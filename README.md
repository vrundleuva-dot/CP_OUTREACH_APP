# Ai SDR — app configuration snapshot

Version-controlled snapshot of the **Ai SDR** application's configuration on the
UnifyApps tenant `yoda-qa.chargepoint.teleport.sh`.

| | |
|---|---|
| App | `ai-sdr` — "Ai SDR" |
| Mode | `config` (no-code) — built in the UnifyApps app builder, not from source code |
| Tenant | `yoda-qa.chargepoint.teleport.sh` |
| Solution | `Ai SDR Outreach` (`e_6acde80970b66f5702ec433e`) |
| Saved config version | see `manifest.json` → `app.interfaceVersion` |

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
