import asyncio
from langchain_core.messages import HumanMessage
from src.agent import build_agent
from src.config import get_config

HELP = '''
Examples:
  List branches in owner/repository
  Read README.md from owner/repository on the main branch
  Create a branch named feature/my-change in owner/repository
  Push this content to docs/notes.md on feature/my-change: ...
  Create a pull request from feature/my-change into main

Commands:
  /tools  Show GitHub MCP tools available to this agent
  /help   Show examples
  /exit   Quit
'''

async def run_terminal():
    config = get_config()
    agent, client, tools = await build_agent(config)

    print("\nGitHub LangChain MCP Agent")
    print("--------------------------")
    print(f"Model: {config['openai_model']}")
    print(f"GitHub MCP: {config['github_mcp_url']}")
    print(f"Loaded {len(tools)} GitHub MCP tools.")
    print(HELP)

    try:
        while True:
            try:
                user_input = input("\nYou > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGoodbye.")
                break

            if not user_input:
                continue
            if user_input.lower() in {"/exit", "exit", "quit"}:
                print("Goodbye.")
                break
            if user_input.lower() == "/help":
                print(HELP)
                continue
            if user_input.lower() == "/tools":
                for tool in tools:
                    print(f"- {tool.name}: {tool.description[:180]}")
                continue

            try:
                result = await agent.ainvoke({
                    "messages": [HumanMessage(content=user_input)]
                })
                messages = result.get("messages", [])
                if messages:
                    final_message = messages[-1]
                    content = getattr(final_message, "content", final_message)
                    if isinstance(content, list):
                        content = "\n".join(
                            item.get("text", str(item))
                            if isinstance(item, dict) else str(item)
                            for item in content
                        )
                    print(f"\nAgent > {content}")
                else:
                    print("\nAgent > No response returned.")
            except Exception as exc:
                print(f"\nError > {type(exc).__name__}: {exc}")
    finally:
        # The MCP adapter manages its connections for the lifetime of the
        # client; close support may vary by adapter version.
        close = getattr(client, "close", None)
        if close:
            maybe = close()
            if asyncio.iscoroutine(maybe):
                await maybe

def main():
    try:
        asyncio.run(run_terminal())
    except RuntimeError as exc:
        print(f"Startup error: {exc}")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
