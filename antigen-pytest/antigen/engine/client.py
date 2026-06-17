"""HTTP client for the Antigen engine protocol (architecture §4).

POSTs one request envelope per call to the engine's loopback port and reads the response envelope
back. Uses ``http.client`` directly — **not** ``requests`` — because the adapter monkeypatches
``requests.Session.request`` for capture/replay, and the engine RPC must bypass that shim.

A single engine process and one session are shared for the whole pytest run (spawned in the
plugin's ``pytest_configure``). Session lifecycle (start/end) is owned by the plugin; this client
is a thin stateless RPC shim issuing ``test/baseline`` / ``test/verdicts`` in between.
"""

import http.client
import json
from typing import Any, Dict, List

from .protocol import PROTOCOL_VERSION


class EngineError(RuntimeError):
    """Raised when the engine returns an ``{"error": {...}}`` envelope."""


class EngineClient:
    def __init__(self, port: int, host: str = "127.0.0.1") -> None:
        self._port = port
        self._host = host

    def _rpc(self, method: str, params: Dict[str, Any]) -> Any:
        payload = json.dumps({"method": method, "params": params}).encode("utf-8")
        conn = http.client.HTTPConnection(self._host, self._port, timeout=60)
        try:
            conn.request(
                "POST",
                "/",
                body=payload,
                headers={"Content-Type": "application/json", "Content-Length": str(len(payload))},
            )
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8")
        finally:
            conn.close()

        try:
            envelope = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise EngineError(f"unparseable engine response on {method}: {raw!r}") from exc

        if envelope.get("error"):
            raise EngineError(f"engine error on {method}: {envelope['error'].get('message')}")
        return envelope.get("result")

    def session_start(self, config_dir: str, adapter_name: str, adapter_version: str) -> str:
        result = self._rpc(
            "session/start",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "configDir": config_dir,
                "adapter": {"name": adapter_name, "version": adapter_version},
            },
        )
        return result["sessionId"]

    def baseline(self, session_id: str, test_id: str, captures: List[Dict[str, Any]]) -> Dict[str, Any]:
        return self._rpc(
            "test/baseline",
            {"sessionId": session_id, "testId": test_id, "captures": captures},
        )

    def verdicts(self, session_id: str, test_id: str, verdicts: List[Dict[str, Any]]) -> Dict[str, Any]:
        return self._rpc(
            "test/verdicts",
            {"sessionId": session_id, "testId": test_id, "verdicts": verdicts},
        )

    def session_end(self, session_id: str) -> Dict[str, Any]:
        return self._rpc("session/end", {"sessionId": session_id})
