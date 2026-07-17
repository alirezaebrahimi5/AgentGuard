"""Legacy port 8501 — redirects to the Next.js admin console."""

from __future__ import annotations

import os

import streamlit as st

FRONTEND_URL = os.getenv("AGENTGUARD_FRONTEND_URL", "http://localhost:3000").rstrip("/")
ADMIN_URL = f"{FRONTEND_URL}/admin"

st.set_page_config(
    page_title="AgentGuard Admin",
    page_icon="🛡️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    f"""
    <meta http-equiv="refresh" content="0; url={ADMIN_URL}">
    <style>
    .stApp {{ background: #050810; color: #e2e8f0; }}
    #MainMenu, footer, header {{ visibility: hidden; }}
    .redirect-card {{
        max-width: 520px; margin: 4rem auto; padding: 2.5rem;
        border: 1px solid rgba(45, 212, 191, 0.25); border-radius: 16px;
        background: linear-gradient(145deg, rgba(15,23,42,0.95), rgba(5,8,16,0.98));
        text-align: center; font-family: system-ui, sans-serif;
    }}
    .redirect-card h1 {{ font-size: 1.5rem; margin-bottom: 0.5rem; }}
    .redirect-card p {{ color: rgba(255,255,255,0.55); line-height: 1.6; }}
    .redirect-card a {{
        display: inline-block; margin-top: 1.25rem; padding: 0.65rem 1.25rem;
        background: #2dd4bf; color: #050810; border-radius: 8px;
        text-decoration: none; font-weight: 600;
    }}
    </style>
    <div class="redirect-card">
        <h1>Admin moved to Next.js</h1>
        <p>
            The Streamlit console is retired. AgentGuard admin now lives in the
            main app — faster, responsive, and built with shadcn/Radix.
        </p>
        <a href="{ADMIN_URL}">Open Admin Console →</a>
        <p style="margin-top:1rem;font-size:0.85rem;">Redirecting automatically…</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.link_button("Open Admin Console", ADMIN_URL, use_container_width=True)
