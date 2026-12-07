import hmac
import hashlib


def verify_uavcomply_signature(secret: str, raw_body: bytes, signature_header: str) -> bool:
    """Verify the X-UAVComply-Signature-256 webhook header (sha256=<hex>)."""
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    expected = f"sha256={digest}"
    return hmac.compare_digest(expected, (signature_header or "").strip())
