# UAVComply MCP Connector (MIT)

Use either native Streamable HTTP (`POST https://www.uavcomply.com/api/mcp`) or the zero-dependency stdio bridge (`bin/uavcomply-mcp-stdio.mjs`) with Claude Desktop, Cursor, Windsurf, or Antigravity.

## Authentication

Generate a workspace API key with `mcp:access` enabled inside **Dashboard -> API & Integrations** and pass it via `UAVCOMPLY_API_KEY` or `Authorization: Bearer <token>`.
