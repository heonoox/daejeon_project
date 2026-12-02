# cli-anything-sumo — Test Plan & Results

## Test Inventory Plan

- `test_core.py`: ~30 unit tests (synthetic data, no SUMO binary needed)
- `test_full_e2e.py`: ~14 E2E tests (real SUMO binaries: netgenerate, netconvert, duarouter, sumo, randomTrips.py)

## Unit Test Plan (`test_core.py`)

| Module | Functions | Edge cases | Count |
|---|---|---|---|
| `project.py` | `create_project`, `save/load_project`, `get_info`, `routes_xml`, `sumocfg_xml`, `validate_id` | bad ids, wrong file version, missing file, missing network, departure ordering, None attrs dropped | 9 |
| `demand.py` | `add_vtype`, `add_flow`, `add_trip`, `remove`, `list_demand` | duplicate ids, number vs per_hour exclusivity, end<=begin, unknown vType, vType in use, unknown id, bad vClass, sigma range | 11 |
| `simulation.py` | `configure`, `set_outputs` | begin>=end, step_length range, unknown output | 4 |
| `analysis.py` | `tripinfo_stats`, `summary_stats`, `fcd_stats` | empty files, missing file | 4 |
| `session.py` | `snapshot/undo/redo`, history persistence | undo on empty, redo cleared by new mutation, history sidecar survives reopen | 4 |

## E2E Test Plan (`test_full_e2e.py`)

All tests invoke real SUMO. No skipping when SUMO is missing — tests fail.

- **netgenerate**: grid/spider/rand networks; verify the `.net.xml` parses, edge/junction counts match the requested grid size, `--tls` yields traffic lights.
- **netconvert**: a tiny hand-written OSM file → net; verify edges exist.
- **sumo run**: verify tripinfo/summary/fcd files exist, are valid XML, vehicle counts match demand.
- **randomTrips + duarouter**: trips file has `<trip>` elements, routed file has `<vehicle>` with `<route edges=...>`.
- **CLI subprocess** via `_resolve_cli("cli-anything-sumo")`: `--help`, `--json project new`, full workflow, error exit code, undo across invocations, `--dry-run`.

## Realistic Workflow Scenarios

1. **Signalized grid corridor study** — Simulates: comparing a corridor with and without traffic lights. Ops: new → net generate grid --tls → vtype-add → flow-add (600 veh/h) → sim run; repeat without TLS. Verified: both runs finish, all flow vehicles arrive, time loss is reported for both.
2. **Random urban demand** — Simulates: a background-traffic stress test. Ops: net generate → random-trips → route (duarouter) → sim run with fcd. Verified: routed vehicles == trips, fcd has vehicle records, summary inserted == loaded.
3. **OSM import** — Simulates: importing a real map extract. Ops: net import-osm → trip-add → sim run. Verified: trip arrives, route length > 0.
4. **Iterative refinement with undo** — Simulates: an agent trying a bad edge, fixing, undoing. Ops: flow-add bad edge (fails, project unchanged) → flow-add → remove → undo → run. Verified: failure leaves project unchanged, undo restores the flow, run succeeds.

## Test Results

Command: `CLI_ANYTHING_FORCE_INSTALLED=1 python3 -m pytest cli_anything/sumo/tests/ -v --tb=no`  
Environment: Eclipse SUMO 1.28.0 (pip eclipse-sumo), Python 3.13, Linux

