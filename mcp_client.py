import os
import shutil
import sys
from pathlib import Path
from typing import Any

import certifi
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_mcp_adapters.client import MultiServerMCPClient
from pydantic import SecretStr

from tools.tavily_tool import tavily_search

# =========================================================
# Environment setup
# =========================================================

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Support both environment-variable names.
AVIATION_STACK_API_KEY = os.getenv("AVIATION_STACK_API_KEY") or os.getenv(
    "AVIATIONSTACK_API_KEY"
)

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

WEATHER_SERVER_PATH = BASE_DIR / "custom_weather_mcp_server.py"
UVX_COMMAND = shutil.which("uvx") or "uvx"

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing. Please add it to your .env file.")

llm = ChatGroq(model="openai/gpt-oss-120b", api_key=SecretStr(GROQ_API_KEY))


def _subprocess_env(**updates: str | None) -> dict[str, str]:
    """
    Preserve the current process environment and add MCP API keys
    for the subprocess.
    """

    env = os.environ.copy()

    for key, value in updates.items():
        if value:
            env[key] = value

    return env


# =========================================================
# MCP client
# =========================================================


client = MultiServerMCPClient(
    {
        "tavily": {
            "transport": "streamable_http",
            "url": (f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY or ''}"),
        },
        "aviationstack": {
            "transport": "stdio",
            "command": UVX_COMMAND,
            "args": [
                "aviationstack-mcp",
            ],
            "env": _subprocess_env(
                AVIATION_STACK_API_KEY=AVIATION_STACK_API_KEY,
            ),
        },
        "weather": {
            "transport": "stdio",
            # Uses the Python executable from the active Conda environment.
            "command": sys.executable,
            # Uses the weather server inside the current project folder.
            "args": [
                str(WEATHER_SERVER_PATH),
            ],
            "env": _subprocess_env(
                OPENWEATHER_API_KEY=OPENWEATHER_API_KEY,
            ),
        },
    }
)


async def get_all_tools():
    tools = await client.get_tools()

    print("\nAvailable tools:\n")

    for tool in tools:
        print(tool.name)


search_tool = None
aviation_tools = {}


async def initialize_mcp():
    global search_tool
    global aviation_tools

    if search_tool is not None and aviation_tools:
        return

    tools = await client.get_tools()

    print("\nAvailable tools:\n")

    for tool in tools:
        print(tool.name)

    search_tool = next(tool for tool in tools if tool.name == "tavily_search")

    aviation_tools = {tool.name: tool for tool in tools if tool.name != "tavily_search"}


# =========================================================
# Tavily MCP
# =========================================================


async def tavily_mcp_search(query: str):
    await initialize_mcp()
    tool = search_tool

    if tool is None:
        raise RuntimeError("Tavily MCP tool is not initialized.")
    result = await tool.ainvoke({"query": query})

    return result


# =========================================================
# AviationStack MCP
# =========================================================
async def aviation_mcp_call(tool_name: str, tool_args: dict[str, Any] | None = None):
    tools = await client.get_tools()

    tool = next(t for t in tools if t.name == tool_name)
    result = await tool.ainvoke(tool_args or {})

    return result


# =========================================================
# Weather MCP
# =========================================================

weather_tool = None
forecast_tool = None


async def initialize_weather_tools():
    global weather_tool, forecast_tool
    if weather_tool is not None:
        return

    tools = await client.get_tools()

    weather_tool = next(t for t in tools if t.name == "get_current_weather")

    forecast_tool = next(t for t in tools if t.name == "get_forecast")


async def weather_mcp_search(city: str):
    await initialize_weather_tools()
    tool = weather_tool

    if tool is None:
        raise RuntimeError("Weather MCP tool is not initialized.")

    return await tool.ainvoke(
        {
            "city": city,
        }
    )


async def forecast_mcp_search(city: str):
    await initialize_weather_tools()

    tool = weather_tool

    if tool is None:
        raise RuntimeError("Forecast MCP tool is not initialized.")

    return await tool.ainvoke(
        {
            "city": city,
        }
    )


# =========================================================
# Destination extractor
# =========================================================


def extract_destination(query: str) -> str:
    prompt = f"""
Extract only the destination city or country from the travel request.

Travel request:
{query}

Return only the destination name.
Do not add any explanation.
"""

    response = llm.invoke(prompt)

    destination = str(response.content).strip()

    if not destination:
        raise ValueError("The destination could not be extracted.")

    return destination
