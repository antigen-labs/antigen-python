# Antigen — Python adapter

A thin **Python/pytest adapter** for the [Antigen](https://github.com/antigen-labs/antigen)
fault-simulation engine. Antigen mutates HTTP responses to violate declared business
**invariants** and reports whether your tests catch the faults (**caught**) or miss them
(**escaped**) — a measure of how much your suite actually verifies.

This package is **glue, not an engine.** All mutation generation and caught/escaped scoring happen
in the language-neutral Antigen engine (a Java process); the adapter only:

1. **spawns / discovers** the engine,
2. **captures** each test's baseline HTTP exchanges,
3. **replays** the test once per planned fault, serving the engine's mutated response, and
4. **reports verdicts** back to the engine, which writes the report.

> Status: **Phase 5 proof-of-concept.** pytest + the `requests` library are supported. The engine
> is reached over its versioned protocol (HTTP transport).

## How it works

```
pytest run (--antigen)
  └─ pytest_configure ─ spawns the engine (fat jar, http mode), opens ONE session
       │
       ├─ per test:  baseline run ──capture──▶  test/baseline ──▶ engine returns a fault PLAN
       │             replay run × N  ◀──mutated body── inject ──┐ (control + one per fault)
       │             collect pass/fail ──────────────▶ test/verdicts
       │
  └─ pytest_unconfigure ─ session/end ▶ engine writes the report, process is killed
```

Each test's *real* pass/fail (the baseline run) is what pytest reports; the replays are internal
and never affect your suite's result. The adapter ships no fault strategies and no report math —
see the engine repo for the protocol and invariant DSL.

> Single-process model: pytest runs the suite in one process, so the engine + session live on the
> pytest config object (no on-disk handoff). Running under `pytest-xdist` (`-n`) is **not**
> supported — each worker would spawn its own engine and overwrite the report.

## Requirements

- **Python** 3.8+
- **Java** 17+ (runs the engine)
- The **Antigen engine fat jar** (`antigen-engine-<version>-all.jar`)
- For the bundled demo suite: **WireMock** (Docker) on port `8089`

## Install

```bash
pip install -e antigen-pytest
```

This registers the pytest plugin (entry point `antigen`).

## Running the tests

### 1. Build the engine fat jar

From a checkout of the [engine repo](https://github.com/antigen-labs/antigen) next to this one:

```bash
cd ../antigen
./gradlew :antigen-engine:shadowJar
# -> antigen-engine/build/libs/antigen-engine-<version>-all.jar
```

The adapter looks for the jar at
`../antigen/antigen-engine/build/libs/antigen-engine-1.0.0-SNAPSHOT-all.jar` by default. Override
with `ANTIGEN_ENGINE_JAR` (and `ANTIGEN_JAVA` if `java` isn't on your `PATH`).

### 2. Start WireMock (demo backend)

The demo suite talks to a local WireMock on `:8089` using the stubs in `resources/mappings`:

```bash
docker run -d --name wiremock -p 8089:8089 \
  -v "$PWD/resources/mappings:/home/wiremock/mappings" \
  wiremock/wiremock:latest --port 8089
```

### 3. Run

```bash
# With fault simulation (the Antigen path): spawns the engine, runs faults, writes the report
pytest --antigen

# Plain test run, no fault simulation (engine never spawned)
pytest
```

Activation is controlled by the `--antigen` flag or the `ANTIGEN_ACTIVE=true` environment variable
(`ANTIGEN_ACTIVE=true pytest`); without either the suite runs normally and the engine is never
started. `--metatest` is kept as a deprecated alias.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `ANTIGEN_ACTIVE` | _(unset)_ | `true` activates fault simulation |
| `ANTIGEN_ENGINE_JAR` | sibling-repo path | path to the engine fat jar |
| `ANTIGEN_JAVA` | `java` | Java executable used to run the engine |
| `ANTIGEN_CONFIG_DIR` | `<rootdir>/antigen` | dir scanned for `simulation/invariants/*.yml` |

## The report

After an active run the engine writes:

```
build/antigen/fault_simulation_report.json
```

Each endpoint lists its invariants with `caught_by_any_test`, the tests that exercised it
(`tested_by`), and — for caught faults — the failing assertion (`caught_by[].error`). A healthy
suite catches most faults; a small number of **escapes** is expected (e.g. presence-only
assertions like `assert x is not None` can't catch an empty-string mutation).

A representative run of the demo suite: **15 faults, 12 caught, 3 escaped, 0 flaky** — the three
escapes are the `is_not_empty` invariants on `username`, `email`, and the payment `id`, which an
`is not None` assertion cannot catch.

## Invariants

Invariants are committed YAML under `antigen/simulation/invariants/*.yml`, matched to responses by
endpoint + method. Example:

```yaml
name: Mock API - Payments (Python adapter)
invariants:
  /api/v1/payments:
    POST:
      invariants:
        - name: payment_valid_status
          field: status
          in: [pending, succeeded, failed]   # caught if a test asserts status
        - name: payment_positive_amount
          field: amount
          greater_than: 0
```

See the [engine repo](https://github.com/antigen-labs/antigen) for the full invariant DSL.

## Project layout

```
antigen-pytest/antigen/engine/        protocol types, HTTP client, engine process spawner
antigen-pytest/antigen/core/runner/   capture/replay context + engine-backed FaultSimulator
antigen-pytest/antigen/core/interceptors/  requests shim (capture during baseline, serve on replay)
antigen-pytest/antigen/pytest_plugin.py     pytest hooks: spawn engine, own session, wrap tests
antigen/simulation/invariants/*.yml      engine config (invariants)
tests/                                   demo pytest suite (+ conftest fixtures)
resources/mappings/                      WireMock stubs for the demo backend
```
