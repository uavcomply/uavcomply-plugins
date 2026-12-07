# UAVComply Custody Verifier CLI (MIT)

Zero-dependency Node.js 20+ CLI for verifying local flight logs against SHA-256 digests and public UAVComply airworthiness seals.

## Examples

Compute local file SHA-256 digest and detect flight controller binary format:
```bash
node bin/uavcomply-verify.mjs file ./flight.ulg --json
```

Verify a public dossier record against `/api/verify/:id`:
```bash
node bin/uavcomply-verify.mjs id VERIFY-DEMO-107 --file ./flight.bin --json
```
