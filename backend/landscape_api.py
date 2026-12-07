"""HTTP routes for the landscape pipeline, mounted under /api/landscape by main.py.

`auth` is the app's JWT dependency and `engine_of` returns the PostgreSQL engine (or None). Every route is scoped
to the verified user id, so one user cannot read another user's snapshots, baselines, runs or reports.
"""
import json
import logging

from fastapi import APIRouter, Depends, HTTPException

import landscape as L
import landscape_store as S


def build_router(auth, engine_of):
    router = APIRouter(prefix="/api/landscape")

    def db(fn, *args):
        eng = engine_of() or S.memory_engine()
        try:
            return fn(eng, *args)
        except Exception:
            logging.getLogger("erpdoctor").exception("landscape storage failed")
            raise HTTPException(503, "Database unavailable. Check DATABASE_URL.")

    @router.get("/sample")
    def sample(changed: bool = False, uid: str = Depends(auth)):
        return L.sample_snapshot(changed)

    @router.post("/snapshots")
    def import_snapshot(body: dict, uid: str = Depends(auth)):
        try:
            snap = L.normalize(body)
        except L.SnapshotError as error:
            raise HTTPException(422, error.errors)
        sid = db(S.save_snapshot, uid, snap)
        return {"id": sid, "source": snap["source"], "captured_at": snap["captured_at"],
                "systems": len(snap["systems"]), "dependencies": len(snap["dependencies"])}

    @router.get("/snapshots")
    def snapshots(uid: str = Depends(auth)):
        return db(S.list_snapshots, uid)

    @router.get("/baseline")
    def baseline(uid: str = Depends(auth)):
        return {"snapshot_id": db(S.get_baseline, uid)}

    @router.post("/baseline/{snapshot_id}")
    def set_baseline(snapshot_id: int, uid: str = Depends(auth)):
        if db(S.load_snapshot, uid, snapshot_id) is None:
            raise HTTPException(404, "Snapshot not found")
        db(S.set_baseline, uid, snapshot_id)
        return {"snapshot_id": snapshot_id}

    @router.post("/analyze")
    def analyze(snapshot_id: int | None = None, uid: str = Depends(auth)):
        baseline_id = db(S.get_baseline, uid)
        if baseline_id is None:
            raise HTTPException(409, "Set a baseline snapshot before analyzing")
        current_id = snapshot_id or db(S.latest_snapshot_id, uid)
        if current_id is None:
            raise HTTPException(409, "Import a snapshot first")
        current = db(S.load_snapshot, uid, current_id)
        baseline_snap = db(S.load_snapshot, uid, baseline_id)
        if current is None:
            raise HTTPException(404, "Snapshot not found")
        if baseline_snap is None:
            raise HTTPException(409, "The baseline snapshot no longer exists. Set a new baseline.")
        result = L.analyze(baseline_snap["payload"], current["payload"])
        report = L.report_markdown(result, baseline_snap, current)
        run_id = db(S.save_run, uid, baseline_id, current_id, result, report)
        return {"id": run_id, **result}

    @router.get("/runs")
    def runs(uid: str = Depends(auth)):
        return db(S.list_runs, uid)

    @router.get("/runs/{run_id}")
    def run_detail(run_id: int, uid: str = Depends(auth)):
        run = db(S.get_run, uid, run_id)
        if run is None:
            raise HTTPException(404, "Run not found")
        return run

    @router.get("/runs/{run_id}/report")
    def run_report(run_id: int, fmt: str = "md", uid: str = Depends(auth)):
        if fmt not in ("md", "json"):
            raise HTTPException(422, "fmt must be md or json")
        if fmt == "md":
            content = db(S.get_report, uid, run_id)
            if content is None:
                raise HTTPException(404, "Run not found")
            return {"format": "md", "content": content}
        run = db(S.get_run, uid, run_id)
        if run is None:
            raise HTTPException(404, "Run not found")
        keep = ("id", "overall_score", "overall_band", "summary", "recommendations", "findings")
        return {"format": "json", "content": json.dumps({k: run[k] for k in keep}, indent=2, default=str)}

    return router
