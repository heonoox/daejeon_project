"""cli-anything-sumo: stateful CLI for Eclipse SUMO traffic simulation.

One-shot:  cli-anything-sumo --project s.json demand flow-add f1 --from A --to B --per-hour 600
REPL:      cli-anything-sumo            (no subcommand)
Agents:    add --json to any command for machine-readable output.
"""

import json
import shlex
import sys

import click

from cli_anything.sumo import __version__
from cli_anything.sumo.core import analysis, demand, network, simulation
from cli_anything.sumo.core import project as proj_mod
from cli_anything.sumo.core.session import Session
from cli_anything.sumo.utils import sumo_backend as backend

_session = Session()
_repl_mode = False
_json_mode = False


def get_session() -> Session:
    return _session


def output(data, message: str | None = None) -> None:
    if _json_mode:
        click.echo(json.dumps(data, indent=2, default=str))
        return
    if message:
        click.echo(message)
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, (dict, list)):
                v = json.dumps(v, default=str)
            click.echo(f"  {k}: {v}")
    elif isinstance(data, list):
        for item in data:
            click.echo(f"  {json.dumps(item, default=str) if isinstance(item, (dict, list)) else item}")


def handle_error(e: Exception) -> None:
    if _json_mode:
        click.echo(json.dumps({"error": str(e), "type": type(e).__name__}))
    else:
        click.echo(f"Error: {e}", err=True)
    if not _repl_mode:
        sys.exit(1)
    raise click.Abort()


def _mutate(label, fn):
    """Snapshot for undo, then apply fn(project). Errors leave the project unchanged."""
    sess = get_session()
    sess.require()
    was_modified, redo = sess._modified, list(sess._redo)
    sess.snapshot(label)
    try:
        return fn(sess.project)
    except Exception:
        # roll back so a failed command changes nothing
        sess.project, _ = sess._undo.pop(), sess._labels.pop()
        sess._modified, sess._redo = was_modified, redo
        raise


@click.group(invoke_without_command=True)
@click.option("--json", "use_json", is_flag=True, help="Output as JSON")
@click.option("--project", "project_path", type=str, default=None, help="Path to project JSON")
@click.option("--dry-run", "dry_run", is_flag=True, default=False, help="Run without saving changes")
@click.version_option(__version__, prog_name="cli-anything-sumo")
@click.pass_context
def cli(ctx, use_json, project_path, dry_run):
    """CLI harness for Eclipse SUMO: networks, demand, simulation, analysis."""
    global _json_mode
    _json_mode = use_json
    if project_path:
        try:
            if get_session().project_path != str(proj_mod.Path(project_path).resolve()):
                get_session().open(project_path)
        except Exception as e:
            handle_error(e)
    if ctx.invoked_subcommand is None:
        ctx.invoke(repl)


@cli.result_callback()
def auto_save_on_exit(result, use_json, project_path, dry_run, **kwargs):
    if _repl_mode or dry_run:
        return
    sess = get_session()
    if sess.has_project() and sess._modified and sess.project_path:
        try:
            sess.save_session()
        except Exception as e:
            click.echo(f"Warning: Auto-save failed: {e}", err=True)


# ── project ────────────────────────────────────────────────────────────────
@cli.group()
def project():
    """Create, open, save and inspect scenario projects."""


@project.command("new")
@click.argument("name")
@click.option("-o", "--output", "out", required=True, help="Project JSON path (its folder holds all files)")
@click.option("--force", is_flag=True, help="Overwrite an existing project file")
def project_new(name, out, force):
    """Create a new empty scenario project."""
    try:
        if proj_mod.Path(out).exists() and not force:
            raise FileExistsError(f"{out} exists (use --force)")
        p = proj_mod.create_project(name)
        sess = get_session()
        sess.set_project(p, out)
        path = sess.save_session(out)
        output({"project": path, **proj_mod.get_info(p)}, f"Created project '{name}'")
    except Exception as e:
        handle_error(e)


@project.command("open")
@click.argument("path")
def project_open(path):
    """Open a project (REPL)."""
    try:
        p = get_session().open(path)
        output(proj_mod.get_info(p), f"Opened {path}")
    except Exception as e:
        handle_error(e)


@project.command("save")
@click.option("-o", "--output", "out", default=None, help="Save to another path")
def project_save(out):
    """Save the project (and undo history)."""
    try:
        output({"saved": get_session().save_session(out)}, "Saved")
    except Exception as e:
        handle_error(e)


