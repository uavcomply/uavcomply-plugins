# UAVComply Signed Webhooks (MIT)

Every outbound webhook event carries an HMAC-SHA256 digest in `X-UAVComply-Signature-256` signed using your subscription's `whsec_...` secret.

- Schema definition: `payload-schemas.json`
- Node verifier: `verify-signature.mjs`
- Python verifier: `verify_signature.py`
- Slack formatting helper: `formatters.mjs`
