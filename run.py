"""Starts APK Kavach on http://127.0.0.1:8300 (builds samples, trains the model and seeds demo data if missing)."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
if not list((ROOT / "samples").glob("*.apk")):
    subprocess.run([sys.executable, "tools/make_samples.py"], check=True)
if not (ROOT / "models" / "permission_model.joblib").exists():
    subprocess.run([sys.executable, "-m", "kavach.train"], check=True)

from kavach import db, seed  # noqa: E402

db.init()
with db.conn() as c:
    has_demo = c.execute("SELECT 1 FROM users WHERE email=?", (seed.DEMO["email"],)).fetchone()
if not has_demo:
    seed.reset_demo()

import uvicorn  # noqa: E402

port = int(os.environ.get("PORT", 8300))
uvicorn.run("kavach.api:app", host=os.environ.get("HOST", "127.0.0.1"), port=port, log_level="warning")
