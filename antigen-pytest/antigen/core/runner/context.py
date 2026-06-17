"""Per-test capture/replay context for the engine-backed adapter.

During the **baseline** run the HTTP shim records each request/response exchange into
``captures``. During a **replay** run (one per planned fault, plus the control) the shim serves
the engine's decided body for the target sequence position and the cached baseline body for every
other — request matching is by sequence index (architecture §4), not by URL.

State is thread-local; pytest executes a test's call phase on a single thread, and the simulator
re-runs the test on that same thread.
"""

import threading
from dataclasses import dataclass, field
from typing import List, Optional

from ...engine.protocol import Capture


@dataclass
class PendingRequest:
    method: str
    url: str
    headers: dict
    body: Optional[str] = None


@dataclass
class ReplayCursor:
    """Replay cursor for one planned re-run.

    ``target_index`` is the sequence position whose body the engine mutated; every other position
    is served its cached baseline body. ``counter`` advances as the test re-issues requests in order.
    """

    target_index: int
    target_body: str
    counter: int = 0


@dataclass
class TestContext:
    test_name: str
    captures: List[Capture] = field(default_factory=list)
    pending_request: Optional[PendingRequest] = None
    replay: Optional[ReplayCursor] = None

    def has_http_traffic(self) -> bool:
        return len(self.captures) > 0

    def begin_replay(self, target_index: int, target_body: str) -> None:
        self.replay = ReplayCursor(target_index=target_index, target_body=target_body)

    def end_replay(self) -> None:
        self.replay = None


class TestContextManager:
    _storage = threading.local()

    @classmethod
    def set_context(cls, context: TestContext) -> None:
        cls._storage.context = context

    @classmethod
    def get_context(cls) -> Optional[TestContext]:
        return getattr(cls._storage, "context", None)

    @classmethod
    def clear_context(cls) -> None:
        if hasattr(cls._storage, "context"):
            del cls._storage.context
