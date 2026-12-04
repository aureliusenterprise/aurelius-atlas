# Implementation plan

The increment specified in [`spec.md`](./spec.md).

1. **Records**: this spec, `design.md` (DD-968), the roadmap and spec-map rows.
2. **The policies** (CHT-159): the server's and validate-entity's `networkpolicy.yaml` and their
   `networkPolicy.peers` values; the peer tests in `tests/test__charts_server.py` and
   `tests/test__charts_aux.py`.

Check with `uv run pytest tests/test__charts_server.py tests/test__charts_aux.py` (helm 4.3.1 on the `PATH`)
and `aurelius-atlas-trace check`.
