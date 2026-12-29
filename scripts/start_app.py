"""Startet RandomFood lokal (Backend + Frontend) auf automatisch gewählten freien Ports.

Aufruf:  python scripts/start_app.py [--no-browser]
Beenden: Strg+C im Fenster oder Fenster schließen.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
IS_WINDOWS = os.name == "nt"


def free_port() -> int:
    """Fragt das Betriebssystem nach einem freien Port (Port 0 = beliebig)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def backend_python() -> str:
    venv = BACKEND / ".venv" / ("Scripts" if IS_WINDOWS else "bin") / ("python.exe" if IS_WINDOWS else "python")
    return str(venv) if venv.exists() else sys.executable


def wait_for(url: str, timeout: float = 90) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2):
                return True
        except Exception:
            time.sleep(0.5)
    return False


def kill_tree(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    if IS_WINDOWS:
        # Beendet auch Kindprozesse (npx -> node), die terminate() sonst übrig ließe.
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    else:
        proc.terminate()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true", help="Browser nicht automatisch öffnen")
    args = parser.parse_args()

    npx = shutil.which("npx")
    if not npx:
        print("npx wurde nicht gefunden – bitte Node.js installieren.")
        return 1

    backend_port = free_port()
    frontend_port = free_port()
    while frontend_port == backend_port:
        frontend_port = free_port()

    front_url = f"http://localhost:{frontend_port}"
    api_url = f"http://localhost:{backend_port}/api/v1"

    backend_env = {
        **os.environ,
        # Das Backend muss den (zufälligen) Frontend-Origin für CORS/CSRF kennen.
        "CORS_ALLOWED_ORIGINS": f"{front_url},http://127.0.0.1:{frontend_port}",
    }
    frontend_env = {**os.environ, "VITE_API_URL": api_url}

    print(f"Backend:  http://localhost:{backend_port}")
    print(f"Frontend: {front_url}")

    procs: list[subprocess.Popen] = []
    try:
        subprocess.run([backend_python(), "manage.py", "migrate", "--noinput"], cwd=BACKEND, env=backend_env, check=True)
        procs.append(
            subprocess.Popen(
                [backend_python(), "manage.py", "runserver", f"localhost:{backend_port}", "--noreload"],
                cwd=BACKEND,
                env=backend_env,
            )
        )
        procs.append(
            subprocess.Popen(
                [npx, "vite", "--port", str(frontend_port), "--strictPort"],
                cwd=FRONTEND,
                env=frontend_env,
            )
        )

        if wait_for(front_url) and wait_for(f"{api_url}/cuisines/"):
            print("RandomFood läuft. Zum Beenden Strg+C drücken oder das Fenster schließen.")
            if not args.no_browser:
                webbrowser.open(front_url)
        else:
            print("Start nicht erfolgreich – siehe Ausgabe oben.")

        while all(p.poll() is None for p in procs):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as exc:
        print(f"Fehler beim Start: {exc}")
        return 1
    finally:
        for p in procs:
            kill_tree(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
