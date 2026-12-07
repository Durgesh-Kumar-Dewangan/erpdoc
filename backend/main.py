import json, logging, os
from fastapi import Depends, FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
import engine as E
import ai
from landscape_api import build_router as build_landscape_router

_prod = os.getenv("ENVIRONMENT", "").lower() == "production"
app = FastAPI(title="ERP Doctor API", docs_url=None if _prod else "/docs", redoc_url=None, openapi_url=None if _prod else "/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")], allow_methods=["*"], allow_headers=["*"])
STORE: dict = {}  # in-memory fallback when DATABASE_URL is unset (tests/local)
_eng = None
if os.getenv("DATABASE_URL"):
    from sqlalchemy import create_engine, text
    _url = os.environ["DATABASE_URL"]
    for _p in ("postgresql://", "postgres://"):
        if _url.startswith(_p): _url = "postgresql+psycopg://" + _url[len(_p):]  # accept the plain Supabase string
    _eng = create_engine(_url, pool_pre_ping=True, connect_args={"prepare_threshold": None})  # None: works with Supabase pooler (pgbouncer)

def load(uid):
    if _eng is None: return STORE.setdefault(uid, E.fresh())
    with _eng.connect() as c:
        r = c.execute(text("select state from public.erp_state where user_id=:u"), {"u": uid}).first()
    return r[0] if r else E.fresh()

def save(uid, w):
    if _eng is None: return
    with _eng.begin() as c:
        c.execute(text("insert into public.erp_state(user_id,state) values (:u, cast(:s as jsonb)) on conflict (user_id) do update set state=excluded.state, updated_at=now()"), {"u": uid, "s": json.dumps(w)})

def _auth_cfg():
    base = os.getenv("SUPABASE_URL", "").rstrip("/")  # JWKS URL and issuer default from SUPABASE_URL
    return (os.getenv("SUPABASE_JWKS_URL") or (base + "/auth/v1/.well-known/jwks.json" if base else ""),
            os.getenv("SUPABASE_JWT_ISSUER") or (base + "/auth/v1" if base else ""))

_JWKS = None
def _jwks(url):
    global _JWKS  # cached so signing keys are not refetched on every request
    import jwt
    if _JWKS is None: _JWKS = jwt.PyJWKClient(url, cache_keys=True)
    return _JWKS

def current_user(authorization: str = Header(default="")) -> str:
    import jwt  # PyJWT
    if not authorization.startswith("Bearer "): raise HTTPException(401, "Missing bearer token")
    jwks, iss = _auth_cfg()
    if not jwks or not iss: raise HTTPException(500, "Server auth is not configured (set SUPABASE_URL)")
    token = authorization[7:]
    try:
        key = _jwks(jwks).get_signing_key_from_jwt(token).key
        return jwt.decode(token, key, algorithms=["ES256", "RS256", "EdDSA"], audience="authenticated", issuer=iss, leeway=30)["sub"]
    except getattr(jwt, "PyJWKClientConnectionError", ()):
        raise HTTPException(503, "Could not reach Supabase to verify the token")
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")
    except Exception:
        raise HTTPException(503, "Token verification failed")

def world(uid: str = Depends(current_user)):
    try: w = load(uid)  # every query is keyed by the verified JWT subject
    except Exception:
        logging.getLogger("erpdoctor").exception("state load failed")
        raise HTTPException(503, "Database unavailable. Check DATABASE_URL.")
    yield w
    try: save(uid, w)
    except Exception: logging.getLogger("erpdoctor").exception("state save failed")
def inc(w, iid):
    try: return E.get(w, iid)  # only searches the caller's own state: ownership enforced by construction
    except KeyError: raise HTTPException(404, "Incident not found")
def run(fn, *a):
    try: return fn(*a)
    except E.Conflict as e: raise HTTPException(409, str(e))
    except KeyError: raise HTTPException(404, "Not found")

@app.get("/health")
def health(): return {"ok": True}
@app.get("/api/me")
def me(uid: str = Depends(current_user)): return {"user_id": uid}
@app.get("/api/dashboard")
def dash(w=Depends(world)): return E.metrics(w)
@app.post("/api/simulator/reset")
def reset(w=Depends(world)): w.clear(); w.update(E.fresh()); return {"ok": True}
@app.post("/api/simulator/{key}/trigger")
def trig(key: str, w=Depends(world)): run(E.trigger, w, key); return {"ok": True}
@app.get("/api/simulator/logs")
def logs(w=Depends(world)): return w["logs"]
@app.post("/api/incidents")
def mk(body: dict, w=Depends(world)): return run(E.create_incident, w, body.get("key"))
@app.get("/api/incidents")
def lst(q: str = "", status: str = "", w=Depends(world)): return [i for i in w["inc"] if q.lower() in i["title"].lower() and (not status or i["status"] == status)]
@app.get("/api/incidents/{iid}")
def one(iid: str, w=Depends(world)): return inc(w, iid)
@app.post("/api/incidents/{iid}/ai-explain")  # declared before the generic step route
def ai_explain(iid: str, w=Depends(world), x_ai_provider: str = Header(default=""), x_ai_key: str = Header(default=""), x_ai_model: str = Header(default="")):
    i = inc(w, iid)
    if not i["inv"]: raise HTTPException(409, "Investigate first")
    try: return {"text": ai.explain(x_ai_provider, x_ai_key, x_ai_model, i["inv"], i["title"]), "advisory": True}
    except ai.AIError as e: raise HTTPException(400, str(e))

@app.post("/api/incidents/{iid}/{step}")
def step(iid: str, step: str, w=Depends(world)):
    fn = {"investigate": E.investigate, "remediation": E.propose, "approve": E.approve, "execute": E.execute, "verify": E.verify, "rollback": E.rollback}.get(step)
    if not fn: raise HTTPException(404, "Unknown step")
    i = inc(w, iid); run(fn, w, i); return i
@app.get("/api/dependencies/{svc}/blast")
def bl(svc: str): return E.blast(svc.upper())
@app.get("/api/audit")
def aud(w=Depends(world)): return w["audit"]
@app.get("/api/reports")
def rep(fmt: str = "md", w=Depends(world)): return {"format": fmt, "content": E.report(w, fmt)}
app.include_router(build_landscape_router(current_user, lambda: _eng))
