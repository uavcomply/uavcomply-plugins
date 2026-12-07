# UAVComply Mission Planner Plugin (MIT)

Open-source C# plugin for Windows Mission Planner integrating ArduPilot `.bin` DataFlash uploads and automated pre-arm dispatch gate checks with UAVComply.

## Build & Install

1. Set the `MissionPlannerDir` property or copy built `UAVComply.MissionPlannerPlugin.dll` into your Mission Planner `plugins/` directory:
   ```powershell
   dotnet build -c Release -p:MissionPlannerDir="C:\Program Files (x86)\Mission Planner"
   ```
2. Generate a workspace API key inside UAVComply (**Dashboard -> API & Integrations**) with `write:telemetry` and `check:dispatch` scopes.
3. Configure `%APPDATA%\UAVComply\mission-planner-plugin.json` with `BaseUrl`, `ApiKey`, `AircraftId`, and your ArduPilot `Logs` directory.

## Security Notes

- API keys stay on disk under `%APPDATA%\UAVComply` and are transmitted exclusively over HTTPS `Authorization: Bearer` headers.
- Never check `mission-planner-plugin.json` into Git.
