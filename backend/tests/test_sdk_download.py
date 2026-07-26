"""The SDK download the dashboard offers has to be a real, installable package."""

from __future__ import annotations

import io
import tarfile

import pytest

from app import sdk_package

# The client fixture already sends a valid key; blank it to test the unauthenticated path.
NO_AUTH = {"X-API-Key": ""}


async def test_info_reports_the_version_from_the_sdk_source(client):
    res = await client.get("/sdk/info")
    assert res.status_code == 200
    body = res.json()

    root = sdk_package.sdk_root()
    assert root is not None, "SDK source tree should be present in a repo checkout"
    assert body["version"] == sdk_package.sdk_version(root)
    assert body["filename"] == f"agentguard-{body['version']}.tar.gz"
    assert body["size_bytes"] > 0
    assert len(body["sha256"]) == 64
    assert body["python_requires"].startswith(">=3.")


@pytest.mark.parametrize("path", ["/sdk/info", "/sdk/download"])
async def test_requires_authentication(client, path):
    assert (await client.get(path, headers=NO_AUTH)).status_code == 401


@pytest.mark.parametrize("path", ["/sdk/info", "/sdk/download"])
async def test_rejects_a_bad_api_key(client, path):
    res = await client.get(path, headers={"X-API-Key": "agk_not_a_real_key"})
    assert res.status_code == 401


async def test_download_returns_a_tarball_named_for_the_version(client):
    res = await client.get("/sdk/download")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/gzip"

    info = (await client.get("/sdk/info")).json()
    assert info["filename"] in res.headers["content-disposition"]
    assert res.headers["x-checksum-sha256"] == info["sha256"]
    assert len(res.content) == info["size_bytes"]


async def test_archive_has_the_layout_pip_expects_of_an_sdist(client):
    """pip only treats it as a source distribution if pyproject.toml sits under a
    single ``name-version/`` directory."""
    res = await client.get("/sdk/download")
    with tarfile.open(fileobj=io.BytesIO(res.content), mode="r:gz") as tar:
        names = tar.getnames()

    version = (await client.get("/sdk/info")).json()["version"]
    prefix = f"agentguard-{version}"

    assert f"{prefix}/pyproject.toml" in names
    assert f"{prefix}/agentguard/__init__.py" in names
    assert f"{prefix}/agentguard/py.typed" in names
    assert f"{prefix}/README.md" in names
    assert all(name.startswith(f"{prefix}/") for name in names)


async def test_archive_excludes_build_artefacts_and_caches(client):
    res = await client.get("/sdk/download")
    with tarfile.open(fileobj=io.BytesIO(res.content), mode="r:gz") as tar:
        names = tar.getnames()

    assert not any("__pycache__" in name for name in names)
    assert not any(name.endswith((".pyc", ".pyo")) for name in names)
    assert not any(".pytest_cache" in name for name in names)
    assert not any("/dist/" in name or "/build/" in name for name in names)
    assert not any(".egg-info" in name for name in names)


async def test_repeated_downloads_are_served_from_cache(client):
    first = await client.get("/sdk/download")
    second = await client.get("/sdk/download")

    assert first.content == second.content
    assert first.headers["etag"] == second.headers["etag"]


async def test_missing_sdk_reports_404(client, monkeypatch):
    """A deployment built without the SDK should say so rather than half-work."""
    monkeypatch.setattr(sdk_package, "sdk_root", lambda: None)
    assert (await client.get("/sdk/info")).status_code == 404
    assert (await client.get("/sdk/download")).status_code == 404


def test_archive_is_byte_identical_between_builds():
    """The dashboard publishes a checksum, so the same source must produce the same file."""
    root = sdk_package.sdk_root()
    assert root is not None
    first = sdk_package.build_archive(root)
    second = sdk_package.build_archive(root)

    assert first.content == second.content
    assert first.sha256 == second.sha256


def test_version_is_read_without_importing_the_sdk(tmp_path):
    """Parsed from source: the API environment does not have the SDK installed."""
    package = tmp_path / "agentguard"
    package.mkdir()
    (package / "__init__.py").write_text('__version__ = "9.9.9"\n', encoding="utf-8")
    assert sdk_package.sdk_version(tmp_path) == "9.9.9"


def test_version_falls_back_when_it_cannot_be_parsed(tmp_path):
    package = tmp_path / "agentguard"
    package.mkdir()
    (package / "__init__.py").write_text("# no version here\n", encoding="utf-8")
    assert sdk_package.sdk_version(tmp_path) == "0.0.0"


def test_configured_directory_wins_over_the_guessed_layout(tmp_path, monkeypatch):
    """A container can put the SDK anywhere, so the setting has to take precedence."""
    package = tmp_path / "agentguard"
    package.mkdir()
    (package / "__init__.py").write_text('__version__ = "1.2.3"\n', encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text("[project]\n", encoding="utf-8")

    monkeypatch.setattr(sdk_package, "get_settings", lambda: _Settings(str(tmp_path)))
    assert sdk_package.sdk_root() == tmp_path


class _Settings:
    def __init__(self, sdk_source_dir: str) -> None:
        self.sdk_source_dir = sdk_source_dir
