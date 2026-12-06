#!/usr/bin/env bash
# Local setup: installs deps, runs backend tests, then starts both servers.
set -e
[ -f .env ] || cp .env.example .env
(cd backend && pip install -r requirements.txt && pytest -q)
(cd frontend && npm install)
echo "Fill .env (and frontend/.env with the VITE_ vars), then:"
echo "  backend:  cd backend && uvicorn main:app --reload"
echo "  frontend: cd frontend && npm run dev"
