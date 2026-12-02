"""Unit tests: synthetic data, no SUMO binary required."""

import json
import xml.etree.ElementTree as ET

import pytest

from cli_anything.sumo.core import analysis, demand, simulation
from cli_anything.sumo.core import project as P
from cli_anything.sumo.core.session import Session


@pytest.fixture
def proj():
    return P.create_project("t")


# ── project ──
def test_create_project_defaults(proj):
    assert proj["name"] == "t" and proj["network"] is None
    assert proj["simulation"]["end"] == 3600 and proj["outputs"]["tripinfo"]


@pytest.mark.parametrize("bad", ["", "a b", "x/y", "é"])
def test_validate_id_rejects(bad):
    with pytest.raises(ValueError):
        P.validate_id(bad)


def test_save_load_roundtrip(proj, tmp_path):
    f = tmp_path / "p.json"
    P.save_project(proj, f)
    assert P.load_project(f) == proj


def test_load_rejects_foreign_json(tmp_path):
    f = tmp_path / "x.json"
    f.write_text(json.dumps({"hello": 1}))
    with pytest.raises(ValueError):
        P.load_project(f)


def test_load_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        P.load_project(tmp_path / "none.json")


def test_routes_xml_sorted_and_attrs(proj):
    demand.add_vtype(proj, "car")
    demand.add_flow(proj, None, "late", "a", "b", begin=100, end=200, number=5)
    demand.add_trip(proj, None, "early", "a", "b", depart=10)
    root = ET.fromstring(P.routes_xml(proj))
    tags = [el.tag for el in root]
    assert tags == ["vType", "trip", "flow"]
    flow = root.find("flow")
    assert flow.get("from") == "a" and flow.get("number") == "5" and flow.get("vehsPerHour") is None
    assert root.find("vType").get("maxSpeed") is None


def test_sumocfg_requires_network(proj):
    with pytest.raises(ValueError, match="no network"):
        P.sumocfg_xml(proj, ["r.xml"], "out/t")


def test_sumocfg_contents(proj):
    proj["network"] = {"file": "net.net.xml"}
    proj["outputs"]["fcd"] = True
    root = ET.fromstring(P.sumocfg_xml(proj, ["a.rou.xml", "b.trips.xml"], "output/t"))
    assert root.find("input/route-files").get("value") == "a.rou.xml,b.trips.xml"
    assert root.find("output/fcd-output").get("value") == "output/t.fcd.xml"
    assert root.find("random_number/seed").get("value") == "42"


def test_get_info(proj):
    assert P.get_info(proj)["flows"] == 0


# ── demand ──
def test_add_vtype_and_duplicate(proj):
    demand.add_vtype(proj, "car")
    with pytest.raises(ValueError, match="exists"):
        demand.add_vtype(proj, "car")


def test_vtype_bad_vclass_and_sigma(proj):
    with pytest.raises(ValueError):
        demand.add_vtype(proj, "x", vclass="spaceship")
    with pytest.raises(ValueError):
        demand.add_vtype(proj, "y", sigma=1.5)


def test_flow_number_xor_per_hour(proj):
    with pytest.raises(ValueError, match="exactly one"):
        demand.add_flow(proj, None, "f", "a", "b")
    with pytest.raises(ValueError, match="exactly one"):
        demand.add_flow(proj, None, "f", "a", "b", number=1, per_hour=1)


def test_flow_time_window(proj):
    with pytest.raises(ValueError, match="end"):
        demand.add_flow(proj, None, "f", "a", "b", begin=10, end=10, number=1)


def test_flow_unknown_vtype(proj):
    with pytest.raises(ValueError, match="Unknown vType"):
        demand.add_flow(proj, None, "f", "a", "b", number=1, vtype="ghost")


def test_flow_ok(proj):
    f = demand.add_flow(proj, None, "f", "a", "b", per_hour=300)
    assert f["vehsPerHour"] == 300 and proj["flows"] == [f]


def test_trip_negative_depart(proj):
    with pytest.raises(ValueError):
        demand.add_trip(proj, None, "t1", "a", "b", depart=-1)


def test_remove_vtype_in_use(proj):
    demand.add_vtype(proj, "car")
    demand.add_trip(proj, None, "t1", "a", "b", vtype="car")
    with pytest.raises(ValueError, match="used by"):
        demand.remove(proj, "car")
    demand.remove(proj, "t1")
    assert demand.remove(proj, "car")["kind"] == "vtype"


