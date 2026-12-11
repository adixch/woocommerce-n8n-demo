import { createHmac, timingSafeEqual } from "node:crypto";

/** WooCommerce signs every delivery: base64(HMAC-SHA256(raw body, webhook secret)) in X-WC-Webhook-Signature. */
export function isSignedBy(secret: string, body: string, signature: string | null): boolean {
  if (!secret || !signature) return false;
  const expected = createHmac("sha256", secret).update(body).digest();
  const given = Buffer.from(signature, "base64");
  return given.length === expected.length && timingSafeEqual(given, expected);
}
