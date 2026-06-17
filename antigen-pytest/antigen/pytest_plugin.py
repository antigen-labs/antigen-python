"""Pytest plugin for Antigen fault simulation.

Activation: ``--antigen`` (or the ``ANTIGEN_ACTIVE=true`` env var). When active the plugin spawns
the engine fat jar once, opens a single session for the whole run, wraps each test (baseline
capture → engine plan → replay per fault → report verdicts), then ends the session (the engine
writes the report) and kills the engine.

Single-process model: unlike the Jest adapter, pytest runs the suite in one process by default, so
the engine + session live on the pytest ``config`` object — no on-disk handoff is needed. Running
under ``pytest-xdist`` would split workers and is not supported (each worker would spawn its own
engine and overwrite the report); run without ``-n`` / ``--dist``.
"""

import os
import sys
from pathlib import Path

import pytest

from .engine.client import EngineClient
from .engine.process import EngineProcess
from .core.interceptors.http_interceptor import RequestsInterceptor
from .core.runner.context import TestContext, TestContextManager
from .core.runner.fault_simulator import FaultSimulator

ADAPTER_NAME = "antigen-pytest"
ADAPTER_VERSION = "0.1.0"


def pytest_addoption(parser):
    group = parser.getgroup("antigen")
    group.addoption(
        "--antigen",
        action="store_true",
        default=False,
        help="Enable Antigen fault simulation (spawns the engine and scores the suite).",
    )
    # Back-compat alias for the original POC flag.
    group.addoption(
        "--metatest", action="store_true", default=False, help="Alias for --antigen (deprecated)."
    )


def _is_active(config) -> bool:
    if os.environ.get("ANTIGEN_ACTIVE", "").lower() == "true":
        return True
    return bool(config.getoption("--antigen") or config.getoption("--metatest"))


def _config_dir(config) -> str:
    override = os.environ.get("ANTIGEN_CONFIG_DIR")
    if override:
        return str(Path(override).resolve())
    return str((Path(config.rootpath) / "antigen").resolve())


def pytest_configure(config):
    config._antigen_active = _is_active(config)
    if not config._antigen_active:
        return

    rootdir = Path(config.rootpath)
    engine = EngineProcess(rootdir)
    port = engine.start()

    client = EngineClient(port)
    session_id = client.session_start(_config_dir(config), ADAPTER_NAME, ADAPTER_VERSION)

    interceptor = RequestsInterceptor()
    interceptor.start()

    config._antigen_engine = engine
    config._antigen_client = client
    config._antigen_session_id = session_id
    config._antigen_interceptor = interceptor
    config._antigen_simulator = FaultSimulator(client, session_id)
    print(f"[Antigen] session {session_id} on port {port}", file=sys.stderr)


def pytest_unconfigure(config):
    if not getattr(config, "_antigen_active", False):
        return

    interceptor = getattr(config, "_antigen_interceptor", None)
    if interceptor:
        interceptor.stop()

    client = getattr(config, "_antigen_client", None)
    session_id = getattr(config, "_antigen_session_id", None)
    if client and session_id:
        try:
            result = client.session_end(session_id)
            summary = result.get("summary", {})
            print(
                f"\n[Antigen] ===== FAULT SIMULATION SUMMARY =====\n"
                f"[Antigen] Faults:  {summary.get('faults', 0)}\n"
                f"[Antigen] Caught:  {summary.get('caught', 0)}\n"
                f"[Antigen] Escaped: {summary.get('escaped', 0)}\n"
                f"[Antigen] Flaky:   {len(summary.get('flakyTests', []))}\n"
                f"[Antigen] Report:  build/antigen/fault_simulation_report.json\n"
                f"[Antigen] =========================================",
                file=sys.stderr,
            )
        except Exception as exc:
            print(f"[Antigen] session/end failed: {exc}", file=sys.stderr)

    engine = getattr(config, "_antigen_engine", None)
    if engine:
        engine.stop()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    """Wrap each test: the real call is the baseline (captures traffic); then drive the plan."""
    if not getattr(item.config, "_antigen_active", False):
        yield
        return

    simulator: FaultSimulator = item.config._antigen_simulator
    context = TestContext(test_name=item.name)
    TestContextManager.set_context(context)

    outcome = yield  # baseline run — real HTTP, captured by the shim

    try:
        # A failing baseline is a genuine test failure; let it stand and skip simulation.
        if outcome.excinfo is not None or not context.has_http_traffic():
            return
        simulator.simulate(item, context)
    except Exception as exc:
        print(f"[Antigen] error during fault simulation for {item.name}: {exc}", file=sys.stderr)
    finally:
        TestContextManager.clear_context()