```
cli_anything/sumo/tests/test_core.py::test_create_project_defaults PASSED
cli_anything/sumo/tests/test_core.py::test_validate_id_rejects[] PASSED
cli_anything/sumo/tests/test_core.py::test_validate_id_rejects[a b] PASSED
cli_anything/sumo/tests/test_core.py::test_validate_id_rejects[x/y] PASSED
cli_anything/sumo/tests/test_core.py::test_validate_id_rejects[\xe9] PASSED
cli_anything/sumo/tests/test_core.py::test_save_load_roundtrip PASSED
cli_anything/sumo/tests/test_core.py::test_load_rejects_foreign_json PASSED
cli_anything/sumo/tests/test_core.py::test_load_missing PASSED
cli_anything/sumo/tests/test_core.py::test_routes_xml_sorted_and_attrs PASSED
cli_anything/sumo/tests/test_core.py::test_sumocfg_requires_network PASSED
cli_anything/sumo/tests/test_core.py::test_sumocfg_contents PASSED
cli_anything/sumo/tests/test_core.py::test_get_info PASSED
cli_anything/sumo/tests/test_core.py::test_add_vtype_and_duplicate PASSED
cli_anything/sumo/tests/test_core.py::test_vtype_bad_vclass_and_sigma PASSED
cli_anything/sumo/tests/test_core.py::test_flow_number_xor_per_hour PASSED
cli_anything/sumo/tests/test_core.py::test_flow_time_window PASSED
cli_anything/sumo/tests/test_core.py::test_flow_unknown_vtype PASSED
cli_anything/sumo/tests/test_core.py::test_flow_ok PASSED
cli_anything/sumo/tests/test_core.py::test_trip_negative_depart PASSED
cli_anything/sumo/tests/test_core.py::test_remove_vtype_in_use PASSED
cli_anything/sumo/tests/test_core.py::test_remove_route_file_and_unknown PASSED
cli_anything/sumo/tests/test_core.py::test_ids_unique_across_kinds PASSED
cli_anything/sumo/tests/test_core.py::test_list_demand PASSED
cli_anything/sumo/tests/test_core.py::test_configure_ok PASSED
cli_anything/sumo/tests/test_core.py::test_configure_bad_window PASSED
cli_anything/sumo/tests/test_core.py::test_configure_bad_step PASSED
cli_anything/sumo/tests/test_core.py::test_outputs PASSED
cli_anything/sumo/tests/test_core.py::test_tripinfo_stats PASSED
cli_anything/sumo/tests/test_core.py::test_tripinfo_empty_and_missing PASSED
cli_anything/sumo/tests/test_core.py::test_summary_stats PASSED
cli_anything/sumo/tests/test_core.py::test_fcd_stats PASSED
cli_anything/sumo/tests/test_core.py::test_undo_redo PASSED
cli_anything/sumo/tests/test_core.py::test_undo_empty PASSED
cli_anything/sumo/tests/test_core.py::test_new_mutation_clears_redo PASSED
cli_anything/sumo/tests/test_core.py::test_history_persists PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_backend_finds_sumo PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_netgenerate_grid_counts PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_netgenerate_tls PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_netgenerate_other_kinds[spider] PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_netgenerate_other_kinds[rand] PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_netconvert_osm PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_set_network_rejects_garbage PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_workflow_signalized_vs_unsignalized PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_workflow_random_demand_routed_fcd PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_workflow_osm_trip PASSED
cli_anything/sumo/tests/test_full_e2e.py::test_sumo_error_is_loud PASSED
cli_anything/sumo/tests/test_full_e2e.py::TestCLISubprocess::test_help PASSED
cli_anything/sumo/tests/test_full_e2e.py::TestCLISubprocess::test_project_new_json PASSED
cli_anything/sumo/tests/test_full_e2e.py::TestCLISubprocess::test_full_workflow_and_undo PASSED
cli_anything/sumo/tests/test_full_e2e.py::TestCLISubprocess::test_dry_run_does_not_save PASSED
============================== 50 passed in 3.42s ==============================
```

## Summary

- 50 tests (35 unit, 15 E2E incl. 4 CLI subprocess), 100% pass, ~3.5 s
- E2E tests ran the real netgenerate, netconvert, duarouter, randomTrips.py and sumo

## Coverage Notes

- REPL tested manually (piped stdin), not in pytest
- No preview bundles, TraCI, detectors or emissions (not implemented)
- OSM import tested on a tiny synthetic map, not a real city extract
