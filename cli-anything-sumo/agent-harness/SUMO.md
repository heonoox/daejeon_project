# SUMO harness — analysis & SOP

## Backend (Phase 1)

- **Engine**: Eclipse SUMO (C++), `src/microsim` (simulation), `src/netbuild`/`src/netimport`
  (network building), `src/router` (routing). Python tooling lives in `tools/` (`sumolib`,
  `traci`, `randomTrips.py`). The GUI apps (`sumo-gui`, `netedit`) are front-ends to the same engines.
- **Existing CLIs used as building blocks**:
  - `netgenerate`: abstract grid/spider/random networks
  - `netconvert`: import OSM and other formats into `.net.xml`
  - `duarouter`: shortest-path routing of trips into routes
  - `sumo`: headless simulation driven by a `.sumocfg`
  - `$SUMO_HOME/tools/randomTrips.py`: random demand
- **Data model**: XML files. These are `.net.xml` (network), `.rou.xml` / `.trips.xml` (vTypes, vehicles, flows, trips), `.sumocfg` (run configuration), and output XML (`tripinfo`, `summary`, `fcd`).
- **GUI → CLI mapping**:

  | GUI action | CLI command |
  |---|---|
  | netedit: create network | `net generate` / `net import-osm` |
  | netedit demand mode: vType, flow, trip | `demand vtype-add` / `flow-add` / `trip-add` |
  | sumo-gui: set end time, delay, seed | `sim config` |
  | sumo-gui: run | `sim run` |
  | netedit undo/redo | `session undo` / `redo` |

## Architecture (Phase 2)

- The project JSON holds the state: network reference, vTypes, flows, trips, extra route files, sim settings, and output toggles.
- `project build` and `sim run` render the native `<name>.rou.xml` and `<name>.sumocfg`. The real `sumo` then runs them.
- Outputs go to `<project dir>/output/<name>.{tripinfo,summary,fcd}.xml` and are parsed by `core/analysis.py`.
- Undo snapshots are stored in a sidecar `<project>.history.json` (max 50).
- Files written to disk by a failed command, such as a half-written network, are not rolled back. Only the project JSON is.

## Not covered (yet)

- TraCI live control
- Detectors, additional files (bus stops, TLS programs)
- Emissions outputs
- OD-matrix demand (`od2trips`)
- Preview bundles
- `sumo-gui` screenshots
