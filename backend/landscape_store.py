"""PostgreSQL persistence for the landscape pipeline.

Tables are defined in supabase/migrations/003_landscape.sql for PostgreSQL. Without DATABASE_URL an in-memory
SQLite database with the same tables keeps local runs and tests working. Every query is scoped to a user id.
"""
from sqlalchemy import (JSON, Column, Integer, MetaData, String, Table, Text, create_engine, delete, desc,
                        insert, select)
from sqlalchemy.pool import StaticPool

from landscape import now_iso

meta = MetaData()
snapshots_t = Table("landscape_snapshots", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", String(64), nullable=False, index=True),
    Column("source", String(200), nullable=False),
    Column("captured_at", String(40), nullable=False),
    Column("system_count", Integer, nullable=False),
    Column("payload", JSON, nullable=False),
    Column("created_at", String(40), nullable=False))
baselines_t = Table("landscape_baselines", meta,
    Column("user_id", String(64), primary_key=True),
    Column("snapshot_id", Integer, nullable=False),
    Column("set_at", String(40), nullable=False))
runs_t = Table("risk_history", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", String(64), nullable=False, index=True),
    Column("baseline_snapshot_id", Integer, nullable=False),
    Column("current_snapshot_id", Integer, nullable=False),
    Column("overall_score", Integer, nullable=False),
    Column("overall_band", String(16), nullable=False),
    Column("summary", JSON, nullable=False),
    Column("recommendations", JSON, nullable=False),
    Column("graph", JSON, nullable=False),
    Column("created_at", String(40), nullable=False))
findings_t = Table("drift_findings", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", String(64), nullable=False),
    Column("run_id", Integer, nullable=False, index=True),
    Column("finding_id", String(16), nullable=False),
    Column("category", String(32), nullable=False),
    Column("system_id", String(120), nullable=False),
    Column("risk_score", Integer, nullable=False),
    Column("risk_band", String(16), nullable=False),
    Column("detail", JSON, nullable=False))
reports_t = Table("landscape_reports", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", String(64), nullable=False),
    Column("run_id", Integer, nullable=False, index=True),
    Column("format", String(8), nullable=False),
    Column("content", Text, nullable=False),
    Column("created_at", String(40), nullable=False))

_memory = None


def memory_engine():
    global _memory
    if _memory is None:
        _memory = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
        meta.create_all(_memory)
    return _memory


def save_snapshot(eng, uid, snap):
    with eng.begin() as c:
        result = c.execute(insert(snapshots_t).values(
            user_id=uid, source=snap["source"], captured_at=snap["captured_at"],
            system_count=len(snap["systems"]), payload=snap, created_at=now_iso()))
        return result.inserted_primary_key[0]


def load_snapshot(eng, uid, sid):
    with eng.connect() as c:
        row = c.execute(select(snapshots_t).where(snapshots_t.c.id == sid, snapshots_t.c.user_id == uid)).first()
    return dict(row._mapping) if row else None


def list_snapshots(eng, uid):
    columns = [snapshots_t.c.id, snapshots_t.c.source, snapshots_t.c.captured_at,
               snapshots_t.c.system_count, snapshots_t.c.created_at]
    with eng.connect() as c:
        rows = c.execute(select(*columns).where(snapshots_t.c.user_id == uid)
                         .order_by(desc(snapshots_t.c.id)).limit(50)).all()
    return [dict(r._mapping) for r in rows]


def latest_snapshot_id(eng, uid):
    with eng.connect() as c:
        return c.execute(select(snapshots_t.c.id).where(snapshots_t.c.user_id == uid)
                         .order_by(desc(snapshots_t.c.id)).limit(1)).scalar()


def get_baseline(eng, uid):
    with eng.connect() as c:
        return c.execute(select(baselines_t.c.snapshot_id).where(baselines_t.c.user_id == uid)).scalar()


def set_baseline(eng, uid, sid):
    with eng.begin() as c:
        c.execute(delete(baselines_t).where(baselines_t.c.user_id == uid))
        c.execute(insert(baselines_t).values(user_id=uid, snapshot_id=sid, set_at=now_iso()))


def save_run(eng, uid, baseline_id, current_id, result, report_md):
    created = now_iso()
    with eng.begin() as c:
        run_id = c.execute(insert(runs_t).values(
            user_id=uid, baseline_snapshot_id=baseline_id, current_snapshot_id=current_id,
            overall_score=result["overall_score"], overall_band=result["overall_band"],
            summary=result["summary"], recommendations=result["recommendations"],
            graph=result["graph"], created_at=created)).inserted_primary_key[0]
        if result["findings"]:
            c.execute(insert(findings_t), [{
                "user_id": uid, "run_id": run_id, "finding_id": f["id"], "category": f["category"],
                "system_id": f["system"], "risk_score": f["risk_score"], "risk_band": f["risk_band"], "detail": f,
            } for f in result["findings"]])
        c.execute(insert(reports_t).values(user_id=uid, run_id=run_id, format="md", content=report_md,
                                           created_at=created))
    return run_id


def list_runs(eng, uid):
    columns = [runs_t.c.id, runs_t.c.overall_score, runs_t.c.overall_band, runs_t.c.summary,
               runs_t.c.baseline_snapshot_id, runs_t.c.current_snapshot_id, runs_t.c.created_at]
    with eng.connect() as c:
        rows = c.execute(select(*columns).where(runs_t.c.user_id == uid).order_by(desc(runs_t.c.id)).limit(50)).all()
    return [dict(r._mapping) for r in rows]


def get_run(eng, uid, rid):
    with eng.connect() as c:
        run = c.execute(select(runs_t).where(runs_t.c.id == rid, runs_t.c.user_id == uid)).first()
        if run is None:
            return None
        rows = c.execute(select(findings_t.c.detail).where(findings_t.c.run_id == rid, findings_t.c.user_id == uid)
                         .order_by(desc(findings_t.c.risk_score), findings_t.c.id)).all()
    out = {k: v for k, v in run._mapping.items() if k != "user_id"}
    out["findings"] = [r[0] for r in rows]
    return out


def get_report(eng, uid, rid):
    with eng.connect() as c:
        return c.execute(select(reports_t.c.content).where(reports_t.c.run_id == rid, reports_t.c.user_id == uid)
                         .order_by(desc(reports_t.c.id)).limit(1)).scalar()
