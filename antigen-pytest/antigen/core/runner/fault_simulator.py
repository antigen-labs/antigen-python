"""Engine-backed fault simulator (architecture §3/§5).

The adapter is "dumb glue": it captures the baseline exchanges, asks the engine for a fault plan,
replays the test once per planned run (serving the engine's mutated body), and reports pass/fail
verdicts back. All mutation generation and caught/escaped/flaky scoring live in the engine — this
module ships neither fault strategies nor report math.
"""

import re
from typing import Any, Dict, List

from ...engine.client import EngineClient
from .context import TestContext

# Strip ANSI colour codes that pytest/assert-rewrite may embed in failure messages.
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class FaultSimulator:
    def __init__(self, client: EngineClient, session_id: str) -> None:
        self._client = client
        self._session_id = session_id

    def simulate(self, item, context: TestContext) -> None:
        """Drive the engine plan for one already-captured test. ``item`` is the pytest item."""
        test_id = item.name

        plan = self._client.baseline(
            self._session_id, test_id, [c.to_dict() for c in context.captures]
        )

        runs: List[Dict[str, Any]] = []
        if plan.get("control"):
            runs.append(plan["control"])
        runs.extend(plan.get("runs") or [])
        if not runs:
            return  # engine planned nothing (no matching invariants)

        verdicts: List[Dict[str, Any]] = []
        for run in runs:
            context.begin_replay(run["targetIndex"], run["responseBody"])
            passed = True
            error = None
            try:
                item.runtest()
            except Exception as exc:  # assertion failure (or any error) => fault caught
                passed = False
                error = _ANSI.sub("", str(exc))
            finally:
                context.end_replay()

            verdict = {"runId": run["runId"], "passed": passed}
            if error is not None:
                verdict["error"] = error
            verdicts.append(verdict)

        self._client.verdicts(self._session_id, test_id, verdicts)
