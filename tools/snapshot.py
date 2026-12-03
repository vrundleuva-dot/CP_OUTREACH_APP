"""Regenerate the Ai SDR app config snapshot from the UnifyApps Headless solution cache.

Safe to re-run inside the git repo: it only ever replaces the generated paths
listed in MANAGED. It must never touch .git, README.md, .gitignore or tools/.
"""
import json, glob, os, re, shutil, collections, datetime, sys

SRC = "/Users/vb/nebula/ai-sdr-yoda-qa"
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = "ai-sdr"
TENANT = "yoda-qa.chargepoint.teleport.sh"
SOLUTION = "e_6acde80970b66f5702ec433e"

# Only these paths are generated, and only these are cleared before a run.
MANAGED = ["app.json", "manifest.json", "pages", "data-sources", "i18n", "icons"]

man_path = f"{SRC}/entity-manifests/interfaces/{APP}.json"
if not os.path.isfile(man_path):
    sys.exit(f"no app manifest at {man_path} — run `solution refresh` in the solution folder first")
man = json.load(open(man_path))


def newest(et, i):
    def ver(p):
        m = re.search(r"_(\d+)\.json$", p)
        return int(m.group(1)) if m else -1
    g = glob.glob(f"{SRC}/entities/{et}/{i}_*.json")
    return max(g, key=ver) if g else None


def slugify(s, fallback):
    s = (s or "").strip()
    if not s:
        return fallback
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s).strip("-.")
    s = re.sub(r"-{2,}", "-", s)
    return s[:90] or fallback


recs = {}
for m in man["members"]:
    p = newest(m["entityType"], m["id"])
    if p:
        recs[(m["entityType"], m["id"])] = json.load(open(p))

page_label = {}
for (et, i), d in recs.items():
    if et == "e_component":
        pr = d["entity"]["properties"]
        page_label[i] = slugify(pr.get("slug") or pr.get("name"), i)

# Clear ONLY the generated paths. Never rmtree(OUT): it holds .git and the docs.
for rel in MANAGED:
    p = os.path.join(OUT, rel)
    if os.path.isdir(p):
        shutil.rmtree(p)
    elif os.path.exists(p):
        os.remove(p)

index, counts, used = [], collections.Counter(), set()


def write(relpath, rec, kind, name):
    body = {k: v for k, v in rec.items() if k not in ("cachedAt", "source")}
    full = os.path.join(OUT, relpath)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        json.dump(body, f, indent=2, sort_keys=True)
        f.write("\n")
    index.append({"path": relpath, "entityType": rec["entityType"], "id": rec["id"],
                  "version": rec["version"], "name": name, "kind": kind})
    counts[kind] += 1


def uniq(relpath):
    base, ext = os.path.splitext(relpath)
    n, cand = 1, relpath
    while cand in used:
        n += 1
        cand = f"{base}-{n}{ext}"
    used.add(cand)
    return cand


for (et, i), d in sorted(recs.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    pr = d["entity"].get("properties", {})
    nm = pr.get("name")
    if et == "e_interface":
        write("app.json", d, "app", nm)
    elif et == "e_component":
        write(uniq(f"pages/{page_label[i]}.json"), d, "page", nm)
    elif et == "e_data_source":
        pg = page_label.get(pr.get("interfacePageId"), "_global")
        write(uniq(f"data-sources/{pg}/{slugify(nm, i)}.json"), d, "data-source", nm)
    elif et == "e_i18n_namespace":
        loc = slugify(pr.get("locale"), "default")
        comp = page_label.get(pr.get("interfaceComponentId"), pr.get("interfaceComponentId") or "app")
        write(uniq(f"i18n/{loc}/{comp}.json"), d, "i18n", f"{loc}/{comp}")
    elif et == "e_icon_registry":
        write(uniq(f"icons/{slugify(nm, i)}.json"), d, "icon", nm)

app_rec = recs[("e_interface", APP)]
with open(os.path.join(OUT, "manifest.json"), "w") as f:
    json.dump({
        "app": {"id": APP, "name": app_rec["entity"]["properties"].get("name"),
                "mode": "config (no-code)", "interfaceVersion": app_rec["version"]},
        "tenant": TENANT,
        "solutionId": SOLUTION,
        "manifestValidatedAt": man["validatedAt"],
        "snapshotTakenAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "memberCount": len(index),
        "counts": dict(counts),
        "files": sorted(index, key=lambda r: r["path"]),
    }, f, indent=2)
    f.write("\n")

print(f"members {len(man['members'])} written {len(index)} {dict(counts)}")
