"""
Dashboard web local pour simplifier les process avec le robot SO-101.
Lance avec: uvicorn main:app --reload --host 0.0.0.0
Puis ouvre http://localhost:8000 dans Chrome.
"""
import os
import signal
import subprocess
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="SO-101 Robot Dashboard")

# Dossier du projet lerobot (parent du dashboard)
LEROBOT_ROOT = Path(__file__).resolve().parent.parent
# Téléop: on lance via conda pour être sûr d'avoir le bon env
TELEOP_CMD = [
    "conda", "run", "-n", "lerobot", "--no-capture-output",
    "lerobot-teleoperate",
    "--robot.type=so101_follower",
    "--robot.port=/dev/ttyACM0",
    "--teleop.type=so101_leader",
    "--teleop.port=/dev/ttyACM1",
]

# Processus de téléop en cours (PID ou subprocess)
_teleop_process: subprocess.Popen | None = None


def _is_wsl() -> bool:
    return "microsoft" in os.uname().release.lower() or os.environ.get("WSL_DISTRO_NAME")


def _run_usbipd_attach(busid: str) -> tuple[bool, str]:
    """Attache un bus USB à WSL via usbipd (à lancer côté Windows)."""
    if _is_wsl():
        # Depuis WSL, on appelle PowerShell sur Windows (usbipd est installé sur Windows)
        ps = f'usbipd attach --wsl --busid {busid}'
        try:
            out = subprocess.run(
                ["powershell.exe", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if out.returncode == 0:
                return True, (out.stdout or "").strip() or "OK"
            return False, out.stderr or out.stdout or f"Exit code {out.returncode}"
        except FileNotFoundError:
            return False, "powershell.exe introuvable (lance la commande manuellement depuis Windows)."
        except subprocess.TimeoutExpired:
            return False, "Timeout."
    else:
        # Côté Windows, on lance usbipd directement
        try:
            out = subprocess.run(
                ["usbipd", "attach", "--wsl", "--busid", busid],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if out.returncode == 0:
                return True, (out.stdout or "").strip() or "OK"
            return False, out.stderr or out.stdout or f"Exit code {out.returncode}"
        except FileNotFoundError:
            return False, "usbipd introuvable. Installe-le sur Windows: winget install usbipd"
        except subprocess.TimeoutExpired:
            return False, "Timeout."


def _check_port(port: str) -> bool:
    p = Path(port)
    return p.exists()


def _check_conda_lerobot() -> tuple[bool, str]:
    try:
        r = subprocess.run(
            ["conda", "run", "-n", "lerobot", "python", "-c", "import lerobot; print(lerobot.__version__)"],
            capture_output=True,
            text=True,
            timeout=10,
            cwd=str(LEROBOT_ROOT),
        )
        if r.returncode == 0 and r.stdout.strip():
            return True, r.stdout.strip()
        return False, r.stderr or "conda env lerobot ou lerobot manquant"
    except FileNotFoundError:
        return False, "conda introuvable"
    except subprocess.TimeoutExpired:
        return False, "Timeout"


@app.get("/", response_class=HTMLResponse)
def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


class AttachUsbRequest(BaseModel):
    busids: list[str] = ["4-1", "4-2"]


@app.post("/api/attach-usb")
def attach_usb(body: AttachUsbRequest):
    results = []
    for busid in body.busids:
        ok, msg = _run_usbipd_attach(busid.strip())
        results.append({"busid": busid, "ok": ok, "message": msg})
    return {"results": results}


@app.get("/api/conditions")
def check_conditions():
    """Vérifie les conditions pour lancer la téléopération."""
    follower_ok = _check_port("/dev/ttyACM0")
    leader_ok = _check_port("/dev/ttyACM1")
    conda_ok, conda_msg = _check_conda_lerobot()
    ready = follower_ok and leader_ok and conda_ok
    return {
        "follower_port": "/dev/ttyACM0",
        "leader_port": "/dev/ttyACM1",
        "follower_ok": follower_ok,
        "leader_ok": leader_ok,
        "conda_ok": conda_ok,
        "conda_message": conda_msg,
        "ready": ready,
    }


@app.post("/api/teleop/start")
def teleop_start():
    """Démarre la téléopération (lerobot-teleoperate) en arrière-plan."""
    global _teleop_process
    if _teleop_process is not None and _teleop_process.poll() is None:
        return {"ok": False, "message": "La téléopération est déjà en cours.", "pid": _teleop_process.pid}

    cond = check_conditions()
    if not cond["ready"]:
        raise HTTPException(status_code=400, detail="Conditions non remplies. Vérifiez les ports USB et conda.")

    env = os.environ.copy()
    env["PATH"] = os.environ.get("PATH", "")

    try:
        # Ne pas capturer stdout/stderr (PIPE) : sinon le tampon se remplit et le processus bloque.
        # start_new_session=True : nouveau groupe de processus pour pouvoir tout arrêter (conda run + enfant).
        _teleop_process = subprocess.Popen(
            TELEOP_CMD,
            cwd=str(LEROBOT_ROOT),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return {"ok": True, "message": "Téléopération démarrée.", "pid": _teleop_process.pid}
    except Exception as e:
        return {"ok": False, "message": str(e), "pid": None}


@app.post("/api/teleop/stop")
def teleop_stop():
    """Arrête la téléopération (SIGINT = comme Ctrl+C, puis tout le groupe si besoin)."""
    global _teleop_process
    if _teleop_process is None:
        return {"ok": True, "message": "Aucune téléopération en cours."}
    proc = _teleop_process
    _teleop_process = None
    try:
        pid = proc.pid
        if pid is not None and os.name == "posix":
            try:
                pgid = os.getpgid(pid)
                # SIGINT comme Ctrl+C, pour que conda/lerobot quittent proprement
                os.killpg(pgid, signal.SIGINT)
            except ProcessLookupError:
                pass
            except Exception:
                proc.terminate()
        else:
            proc.terminate()
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        if proc.pid and os.name == "posix":
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                proc.kill()
        else:
            proc.kill()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
    except ProcessLookupError:
        pass
    return {"ok": True, "message": "Téléopération arrêtée."}


@app.get("/api/teleop/status")
def teleop_status():
    """Indique si la téléopération tourne."""
    if _teleop_process is None:
        return {"running": False, "pid": None}
    running = _teleop_process.poll() is None
    return {"running": running, "pid": _teleop_process.pid if running else None}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
