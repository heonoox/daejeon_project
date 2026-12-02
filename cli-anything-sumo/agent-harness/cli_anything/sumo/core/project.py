"""SUMO scenario project: a JSON description that is built into native SUMO files.

The project JSON is the CLI's state. `build_files()` turns it into the native
SUMO inputs (<name>.rou.xml + <name>.sumocfg) that the real `sumo` binary runs.
Paths inside the project are stored relative to the project file's directory.
"""

import json
import os
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_VERSION = 1
_ID_RE = re.compile(r"^[A-Za-z0-9_.:#-]+$")


def _locked_save_json(path, data, **dump_kwargs) -> None:
    """Atomically write JSON with exclusive file locking (see guides/session-locking.md)."""
    path = str(path)
    try:
        f = open(path, "r+")
    except FileNotFoundError:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        f = open(path, "w")
    with f:
        locked = False
        try:
            import fcntl

            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            locked = True
        except (ImportError, OSError):
            pass
        try:
            f.seek(0)
            f.truncate()
            json.dump(data, f, **dump_kwargs)
            f.flush()
        finally:
            if locked:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def validate_id(value: str, what: str = "id") -> str:
    if not value or not _ID_RE.match(value):
        raise ValueError(f"Invalid {what} '{value}': use letters, digits, _ . : # -")
    return value


def create_project(name: str) -> dict:
    validate_id(name, "project name")
    return {
        "version": PROJECT_VERSION,
        "name": name,
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "network": None,  # {"file": "net.net.xml", "source": {...}}
        "vtypes": [],
        "flows": [],
        "trips": [],
        "route_files": [],  # extra route/trip files (e.g. randomTrips output)
        "simulation": {"begin": 0, "end": 3600, "step_length": 1.0, "seed": 42},
        "outputs": {"tripinfo": True, "summary": True, "fcd": False},
    }


def load_project(path: str) -> dict:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Project file not found: {path}")
    with open(p) as f:
        proj = json.load(f)
    if proj.get("version") != PROJECT_VERSION or "name" not in proj:
        raise ValueError(f"Not a cli-anything-sumo project (version {PROJECT_VERSION}): {path}")
    return proj


def save_project(proj: dict, path: str) -> str:
    _locked_save_json(path, proj, indent=2)
    return str(Path(path).resolve())


def project_dir(project_path: str) -> Path:
    return Path(project_path).resolve().parent


def resolve(project_path: str, rel: str) -> str:
    return str((project_dir(project_path) / rel).resolve())


def get_info(proj: dict) -> dict:
    return {
        "name": proj["name"],
        "network": proj["network"]["file"] if proj.get("network") else None,
        "vtypes": len(proj["vtypes"]),
        "flows": len(proj["flows"]),
        "trips": len(proj["trips"]),
        "route_files": list(proj["route_files"]),
        "simulation": dict(proj["simulation"]),
        "outputs": dict(proj["outputs"]),
    }


def _fmt(v) -> str:
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def routes_xml(proj: dict) -> str:
    """Render vtypes/flows/trips as a SUMO <routes> document (departure-sorted)."""
    root = ET.Element("routes")
    for vt in proj["vtypes"]:
        ET.SubElement(root, "vType", {k: _fmt(v) for k, v in vt.items() if v is not None})
    # SUMO expects route-file entries sorted by departure time.
    items = [("flow", f, float(f["begin"])) for f in proj["flows"]]
    items += [("trip", t, float(t["depart"])) for t in proj["trips"]]
    items.sort(key=lambda x: (x[2], x[1]["id"]))
    for tag, item, _ in items:
        attrs = {}
        for k, v in item.items():
            if v is None:
                continue
            attrs["from" if k == "from_edge" else "to" if k == "to_edge" else k] = _fmt(v)
        ET.SubElement(root, tag, attrs)
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def sumocfg_xml(proj: dict, route_files: list[str], out_prefix: str) -> str:
    """Render a .sumocfg. Output files are written to `<out_prefix>.<kind>.xml`."""
    if not proj.get("network"):
        raise ValueError("Project has no network. Run 'net generate', 'net import-osm' or 'net set' first.")
    sim = proj["simulation"]
    root = ET.Element("configuration")
    inp = ET.SubElement(root, "input")
    ET.SubElement(inp, "net-file", value=proj["network"]["file"])
    if route_files:
        ET.SubElement(inp, "route-files", value=",".join(route_files))
    t = ET.SubElement(root, "time")
    ET.SubElement(t, "begin", value=_fmt(sim["begin"]))
    ET.SubElement(t, "end", value=_fmt(sim["end"]))
    ET.SubElement(t, "step-length", value=_fmt(sim["step_length"]))
    out = ET.SubElement(root, "output")
    for kind in ("tripinfo", "summary", "fcd"):
        if proj["outputs"].get(kind):
            ET.SubElement(out, f"{kind}-output", value=f"{out_prefix}.{kind}.xml")
    rnd = ET.SubElement(root, "random_number")
    ET.SubElement(rnd, "seed", value=str(sim["seed"]))
    rep = ET.SubElement(root, "report")
    ET.SubElement(rep, "no-step-log", value="true")
    ET.SubElement(rep, "duration-log.statistics", value="true")
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def build_files(proj: dict, project_path: str) -> dict:
    """Write <name>.rou.xml and <name>.sumocfg next to the project file."""
    d = project_dir(project_path)
    name = proj["name"]
    route_files = []
    rou = d / f"{name}.rou.xml"
    if proj["vtypes"] or proj["flows"] or proj["trips"]:
        rou.write_text(routes_xml(proj))
        route_files.append(rou.name)
    route_files += proj["route_files"]
    if not route_files:
        raise ValueError("Project has no demand. Add flows/trips ('demand ...') first.")
    cfg = d / f"{name}.sumocfg"
    cfg.write_text(sumocfg_xml(proj, route_files, f"output/{name}"))
    (d / "output").mkdir(exist_ok=True)
    return {"sumocfg": str(cfg), "route_files": [str(d / r) for r in route_files]}
