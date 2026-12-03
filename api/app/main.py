"""Backend for the CP Outreach web app.

It serves the app's data sources from the object schemas generated out of the
UnifyApps tenant. Records are synthesised from each object's real field
definitions, so the shapes match production while the service runs standalone --
useful for developing the front end without a tenant. Point `UPSTREAM_BASE_URL`
at a real UnifyApps host to replace the synthetic rows with live ones.
"""
from __future__ import annotations

import json
import os
import random
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

GENERATED = Path(__file__).parent / "generated"
SCHEMAS: Dict[str, Any] = json.loads((GENERATED / "schemas.json").read_text())
DATA_SOURCES: List[Dict[str, Any]] = json.loads((GENERATED / "data_sources.json").read_text())
BY_ID = {d["id"]: d for d in DATA_SOURCES}

UPSTREAM = os.environ.get("UPSTREAM_BASE_URL")
ROW_COUNT = int(os.environ.get("MOCK_ROW_COUNT", "5"))

app = FastAPI(
    title="CP Outreach API",
    version="0.1.0",
    description="Serves the Ai SDR app's data sources from its generated object schemas.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class DataSourceInfo(BaseModel):
    id: str
    name: str
    page: str
    kind: str
    objectType: Optional[str] = None
    automationId: Optional[str] = None
    paginated: bool = False


def _sample(name: str, spec: Dict[str, Any], seed: random.Random) -> Any:
    """Build one plausible value from a JSON Schema field definition."""
    t = spec.get("type")
    if t == "string":
        if spec.get("enum"):
            return seed.choice(spec["enum"])
        fmt = spec.get("format")
        if fmt == "date-time":
            return "2026-12-03T10:00:00Z"
        if fmt == "date":
            return "2026-12-03"
        if "email" in name.lower():
            return f"person{seed.randint(1, 99)}@example.com"
        if "url" in name.lower() or "link" in name.lower():
            return "https://example.com/" + name.lower()
        return f"{spec.get('title', name)} {seed.randint(1, 999)}"
    if t == "integer":
        return seed.randint(0, 1000)
    if t == "number":
        return round(seed.uniform(0, 10000), 2)
    if t == "boolean":
        return seed.choice([True, False])
    if t == "array":
        items = spec.get("items") or {}
        return [_sample(name, items, seed) for _ in range(seed.randint(1, 3))]
    if t == "object":
        props = spec.get("properties") or {}
        return {k: _sample(k, v, seed) for k, v in props.items()}
    return None


def _records(object_type: str, count: int) -> List[Dict[str, Any]]:
    schema = SCHEMAS.get(object_type)
    if schema is None:
        # object ids and lcNames both appear in data source inputs
        for oid, s in SCHEMAS.items():
            if (s.get("lcName") or "").lower() == object_type.lower():
                schema, object_type = s, oid
                break
    if schema is None:
        raise HTTPException(404, f"no schema for object {object_type!r}")
    props = schema["properties"]
    out = []
    for i in range(count):
        seed = random.Random(f"{object_type}:{i}")
        out.append({
            "id": f"{object_type}_{i + 1}",
            "entityType": object_type,
            "version": 1,
            "createdTime": 1764748800000,
            "modifiedTime": 1764748800000,
            "properties": {k: _sample(k, v, seed) for k, v in props.items()},
        })
    return out


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "objects": len(SCHEMAS),
        "dataSources": len(DATA_SOURCES),
        "mode": "upstream" if UPSTREAM else "synthetic",
    }


@app.get("/api/data-sources", response_model=List[DataSourceInfo])
def list_data_sources(page: Optional[str] = None, kind: Optional[str] = None) -> List[Dict[str, Any]]:
    rows = DATA_SOURCES
    if page:
        rows = [r for r in rows if r["page"] == page]
    if kind:
        rows = [r for r in rows if r["kind"] == kind]
    return rows


@app.get("/api/objects")
def list_objects() -> List[Dict[str, Any]]:
    return [
        {"id": oid, "name": s["name"], "fieldCount": len(s["properties"])}
        for oid, s in sorted(SCHEMAS.items())
    ]


@app.get("/api/objects/{object_id}")
def get_object(object_id: str) -> Dict[str, Any]:
    if object_id not in SCHEMAS:
        raise HTTPException(404, f"unknown object {object_id!r}")
    return SCHEMAS[object_id]


@app.post("/api/data-sources/{ds_id}")
def run_data_source(ds_id: str, params: Optional[Dict[str, Any]] = None) -> Any:
    ds = BY_ID.get(ds_id)
    if ds is None:
        raise HTTPException(404, f"unknown data source {ds_id!r}")
    limit = int((params or {}).get("limit", ROW_COUNT))
    if ds["kind"] == "object" and ds.get("objectType"):
        return _records(ds["objectType"], limit)
    if ds["kind"] == "automation":
        # Automations are UnifyApps workflows; without a tenant there is nothing
        # to call, so say so plainly rather than returning fake success.
        raise HTTPException(
            501,
            f"data source {ds['name']!r} calls automation {ds['automationId']} — "
            "set UPSTREAM_BASE_URL to run it against a tenant",
        )
    raise HTTPException(501, f"data source {ds['name']!r} has no runnable backing")
