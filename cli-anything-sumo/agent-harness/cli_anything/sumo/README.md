# cli-anything-sumo

A stateful CLI for [Eclipse SUMO](https://github.com/eclipse-sumo/sumo) traffic simulation,
built for AI agents and scripts. It builds road networks, defines traffic demand, runs the
real `sumo` simulator headless, and summarizes the results. Every command supports `--json`.

## 1. Install SUMO (required)

The CLI calls the real SUMO binaries (`sumo`, `netgenerate`, `netconvert`, `duarouter`) and
SUMO's `randomTrips.py`. It does not work without them.

```bash
pip install eclipse-sumo          # easiest; includes binaries and tools
# or: sudo apt-get install sumo sumo-tools   (then export SUMO_HOME=/usr/share/sumo)
```

## 2. Install the CLI

```bash
cd cli-anything-sumo/agent-harness
pip install -e .                  # on Debian's system Python add: --use-pep517
cli-anything-sumo doctor          # checks every SUMO binary/tool is found
```

## 3. Usage

A project is one JSON file. Its folder holds the network, route files, `.sumocfg` and `output/`.

```bash
P="--project corridor/corridor.json"
cli-anything-sumo project new corridor -o corridor/corridor.json
cli-anything-sumo $P net generate --type grid --number 4 --length 200 --tls
cli-anything-sumo $P net edges --limit 10
cli-anything-sumo $P demand vtype-add car --sigma 0.3
cli-anything-sumo $P demand flow-add f1 --from A0A1 --to D3D2 --begin 0 --end 900 --per-hour 600 --type car
cli-anything-sumo $P demand random-trips --end 900 --period 3
cli-anything-sumo $P sim config --end 1200
cli-anything-sumo --json $P sim run
```

Command groups:

| Group | Commands |
|---|---|
| `project` | `new`, `open`, `save`, `info`, `build` (write `.rou.xml` + `.sumocfg` only) |
| `net` | `generate` (netgenerate grid/spider/rand), `import-osm` (netconvert), `set` (existing `.net.xml`), `info`, `edges` |
| `demand` | `vtype-add`, `flow-add`, `trip-add`, `remove`, `list`, `random-trips`, `route` (duarouter) |
| `sim` | `config` (begin/end/step-length/seed), `outputs` (tripinfo/summary/fcd), `run` |
| `analyze` | `tripinfo`, `summary`, `fcd` on any SUMO output file |
| `session` | `status`, `undo`, `redo`, `history` |
| `doctor` | check the SUMO installation |

- Running with no subcommand starts the interactive REPL.
- One-shot commands auto-save the project. Pass `--dry-run` to skip the save.
- Undo history is kept in `<project>.history.json`, so `session undo` works across separate commands.
- A command that fails leaves the project unchanged and exits with code 1. With `--json`, it prints `{"error": ...}`.
- Flows and trips are checked against the network's edge ids before they are added.
- A flow spreads `--number` vehicles over `--begin`..`--end`. If `sim config --end` is earlier, only part of the flow departs.

Preview bundles are not implemented. To inspect results, use `analyze` or the raw SUMO output files. To view a run visually, open the generated `.sumocfg` in `sumo-gui`.

## 4. Tests

```bash
CLI_ANYTHING_FORCE_INSTALLED=1 python3 -m pytest cli_anything/sumo/tests/ -v -s
```

The E2E tests run the real SUMO binaries. They fail, rather than skip, if SUMO is missing.
