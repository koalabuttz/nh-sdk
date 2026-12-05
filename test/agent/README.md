# test/agent — conformance tests for the agent window port

These tests cover the raw tier of NH-SDK: the headless window port in
`win/agent/`, the trusted launcher `sys/unix/agent_runner.c`, and the JSON wire
specified in `doc/agent-interface.md`. They came across from the earlier
NetHack 5.0 agent experiment (koalabuttz/NetHack) together with the port.
The autonomous player, bench and spectate tooling from that project were left
behind on purpose.

| File | What it is |
|---|---|
| `test_view.c`, `test_menu.c`, `test_protocol.c`, `test_state.c`, `reference_state.[ch]` | engine-free C fixtures for appearance normalization, the menu model and the wire encoder |
| `gen_profile.py` | generates `doc/agent-profile-v1.tsv` and `win/agent/agent_profile.h` from `include/optlist.h`; `make check` fails if either drifts |
| `schema_check.py` | validates records against `doc/agent-v1.schema.json` |
| `wire_codec.py`, `format_obs.py` | strict chunk assembler and snapshot decoder, plus a human-readable projection CLI |
| `driver.py` | reference protocol driver: scripted native episodes, save/restore, sentinels, plateau, launcher drain |
| `hostile_matrix.py` | the startup and restore hostile-input matrix for the launcher and worker |
| `sysconf` | the sysconf staged for test episodes |

## Running

Engine-free checks (no game build needed):

```sh
make -C test/agent check
```

Native checks need an agent build and staged data:

```sh
(cd sys/unix && sh setup.sh hints/linux.501)
make WANT_WIN_AGENT=1 WANT_DEFAULT=agent WANT_AGENT_STRICT=1 all
make WANT_WIN_AGENT=1 WANT_DEFAULT=agent WANT_AGENT_STRICT=1 \
    AGENT_TEST_DATA=/tmp/nhdata agent-test-data

V="WORKER=$PWD/src/nethack RUNNER=$PWD/src/nethack-agent DATA=/tmp/nhdata SYSCONF=/tmp/nhdata/sysconf"
make -C test/agent matrix $V     # hostile startup matrix (smoke)
make -C test/agent play $V       # scripted native game: role menus, moves, quit
make -C test/agent breadth $V    # inventory, farlook, help paging, annotate
make -C test/agent lifecycle $V  # native save, then restore into a fresh worker
```
