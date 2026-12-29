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
:root { color-scheme: light; }
.stApp {
  background: radial-gradient(circle at 8% 4%, rgba(191,219,254,.55), transparent 27%),
              radial-gradient(circle at 94% 8%, rgba(221,214,254,.55), transparent 25%),
              linear-gradient(135deg, #f8fbff 0%, #f7f5ff 48%, #f2fbfa 100%);
  color: #17233b;
}
[data-testid="stHeader"] { background: rgba(248,251,255,.78); }
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #eef5ff 0%, #f4f0ff 52%, #effaf8 100%);
  border-right: 1px solid #dce5f2;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color: #24324b; }
.block-container { padding-top: 1.35rem; padding-bottom: 3rem; max-width: 1480px; }
.hero {
  position: relative; overflow: hidden; padding: 26px 30px; margin: 4px 0 22px;
  border: 1px solid rgba(179,195,226,.75); border-radius: 22px;
  background: linear-gradient(112deg, rgba(255,255,255,.94), rgba(239,245,255,.92) 48%, rgba(246,241,255,.94));
  box-shadow: 0 14px 40px rgba(68,91,140,.09);
  animation: riseIn .65s ease-out both;
}
.hero:after {
  content: ""; position: absolute; width: 240px; height: 240px; right: -68px; top: -125px;
  border-radius: 50%; background: linear-gradient(135deg, #a5b4fc, #67e8f9);
  opacity: .22; filter: blur(2px); animation: floatGlow 7s ease-in-out infinite alternate;
}
.hero h1 { color:#17233b; font-size:2.15rem; letter-spacing:-.045em; margin:0 0 6px; }
.hero p { color:#63718b; margin:0; font-size:1rem; }
.hero-kicker { color:#6557c8; text-transform:uppercase; letter-spacing:.13em; font-size:.7rem; font-weight:800; margin-bottom:8px; }
.repo-card {
  background: rgba(255,255,255,.88); border:1px solid #e0e7f2; border-radius:16px;
  padding:17px 18px; min-height:108px; box-shadow:0 8px 24px rgba(55,76,120,.055);
  transition: transform .22s ease, box-shadow .22s ease, border-color .22s ease;
  animation: riseIn .55s ease-out both;
}
.repo-card:hover { transform:translateY(-4px); box-shadow:0 14px 30px rgba(76,91,150,.13); border-color:#b8c5f4; }
.repo-label { color:#71809a; font-size:.82rem; font-weight:650; }
.repo-value { color:#26375a; font-size:1.65rem; font-weight:760; margin-top:6px; letter-spacing:-.035em; }
.activity { border:1px solid #e2e9f4; border-left:4px solid #7c83ee; padding:10px 12px; margin:8px 0;
  background:rgba(255,255,255,.9); border-radius:10px; font-size:.86rem; color:#34415c;
  animation: slideIn .35s ease-out both; }
.small-muted { color:#71809a; font-size:.86rem; }
.stMarkdown, [data-testid="stCaptionContainer"] { color:#34415c; }
[data-testid="stMetric"] { background:#fff; border:1px solid #e2e9f4; border-radius:14px; padding:12px; }
[data-testid="stTabs"] [role="tablist"] { gap:8px; border-bottom:1px solid #e1e8f2; }
[data-testid="stTabs"] button[role="tab"] { border-radius:10px 10px 0 0; color:#65728a; padding:10px 16px; }
[data-testid="stTabs"] button[aria-selected="true"] { color:#5b55c8; background:#eeefff; border-bottom:2px solid #7774e8; }
.stButton > button {
  border-radius:11px; border:1px solid #d5def0; color:#35466a; background:#fff;
  font-weight:650; transition:all .2s ease; box-shadow:0 3px 10px rgba(50,70,110,.04);
}
.stButton > button:hover { border-color:#9999ec; color:#5149bd; transform:translateY(-1px); box-shadow:0 7px 18px rgba(87,91,180,.12); }
.stButton > button[kind="primary"] { color:white; border:0; background:linear-gradient(110deg,#6968df,#8b72e8 55%,#4bb9c7); }
.stButton > button[kind="primary"]:hover { filter:brightness(1.06); box-shadow:0 8px 20px rgba(105,104,223,.25); }
[data-testid="stTextInput"] input, [data-testid="stChatInput"] textarea {
  background:#fff; color:#24324b; border:1px solid #dce4f1; border-radius:11px;
}
[data-testid="stTextInput"] input:focus, [data-testid="stChatInput"] textarea:focus { border-color:#8d8ce9; box-shadow:0 0 0 3px rgba(141,140,233,.13); }
[data-testid="stExpander"] { background:rgba(255,255,255,.72); border:1px solid #e0e7f2; border-radius:14px; }
[data-testid="stChatMessage"] { background:rgba(255,255,255,.76); border:1px solid #e5eaf3; border-radius:14px; }
[data-testid="stDataFrame"] { border:1px solid #e2e9f4; border-radius:12px; overflow:hidden; }
@keyframes riseIn { from { opacity:0; transform:translateY(12px); } to { opacity:1; transform:translateY(0); } }
@keyframes slideIn { from { opacity:0; transform:translateX(9px); } to { opacity:1; transform:translateX(0); } }
@keyframes floatGlow { from { transform:translate(0,0) scale(1); } to { transform:translate(-18px,22px) scale(1.12); } }
@media (prefers-reduced-motion: reduce) { *, *:before, *:after { animation:none !important; transition:none !important; } }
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

st.markdown(
    '<section class="hero"><div class="hero-kicker">AI-powered developer workspace</div>'
    '<h1>🐙 RepoPilot AI</h1>'
    '<p>Understand any public GitHub repository. Ask smarter questions. Ship with confidence.</p>'
    '</section>',
    unsafe_allow_html=True,
)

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
                f'<div class="repo-value">{value:,}</div></div>'
               if isinstance(value, (int, float))
               else f'<div class="repo-value">{value}</div></div>',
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
