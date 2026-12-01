# GitHub LangChain MCP Agent

A small interactive terminal agent built with LangChain/LangGraph. It connects
to GitHub's hosted remote MCP server and uses the tools exposed by that server.

## Capabilities

Depending on the tools enabled by GitHub and the permissions of your token, you
can ask the agent to:

- Read repository file contents
- List repository branches
- Create a branch
- Push/create files
- Create pull requests

The agent discovers the available tools from the remote MCP server at startup.
Tool names and availability are controlled by the GitHub MCP server.

## Requirements

- Python 3.11 or newer
- An OpenAI API key
- A GitHub fine-grained personal access token with access to the target
  repositories and the required repository permissions
- Network access to `https://api.githubcopilot.com/mcp/`

## Setup (Windows CMD)

```cmd
cd github_langchain_mcp_agent
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e .
copy .env.example .env
notepad .env
```

Set `OPENAI_API_KEY` and `GITHUB_TOKEN` in `.env`.

For the GitHub token, grant only the repositories and permissions required.
Typical operations need repository metadata and contents read/write, plus pull
requests read/write. Exact permission names can change in GitHub settings.
Do not use a broad classic token unless you understand the access it grants.

## Run

```cmd
github-agent
```

Alternatively:

```cmd
python -m src.main
```

## Streamlit web app

Run locally:

```cmd
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Enter your OpenAI key and GitHub token in the sidebar. To use saved keys
(`.env` or Streamlit secrets) instead, set `APP_PASSWORD` there too and enter it
in the sidebar.

Deploy on Streamlit Community Cloud:

1. Push this project to a GitHub repository (`.env` and
   `.streamlit/secrets.toml` are ignored by Git).
2. At <https://share.streamlit.io>, create an app from that repository with
   `streamlit_app.py` as the main file.
3. In **Advanced settings**, choose Python 3.12.
4. Optionally add secrets, using `.streamlit/secrets.toml.example` as the
   template. If you save your own keys, use a long, random `APP_PASSWORD`:
   anyone who knows it can act with your GitHub token.

## Example prompts

```text
List branches in isurunawarathna/my-repository
Read README.md from isurunawarathna/my-repository on main
Create a branch named feature/update-readme in isurunawarathna/my-repository
Push the following content to docs/overview.md on feature/update-readme: ...
Create a pull request from feature/update-readme into main
```

Use `/tools` inside the terminal to inspect the tools actually provided by the
remote server. Use `/help` for examples and `/exit` to quit.

## Configuration

| Variable | Description | Default |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI API key | Required |
| `OPENAI_MODEL` | Chat model | `gpt-4o-mini` |
| `GITHUB_TOKEN` | GitHub fine-grained PAT | Required |
| `GITHUB_MCP_URL` | Remote MCP endpoint | `https://api.githubcopilot.com/mcp/` |
| `GITHUB_MCP_TOOLSETS` | Optional GitHub MCP toolset selection | Empty |

The optional `GITHUB_MCP_TOOLSETS` value is sent as the `X-MCP-Toolsets`
header. Leave it empty unless you want to restrict the toolsets and have
verified the supported names for your GitHub MCP endpoint.

## Important notes

- This project connects to GitHub's remote MCP server; it does not run a local
  GitHub MCP server.
- The server's available tools may change. The `/tools` command shows what the
  endpoint currently exposes.
- The system prompt tells the agent to request confirmation before write
  operations. This is an instruction to the model, not a hard security
  boundary. Review proposed changes and use a least-privilege token.
- Never commit `.env` or paste tokens into prompts, logs, or source files.
- This starter project does not implement a separate deterministic approval
  layer. For production use, add tool-level approval enforcement before
  allowing write operations.

## Troubleshooting

**401 / 403 responses**
- Check that the token is valid and has access to the selected repository.
- Check repository permissions for contents and pull requests.
- Confirm the token has not expired.

**No tools returned**
- Check the remote MCP URL and network access.
- Check GitHub's current remote MCP availability and account eligibility.
- Run the agent and inspect `/tools`.

**Tool not found**
- The requested capability may not be enabled by the remote server or token.
- Inspect `/tools`; do not assume every GitHub MCP deployment exposes every
  operation.

**Model errors**
- Verify `OPENAI_API_KEY` and `OPENAI_MODEL`.
- Ensure your OpenAI project has access to the selected model.
