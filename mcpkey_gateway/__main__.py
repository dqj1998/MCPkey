"""
python -m mcpkey_gateway --cmd <upstream-cmd> [args...]

Starts the MCPkey Gateway as an MCP stdio server that proxies the
given upstream MCP server command.

Environment variables:
  FIDO2_GATEWAY_URL   fido2-node base URL  (default: http://localhost:3001)
  FIDO2_RP_ID         WebAuthn rpId        (default: localhost)
  FIDO2_USERNAME      registered username  (default: poc_user)

Example — connect ADK to the gateway instead of the real server:
  StdioServerParameters(
      command="python",
      args=["-m", "mcpkey_gateway", "--cmd", "python",
            "--", "-m", "demo.mcp_server.server"],
  )
"""
import asyncio
import os
import sys

from mcp import StdioServerParameters

from .config import GatewayConfig
from .proxy import run_stdio_gateway


def _parse_args(argv: list[str]) -> tuple[str, list[str]]:
    """Parse: --cmd <cmd> [-- <arg1> <arg2> ...]"""
    if "--cmd" not in argv:
        print("Usage: python -m mcpkey_gateway --cmd <command> [-- <args...>]",
              file=sys.stderr)
        sys.exit(1)
    idx = argv.index("--cmd")
    cmd = argv[idx + 1]
    sep = argv.index("--") if "--" in argv else None
    args = argv[sep + 1:] if sep is not None else []
    return cmd, args


def main() -> None:
    cmd, args = _parse_args(sys.argv[1:])

    upstream = StdioServerParameters(command=cmd, args=args)
    config = GatewayConfig(
        fido2_url=os.getenv("FIDO2_GATEWAY_URL", "http://localhost:3001"),
        rp_id=os.getenv("FIDO2_RP_ID", "localhost"),
        username=os.getenv("FIDO2_USERNAME", "poc_user"),
    )

    asyncio.run(run_stdio_gateway(upstream, config))


if __name__ == "__main__":
    main()
