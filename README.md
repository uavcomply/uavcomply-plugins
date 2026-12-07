# UAVComply Open-Source Plugins & Automation Connectors

MIT-licensed Ground Control plugins, telemetry bridges, SHA-256 verification CLI tools, Model Context Protocol adapters, and webhook templates for integrating third-party flight stacks with [UAVComply](https://www.uavcomply.com).

## Included Packages

| Package | Stack | Primary Endpoints |
| :--- | :--- | :--- |
| `mission-planner-plugin/` | C# .NET Mission Planner Plugin | `POST /api/v1/telemetry/ingest`, `POST /api/v1/dispatch/check` |
| `qgroundcontrol-mavlink-bridge/` | Python 3.9+ Watchdog & MAVLink Bridge | `POST /api/v1/integrations/qgc/upload`, `POST /api/v1/telemetry/ingest` |
| `custody-verifier-cli/` | Zero-dependency Node 20+ CLI | `GET /api/verify/:id` |
| `automation-connectors/` | MCP Stdio Bridge, n8n JSON & Signed Webhooks | `POST /api/mcp`, `GET /api/v1/fleet/readiness` |

## Authentication

All workspace plugins authenticate using standard Workspace API Keys (`uav_live_...`) generated inside **Dashboard -> API & Integrations**. Pass keys via the `UAVCOMPLY_API_KEY` environment variable or `Authorization: Bearer <token>`.

Never commit real API keys or flight credentials to source control.
