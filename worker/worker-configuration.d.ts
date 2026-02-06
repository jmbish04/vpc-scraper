/**
 * Environment bindings for the Colby Worker.
 *
 * `LOCAL_MAC` is a Service Binding that reaches the local bridge
 * running on your Mac Mini through a Cloudflare Tunnel / VPC Service.
 *
 * Regenerate with:  npx wrangler types
 */
interface Env {
  LOCAL_MAC: Fetcher;
}