@project.command("info")
def project_info():
    """Show project summary."""
    try:
        output(proj_mod.get_info(get_session().require()))
    except Exception as e:
        handle_error(e)


@project.command("build")
def project_build():
    """Write native SUMO files (<name>.rou.xml, <name>.sumocfg) without running."""
    try:
        sess = get_session()
        output(proj_mod.build_files(sess.require(), sess.project_path), "Built SUMO files")
    except Exception as e:
        handle_error(e)


# ── net ────────────────────────────────────────────────────────────────────
@cli.group()
def net():
    """Build (netgenerate/netconvert), attach and inspect road networks."""


@net.command("generate")
@click.option("--type", "kind", type=click.Choice(["grid", "spider", "rand"]), default="grid")
@click.option("--number", type=int, default=3, help="Grid junctions per side / spider circles")
@click.option("--length", type=float, default=200.0, help="Edge length or ring spacing (m)")
@click.option("--lanes", type=int, default=1)
@click.option("--speed", type=float, default=13.89, help="Speed limit (m/s)")
@click.option("--tls", is_flag=True, help="Add traffic lights")
@click.option("--seed", type=int, default=42)
def net_generate(kind, number, length, lanes, speed, tls, seed):
    """Generate an abstract network with netgenerate."""
    try:
        sess = get_session()
        res = _mutate(f"net generate {kind}", lambda p: network.generate(
            p, sess.project_path, kind, number, length, lanes, speed, tls, seed))
        output(res, f"Generated {kind} network")
    except Exception as e:
        handle_error(e)


@net.command("import-osm")
@click.argument("osm_file")
@click.option("--no-tls", is_flag=True, help="Do not guess traffic lights")
def net_import_osm(osm_file, no_tls):
    """Convert an OpenStreetMap .osm file with netconvert."""
    try:
        sess = get_session()
        res = _mutate("net import-osm", lambda p: network.import_osm(p, sess.project_path, osm_file, not no_tls))
        output(res, "Imported OSM network")
    except Exception as e:
        handle_error(e)


@net.command("set")
@click.argument("net_file")
@click.option("--link", is_flag=True, help="Reference the file in place instead of copying")
def net_set(net_file, link):
    """Use an existing .net.xml file."""
    try:
        sess = get_session()
        res = _mutate("net set", lambda p: network.set_network(p, sess.project_path, net_file, not link))
        output(res, "Network attached")
    except Exception as e:
        handle_error(e)


def _net_path():
    sess = get_session()
    p = sess.require()
    if not p.get("network"):
        raise ValueError("Project has no network")
    return proj_mod.resolve(sess.project_path, p["network"]["file"])


@net.command("info")
def net_info():
    """Edge/junction/traffic-light counts and bounds."""
    try:
        output(network.summary(_net_path()))
    except Exception as e:
        handle_error(e)


@net.command("edges")
@click.option("--limit", type=int, default=50)
@click.option("--contains", default=None, help="Filter edge ids containing text")
def net_edges(limit, contains):
    """List edges (ids to use in flows and trips)."""
    try:
        es = network.edges(_net_path())
        if contains:
            es = [e for e in es if contains in e["id"]]
        if _json_mode:
            output({"total": len(es), "edges": es[:limit]})
        else:
            click.echo(f"{len(es)} edges")
            for e in es[:limit]:
                click.echo(f"  {e['id']:<16} {e['from']}->{e['to']}  lanes={e['lanes']} "
                           f"len={e['length']:.1f}m speed={e['speed']:.2f}m/s")
    except Exception as e:
        handle_error(e)


# ── demand ─────────────────────────────────────────────────────────────────
@cli.group("demand")
def demand_grp():
    """Vehicle types, flows, trips and random demand."""


@demand_grp.command("vtype-add")
@click.argument("vtype_id")
@click.option("--vclass", default="passenger")
@click.option("--accel", type=float, default=2.6)
@click.option("--decel", type=float, default=4.5)
@click.option("--sigma", type=float, default=0.5, help="Driver imperfection 0..1")
@click.option("--length", type=float, default=5.0)
@click.option("--max-speed", type=float, default=None)
@click.option("--color", default=None, help="e.g. 1,0,0")
def vtype_add(vtype_id, vclass, accel, decel, sigma, length, max_speed, color):
    """Add a vehicle type."""
    try:
        res = _mutate(f"vtype-add {vtype_id}", lambda p: demand.add_vtype(
            p, vtype_id, vclass, accel, decel, sigma, length, max_speed, color))
        output(res, f"Added vType {vtype_id}")
    except Exception as e:
        handle_error(e)


