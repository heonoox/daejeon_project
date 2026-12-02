"""Simulation settings and running the real `sumo` binary."""

import time
from pathlib import Path

from ..utils import sumo_backend as backend
from . import analysis
from .project import build_files, project_dir


def configure(proj: dict, begin: float | None = None, end: float | None = None,
              step_length: float | None = None, seed: int | None = None) -> dict:
    sim = dict(proj["simulation"])
    for k, v in (("begin", begin), ("end", end), ("step_length", step_length), ("seed", seed)):
        if v is not None:
            sim[k] = v
    if sim["begin"] < 0 or sim["end"] <= sim["begin"]:
        raise ValueError("Need 0 <= begin < end")
    if not 0 < sim["step_length"] <= 10:
        raise ValueError("step_length must be in (0, 10]")
    proj["simulation"] = sim
    return sim


def set_outputs(proj: dict, **flags) -> dict:
    for k, v in flags.items():
        if k not in proj["outputs"]:
            raise ValueError(f"Unknown output '{k}'")
        if v is not None:
            proj["outputs"][k] = bool(v)
    return dict(proj["outputs"])


def run(proj: dict, project_path: str, timeout: int | None = None) -> dict:
    """Build native files, run sumo headless, and return parsed statistics."""
    files = build_files(proj, project_path)
    d = project_dir(project_path)
    start = time.time()
    res = backend.run([backend.find_binary("sumo"), "-c", files["sumocfg"]], cwd=str(d), timeout=timeout)
    elapsed = round(time.time() - start, 3)
    prefix = d / "output" / proj["name"]
    outputs = {k: str(prefix) + f".{k}.xml" for k, on in proj["outputs"].items() if on}
    for path in outputs.values():
        if not Path(path).is_file() or Path(path).stat().st_size == 0:
            raise RuntimeError(f"sumo finished but did not write {path}")
    result = {"sumocfg": files["sumocfg"], "outputs": outputs, "wall_time_s": elapsed,
              "warnings": [ln for ln in res["stderr"].splitlines() if ln.startswith("Warning")][:20]}
    if "tripinfo" in outputs:
        result["tripinfo"] = analysis.tripinfo_stats(outputs["tripinfo"])
    if "summary" in outputs:
        result["summary"] = analysis.summary_stats(outputs["summary"])
    return result
