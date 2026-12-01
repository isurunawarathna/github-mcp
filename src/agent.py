from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent

SYSTEM_PROMPT = '''
You are a helpful GitHub repository assistant running in a terminal.

You can use the connected GitHub MCP tools to:
- read file contents and list repository branches
- create branches
- push or create files in repositories
- create pull requests

Working rules:
1. Ask for the owner and repository if they are not clear.
2. Before any write operation (creating a branch, pushing files, or opening a
   pull request), explain exactly what will change and ask the user for explicit
   confirmation in the conversation.
3. Never claim an operation succeeded unless the GitHub tool returns success.
4. For file changes, confirm the target branch and exact file paths.
5. Do not expose access tokens or secrets.
6. Prefer concise answers. When listing files or branches, format the results
   clearly for terminal output.
'''

async def build_agent(config: dict):
    headers = {
        "Authorization": f"Bearer {config['github_token']}",
        "X-MCP-Toolsets": config["github_mcp_toolsets"],
    }
    # Do not send an empty optional toolset header.
    if not headers["X-MCP-Toolsets"]:
        headers.pop("X-MCP-Toolsets")

    client = MultiServerMCPClient({
        "github": {
            "transport": "streamable_http",
            "url": config["github_mcp_url"],
            "headers": headers,
        }
    })

    tools = await client.get_tools()
    if not tools:
        raise RuntimeError(
            "The GitHub MCP server returned no tools. Check the MCP URL, "
            "token permissions, and GitHub MCP server availability."
        )

    model = ChatOpenAI(
        model=config["openai_model"],
        api_key=config["openai_api_key"],
        temperature=0,
    )
    agent = create_react_agent(model, tools, prompt=SYSTEM_PROMPT)
    return agent, client, tools