@demand_grp.command("flow-add")
@click.argument("flow_id")
@click.option("--from", "from_edge", required=True)
@click.option("--to", "to_edge", required=True)
@click.option("--begin", type=float, default=0)
@click.option("--end", type=float, default=3600)
@click.option("--number", type=int, default=None, help="Total vehicles")
@click.option("--per-hour", type=float, default=None, help="Vehicles per hour")
@click.option("--type", "vtype", default=None)
def flow_add(flow_id, from_edge, to_edge, begin, end, number, per_hour, vtype):
    """Add a vehicle flow between two edges (routed by sumo at runtime)."""
    try:
        sess = get_session()
        res = _mutate(f"flow-add {flow_id}", lambda p: demand.add_flow(
            p, sess.project_path, flow_id, from_edge, to_edge, begin, end, number, per_hour, vtype))
        output(res, f"Added flow {flow_id}")
    except Exception as e:
        handle_error(e)


@demand_grp.command("trip-add")
@click.argument("trip_id")
@click.option("--from", "from_edge", required=True)
@click.option("--to", "to_edge", required=True)
@click.option("--depart", type=float, default=0)
@click.option("--type", "vtype", default=None)
def trip_add(trip_id, from_edge, to_edge, depart, vtype):
    """Add a single vehicle trip."""
    try:
        sess = get_session()
        res = _mutate(f"trip-add {trip_id}", lambda p: demand.add_trip(
            p, sess.project_path, trip_id, from_edge, to_edge, depart, vtype))
        output(res, f"Added trip {trip_id}")
    except Exception as e:
        handle_error(e)


@demand_grp.command("remove")
@click.argument("item_id")
def demand_remove(item_id):
    """Remove a vType, flow, trip or attached route file."""
    try:
        output(_mutate(f"remove {item_id}", lambda p: demand.remove(p, item_id)), f"Removed {item_id}")
    except Exception as e:
        handle_error(e)


@demand_grp.command("list")
def demand_list():
    """List all demand items."""
    try:
        output(demand.list_demand(get_session().require()))
    except Exception as e:
        handle_error(e)


@demand_grp.command("random-trips")
@click.option("--end", type=float, default=3600)
@click.option("--period", type=float, default=2.0, help="Seconds between departures")
@click.option("--seed", type=int, default=42)
@click.option("--prefix", default="rt")
@click.option("--fringe-factor", type=float, default=1.0)
@click.option("--min-distance", type=float, default=0.0)
def random_trips(end, period, seed, prefix, fringe_factor, min_distance):
    """Generate random trips with SUMO's randomTrips.py."""
    try:
        sess = get_session()
        res = _mutate("random-trips", lambda p: demand.random_trips(
            p, sess.project_path, end, period, seed, prefix, fringe_factor, min_distance))
        output(res, f"Generated {res['trips']} random trips")
    except Exception as e:
        handle_error(e)


@demand_grp.command("route")
@click.argument("trips_file")
def demand_route(trips_file):
    """Pre-route an attached trips file with duarouter."""
    try:
        sess = get_session()
        res = _mutate("route", lambda p: demand.route_with_duarouter(p, sess.project_path, trips_file))
        output(res, f"Routed {res['vehicles']} vehicles")
    except Exception as e:
        handle_error(e)


# ── sim ────────────────────────────────────────────────────────────────────
@cli.group()
def sim():
    """Configure and run the simulation with the real sumo binary."""


@sim.command("config")
@click.option("--begin", type=float, default=None)
@click.option("--end", type=float, default=None)
@click.option("--step-length", type=float, default=None)
@click.option("--seed", type=int, default=None)
def sim_config(begin, end, step_length, seed):
    """Set simulation time window, step length and seed."""
    try:
        output(_mutate("sim config", lambda p: simulation.configure(p, begin, end, step_length, seed)),
               "Simulation settings")
    except Exception as e:
        handle_error(e)


