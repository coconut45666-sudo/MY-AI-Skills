# Publish adaptations — exact code patterns

These are the changes that make a self-contained Node + SQLite project survive the publish sandbox.

## 1. Server bundle is self-contained

`scripts/build-server.mjs`:

```js
import { build } from "esbuild";
await build({
  entryPoints: ["server/main.ts"],
  bundle: true,
  platform: "node",
  format: "esm",
  outfile: "dist-server/server.mjs",
  external: ["node:*"],          // only Node built-ins stay external
  // DO NOT add packages: "external" — npm deps must be bundled in
});
```

Verify: `grep -oE 'from "[^"]+"' dist-server/server.mjs` should show only `node:` imports.

## 2. Frontend fallback directory

```ts
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const bundledDist = path.join(root, "dist");
const portableDist = path.join(root, "public-web");
const distDir = existsSync(path.join(portableDist, "index.html"))
  ? portableDist : bundledDist;
```

Ship `public-web/` as a verbatim copy of `dist/`. Without it, `/` returns 503 and the health probe fails even though the port is listening.

## 3. Seed data restore

```ts
function restoreSeedData(root: string, dataDir: string): void {
  const seed = path.join(root, "seed-data");
  if (!existsSync(seed)) return;
  const dbFile = path.join(dataDir, "db", "platform.db");
  const seedDb = path.join(seed, "db", "platform.db");
  if (existsSync(seedDb) && !existsSync(dbFile)) copyTree(seed, dataDir);
}
```

Call after creating the empty `db/` and `objects/` dirs, before opening the database. Never overwrite an existing database.

## 4. Env fallback

```ts
await loadEnvFile(path.join(root, "env.config"));   // survives .gitignore filtering
await loadEnvFile(path.join(root, ".env"));
```

## 5. SQLite settings

```ts
this.raw = new DatabaseSync(file);
this.raw.exec("PRAGMA mmap_size = 0;");
const mode = (process.env.SQLITE_JOURNAL_MODE ?? "WAL").replace(/[^A-Za-z]/g, "");
this.raw.exec(`PRAGMA journal_mode = ${mode};`);
this.raw.exec("PRAGMA busy_timeout = 5000;");
```

Checkpoint and delete leftover `-wal` / `-shm` files before packaging.

## 6. Reverse-proxy origin

```ts
function firstHeader(v: string | string[] | undefined): string {
  const raw = Array.isArray(v) ? v[0] : v;
  return (raw ?? "").split(",")[0].trim();
}
function buildUrl(req: IncomingMessage): string {
  const configured = (process.env.PUBLIC_ORIGIN ?? "").trim().replace(/\/+$/, "");
  const forwardedHost = firstHeader(req.headers["x-forwarded-host"]) || firstHeader(req.headers["x-original-host"]);
  const forwardedProto = firstHeader(req.headers["x-forwarded-proto"]);
  let host = forwardedHost, proto = forwardedProto;
  const behindProxy = Boolean(forwardedProto || forwardedHost);
  if (configured && behindProxy) {
    const u = new URL(configured);
    if (!host) host = u.host;
    if (!proto) proto = u.protocol.replace(/:$/, "");
  }
  return `${proto || "http"}://${host || req.headers.host || "127.0.0.1"}${req.url ?? "/"}`;
}
```

```ts
export function sameOrigin(r: Request) {
  const origin = r.headers.get("origin");
  if (!origin) {
    if (r.headers.get("x-dayun-client") !== "platform")
      throw new HttpError(403, "Missing request-origin identifier.");
    return;
  }
  const trusted = new Set([new URL(r.url).origin]);
  const configured = String(process.env.PUBLIC_ORIGIN ?? "").trim().replace(/\/+$/, "");
  if (configured) { try { trusted.add(new URL(configured).origin); } catch {} }
  const fh = (r.headers.get("x-forwarded-host") ?? "").split(",")[0].trim();
  const fp = (r.headers.get("x-forwarded-proto") ?? "").split(",")[0].trim() || "https";
  if (fh) { try { trusted.add(new URL(`${fp}://${fh}`).origin); } catch {} }
  if (!trusted.has(origin)) throw new HttpError(403, "Untrusted request origin.");
}
```

## 7. Gateway cookies

`Set-Cookie` may arrive as one comma-joined header containing the gateway's `__wb_rsc` plus the app's session cookie. Parse all segments and send them together. Never take only the first `name=value`.
