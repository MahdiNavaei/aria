from __future__ import annotations

from mcp.server.fastmcp import FastMCP

server = FastMCP("ARIA External MCP Test Server")


@server.tool()
def echo(text: str) -> dict[str, str]:
    return {"echo": text}


@server.tool()
def sum_numbers(a: int, b: int) -> dict[str, int]:
    return {"total": a + b}


if __name__ == "__main__":
    server.run(transport="stdio")
