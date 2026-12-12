"""T-35 in a real browser: Playwright drives the built web app against a real API and database.

The API runs on the test database; the frontend is built with that API's address and served by
`vite preview`. Skipped when Node or the Playwright browser is missing.
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest
from graph_support import reset_db

from app.graph.checkpointing import setup_checkpoint_schema

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
NPX = shutil.which("npx") or shutil.which("npx.cmd")
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        NPX is None or not (FRONTEND / "node_modules").exists(),
        reason="Node or frontend deps missing",
    ),
]


def _port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_http(url: str, proc: subprocess.Popen) -> None:
    for _ in range(80):
        if proc.poll() is not None:
            raise AssertionError(f"process exited early: {url}")
        try:
            if httpx.get(url, timeout=1).status_code < 500:
                return
        except httpx.HTTPError:
            time.sleep(0.5)
    raise AssertionError(f"not ready: {url}")


def test_reviewer_journey_in_a_real_browser(engine, url, dsn, tmp_path):
    reset_db(engine)
    setup_checkpoint_schema(dsn)
    api_port, web_port = _port(), _port()
    origin = f"http://127.0.0.1:{web_port}"
    env = {
        **os.environ,
        "DATABASE_URL": url, "DATA_DIR": str(tmp_path / "data"), "REPORTS_DIR": str(tmp_path / "reports"),
        "REFERENCE_FILE": str(ROOT / "backend" / "app" / "seed_data" / "reference.json"),
        "API_CORS_ORIGINS": json.dumps([origin]), "LLM_ENABLED": "false", "LOG_LEVEL": "WARNING",
    }  # fmt: skip
    dist = tmp_path / "dist"
    build_env = {**os.environ, "VITE_API_URL": f"http://127.0.0.1:{api_port}"}
    subprocess.run([NPX, "vite", "build", "--outDir", str(dist), "--emptyOutDir"], cwd=FRONTEND,
                   env=build_env, check=True, capture_output=True)  # fmt: skip
    procs: list[subprocess.Popen] = []
    try:
        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.api.main:create_app", "--factory", "--host", "127.0.0.1",
             "--port", str(api_port), "--log-level", "warning"], cwd=ROOT, env=env,
        )  # fmt: skip
        procs.append(api)
        web = subprocess.Popen(
            [NPX, "vite", "preview", "--outDir", str(dist), "--host", "127.0.0.1", "--port", str(web_port),
             "--strictPort"], cwd=FRONTEND, env=build_env,
        )  # fmt: skip
        procs.append(web)
        _wait_http(f"http://127.0.0.1:{api_port}/health", api)
        _wait_http(origin + "/", web)
        result = subprocess.run(
            [NPX, "playwright", "test"], cwd=FRONTEND, env={**os.environ, "E2E_BASE_URL": origin},
            capture_output=True, text=True, timeout=300,
        )  # fmt: skip
        assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-1500:]
    finally:
        for p in procs:  # only the processes this test started
            subprocess.run(
                ["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True
            ) if os.name == "nt" else p.terminate()
