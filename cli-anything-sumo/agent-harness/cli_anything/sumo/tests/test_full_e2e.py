"""E2E tests: invoke the real SUMO binaries. No skipping — SUMO is a hard dependency."""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

from cli_anything.sumo.core import demand, network, simulation
from cli_anything.sumo.core import project as P
from cli_anything.sumo.utils import sumo_backend as backend

OSM = """<?xml version="1.0" encoding="UTF-8"?>
<osm version="0.6">
 <node id="1" lat="36.3500" lon="127.3800"/>
 <node id="2" lat="36.3500" lon="127.3850"/>
 <node id="3" lat="36.3500" lon="127.3900"/>
 <node id="4" lat="36.3540" lon="127.3850"/>
 <way id="10"><nd ref="1"/><nd ref="2"/><nd ref="3"/><tag k="highway" v="primary"/></way>
 <way id="11"><nd ref="2"/><nd ref="4"/><tag k="highway" v="residential"/></way>
</osm>
"""


def _resolve_cli(name):
    """Resolve installed CLI command; falls back to python -m for dev.

    Set env CLI_ANYTHING_FORCE_INSTALLED=1 to require the installed command.
    """
    import shutil

    force = os.environ.get("CLI_ANYTHING_FORCE_INSTALLED", "").strip() == "1"
    path = shutil.which(name)
    if path:
        print(f"[_resolve_cli] Using installed command: {path}")
        return [path]
    if force:
        raise RuntimeError(f"{name} not found in PATH. Install with: pip install -e .")
    module = name.replace("cli-anything-", "cli_anything.") + "." + name.split("-")[-1] + "_cli"
    print(f"[_resolve_cli] Falling back to: {sys.executable} -m {module}")
    return [sys.executable, "-m", module]


def _new(tmp_path, name="e2e"):
    path = str(tmp_path / f"{name}.json")
    proj = P.create_project(name)
    P.save_project(proj, path)
    return proj, path


def _parse(path):
    assert os.path.getsize(path) > 0, path
    return ET.parse(path).getroot()


# ── backend / network ──
def test_backend_finds_sumo():
    assert "SUMO" in backend.version()


def test_netgenerate_grid_counts(tmp_path):
    proj, path = _new(tmp_path)
    res = network.generate(proj, path, "grid", number=4, length=150, lanes=2)
    root = _parse(res["network"])
    assert root.tag == "net"
    assert res["junctions"] == 16 and res["edges"] == 48 and res["lanes"] == 96
    print(f"\n  NET: {res['network']} ({os.path.getsize(res['network']):,} bytes)")


def test_netgenerate_tls(tmp_path):
    proj, path = _new(tmp_path)
    res = network.generate(proj, path, "grid", number=3, tls=True)
    assert res["traffic_lights"] == 9
    assert _parse(res["network"]).find("tlLogic") is not None


@pytest.mark.parametrize("kind", ["spider", "rand"])
def test_netgenerate_other_kinds(tmp_path, kind):
    proj, path = _new(tmp_path)
    res = network.generate(proj, path, kind, number=3)
    assert res["edges"] > 0


def test_netconvert_osm(tmp_path):
    osm = tmp_path / "map.osm"
    osm.write_text(OSM)
    proj, path = _new(tmp_path)
    res = network.import_osm(proj, path, str(osm))
    assert res["edges"] >= 4 and proj["network"]["source"]["tool"] == "netconvert"


def test_set_network_rejects_garbage(tmp_path):
    bad = tmp_path / "bad.net.xml"
    bad.write_text("<net><edge")
    proj, path = _new(tmp_path)
    with pytest.raises(ValueError):
        network.set_network(proj, path, str(bad))


# ── workflows through the real simulator ──
def test_workflow_signalized_vs_unsignalized(tmp_path):
    """Workflow 1: corridor with vs without traffic lights."""
    results = {}
    for tls in (True, False):
        d = tmp_path / ("tls" if tls else "plain")
        d.mkdir()
        proj, path = _new(d, "corridor")
        network.generate(proj, path, "grid", number=3, length=200, tls=tls)
        demand.add_vtype(proj, "car", sigma=0.3)
        demand.add_flow(proj, path, "f1", "A0A1", "C2C1", begin=0, end=600, number=60, vtype="car")
        simulation.configure(proj, end=1500)
        res = simulation.run(proj, path)
        assert res["tripinfo"]["vehicles"] == 60
        assert res["summary"]["arrived"] == 60 and res["summary"]["teleports"] == 0
        assert _parse(res["outputs"]["tripinfo"]).tag == "tripinfos"
        results[tls] = res["tripinfo"]["mean_time_loss_s"]
        print(f"\n  TRIPINFO: {res['outputs']['tripinfo']}")
    assert results[True] >= 0 and results[False] >= 0


