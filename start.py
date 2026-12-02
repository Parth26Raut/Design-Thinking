"""Start the packaged, single-user workbench on localhost with the bundled UI."""

import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use deterministic demo data for this run.",
    )
    parser.add_argument(
        "--port", type=int, default=8000, help="Local HTTP port (default 8000)."
    )
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Python 3.11 or newer is required. Python 3.12 is recommended.")
    if not (ROOT / "frontend/dist/index.html").is_file():
        parser.error(
            "The frontend build is missing. Run npm ci and npm run build in frontend."
        )
    env_dir = ROOT / ".venv"
    python = env_dir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        print("Creating the local Python environment…", flush=True)
        venv.EnvBuilder(with_pip=True).create(env_dir)
    req = ROOT / "backend/requirements.txt"
    signature = hashlib.sha256(req.read_bytes()).hexdigest()
    marker = env_dir / "riskwise-requirements.sha256"
    if not marker.is_file() or marker.read_text().strip() != signature:
        print("Installing the application dependencies for this project…", flush=True)
        subprocess.run(
            [str(python), "-m", "pip", "install", "-r", str(req)], check=True
        )
        marker.write_text(signature)
    env = dict(os.environ)
    if args.offline:
        env["MARKET_MODE"] = "offline"
    print(
        f"Open http://127.0.0.1:{args.port} after startup. Press Ctrl+C to stop.",
        flush=True,
    )
    try:
        return subprocess.call(
            [
                str(python),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(args.port),
            ],
            cwd=ROOT / "backend",
            env=env,
        )
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
