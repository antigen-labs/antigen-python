"""Python mirror of the Antigen engine protocol (architecture §4, "Protocol v1").

These types are the wire contract the adapter speaks to the engine; they intentionally match the
engine's Jackson DTOs field-for-field (``io.antigen.core.protocol.*``). The transport here is the
HTTP one: one request envelope POSTed to the engine's loopback port, one response envelope back.

Request payloads are built as plain dicts (``json.dumps``-friendly); responses are returned as
parsed dicts and read by the simulator, so only the request-side shapes are modelled as
dataclasses. ``Capture`` is the one structure the adapter constructs by hand each baseline run.
"""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, Optional

PROTOCOL_VERSION = "1"


@dataclass
class CapturedRequest:
    method: str
    url: str
    headers: Dict[str, Any] = field(default_factory=dict)
    body: Optional[str] = None


@dataclass
class CapturedResponse:
    status: int
    body: str
    headers: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Capture:
    """One baseline request/response exchange, matched to a planned run by ``index``."""

    index: int
    request: CapturedRequest
    response: CapturedResponse

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
