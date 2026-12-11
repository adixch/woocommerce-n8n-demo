import { revalidateTag } from "next/cache";
import { isSignedBy } from "@/lib/webhook";
import { PRODUCTS_TAG } from "@/lib/woo";

/** Called by WooCommerce webhooks: product created, updated, deleted or restored, and stock changed by an order. */
export async function POST(request: Request) {
  const body = await request.text();
  // Saving a webhook in WooCommerce sends an unsigned "webhook_id=N" ping that expects a 200.
  if (/^webhook_id=\d+$/.test(body)) return new Response("pong");
  if (!isSignedBy(process.env.WOO_WEBHOOK_SECRET ?? "", body, request.headers.get("x-wc-webhook-signature"))) {
    return new Response("Invalid signature", { status: 401 });
  }
  // expire: 0, so the next visitor waits for fresh data instead of seeing the old price once more.
  revalidateTag(PRODUCTS_TAG, { expire: 0 });
  return Response.json({ revalidated: true });
}
