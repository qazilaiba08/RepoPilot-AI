# RepoPilot AI — GitHub Repository Analyst Agent

RepoPilot AI is a Streamlit dashboard that inspects **public GitHub repositories** and answers technical questions with one CrewAI agent named `RepositoryAnalystAgent`.

## Features

- Repository metadata: name, description, stars, forks, open issues and owner.
- Programming language byte counts and calculated usage percentages.
- README retrieval, Base64 decoding and documentation preview.
- Follow-up technical Q&A powered by Gemini through CrewAI.
- Three real CrewAI tools: `repository_info`, `language_analyzer`, and `readme_reader`.
- Session-based short-term conversation memory.
- Optional MongoDB Atlas storage for repository history and a lightweight preference field.
- Gemini transient-error retry with exponential backoff and configurable model fallback order.
- Public GitHub REST API access without a GitHub token.

## Project files

All seven files belong in the repository root:

```text
RepoPilot_AI/
├── app.py
├── agent.py
├── tools.py
├── github_client.py
├── memory_store.py
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.12
- A Gemini API key from Google AI Studio
- Internet access
- Optional: MongoDB Atlas connection string

No GitHub token is required for public repositories. GitHub's unauthenticated API has rate limits; if you hit them, wait before retrying.

## Run locally

1. Install Python 3.12.
2. Download/unzip this project.
3. Open a terminal in the project folder.
4. Create and activate a virtual environment:

   **Windows**
   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\activate
   ```

   **macOS/Linux**
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```

5. Install packages:
   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
6. Start the app:
   ```bash
   streamlit run app.py
   ```
7. In the sidebar, paste your Gemini API key. Then enter a public GitHub URL and click **Analyze Repository**.

## Gemini setup and safety

1. Open [Google AI Studio](https://aistudio.google.com/app/apikey).
2. Create an API key.
3. Paste it into the password field in RepoPilot's sidebar.

The app does not hardcode credentials or require a `.env` file. The sidebar key is held in Streamlit session state for the active session. For a public deployment, prefer Streamlit Secrets rather than sharing the key in a browser session.

The model fallback field accepts comma-separated model IDs supported by your Google AI Studio account. Defaults are `gemini-3.6-flash,gemini-3.1-flash`; model availability can change. If your account does not support these IDs, enter currently supported IDs in that field. HTTP 429/503-like provider failures are retried with exponential backoff, then the next configured model is attempted.

## Optional MongoDB Atlas

The application works without MongoDB. To enable it:

1. Create a free MongoDB Atlas cluster.
2. Create a database user and allow the Streamlit app's network access in Atlas.
3. Copy the MongoDB connection string.
4. Paste it into **Optional long-term memory → MongoDB Atlas URI** in the sidebar.

The optional collection stores repository URL/name, a small preference field, and timestamp. It does not store Gemini API keys or full chat transcripts. For production, restrict database network access and use a least-privilege database user.

## Deploy with a browser (GitHub + Streamlit Community Cloud)

1. Sign in to [GitHub](https://github.com/).
2. Create a new **public or private** repository, for example `repopilot-ai`.
3. Open the downloaded ZIP on your computer and extract the seven files.
4. In your GitHub repository, choose **Add file → Upload files**.
5. Drag the seven files from the extracted folder into the browser. Ensure `app.py` and `requirements.txt` are at the repository root.
6. Enter a commit message and click **Commit changes**.
7. Open [Streamlit Community Cloud](https://share.streamlit.io/) and sign in with GitHub.
8. Select **Create app → From existing repo**.
9. Choose your repository, branch (usually `main`) and main file path `app.py`.
10. Open **Advanced settings** and select **Python 3.12**.
11. Click **Deploy** and wait for dependency installation.
12. Open the deployed app and enter your Gemini key in the sidebar. Do not commit credentials to GitHub.

Streamlit's browser deployment flow and Python-version setting are documented here:
- [Deploy an app on Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [Manage app dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)

### Recommended production secret setup

For a single-owner deployment, you may add a Streamlit secret named `GEMINI_API_KEY` in the app's **Settings → Secrets** panel. The current UI intentionally asks for a key in the sidebar and does not automatically read a saved secret; this keeps the key-entry flow explicit. If you adapt the app to read secrets, never print or log them.

## Architecture

- `github_client.py`: validates repository URLs and calls GitHub REST API endpoints.
- `tools.py`: defines the three CrewAI tools and reports tool execution events.
- `agent.py`: creates `RepositoryAnalystAgent`, its task and Crew; retries transient Gemini failures.
- `memory_store.py`: optional MongoDB persistence.
- `app.py`: Streamlit UI, session state, charts, README preview and chat.

## Limitations and operational notes

- Only public repositories are supported.
- GitHub language endpoint values are byte counts, not exact source-code line counts.
- README preview is intentionally bounded for display. The reader tool also truncates its output to keep prompts manageable.
- Gemini model IDs, API quotas and availability vary by account and may change; use the model fallback field to set IDs available to your account.
- Short-term memory is per Streamlit session. MongoDB stores repository history and a preference field, not a full vector-memory system.
- This project was syntax-checked and ZIP-validated. Live GitHub, Gemini, CrewAI provider and MongoDB Atlas integration tests require external credentials/network access and are not represented as live-tested here.

## Troubleshooting

- **Gemini 429/503:** wait, check quota/billing/region and configure a supported fallback model.
- **Model not found:** replace the model IDs in the sidebar with IDs currently available to your Google AI Studio account.
- **GitHub 403:** unauthenticated public API rate limit may have been reached; retry later.
- **README 404:** some repositories do not have a README exposed at the default GitHub README endpoint.
- **MongoDB warning:** the app continues with session memory when Atlas is unavailable.