def test_remove_route_file_and_unknown(proj):
    proj["route_files"].append("rt.trips.xml")
    assert demand.remove(proj, "rt.trips.xml")["kind"] == "route_file"
    with pytest.raises(ValueError):
        demand.remove(proj, "nothing")


def test_ids_unique_across_kinds(proj):
    demand.add_vtype(proj, "x")
    with pytest.raises(ValueError):
        demand.add_trip(proj, None, "x", "a", "b")


def test_list_demand(proj):
    demand.add_trip(proj, None, "t1", "a", "b")
    assert [t["id"] for t in demand.list_demand(proj)["trips"]] == ["t1"]


# ── simulation ──
def test_configure_ok(proj):
    assert simulation.configure(proj, end=900, step_length=0.5)["end"] == 900


def test_configure_bad_window(proj):
    with pytest.raises(ValueError):
        simulation.configure(proj, begin=100, end=50)


def test_configure_bad_step(proj):
    with pytest.raises(ValueError):
        simulation.configure(proj, step_length=0)


def test_outputs(proj):
    assert simulation.set_outputs(proj, fcd=True, summary=None)["fcd"] is True
    with pytest.raises(ValueError):
        simulation.set_outputs(proj, emissions=True)


# ── analysis ──
def test_tripinfo_stats(tmp_path):
    f = tmp_path / "ti.xml"
    f.write_text('<tripinfos><tripinfo id="a" duration="100" routeLength="1000" waitingTime="10" timeLoss="20"/>'
                 '<tripinfo id="b" duration="300" routeLength="2000" waitingTime="30" timeLoss="40"/></tripinfos>')
    s = analysis.tripinfo_stats(str(f))
    assert s["vehicles"] == 2 and s["mean_duration_s"] == 200 and s["max_duration_s"] == 300
    assert s["mean_speed_kmh"] == round(3000 / 400 * 3.6, 2)


def test_tripinfo_empty_and_missing(tmp_path):
    f = tmp_path / "e.xml"
    f.write_text("<tripinfos/>")
    assert analysis.tripinfo_stats(str(f)) == {"vehicles": 0}
    with pytest.raises(FileNotFoundError):
        analysis.tripinfo_stats(str(tmp_path / "nope.xml"))


def test_summary_stats(tmp_path):
    f = tmp_path / "s.xml"
    f.write_text('<summary><step time="0" loaded="5" inserted="5" running="5" waiting="0" arrived="0" meanTravelTime="-1"/>'
                 '<step time="1" loaded="5" inserted="5" running="2" waiting="0" arrived="3" teleports="1" meanTravelTime="12.5"/></summary>')
    s = analysis.summary_stats(str(f))
    assert s["peak_running"] == 5 and s["arrived"] == 3 and s["teleports"] == 1 and s["steps"] == 2


def test_fcd_stats(tmp_path):
    f = tmp_path / "f.xml"
    f.write_text('<fcd-export><timestep time="0"><vehicle id="a" speed="2"/></timestep>'
                 '<timestep time="1"><vehicle id="a" speed="4"/><vehicle id="b" speed="0"/></timestep></fcd-export>')
    s = analysis.fcd_stats(str(f))
    assert s == {"timesteps": 2, "vehicles": 2, "records": 3, "mean_speed_ms": 2.0, "max_speed_ms": 4.0}


# ── session ──
def test_undo_redo(proj):
    s = Session()
    s.set_project(proj, None)
    s.snapshot("add")
    demand.add_trip(s.project, None, "t1", "a", "b")
    assert s.undo() == "add" and s.project["trips"] == []
    s.redo()
    assert s.project["trips"][0]["id"] == "t1"


def test_undo_empty():
    s = Session()
    s.set_project(P.create_project("x"), None)
    with pytest.raises(RuntimeError):
        s.undo()


def test_new_mutation_clears_redo(proj):
    s = Session()
    s.set_project(proj, None)
    s.snapshot("a")
    s.undo()
    s.snapshot("b")
    with pytest.raises(RuntimeError):
        s.redo()


def test_history_persists(proj, tmp_path):
    path = str(tmp_path / "p.json")
    s = Session()
    s.set_project(proj, path)
    s.snapshot("one")
    demand.add_trip(s.project, None, "t1", "a", "b")
    s.save_session()
    s2 = Session()
    s2.open(path)
    assert s2.history() == ["one"]
    s2.undo()
    assert s2.project["trips"] == []
