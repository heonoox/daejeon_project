---
name: "cli-anything-sumo"
description: "Build road networks, define traffic demand, run Eclipse SUMO traffic simulations headless and read trip/summary statistics via the cli-anything-sumo CLI. Use for SUMO scenarios: netgenerate/netconvert networks, flows, trips, randomTrips, duarouter, sumo runs, tripinfo analysis."
---

# cli-anything-sumo

A stateful CLI for Eclipse SUMO. It calls the real SUMO binaries (`sumo`, `netgenerate`, `netconvert`, `duarouter`, `randomTrips.py`) and returns JSON for agents.

## Prerequisites

```bash
pip install eclipse-sumo                         # SUMO binaries + tools
pip install -e cli-anything-sumo/agent-harness   # this CLI (add --use-pep517 on Debian system Python)
cli-anything-sumo doctor                         # must print "SUMO OK"
```

## Model

- A **project** is one JSON file. Its folder holds `net.net.xml`, `<name>.rou.xml`, `<name>.sumocfg` and `output/`.
- Pass `--project <file>` on every one-shot command. Mutations auto-save; `--dry-run` skips the save.
- Always put `--json` first for machine output. Errors return `{"error", "type"}` and exit code 1. A failed command leaves the project unchanged.
- Undo history persists in `<project>.history.json`.

## Commands

| Group | Command | Purpose |
|---|---|---|
| project | `new NAME -o FILE [--force]` | create project |
| project | `info`, `save [-o FILE]`, `open FILE`, `build` | inspect / persist / write native SUMO files |
| net | `generate --type grid\|spider\|rand --number N --length M --lanes L --speed MS [--tls]` | netgenerate |
| net | `import-osm FILE.osm [--no-tls]` | netconvert from OpenStreetMap |
| net | `set FILE.net.xml [--link]` | use existing network |
| net | `info`, `edges [--limit N] [--contains TXT]` | counts, bounds, edge ids |
| demand | `vtype-add ID [--vclass passenger] [--accel] [--decel] [--sigma 0..1] [--length] [--max-speed]` | vehicle type |
| demand | `flow-add ID --from EDGE --to EDGE [--begin] [--end] (--number N \| --per-hour R) [--type VT]` | flow |
| demand | `trip-add ID --from EDGE --to EDGE [--depart S] [--type VT]` | single vehicle |
| demand | `random-trips [--end] [--period] [--seed] [--prefix rt] [--min-distance]` | randomTrips.py → `<prefix>.trips.xml` |
| demand | `route TRIPS_FILE` | duarouter → replaces trips file with routed `.rou.xml` |
| demand | `list`, `remove ID` | inspect / delete vType, flow, trip or route file |
| sim | `config [--begin] [--end] [--step-length] [--seed]` | time window |
| sim | `outputs [--tripinfo/--no-tripinfo] [--summary/--no-summary] [--fcd/--no-fcd]` | output files |
| sim | `run [--timeout S]` | run sumo; returns tripinfo + summary stats |
| analyze | `tripinfo FILE`, `summary FILE`, `fcd FILE` | stats from any SUMO output |
| session | `status`, `undo`, `redo`, `history` | state |

## Example workflow

```bash
P="--json --project study/study.json"
cli-anything-sumo project new study -o study/study.json
cli-anything-sumo $P net generate --type grid --number 4 --length 200 --tls
cli-anything-sumo $P net edges --limit 20            # pick real edge ids
cli-anything-sumo $P demand vtype-add car --sigma 0.3
cli-anything-sumo $P demand flow-add f1 --from A0A1 --to D3D2 --end 900 --per-hour 600 --type car
cli-anything-sumo $P sim config --end 1200
cli-anything-sumo $P sim run
```

`sim run` returns `tripinfo` (vehicles, mean_duration_s, mean_waiting_time_s, mean_time_loss_s, mean_speed_kmh), `summary` (loaded, inserted, arrived, running_at_end, teleports, peak_running), and output paths.

## Agent tips

- Run `net edges` before adding flows. Unknown edge ids are rejected, and the error lists example ids.
- A flow spreads `--number` vehicles over begin..end. Make `sim config --end` cover the flow window plus travel time, or fewer vehicles arrive.
- Check `summary.running_at_end` and `teleports`. Non-zero values mean the run ended early or there was gridlock.
- Use `--dry-run` to try a command without saving.
- Visual inspection is a human step: open `<name>.sumocfg` in `sumo-gui`. Preview bundles are not implemented.
