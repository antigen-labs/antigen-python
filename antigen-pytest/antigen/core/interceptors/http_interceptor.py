"""HTTP client interception for the engine-backed adapter.

Patches ``requests.Session.request``. During the baseline run it lets the real call happen and
records the exchange; during a replay run it serves a synthetic ``requests.Response`` (the engine's
mutated body for the target sequence position, the cached baseline body otherwise) **without
touching the network**. The engine's own RPC uses ``http.client`` directly, so it is never caught
by this patch.
"""

import json
from typing import Any, Dict, Optional

from requests.sessions import Session
from requests.structures import CaseInsensitiveDict
import requests

from ..runner.context import PendingRequest, TestContextManager
from ...engine.protocol import Capture, CapturedRequest, CapturedResponse


def _extract_request_body(kwargs: Dict[str, Any]) -> Optional[str]:
    json_data = kwargs.get("json")
    if json_data is not None:
        return json.dumps(json_data)
    data = kwargs.get("data")
    if data is None:
        return None
    if isinstance(data, (str, bytes)):
        return data.decode("utf-8") if isinstance(data, bytes) else data
    if isinstance(data, dict):
        return "&".join(f"{k}={v}" for k, v in data.items())
    return str(data)


def _build_response(status: int, headers: Dict[str, Any], body: str, url: str) -> requests.Response:
    """Construct a real ``requests.Response`` (so ``.json()`` / ``.text`` work) for a replay run."""
    resp = requests.Response()
    resp.status_code = status
    resp._content = body.encode("utf-8")
    resp.headers = CaseInsensitiveDict(headers or {})
    resp.url = url
    resp.encoding = "utf-8"
    return resp


class RequestsInterceptor:
    """Monkeypatch shim for the ``requests`` library."""

    def __init__(self) -> None:
        self._original_request = None
        self._patched = False

    def start(self) -> None:
        if self._patched:
            return
        self._original_request = Session.request
        original = self._original_request

        def patched_request(session_self, method, url, **kwargs):
            context = TestContextManager.get_context()
            if context is None:
                return original(session_self, method, url, **kwargs)

            # --- Replay run: serve the engine-decided body for this sequence position. ---
            if context.replay is not None:
                cursor = context.replay
                idx = cursor.counter
                cursor.counter += 1
                cached = context.captures[idx].response if idx < len(context.captures) else None
                body = cursor.target_body if idx == cursor.target_index else (cached.body if cached else "")
                status = cached.status if cached else 200
                headers = cached.headers if cached else {"Content-Type": "application/json"}
                return _build_response(status, headers, body, url)

            # --- Baseline run: do the real request and record the exchange. ---
            context.pending_request = PendingRequest(
                method=method.upper(),
                url=url,
                headers=dict(kwargs.get("headers") or {}),
                body=_extract_request_body(kwargs),
            )
            response = original(session_self, method, url, **kwargs)

            req = context.pending_request
            context.captures.append(
                Capture(
                    index=len(context.captures),
                    request=CapturedRequest(
                        method=req.method, url=req.url, headers=req.headers, body=req.body
                    ),
                    response=CapturedResponse(
                        status=response.status_code,
                        headers=dict(response.headers),
                        body=response.text,
                    ),
                )
            )
            context.pending_request = None
            return response

        Session.request = patched_request
        self._patched = True

    def stop(self) -> None:
        if not self._patched or self._original_request is None:
            return
        Session.request = self._original_request
        self._patched = False
