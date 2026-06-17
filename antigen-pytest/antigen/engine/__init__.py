"""Antigen engine protocol binding for the Python adapter.

The engine is a language-neutral Java process that owns all mutation generation and
caught/escaped/flaky scoring. This package is the thin client side: protocol DTOs, an HTTP RPC
client, and a process spawner. See the engine repo's `docs/knowledge/architecture.md` (§4).
"""
