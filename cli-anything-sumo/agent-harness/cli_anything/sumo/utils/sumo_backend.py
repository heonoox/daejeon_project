"""Backend: locates and invokes the real Eclipse SUMO executables and tools.

Every simulation, network build and routing step goes through the SUMO
binaries (sumo, netgenerate, netconvert, duarouter) or SUMO's own Python tools
(randomTrips.py). Nothing is reimplemented here.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

INSTALL_HINT = (
    "Eclipse SUMO is required. Install one of:\n"
    "  pip install eclipse-sumo            # binaries + tools, any OS\n"
    "  sudo apt-get install sumo sumo-tools  # Debian/Ubuntu\n"
    "  brew install sumo                   # macOS (tap dlr-ts/sumo)\n"
    "and/or set SUMO_HOME to the SUMO install directory."
)


def sumo_home() -> str | None:
    """Return SUMO_HOME: env var first, then the pip `eclipse-sumo` package."""
    env = os.environ.get("SUMO_HOME")
    if env and Path(env).is_dir():
        return env
    # Look up the eclipse-sumo wheel by distribution, not `import sumo`, which can
    # resolve to this package (cli_anything/sumo) when cli_anything/ is on sys.path.
    try:
        from importlib.metadata import distribution

        home = Path(distribution("eclipse-sumo").locate_file("sumo"))
        return str(home) if (home / "bin").is_dir() else None
    except Exception:
        return None


def find_binary(name: str) -> str:
    """Find a SUMO executable (e.g. 'sumo', 'netconvert'). Raises with install help."""
    home = sumo_home()
    if home:
        for cand in (Path(home) / "bin" / name, Path(home) / "bin" / f"{name}.exe"):
            if cand.is_file() and os.access(cand, os.X_OK):
                return str(cand)
    path = shutil.which(name)
    if path:
        return path
    raise RuntimeError(f"SUMO executable '{name}' not found.\n{INSTALL_HINT}")


def find_tool(rel_path: str) -> str:
    """Find a script under $SUMO_HOME/tools (e.g. 'randomTrips.py')."""
    home = sumo_home()
    if home:
        cand = Path(home) / "tools" / rel_path
        if cand.is_file():
            return str(cand)
    raise RuntimeError(f"SUMO tool '{rel_path}' not found under $SUMO_HOME/tools.\n{INSTALL_HINT}")


def version() -> str:
    out = subprocess.run([find_binary("sumo"), "--version"], capture_output=True, text=True)
    first = (out.stdout or out.stderr).strip().splitlines()
    return first[0] if first else "unknown"


def run(cmd: list[str], cwd: str | None = None, timeout: int | None = None) -> dict:
    """Run a SUMO command. Raises RuntimeError with stderr on failure."""
    env = dict(os.environ)
    home = sumo_home()
    if home:
        env.setdefault("SUMO_HOME", home)
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=timeout, env=env)
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"{Path(cmd[0]).name} failed (exit {proc.returncode}):\n{msg[-2000:]}")
    return {"command": cmd, "stdout": proc.stdout, "stderr": proc.stderr, "returncode": 0}


def run_tool(rel_path: str, args: list[str], cwd: str | None = None) -> dict:
    """Run a SUMO Python tool with the current interpreter."""
    return run([sys.executable, find_tool(rel_path), *args], cwd=cwd)
