from agentguard.integrations.langchain import is_langchain_available


def test_langchain_integration_optional():
    # langchain-core is an optional extra; handler import should not break base install.
    assert is_langchain_available() in (True, False)
