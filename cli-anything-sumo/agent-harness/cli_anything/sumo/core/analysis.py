"""Parse SUMO output files (tripinfo, summary, fcd) into statistics."""

import xml.etree.ElementTree as ET
from pathlib import Path


def _require(path: str) -> None:
    if not Path(path).is_file():
        raise FileNotFoundError(f"Output file not found: {path}")


def tripinfo_stats(path: str) -> dict:
    """Aggregate a tripinfo-output file (one <tripinfo> per finished vehicle)."""
    _require(path)
    keys = ("duration", "routeLength", "waitingTime", "timeLoss")
    sums = dict.fromkeys(keys, 0.0)
    n = 0
    max_duration = 0.0
    for _, el in ET.iterparse(path, events=("end",)):
        if el.tag == "tripinfo":
            n += 1
            for k in keys:
                sums[k] += float(el.get(k, 0))
            max_duration = max(max_duration, float(el.get("duration", 0)))
            el.clear()
    if n == 0:
        return {"vehicles": 0}
    return {
        "vehicles": n,
        "mean_duration_s": round(sums["duration"] / n, 2),
        "max_duration_s": round(max_duration, 2),
        "mean_route_length_m": round(sums["routeLength"] / n, 2),
        "mean_waiting_time_s": round(sums["waitingTime"] / n, 2),
        "mean_time_loss_s": round(sums["timeLoss"] / n, 2),
        "mean_speed_kmh": round(sums["routeLength"] / sums["duration"] * 3.6, 2) if sums["duration"] else 0,
    }


def summary_stats(path: str) -> dict:
    """Last step of a summary-output file plus the peak number of running vehicles."""
    _require(path)
    last = None
    peak = 0
    steps = 0
    for _, el in ET.iterparse(path, events=("end",)):
        if el.tag == "step":
            steps += 1
            peak = max(peak, int(el.get("running", 0)))
            last = dict(el.attrib)
            el.clear()
    if last is None:
        return {"steps": 0}
    return {
        "steps": steps,
        "end_time": float(last["time"]),
        "loaded": int(last["loaded"]),
        "inserted": int(last["inserted"]),
        "arrived": int(last["arrived"]),
        "running_at_end": int(last["running"]),
        "waiting_to_insert": int(last["waiting"]),
        "teleports": int(last.get("teleports", 0)),
        "peak_running": peak,
        "mean_travel_time_s": float(last["meanTravelTime"]),
    }


def fcd_stats(path: str) -> dict:
    """Vehicle count and speed range from an fcd-output file."""
    _require(path)
    ids = set()
    timesteps = 0
    speeds = []
    for _, el in ET.iterparse(path, events=("end",)):
        if el.tag == "vehicle":
            ids.add(el.get("id"))
            speeds.append(float(el.get("speed", 0)))
        elif el.tag == "timestep":
            timesteps += 1
            el.clear()
    return {"timesteps": timesteps, "vehicles": len(ids), "records": len(speeds),
            "mean_speed_ms": round(sum(speeds) / len(speeds), 3) if speeds else 0,
            "max_speed_ms": round(max(speeds), 3) if speeds else 0}
