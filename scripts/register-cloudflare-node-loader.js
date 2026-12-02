import { register } from "node:module";

// Allow Node's unit-test runner to import Cloudflare Worker modules that use
// the Workers-only DurableObject base class. Production uses Cloudflare's
// native cloudflare:workers implementation; this stub is test-only.
register("./cloudflare-node-loader.js", import.meta.url);
