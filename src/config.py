import os
from dotenv import load_dotenv

load_dotenv()

def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"Missing {name}. Copy .env.example to .env and configure it."
        )
    return value

def get_config() -> dict:
    return {
        "openai_api_key": required_env("OPENAI_API_KEY"),
        "openai_model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        "github_token": required_env("GITHUB_TOKEN"),
        "github_mcp_url": os.getenv(
            "GITHUB_MCP_URL", "https://api.githubcopilot.com/mcp/"
        ),
        "github_mcp_toolsets": os.getenv("GITHUB_MCP_TOOLSETS", "").strip(),
    }