def test_workflow_random_demand_routed_fcd(tmp_path):
    """Workflow 2: randomTrips → duarouter → sumo with fcd."""
    proj, path = _new(tmp_path)
    network.generate(proj, path, "grid", number=4)
    rt = demand.random_trips(proj, path, end=300, period=5, seed=1)
    trips_root = _parse(rt["file"])
    assert len(trips_root.findall("trip")) == rt["trips"] > 0
    routed = demand.route_with_duarouter(proj, path, "rt.trips.xml")
    vehicles = _parse(routed["file"]).findall("vehicle")
    assert len(vehicles) == rt["trips"]
    assert all(v.find("route").get("edges") for v in vehicles)
    assert proj["route_files"] == ["rt.rou.xml"]
    simulation.set_outputs(proj, fcd=True)
    simulation.configure(proj, end=900)
    res = simulation.run(proj, path)
    assert res["summary"]["inserted"] == res["summary"]["loaded"] == rt["trips"]
    fcd = _parse(res["outputs"]["fcd"])
    assert fcd.find("timestep/vehicle") is not None
    assert not list(tmp_path.glob(".rt.validate*"))


def test_workflow_osm_trip(tmp_path):
    """Workflow 3: OSM import → single trip → run."""
    osm = tmp_path / "map.osm"
    osm.write_text(OSM)
    proj, path = _new(tmp_path)
    network.import_osm(proj, path, str(osm))
    es = [e["id"] for e in network.edges(P.resolve(path, proj["network"]["file"]))]
    demand.add_trip(proj, path, "t1", es[0], es[0], depart=0)
    res = simulation.run(proj, path)
    assert res["tripinfo"]["vehicles"] == 1 and res["tripinfo"]["mean_route_length_m"] > 0


def test_sumo_error_is_loud(tmp_path):
    proj, path = _new(tmp_path)
    network.generate(proj, path, "grid", number=3)
    proj["route_files"].append("missing.rou.xml")
    with pytest.raises(RuntimeError, match="sumo failed"):
        simulation.run(proj, path)


# ── installed CLI via subprocess ──
class TestCLISubprocess:
    CLI_BASE = _resolve_cli("cli-anything-sumo")

    def _run(self, args, check=True):
        return subprocess.run(self.CLI_BASE + args, capture_output=True, text=True, check=check)

    def test_help(self):
        r = self._run(["--help"])
        assert r.returncode == 0 and "demand" in r.stdout

    def test_project_new_json(self, tmp_path):
        out = str(tmp_path / "p.json")
        data = json.loads(self._run(["--json", "project", "new", "p", "-o", out]).stdout)
        assert data["name"] == "p" and os.path.isfile(out)

    def test_full_workflow_and_undo(self, tmp_path):
        """Workflow 4: bad edge fails cleanly, undo across invocations, run."""
        p = str(tmp_path / "w.json")
        base = ["--json", "--project", p]
        self._run(["project", "new", "w", "-o", p])
        self._run(base + ["net", "generate", "--number", "3"])
        bad = self._run(base + ["demand", "flow-add", "f0", "--from", "zz", "--to", "A0A1", "--number", "5"], check=False)
        assert bad.returncode == 1 and "Unknown edge" in json.loads(bad.stdout)["error"]
        self._run(base + ["demand", "flow-add", "f1", "--from", "A0A1", "--to", "C2C1", "--end", "600", "--number", "20"])
        self._run(base + ["demand", "remove", "f1"])
        self._run(base + ["session", "undo"])
        flows = json.loads(self._run(base + ["demand", "list"]).stdout)["flows"]
        assert [f["id"] for f in flows] == ["f1"]
        self._run(base + ["sim", "config", "--end", "900"])
        res = json.loads(self._run(base + ["sim", "run"]).stdout)
        assert res["tripinfo"]["vehicles"] == 20
        assert _parse(res["outputs"]["summary"]).tag == "summary"
        print(f"\n  SUMMARY: {res['outputs']['summary']}")

    def test_dry_run_does_not_save(self, tmp_path):
        p = str(tmp_path / "d.json")
        self._run(["project", "new", "d", "-o", p])
        self._run(["--dry-run", "--project", p, "sim", "config", "--end", "100"])
        assert json.load(open(p))["simulation"]["end"] == 3600
