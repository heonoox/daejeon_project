"""Network operations: build with netgenerate/netconvert, attach, inspect."""

import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from ..utils import sumo_backend as backend
from .project import project_dir

NET_NAME = "net.net.xml"


def _attach(proj: dict, project_path: str, out: Path, source: dict) -> dict:
    proj["network"] = {"file": out.name, "source": source}
    return {"network": str(out), **summary(str(out))}


def generate(proj: dict, project_path: str, kind: str = "grid", number: int = 3,
             length: float = 200.0, lanes: int = 1, speed: float = 13.89,
             tls: bool = False, seed: int = 42) -> dict:
    """Generate an abstract network with SUMO's netgenerate."""
    if kind not in ("grid", "spider", "rand"):
        raise ValueError("kind must be grid, spider or rand")
    if number < 2:
        raise ValueError("number must be >= 2")
    out = project_dir(project_path) / NET_NAME
    cmd = [backend.find_binary("netgenerate"), f"--{kind}", "-o", str(out),
           "-L", str(lanes), "-S", str(speed), "--seed", str(seed), "--no-turnarounds"]
    if kind == "grid":
        cmd += ["--grid.number", str(number), "--grid.length", str(length)]
    elif kind == "spider":
        cmd += ["--spider.arm-number", str(max(number, 3)), "--spider.circle-number", str(number),
                "--spider.space-radius", str(length)]
    else:
        cmd += ["--rand.iterations", str(number * 50)]
    if tls:
        cmd += ["-j", "traffic_light"]
    backend.run(cmd)
    return _attach(proj, project_path, out, {"tool": "netgenerate", "kind": kind, "number": number,
                                             "length": length, "lanes": lanes, "speed": speed,
                                             "tls": tls, "seed": seed})


def import_osm(proj: dict, project_path: str, osm_file: str, tls: bool = True) -> dict:
    """Convert an OpenStreetMap .osm file with netconvert."""
    src = Path(osm_file)
    if not src.is_file():
        raise FileNotFoundError(f"OSM file not found: {osm_file}")
    out = project_dir(project_path) / NET_NAME
    cmd = [backend.find_binary("netconvert"), "--osm-files", str(src.resolve()), "-o", str(out),
           "--geometry.remove", "--ramps.guess", "--junctions.join", "--roundabouts.guess"]
    if tls:
        cmd += ["--tls.guess-signals", "--tls.discard-simple", "--tls.join"]
    backend.run(cmd)
    return _attach(proj, project_path, out, {"tool": "netconvert", "osm": str(src.resolve())})


def set_network(proj: dict, project_path: str, net_file: str, copy: bool = True) -> dict:
    """Use an existing .net.xml (copied next to the project by default)."""
    src = Path(net_file)
    if not src.is_file():
        raise FileNotFoundError(f"Network file not found: {net_file}")
    edge_ids(str(src))  # validates it parses as a SUMO network
    d = project_dir(project_path)
    if copy:
        out = d / NET_NAME
        if src.resolve() != out.resolve():
            shutil.copyfile(src, out)
        proj["network"] = {"file": out.name, "source": {"tool": "copy", "from": str(src.resolve())}}
        return {"network": str(out), **summary(str(out))}
    import os

    rel = os.path.relpath(src.resolve(), d)
    proj["network"] = {"file": rel, "source": {"tool": "link"}}
    return {"network": str(src.resolve()), **summary(str(src))}


def edges(net_file: str) -> list[dict]:
    """Non-internal edges with lane count, speed and length."""
    if not Path(net_file).is_file():
        raise FileNotFoundError(f"Network file not found: {net_file}")
    result = []
    try:
        for _, el in ET.iterparse(net_file, events=("end",)):
            if el.tag == "edge" and el.get("function") != "internal":
                lanes = el.findall("lane")
                if lanes:
                    result.append({
                        "id": el.get("id"), "from": el.get("from"), "to": el.get("to"),
                        "lanes": len(lanes), "speed": float(lanes[0].get("speed")),
                        "length": float(lanes[0].get("length")),
                    })
                el.clear()
    except ET.ParseError as e:
        raise ValueError(f"Not a valid SUMO network ({net_file}): {e}")
    return result


def edge_ids(net_file: str) -> set[str]:
    return {e["id"] for e in edges(net_file)}


def summary(net_file: str) -> dict:
    es = edges(net_file)
    root_loc = None
    junctions = tls = 0
    for _, el in ET.iterparse(net_file, events=("end",)):
        if el.tag == "location":
            root_loc = el.get("convBoundary")
        elif el.tag == "junction" and el.get("type") != "internal":
            junctions += 1
            if el.get("type") == "traffic_light":
                tls += 1
        el.clear() if el.tag in ("edge", "junction") else None
    return {
        "edges": len(es), "junctions": junctions, "traffic_lights": tls,
        "lanes": sum(e["lanes"] for e in es),
        "total_length_km": round(sum(e["length"] for e in es) / 1000, 3),
        "bounds": root_loc,
    }
