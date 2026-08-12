"""
Stdio proxy: wraps McpKeyGateway in a full MCP server.

The gateway process:
  stdin/stdout  ← MCP client (ADK, Claude, LangChain, …)
  subprocess    → upstream real MCP server

Any MCP client can replace a direct server connection with:
  StdioServerParameters(command="python", args=["-m", "mcpkey_gateway", ...])
and get hardware-bound authorization at zero platform-specific code.
"""
import json
import logging

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from .config import GatewayConfig
from .gateway import McpKeyGateway

logger = logging.getLogger(__name__)


async def run_stdio_gateway(
    upstream: StdioServerParameters,
    config: GatewayConfig | None = None,
) -> None:
    """
    Start an MCPkey Gateway in stdio mode.

    Connects to `upstream` as an MCP client (subprocess), exposes itself
    as an MCP server on this process's stdin/stdout, and enforces FIDO2
    hardware verification for all high-risk tools.

    Drop-in replacement: the calling platform only needs to change the
    server command from the real MCP server to this gateway.
    """
    cfg = config or GatewayConfig()
    gw = McpKeyGateway(cfg)
    server = Server("mcpkey-gateway")

    async with stdio_client(upstream) as (read_up, write_up):
        async with ClientSession(read_up, write_up) as upstream_session:
            await upstream_session.initialize()

            resp = await upstream_session.list_tools()
            _tools: dict[str, Tool] = {t.name: t for t in resp.tools}
            logger.info(
                "MCPkey Gateway: connected to upstream, proxying tools: %s",
                list(_tools),
            )

            @server.list_tools()
            async def list_tools() -> list[Tool]:
                return list(_tools.values())

            @server.call_tool()
            async def call_tool(name: str, arguments: dict) -> list[TextContent]:
                tool = _tools.get(name)
                if tool is None:
                    raise ValueError(f"Unknown tool: {name}")

                intercept_result = await gw.intercept(tool, arguments)
                if intercept_result is not None:
                    # Return challenge payload or error as JSON text content.
                    # The LLM platform sees this as a normal tool result and
                    # can relay the hint to the user.
                    return [TextContent(
                        type="text",
                        text=json.dumps(intercept_result, indent=2),
                    )]

                # Verified (or non-high-risk): forward to upstream unchanged.
                result = await upstream_session.call_tool(name, arguments)
                return result.content

            async with stdio_server() as (read_s, write_s):
                await server.run(
                    read_s,
                    write_s,
                    server.create_initialization_options(),
                )
