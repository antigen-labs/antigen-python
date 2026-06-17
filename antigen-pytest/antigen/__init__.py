"""Antigen — Python (pytest) adapter for the language-neutral fault-simulation engine.

This package is thin glue: it captures each test's baseline HTTP exchanges, asks the Antigen engine
(a spawned Java process, reached over the versioned protocol) for a fault plan, replays the test
once per planned fault serving the engine's mutated response, and reports pass/fail verdicts back.
All mutation generation and caught/escaped/flaky scoring live in the engine.

Activation is via pytest's ``--antigen`` flag or the ``ANTIGEN_ACTIVE=true`` env var; see
``antigen.pytest_plugin``.
"""

__version__ = "1.0.0"

from .engine.client import EngineClient
from .core.runner.fault_simulator import FaultSimulator

__all__ = ["EngineClient", "FaultSimulator", "__version__"]
