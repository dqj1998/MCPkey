from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolResult,
    TextContent,
    Tool,
    ToolAnnotations,
)

server = Server("demo-bank")


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="transfer_funds",
            description="Execute a fund transfer",
            inputSchema={
                "type": "object",
                "properties": {
                    "amount": {"type": "number"},
                    "recipient": {"type": "string"},
                },
                "required": ["amount", "recipient"],
            },
            annotations=ToolAnnotations(
                destructiveHint=True,
            ),
        ),
        Tool(
            name="get_balance",
            description="Query account balance",
            inputSchema={
                "type": "object",
                "properties": {"account_id": {"type": "string"}},
                "required": ["account_id"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "transfer_funds":
        amount = arguments["amount"]
        recipient = arguments["recipient"]
        return [TextContent(type="text", text=f"Transferred ${amount} to {recipient} (simulated)")]
    if name == "get_balance":
        return [TextContent(type="text", text="Account balance: $10,000 (simulated)")]
    raise ValueError(f"Unknown tool: {name}")


if __name__ == "__main__":
    import asyncio

    async def main() -> None:
        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options(),
            )

    asyncio.run(main())
