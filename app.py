"""RepoPilot AI — GitHub Repository Analyst dashboard."""
from __future__ import annotations

import os
from datetime import datetime
import streamlit as st
import pandas as pd

from github_client import GitHubClient, GitHubAPIError
from agent import run_repository_analysis
from memory_store import MemoryStore

st.set_page_config(page_title="RepoPilot AI", page_icon="🐙", layout="wide")

st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp { background: #0d1117; color: #e6edf3; }
[data-testid="stSidebar"] { background: #010409; border-right: 1px solid #30363d; }
.block-container { padding-top: 1.6rem; max-width: 1450px; }
.repo-card { background:#161b22; border:1px solid #30363d; border-radius:12px;
             padding:16px 18px; min-height:105px; }
.repo-label { color:#8b949e; font-size:0.82rem; }
.repo-value { color:#f0f6fc; font-size:1.65rem; font-weight:700; margin-top:5px; }
.activity { border-left:3px solid #238636; padding:7px 10px; margin:7px 0;
            background:#161b22; border-radius:4px; font-size:0.86rem; }
.small-muted { color:#8b949e; font-size:0.85rem; }
div.stButton > button { border-radius:8px; }
</style>
""", unsafe_allow_html=True)

def init_state():
    defaults = {
        "repo_url": "", "repo_info": None, "languages": {}, "readme": None,
        "readme_summary": "", "chat": [], "activity": [], "analysis_ready": False,
        "last_error": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_state()

def log_activity(event):
    st.session_state.activity.append({
        "time": datetime.now().strftime("%H:%M:%S"),
        "tool": event.get("tool", "Tool"),
        "status": event.get("status", "executed"),
    })

def clear_analysis():
    for key, value in {
        "repo_url": "", "repo_info": None, "languages": {}, "readme": None,
        "readme_summary": "", "chat": [], "activity": [],
        "analysis_ready": False, "last_error": None,
    }.items():
        st.session_state[key] = value

with st.sidebar:
    st.markdown("## 🐙 RepoPilot AI")
    st.caption("GitHub Repository Analyst Agent")
    st.markdown("---")
    st.markdown("### Gemini configuration")
    api_key = st.text_input(
        "Gemini API key", type="password",
        value=st.session_state.get("gemini_key", ""),
        help="Used only for this app session. Never commit this key.",
    )
    st.session_state.gemini_key = api_key
    if api_key:
        st.success("API key entered")
    else:
        st.info("Add a Gemini key to enable AI analysis.")
    model_text = st.text_input(
        "Model fallback order",
        value="gemini-3.6-flash,gemini-3.1-flash",
        help="Comma-separated Gemini model IDs supported by your Google AI Studio account.",
    )
    st.markdown("---")
    st.markdown("### Optional long-term memory")
    mongo_uri = st.text_input(
        "MongoDB Atlas URI", type="password",
        help="Leave blank to use session-only memory.",
    )
    if mongo_uri:
        st.caption("MongoDB connection is checked when memory is used.")
    store = MemoryStore(mongo_uri or None)
    if store.enabled:
        st.success("MongoDB Atlas connected")
    elif mongo_uri:
        st.warning("MongoDB unavailable; session memory will continue.")
    else:
        st.caption("Disabled — app works without MongoDB.")
    st.markdown("---")
    if st.button("＋ New Chat", use_container_width=True):
        st.session_state.chat = []
        st.rerun()
    if st.button("Clear Analysis", use_container_width=True):
        clear_analysis()
        st.rerun()
    st.markdown("---")
    st.caption("Public repositories only · No GitHub token required")

st.markdown("# 🐙 RepoPilot AI")
st.markdown("Explore a public GitHub repository with an AI-powered technical analyst.")
st.markdown('<p class="small-muted">Powered by CrewAI · Gemini · GitHub REST API</p>', unsafe_allow_html=True)

with st.container(border=True):
    left, right = st.columns([5, 1])
    with left:
        repo_input = st.text_input(
            "GitHub repository URL",
            value=st.session_state.repo_url,
            placeholder="https://github.com/streamlit/streamlit",
            label_visibility="visible",
        )
    with right:
        st.write("")
        analyze_clicked = st.button("Analyze Repository", type="primary", use_container_width=True)

if analyze_clicked:
    try:
        # Validate URL and fetch the three live GitHub resources for dashboard rendering.
        client = GitHubClient()
        with st.spinner("Fetching live repository data from GitHub..."):
            info = client.repository_info(repo_input)
            languages = client.languages(repo_input)
            readme = client.readme(repo_input)
        st.session_state.repo_url = repo_input.strip()
        st.session_state.repo_info = info
        st.session_state.languages = languages
        st.session_state.readme = readme
        st.session_state.analysis_ready = True
        st.session_state.activity.extend([
            {"time": datetime.now().strftime("%H:%M:%S"), "tool": "repository_info", "status": "completed (GitHub REST API)"},
            {"time": datetime.now().strftime("%H:%M:%S"), "tool": "language_analyzer", "status": "completed (GitHub REST API)"},
            {"time": datetime.now().strftime("%H:%M:%S"), "tool": "readme_reader", "status": "completed (GitHub REST API)"},
        ])
        if store.enabled:
            store.save_analysis(repo_input.strip(), info["name"])
        st.success(f"Repository loaded: {info['name']}")
    except (ValueError, GitHubAPIError) as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Could not analyze repository: {exc}")

if st.session_state.analysis_ready and st.session_state.repo_info:
    info = st.session_state.repo_info
    st.markdown(f"### [{info['name']}]({info['url']})")
    st.caption(info["description"])
    cols = st.columns(4)
    metrics = [
        ("⭐ Stars", info["stars"]), ("⑂ Forks", info["forks"]),
        ("◉ Open issues", info["open_issues"]), ("Owner", info["owner"]),
    ]
    for col, (label, value) in zip(cols, metrics):
        with col:
            st.markdown(
                f'<div class="repo-card"><div class="repo-label">{label}</div>'
                f'<div class="repo-value">{value:,}</div></div>',
                unsafe_allow_html=True,
            )
    st.write("")
    tab_overview, tab_readme, tab_chat = st.tabs(["📊 Overview", "📘 README & Docs", "💬 Ask the Agent"])
    with tab_overview:
        c1, c2 = st.columns([1.2, 1])
        with c1:
            st.markdown("#### Programming languages")
            languages = st.session_state.languages
            if languages:
                df = pd.DataFrame(
                    [{"Language": name, "Bytes": count} for name, count in languages.items()]
                ).sort_values("Bytes", ascending=False)
                df["Usage (%)"] = (df["Bytes"] / df["Bytes"].sum() * 100).round(2)
                st.bar_chart(df.set_index("Language")["Usage (%)"], height=280)
                st.dataframe(df[["Language", "Usage (%)", "Bytes"]], hide_index=True, use_container_width=True)
            else:
                st.info("GitHub reports no language data for this repository.")
        with c2:
            st.markdown("#### Repository details")
            st.write(f"**Default branch:** `{info['default_branch']}`")
            st.write(f"**License:** {info['license']}")
            st.write(f"**Last updated:** {info['updated_at']}")
            st.write(f"**Repository:** [Open on GitHub]({info['url']})")
            st.caption("Language percentages are calculated from GitHub's language byte counts.")
    with tab_readme:
        readme = st.session_state.readme or {}
        st.markdown(f"#### {readme.get('name', 'README')}")
        if readme.get("html_url"):
            st.markdown(f"[View original README]({readme['html_url']})")
        readme_text = readme.get("content", "")
        if readme_text:
            st.markdown("**Documentation preview**")
            st.code(readme_text[:12000], language="markdown")
        else:
            st.info("This repository does not expose a README through the GitHub API.")
    with tab_chat:
        st.markdown("#### Chat with RepositoryAnalystAgent")
        st.caption("Ask about architecture, languages, setup instructions, dependencies or documented behavior.")
        for item in st.session_state.chat:
            with st.chat_message(item["role"]):
                st.markdown(item["content"])
        prompt = st.chat_input("Ask a technical question about this repository...")
        if prompt:
            st.session_state.chat.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            if not api_key:
                answer = "Please enter your Gemini API key in the sidebar to use the AI agent."
                st.session_state.chat.append({"role": "assistant", "content": answer})
                with st.chat_message("assistant"):
                    st.warning(answer)
            else:
                # Keep the latest conversation turns in session state as short-term context.
                history = st.session_state.chat[-8:-1]
                context = "\n".join(
                    f"{item['role']}: {item['content']}" for item in history
                )
                question = f"Recent conversation:\n{context}\n\nCurrent question: {prompt}"
                with st.chat_message("assistant"):
                    with st.spinner("RepositoryAnalystAgent is checking repository evidence..."):
                        try:
                            answer = run_repository_analysis(
                                st.session_state.repo_url,
                                question,
                                api_key,
                                [m.strip() for m in model_text.split(",") if m.strip()],
                                log_activity,
                            )
                            st.markdown(answer)
                        except Exception as exc:
                            answer = f"**Agent error:** {exc}"
                            st.error(answer)
                st.session_state.chat.append({"role": "assistant", "content": answer})

    with st.expander("🧭 Agent Activity", expanded=True):
        if st.session_state.activity:
            for event in reversed(st.session_state.activity[-15:]):
                st.markdown(
                    f'<div class="activity"><b>{event["tool"]}</b> · '
                    f'{event["status"]} <span style="float:right;color:#8b949e">'
                    f'{event["time"]}</span></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("Tool execution events will appear here.")
else:
    st.markdown("")
    st.info("Paste a public GitHub repository URL and select **Analyze Repository** to begin.")
    st.markdown("#### What RepoPilot can inspect")
    a, b, c = st.columns(3)
    a.markdown("**📦 Repository metadata**\n\nStars, forks, open issues, owner and description.")
    b.markdown("**💻 Language breakdown**\n\nProgramming languages and relative byte usage.")
    c.markdown("**📖 Project documentation**\n\nFetch and inspect the repository README.")
