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
:root { color-scheme: light; --ink:#17243b; --muted:#73819a; --line:#e6ebf4; --violet:#7567e8; --cyan:#43b9c9; }
.stApp {
  background:
    radial-gradient(ellipse at 8% 3%, rgba(190,213,255,.42), transparent 30%),
    radial-gradient(ellipse at 93% 12%, rgba(222,205,255,.40), transparent 28%),
    radial-gradient(ellipse at 50% 100%, rgba(198,245,237,.26), transparent 35%),
    #f7f9fd;
  color:var(--ink);
}
/* Remove Streamlit's thin top decoration/status stripe and default red accents. */
[data-testid="stDecoration"], [data-testid="stStatusWidget"] { display:none !important; }
[data-testid="stHeader"] { background:rgba(247,249,253,.82); }
[data-testid="stSidebar"] {
  background:linear-gradient(165deg,#f0f5ff 0%,#f7f3ff 55%,#effaf8 100%);
  border-right:1px solid #e3e9f3;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color:#263650; }
.block-container { padding-top:1.45rem; padding-bottom:3.5rem; max-width:1480px; }
.hero {
  position:relative; isolation:isolate; overflow:hidden; padding:30px 34px; margin:3px 0 24px;
  border:1px solid rgba(194,205,230,.78); border-radius:25px;
  background:linear-gradient(112deg,rgba(255,255,255,.96),rgba(239,245,255,.94) 52%,rgba(247,241,255,.96));
  box-shadow:0 18px 48px rgba(70,88,135,.09);
  animation:rpEnter .7s cubic-bezier(.2,.7,.2,1) both;
}
.hero:before,.hero:after { content:""; position:absolute; z-index:-1; border-radius:50%; pointer-events:none; }
.hero:before { width:260px;height:260px;right:-55px;top:-155px;background:linear-gradient(135deg,#9da7ff,#77d9e6);opacity:.24;filter:blur(3px);animation:rpFloat 9s ease-in-out infinite alternate; }
.hero:after { width:150px;height:150px;right:180px;bottom:-125px;background:#c9baff;opacity:.22;filter:blur(4px); }
.hero h1 { color:#182743; font-size:clamp(1.8rem,3vw,2.45rem); letter-spacing:-.05em; margin:0 0 7px; font-weight:800; }
.hero p { color:#687792; margin:0; font-size:1rem; }
.hero-kicker { display:inline-flex;align-items:center;gap:8px;color:#6558c9;text-transform:uppercase;letter-spacing:.14em;font-size:.69rem;font-weight:800;margin-bottom:10px; }
.hero-kicker:before { content:"";width:7px;height:7px;border-radius:50%;background:#42b9aa;box-shadow:0 0 0 4px rgba(66,185,170,.13); }
.repo-card {
  position:relative;overflow:hidden;background:rgba(255,255,255,.9);border:1px solid #e2e8f2;border-radius:17px;
  padding:18px 19px;min-height:112px;box-shadow:0 8px 24px rgba(55,76,120,.055);
  transition:transform .24s ease,box-shadow .24s ease,border-color .24s ease;animation:rpEnter .55s ease both;
}
.repo-card:after { content:"";position:absolute;right:-24px;bottom:-40px;width:92px;height:92px;border-radius:50%;background:linear-gradient(135deg,rgba(142,147,245,.12),rgba(92,204,205,.10)); }
.repo-card:hover { transform:translateY(-5px);box-shadow:0 17px 34px rgba(76,91,150,.13);border-color:#c4c9f4; }
.repo-label { color:#77849b;font-size:.79rem;font-weight:700;letter-spacing:.015em; }
.repo-value { color:#26375a;font-size:1.58rem;font-weight:790;margin-top:8px;letter-spacing:-.04em;overflow-wrap:anywhere; }
/* Inputs: consistent heights, soft borders, no red focus/validation glow. */
[data-testid="stTextInput"] input,[data-testid="stChatInput"] textarea,[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,[data-testid="stSelectbox"] [data-baseweb="select"] > div {
  background:#fff !important;color:#263650 !important;border:1px solid #dce4f0 !important;
  border-radius:12px !important;min-height:44px;box-shadow:0 2px 7px rgba(55,76,120,.025) !important;
  transition:border-color .2s ease,box-shadow .2s ease,transform .2s ease !important;
}
[data-testid="stTextInput"] input:focus,[data-testid="stChatInput"] textarea:focus,[data-testid="stTextArea"] textarea:focus,
[data-testid="stNumberInput"] input:focus,[data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within {
  border-color:#9b96ee !important;outline:none !important;box-shadow:0 0 0 3px rgba(133,124,232,.12) !important;
}
[data-testid="stTextInput"] input::placeholder,[data-testid="stChatInput"] textarea::placeholder { color:#a1abc0 !important; }
[data-testid="stTextInput"] label,[data-testid="stSelectbox"] label { color:#53627d;font-weight:650; }
.stButton > button {
  min-height:43px;border-radius:12px;border:1px solid #dce3f0;color:#3c4d6d;background:rgba(255,255,255,.94);
  font-weight:680;letter-spacing:.005em;box-shadow:0 4px 12px rgba(50,70,110,.045);
  transition:transform .2s ease,box-shadow .2s ease,border-color .2s ease,filter .2s ease;
}
.stButton > button:hover { border-color:#aaa5ed;color:#5149bd;transform:translateY(-2px);box-shadow:0 9px 20px rgba(87,91,180,.13); }
.stButton > button:active { transform:translateY(0) scale(.985); }
.stButton > button[kind="primary"] { color:#fff;border:0;background:linear-gradient(112deg,#7169e8 0%,#8a72e9 55%,#45b9c7 100%);box-shadow:0 8px 18px rgba(113,105,232,.2); }
.stButton > button[kind="primary"]:hover { color:#fff;filter:saturate(1.08) brightness(1.04);box-shadow:0 12px 25px rgba(113,105,232,.27); }
[data-testid="stTabs"] [role="tablist"] { gap:8px;border-bottom:1px solid #e4eaf3;padding-bottom:4px; }
[data-testid="stTabs"] button[role="tab"] { border-radius:11px 11px 7px 7px;color:#73809a;padding:10px 15px;font-weight:650;transition:all .2s ease; }
[data-testid="stTabs"] button[role="tab"]:hover { background:#f0f1ff;color:#5d56c9; }
[data-testid="stTabs"] button[aria-selected="true"] { color:#5c55c9;background:#efefff;border-bottom:2px solid #8178e8; }
[data-testid="stExpander"], [data-testid="stDataFrame"], [data-testid="stMetric"] {
  background:rgba(255,255,255,.78);border:1px solid #e3e9f2;border-radius:15px;overflow:hidden;
}
[data-testid="stMetric"] { padding:13px; }
[data-testid="stChatMessage"] { background:rgba(255,255,255,.82);border:1px solid #e6ebf3;border-radius:15px;padding:12px 14px;animation:rpEnter .35s ease both; }
.activity { border:1px solid #e4eaf3;border-left:3px solid #8a80e8;padding:10px 13px;margin:8px 0;background:rgba(255,255,255,.92);border-radius:11px;font-size:.85rem;color:#34415c;animation:rpSlide .35s ease both; }
.small-muted { color:#77849b;font-size:.86rem; }
.stMarkdown,[data-testid="stCaptionContainer"] { color:#34415c; }
[data-testid="stAlert"] { border-radius:12px; }
/* Quietly animate content; keep motion subtle and honor accessibility preferences. */
@keyframes rpEnter { from { opacity:0;transform:translateY(11px); } to { opacity:1;transform:translateY(0); } }
@keyframes rpSlide { from { opacity:0;transform:translateX(8px); } to { opacity:1;transform:translateX(0); } }
@keyframes rpFloat { from { transform:translate3d(0,0,0) scale(1); } to { transform:translate3d(-18px,20px,0) scale(1.08); } }
@media (max-width:760px) { .hero { padding:23px 20px;border-radius:19px; } .repo-value { font-size:1.35rem; } }
@media (prefers-reduced-motion:reduce) { *,*:before,*:after { animation:none !important;transition:none !important;scroll-behavior:auto !important; } }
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
    if st.button("✧  New Chat", use_container_width=True):
        st.session_state.chat = []
        st.rerun()
    if st.button("⌫  Clear Analysis", use_container_width=True):
        clear_analysis()
        st.rerun()
    st.markdown("---")
    st.caption("Public repositories only · No GitHub token required")

st.markdown(
    '<section class="hero"><div class="hero-kicker">AI-powered developer workspace</div>'
    '<h1>◈ RepoPilot AI</h1>'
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
        analyze_clicked = st.button("✦  Analyze Repository", type="primary", use_container_width=True)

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
        ("✦ Stars", info["stars"]), ("⑂ Forks", info["forks"]),
        ("◉ Open issues", info["open_issues"]), ("♙ Owner", info["owner"]),
    ]
    for col, (label, value) in zip(cols, metrics):
        with col:
            display_value = f"{value:,}" if isinstance(value, (int, float)) else str(value)
            st.markdown(
                f'<div class="repo-card"><div class="repo-label">{label}</div>'
                f'<div class="repo-value">{display_value}</div></div>',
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
