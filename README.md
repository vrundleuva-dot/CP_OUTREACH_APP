# CP Outreach — Ai SDR

Two things live here:

1. **`web/` + `api/`** — a real, building codebase generated from the app's actual
   definitions: TypeScript interfaces for all 65 storage objects, a typed client
   for all 783 data sources, the route table, and a Python service that serves
   them. See [Codebase](#codebase).
2. **`app.json`, `pages/`, `data-sources/`, `i18n/`, `icons/`** — the
   version-controlled configuration snapshot of the app as it exists on the
   UnifyApps tenant. See [Configuration snapshot](#configuration-snapshot).

| | |
|---|---|
| App | `ai-sdr` — "Ai SDR" |
| Mode on the platform | `config` (no-code) |
| Tenant | `yoda-qa.chargepoint.teleport.sh` |
| Solution | `Ai SDR Outreach` (`e_6acde80970b66f5702ec433e`) |
| Saved config version | see `manifest.json` → `app.interfaceVersion` |

## Codebase

```
web/                     React 18 + TypeScript + Vite
  src/generated/           GENERATED — do not hand-edit
    objects.ts               65 interfaces from the object JSON Schemas
    dataSources.ts           783 typed functions + a registry
    pages.ts                 64 pages, 37 with routes
  src/components/          hand-written React
api/                     FastAPI + Pydantic
  app/main.py              serves objects and data sources
  app/generated/           GENERATED — 65 Pydantic models, schemas, ds registry
  requirements.txt
tools/generate_code.py   regenerates everything under the two generated/ folders
Dockerfile               multi-stage: builds web, serves it from the API image
docker-compose.yml
```

### Run it

```bash
# backend
cd api && python3 -m venv venv && ./venv/bin/pip install -r requirements.txt
./venv/bin/uvicorn app.main:app --reload

# frontend (separate shell)
cd web && npm install && npm run dev     # http://localhost:5173
```

Or `docker compose up --build`.

### What is real, and what is not

Everything under `generated/` is derived mechanically from the tenant's own
records — object field names and types, data source ids and their backing object
or automation, page names and routes. It compiles under `strict` TypeScript and
the API has been run against it.

What it is **not** is a reimplementation of the app's screens. The platform
stores each page as a tree of builder blocks, and that does not translate
mechanically into React components, so the UI here is a working shell that
renders each real page with its real data sources and lets you call them. Build
the actual screens on top of the generated types.

Two more honest limits:

- **Object-backed data sources return synthesised records.** The shapes come from
  the real schemas; the values are generated. Set `UPSTREAM_BASE_URL` to point at
  a tenant for live data.
- **Automation-backed data sources (310 of them) return HTTP 501.** They call
  UnifyApps workflows; without a tenant there is nothing to call, so the service
  says so rather than faking a success.

### Regenerating

```bash
node /Users/vb/.claude/plugins/cache/unifyapps-headless/ua/3.76.5/scripts/nebula.mjs solution refresh   # in the solution folder
python3 tools/snapshot.py        # refresh the config snapshot
python3 tools/generate_code.py   # regenerate types, client, routes, models
```

Each script writes only its own paths and never touches `.git`, the READMEs or
hand-written source.

## Configuration snapshot

## Read this first: what this repo is and is not

This app is a **no-code** UnifyApps app. It has no source code. Its pages, data
sources and settings are configuration records stored on the tenant, and the
tenant is the single source of truth.

- **This repo is a snapshot for history, review and diffing.** Commit it after
  meaningful changes to get a readable record of what changed in the app, to
  review config changes in pull requests, and to answer "when did this page
  change, and how?".
- **This repo is not a deployable artifact and not a backup you can restore
  from.** Editing JSON here changes nothing on the tenant; there is no import
  path from these files back into UnifyApps. Pushing a commit does not deploy,
  and a publish on the tenant does not update this repo — refresh it (below).
- **For an actual restore or an environment-to-environment move**, use the
  platform's changeset feature (Settings → Change Sets), which produces a
  password-protected, re-importable package. That package is an encrypted zip,
  so it is deliberately not stored here — it would be an opaque binary blob with
  no useful diffs.

## Saved config vs published version

The snapshot tracks the app's **saved** configuration, which is what the builder
holds. That can sit ahead of what is live: `manifest.json` records the saved
`interfaceVersion`, while the deployed version is shown on the tenant. A commit
here means "this is how the app was configured", not "this is what is live".

## Layout

| Path | Contents |
|---|---|
| `app.json` | The interface record: navigation, paths, theme, flags, metadata |
| `pages/` | One file per page, named by page slug |
| `data-sources/<page>/` | Data sources grouped by the page that owns them; `_global/` holds app-wide ones |
| `i18n/<locale>/` | Translation namespaces |
| `icons/` | Icon registry entries |
| `manifest.json` | Every member: file path, entity id, entity type, version, name |
| `tools/snapshot.py` | The script that regenerates the generated paths above |

Entity ids are preserved inside each file and in `manifest.json`, so a file can
always be traced back to the record it came from.

Each file keeps the platform's own record shape (`entity.properties` holds the
configuration). The cache-only fields `cachedAt` and `source` are stripped,
because they change on every sync even when nothing about the app changed — so a
diff here reflects a real configuration change.

## Refreshing the snapshot

The snapshot is generated from the UnifyApps Headless local cache of the
solution folder (`/Users/vb/nebula/ai-sdr-yoda-qa`), not from the tenant
directly. After a change or a publish, take a fresh one:

```bash
# 1. in the solution folder, pull the current tenant state into the cache
node /Users/vb/.claude/plugins/cache/unifyapps-headless/ua/3.76.5/scripts/nebula.mjs solution refresh

# 2. regenerate this repo from that cache
python3 tools/snapshot.py

# 3. review and commit
git add -A && git commit -m "Snapshot ai-sdr at config version <n>"
```

`tools/snapshot.py` replaces only the generated paths listed in its `MANAGED`
constant — `app.json`, `manifest.json`, `pages/`, `data-sources/`, `i18n/`,
`icons/`. It never touches `.git`, `README.md`, `.gitignore` or `tools/`, so it
is safe to run inside the repo. `git diff` after step 2 is exactly what changed
on the tenant since the last snapshot.

## Secrets

Checked before each commit: no credentials, tokens or keys appear in these
records. UnifyApps data sources reference connections by id, and the connection's
credentials stay on the tenant. `tools/snapshot.py` does **not** redact, so
re-scan after a refresh if the app gains data sources that embed literal values.
