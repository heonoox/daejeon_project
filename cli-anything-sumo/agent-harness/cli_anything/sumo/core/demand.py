"""Traffic demand: vehicle types, flows, trips, and randomTrips-generated files."""

from pathlib import Path

from ..utils import sumo_backend as backend
from .network import edge_ids
from .project import project_dir, resolve, validate_id

VCLASSES = {"passenger", "bus", "truck", "trailer", "taxi", "delivery", "motorcycle",
            "bicycle", "pedestrian", "tram", "rail_urban", "emergency", "coach"}


def _all_ids(proj: dict) -> set[str]:
    return {x["id"] for k in ("vtypes", "flows", "trips") for x in proj[k]}


def _check_edges(proj: dict, project_path: str | None, *ids: str) -> None:
    if not proj.get("network") or not project_path:
        return
    known = edge_ids(resolve(project_path, proj["network"]["file"]))
    missing = [e for e in ids if e not in known]
    if missing:
        sample = sorted(known)[:10]
        raise ValueError(f"Unknown edge(s) {missing}. Use 'net edges' to list. Examples: {sample}")


def _vtype_exists(proj: dict, vtype: str | None) -> None:
    if vtype and vtype != "DEFAULT_VEHTYPE" and vtype not in {v["id"] for v in proj["vtypes"]}:
        raise ValueError(f"Unknown vType '{vtype}'. Add it with 'demand vtype-add'.")


def add_vtype(proj: dict, vtype_id: str, vclass: str = "passenger", accel: float = 2.6,
              decel: float = 4.5, sigma: float = 0.5, length: float = 5.0,
              max_speed: float | None = None, color: str | None = None) -> dict:
    validate_id(vtype_id, "vType id")
    if vtype_id in _all_ids(proj):
        raise ValueError(f"Id '{vtype_id}' already exists")
    if vclass not in VCLASSES:
        raise ValueError(f"vClass must be one of {sorted(VCLASSES)}")
    if not 0 <= sigma <= 1:
        raise ValueError("sigma must be within [0, 1]")
    if accel <= 0 or decel <= 0 or length <= 0:
        raise ValueError("accel, decel and length must be > 0")
    vt = {"id": vtype_id, "vClass": vclass, "accel": accel, "decel": decel, "sigma": sigma,
          "length": length, "maxSpeed": max_speed, "color": color}
    proj["vtypes"].append(vt)
    return vt


def add_flow(proj: dict, project_path: str | None, flow_id: str, from_edge: str, to_edge: str,
             begin: float = 0, end: float = 3600, number: int | None = None,
             per_hour: float | None = None, vtype: str | None = None,
             depart_lane: str = "best", depart_speed: str = "max") -> dict:
    validate_id(flow_id, "flow id")
    if flow_id in _all_ids(proj):
        raise ValueError(f"Id '{flow_id}' already exists")
    if (number is None) == (per_hour is None):
        raise ValueError("Give exactly one of number or per_hour")
    if end <= begin:
        raise ValueError("end must be greater than begin")
    if (number is not None and number <= 0) or (per_hour is not None and per_hour <= 0):
        raise ValueError("number/per_hour must be > 0")
    _vtype_exists(proj, vtype)
    _check_edges(proj, project_path, from_edge, to_edge)
    fl = {"id": flow_id, "type": vtype, "begin": begin, "end": end, "from_edge": from_edge,
          "to_edge": to_edge, "number": number, "vehsPerHour": per_hour,
          "departLane": depart_lane, "departSpeed": depart_speed}
    proj["flows"].append(fl)
    return fl


def add_trip(proj: dict, project_path: str | None, trip_id: str, from_edge: str, to_edge: str,
             depart: float = 0, vtype: str | None = None) -> dict:
    validate_id(trip_id, "trip id")
    if trip_id in _all_ids(proj):
        raise ValueError(f"Id '{trip_id}' already exists")
    if depart < 0:
        raise ValueError("depart must be >= 0")
    _vtype_exists(proj, vtype)
    _check_edges(proj, project_path, from_edge, to_edge)
    tr = {"id": trip_id, "type": vtype, "depart": depart, "from_edge": from_edge,
          "to_edge": to_edge, "departLane": "best", "departSpeed": "max"}
    proj["trips"].append(tr)
    return tr


def remove(proj: dict, item_id: str) -> dict:
    for key in ("vtypes", "flows", "trips"):
        for i, item in enumerate(proj[key]):
            if item["id"] == item_id:
                if key == "vtypes":
                    users = [x["id"] for k in ("flows", "trips") for x in proj[k] if x.get("type") == item_id]
                    if users:
                        raise ValueError(f"vType '{item_id}' is used by {users}; remove those first")
                proj[key].pop(i)
                return {"removed": item_id, "kind": key[:-1]}
    if item_id in proj["route_files"]:
        proj["route_files"].remove(item_id)
        return {"removed": item_id, "kind": "route_file"}
    raise ValueError(f"No vType/flow/trip/route file with id '{item_id}'")


def list_demand(proj: dict) -> dict:
    return {"vtypes": proj["vtypes"], "flows": proj["flows"], "trips": proj["trips"],
            "route_files": proj["route_files"]}


def random_trips(proj: dict, project_path: str, end: float = 3600, period: float = 2.0,
                 seed: int = 42, prefix: str = "rt", fringe_factor: float = 1.0,
                 min_distance: float = 0.0) -> dict:
    """Generate random trips with SUMO's randomTrips.py and attach the file."""
    if not proj.get("network"):
        raise ValueError("Project has no network")
    if period <= 0 or end <= 0:
        raise ValueError("period and end must be > 0")
    validate_id(prefix, "prefix")
    d = project_dir(project_path)
    name = f"{prefix}.trips.xml"
    net = resolve(project_path, proj["network"]["file"])
    # --validate drops unroutable trips via duarouter; its side route file is not needed
    scratch = d / f".{prefix}.validate.rou.xml"
    try:
        backend.run_tool("randomTrips.py", [
            "-n", net, "-o", str(d / name), "-r", str(scratch), "-b", "0", "-e", str(end),
            "-p", str(period), "--seed", str(seed), "--prefix", prefix,
            "--fringe-factor", str(fringe_factor), "--min-distance", str(min_distance), "--validate",
        ], cwd=str(d))
    finally:
        for f in d.glob(f".{prefix}.validate*"):
            f.unlink()
    count = Path(d / name).read_text().count("<trip ")
    if name not in proj["route_files"]:
        proj["route_files"].append(name)
    return {"file": str(d / name), "trips": count}


def route_with_duarouter(proj: dict, project_path: str, trips_file: str) -> dict:
    """Pre-compute routes for a trips file with duarouter (shortest travel time)."""
    d = project_dir(project_path)
    src = d / trips_file
    if not src.is_file():
        raise FileNotFoundError(f"Trips file not found: {src}")
    out = d / (trips_file.replace(".trips.xml", "") + ".rou.xml")
    if out.name == f"{proj['name']}.rou.xml":
        raise ValueError("Output name collides with the project's own route file")
    backend.run([backend.find_binary("duarouter"), "-n", resolve(project_path, proj["network"]["file"]),
                 "--route-files", str(src), "-o", str(out), "--ignore-errors", "--no-step-log"])
    proj["route_files"] = [out.name if r == trips_file else r for r in proj["route_files"]]
    if out.name not in proj["route_files"]:
        proj["route_files"].append(out.name)
    return {"file": str(out), "vehicles": out.read_text().count("<vehicle ")}