@sim.command("outputs")
@click.option("--tripinfo/--no-tripinfo", default=None)
@click.option("--summary/--no-summary", default=None)
@click.option("--fcd/--no-fcd", default=None, help="Per-step vehicle positions (large)")
def sim_outputs(tripinfo, summary, fcd):
    """Choose which SUMO output files to write."""
    try:
        output(_mutate("sim outputs", lambda p: simulation.set_outputs(
            p, tripinfo=tripinfo, summary=summary, fcd=fcd)), "Outputs")
    except Exception as e:
        handle_error(e)


@sim.command("run")
@click.option("--timeout", type=int, default=None, help="Seconds before aborting sumo")
def sim_run(timeout):
    """Build SUMO files and run sumo headless; prints result statistics."""
    try:
        sess = get_session()
        res = simulation.run(sess.require(), sess.project_path, timeout)
        output(res, "Simulation finished")
    except Exception as e:
        handle_error(e)


# ── analyze ────────────────────────────────────────────────────────────────
@cli.group("analyze")
def analyze_grp():
    """Statistics from SUMO output files."""


@analyze_grp.command("tripinfo")
@click.argument("path")
def analyze_tripinfo(path):
    try:
        output(analysis.tripinfo_stats(path))
    except Exception as e:
        handle_error(e)


@analyze_grp.command("summary")
@click.argument("path")
def analyze_summary(path):
    try:
        output(analysis.summary_stats(path))
    except Exception as e:
        handle_error(e)


@analyze_grp.command("fcd")
@click.argument("path")
def analyze_fcd(path):
    try:
        output(analysis.fcd_stats(path))
    except Exception as e:
        handle_error(e)


# ── session ────────────────────────────────────────────────────────────────
@cli.group("session")
def session_grp():
    """Status, undo, redo, history."""


@session_grp.command("status")
def session_status():
    output(get_session().status())


@session_grp.command("undo")
def session_undo():
    try:
        label = get_session().undo()
        output({"undone": label, **get_session().status()}, f"Undid: {label}")
    except Exception as e:
        handle_error(e)


@session_grp.command("redo")
def session_redo():
    try:
        get_session().redo()
        output(get_session().status(), "Redone")
    except Exception as e:
        handle_error(e)


@session_grp.command("history")
def session_history():
    output({"history": get_session().history()})


@cli.command("doctor")
def doctor():
    """Check that SUMO is installed and reachable."""
    try:
        output({"sumo_home": backend.sumo_home(), "version": backend.version(),
                "sumo": backend.find_binary("sumo"), "netconvert": backend.find_binary("netconvert"),
                "netgenerate": backend.find_binary("netgenerate"), "duarouter": backend.find_binary("duarouter"),
                "randomTrips": backend.find_tool("randomTrips.py")}, "SUMO OK")
    except Exception as e:
        handle_error(e)


# ── repl ───────────────────────────────────────────────────────────────────
@cli.command()
def repl():
    """Interactive mode (default when no command is given)."""
    global _repl_mode
    from cli_anything.sumo.utils.repl_skin import ReplSkin

    _repl_mode = True
    skin = ReplSkin("sumo", version=__version__)
    skin.print_banner()
    pt = skin.create_prompt_session()
    commands = {
        "project new|open|save|info|build": "Scenario project",
        "net generate|import-osm|set|info|edges": "Road network",
        "demand vtype-add|flow-add|trip-add|remove|list|random-trips|route": "Traffic demand",
        "sim config|outputs|run": "Run SUMO",
        "analyze tripinfo|summary|fcd": "Output statistics",
        "session status|undo|redo|history": "State",
        "doctor": "Check SUMO install",
        "help / quit": "",
    }
    while True:
        sess = get_session()
        try:
            line = skin.get_input(pt, project_name=sess.project["name"] if sess.project else "",
                                  modified=sess._modified)
        except (EOFError, KeyboardInterrupt):
            break
        line = (line or "").strip()
        if not line:
            continue
        if line in ("quit", "exit", "q"):
            if sess._modified:
                skin.warning("Unsaved changes (use 'project save'). Quit again to discard.")
                sess._modified = False
                continue
            break
        if line == "help":
            skin.help(commands)
            continue
        try:
            cli.main(shlex.split(line), standalone_mode=False, prog_name="sumo")
        except click.exceptions.Exit:
            pass
        except (click.Abort, click.UsageError, SystemExit) as e:
            if isinstance(e, click.UsageError):
                skin.error(str(e))
        except Exception as e:
            skin.error(str(e))
    skin.print_goodbye()
    _repl_mode = False


if __name__ == "__main__":
    cli()
