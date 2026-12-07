import { createHmac, timingSafeEqual } from "node:crypto";

/**
 * Verify the `X-UAVComply-Signature-256` webhook header (`sha256=<hex>`).
 */
export function verifyUAVComplySignature(secret, rawBody, signatureHeader) {
  const expected =
    "sha256=" + createHmac("sha256", secret).update(rawBody, "utf8").digest("hex");
  const provided = String(signatureHeader || "").trim();
  const a = Buffer.from(expected, "utf8");
  const b = Buffer.from(provided, "utf8");
  if (a.length !== b.length) return false;
  return timingSafeEqual(a, b);
}
