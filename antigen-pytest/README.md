# antigen (pytest adapter)

The installable **Antigen pytest adapter** — thin glue that captures each test's baseline HTTP
exchanges, asks the language-neutral Antigen engine for a fault plan, replays the test once per
planned fault (serving the engine's mutated response), and reports verdicts back. All mutation
generation and caught/escaped scoring live in the engine.

```bash
pip install -e .
```

Registers the pytest plugin (entry point `antigen`); activate with `pytest --antigen` or
`ANTIGEN_ACTIVE=true`.

See the [repository README](../README.md) for the full setup (engine jar, WireMock, env vars) and
the [engine repo](https://github.com/antigen-labs/antigen) for the protocol and invariant DSL.
