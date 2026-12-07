# UAVComply QGroundControl & PX4 MAVLink Bridge (MIT)

Cross-platform Python bridge and QGroundControl direct upload integration for PX4 `.ulg`, ArduPilot `.bin`, `.tlog`, and DJI `.txt` telemetry logs.

## Option A: QGroundControl Direct Upload URL

1. Copy your QGroundControl Direct Upload URL from **Dashboard -> API & Integrations**.
2. Configure PX4/QGC to POST `.ulg` files directly to:
   `https://www.uavcomply.com/api/v1/integrations/qgc/upload?token=YOUR_API_KEY`
   (or pass `Authorization: Bearer YOUR_API_KEY`).

## Option B: Automated Ground Station Watchdog

```bash
export UAVCOMPLY_API_KEY="uav_live_..."
python3 uavcomply_bridge.py --watch "$HOME/Documents/QGroundControl/Telemetry"
```

One-shot directory sync:
```bash
python3 uavcomply_bridge.py --watch "$HOME/Documents/QGroundControl/Telemetry" --once
```

Pre-flight dispatch check:
```bash
python3 uavcomply_bridge.py --dispatch-check --aircraft-id YOUR_AIRCRAFT_ID
```

## Daemon Setup

### Linux (`systemd`)
Create `/etc/systemd/system/uavcomply-bridge.service` pointing to `python3 /opt/uavcomply/uavcomply_bridge.py --watch /var/log/qgc`.

### macOS (`launchd`) & Windows Task Scheduler
Invoke `python3 uavcomply_bridge.py --watch <folder>` at user login with `UAVCOMPLY_API_KEY` set in the service environment.
