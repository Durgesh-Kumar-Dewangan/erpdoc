"""Deployment preflight: python check_env.py  (run with the same env vars as the server)."""
import json, os, urllib.request
from main import _auth_cfg  # noqa: needs fastapi installed
def line(ok, msg): print(("OK      " if ok else "PROBLEM ") + msg)
line(bool(os.getenv("SUPABASE_URL")), "SUPABASE_URL set")
jwks, iss = _auth_cfg(); line(bool(iss), f"issuer = {iss or 'unset'}")
line(bool(os.getenv("FRONTEND_URL")), "FRONTEND_URL set (CORS)")
try:
    with urllib.request.urlopen(jwks, timeout=10) as r: keys = json.load(r).get("keys", [])
    line(bool(keys), f"JWKS reachable, {len(keys)} key(s)" + ("" if keys else " (project may use legacy HS256 signing; enable asymmetric keys)"))
except Exception as e: line(False, f"JWKS fetch failed: {e}")
url = os.getenv("DATABASE_URL")
if not url: line(False, "DATABASE_URL unset (API will use memory and lose data on restart)")
else:
    try:
        import main; from sqlalchemy import text
        with main._eng.connect() as c: c.execute(text("select 1")); ok = c.execute(text("select to_regclass('public.erp_state')")).scalar() is not None
        line(ok, "database reachable; erp_state table " + ("found" if ok else "MISSING: run 002_state.sql"))
    except Exception as e: line(False, f"database connection failed: {e}")
