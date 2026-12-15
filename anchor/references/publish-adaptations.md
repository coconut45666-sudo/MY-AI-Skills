# Prepare a website for a compatible host

Choose a [publishing route](publishing.md) that supports the project. The optional helper uses Python 3.11+ with no packages to install. Run it relative to the skill's own directory. If only native site-building tools are available, use the platform's preview and publishing controls directly. For other runtimes, preserve the existing build process and use the host's documented output format.

## Static pages

Use a clean public folder with `index.html` at its root. Include only the CSS, scripts, fonts, images and documents intended for visitors. Use web paths relative to the site. Check filename case. Never publish a parent folder full of source material.

For an optional checked copy, run this command from `anchor/`. Choose a new output folder outside the public folder.

```sh
python scripts/stage-site.py static PUBLIC_DIR NEW_DIR --zip SITE.zip
```

The optional `--zip` creates a separate website archive with `index.html` at its root. Choose a new ZIP path outside both folders. The archive contains exactly the staged website. Keep it separate from the ZIP that installs Anchor.

The helper checks for the exact lowercase `index.html`, local-only URLs in HTML and missing literal static assets such as image sources, stylesheets and links to files with extensions. It does not follow remote links or evaluate CSS, JavaScript or dynamic routes.

If `rootRelativeUrls` is nonzero, check the hosting path. Under a project URL such as `https://example.org/album/`, a link to `/photos/one.jpg` points outside the album. Use `photos/one.jpg` for a portable page in the album root. Preview over local HTTP using the intended base path. Test images and download links on a narrow screen. A page that stores uploads only in the viewer's browser cannot make them visible to other people.

## When only selected files should be visible

The helper copies the entire public folder, including files the homepage never mentions. Create a fresh folder with just the chosen assets. For either route add `--public-list APPROVED.json` to check every public path against the intended list. Store that JSON outside the public folder. For a gallery with inline styles it might contain

```json
{"files": ["index.html", "photos/one.jpg", "photos/two.jpg", "photos/three.jpg"]}
```

Use paths relative to the static root or Node's `public-web/`, including any separate stylesheets and scripts. Extra and missing files both stop the run. Also check which downloads the server exposes through its routes.

## Build and stage a single-port Node app

Build locally after code changes. A self-contained server entry avoids running an install or a slow frontend build during startup. For example, an esbuild project might use this build script.

```js
import { build } from "esbuild";
await build({
  entryPoints: ["server/main.ts"],
  bundle: true,
  platform: "node",
  format: "esm",
  external: ["node:*"],
  outfile: "dist-server/server.mjs",
});
```

Bundle any compatible runtime dependencies. Check native modules and dynamic imports separately. Copy the reviewed frontend output into `public-web/` if the publisher filters `dist/`. Serve static content **only** from the intended web directory. Serve authorized downloads through the app's access controls.

For this layout, run the local helper from the installed `anchor/` directory. Pass the project path and a new sibling directory outside the project.

```sh
python scripts/stage-site.py node PROJECT NEW_DIR
```

| Included | Rule |
| --- | --- |
| `dist-server/server.mjs` and `public-web/` | Required. The frontend must include `index.html`. |
| `env.config` | Optional. Rebuilt with only the two public settings below. |
| `seed-data/` | Omitted by default. For data stored on the runtime disk, follow the [snapshot procedure](data-durability.md) before staging an update. |

The helper refuses existing output folders, links and common private files in the selected trees. It cannot detect credentials embedded in JavaScript, database rows, images or arbitrary text. Inspect the actual contents before deploying. For other layouts, stage an equivalent explicit file list. Never rely on `.gitignore` to filter a site upload.

## Public settings and private credentials

If the app needs a shared config file, support only these non-sensitive settings. Use the real HTTPS origin, with no trailing slash, path or share code.

```ini
PUBLIC_ORIGIN=https://demo.example.org
SQLITE_JOURNAL_MODE=DELETE
```

Use a small allowlist when reading `env.config`. Never copy `.env` into it. Keep runtime secrets in a supported private injection mechanism, separate from the build and the local export credentials. Fail startup for missing required secrets. If the publisher cannot supply them privately, stop before uploading. For local development keep separate settings out of version control.

## Startup and first boot

- Listen on `0.0.0.0` and `Number(process.env.PORT || 3000)`. Serve the API and frontend from that one service. Try a clean start in a **copy** of the staged package without the parent project's `node_modules` or local environment files.
- If using a seed, restore the database and object tree together **only on an empty runtime**. Prepare a sibling temporary directory, validate the copy, then rename it into place before opening SQLite. Never overwrite an existing database or merge into a partially populated runtime. Stop and inspect partial state.
- If a restricted filesystem cannot use WAL, test `DELETE` mode with `PRAGMA mmap_size = 0`. Allow only known journal modes. Do not discard SQLite journals. Use a [consistent snapshot](data-durability.md).
- Test first boot and a second start with disposable data. Confirm the second start leaves new runtime files intact. A fresh sandbox with only the package should show exactly the reviewed starting state.

## Login through a gateway

A proxy may rewrite `Host`. Use the exact configured public origin for production, separate from development. Never add whatever the client supplied in `Host`, `X-Forwarded-Host` or `X-Original-Host` to a trusted list. If the final URL is unknown, obtain the trusted platform origin first or keep protected writes disabled until configured.

This example is an additional check for browser requests that **must** include an Origin header. Keep the framework's CSRF, session and authorization checks.

```js
function checkBrowserWrite(request, configured) {
  const site = new URL(configured);
  if (site.protocol !== "https:" || configured !== site.origin) {
    throw new Error("Invalid PUBLIC_ORIGIN");
  }
  return request.headers.get("origin") === site.origin;
}
```

Reject an untrusted browser origin. A custom header alone does not prove identity. Test real browser login with the public origin and confirm cross-site writes are rejected. Use a cookie jar that retains both gateway and application cookies, including when a cookie expiry contains a comma. See [OWASP guidance on origin validation](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html#using-standard-headers-to-verify-origin).

## Deployment settings

For a host that accepts a prebuilt Node service, select the reviewed output folder and the tested Node version. For this layout use `node dist-server/server.mjs` as the start command and the host's assigned port. Skip the install step only if the bundle is self-contained. A source-based host may instead require the existing build command, dependency manifest and lockfile. Check the actual deployment inputs before proceeding.

Use the existing target for an authorized update. Verify which action promotes a preview to production. Keep private staging files outside any public root. A host that serves all files as static downloads cannot safely run a server bundle with private data.

After publishing, use the returned URL from a fresh browser session. Check the homepage, assets, a direct route refresh, a shared download and any applicable health and login flows. Verify access restrictions too. Use the site's actual routes. Record the exact verified version and keep the previous package for recovery.
