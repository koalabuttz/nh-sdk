# NH-SDK

NetHack 5.0 for coding agents. Agents write Python programs that play NetHack,
run them against a live game, see what happened, and improve them. Inspired by
[RS-SDK](https://github.com/MaxBittker/rs-sdk).

- **Engine:** NetHack 5.0 with a headless agent window port (`win/agent/`) and a
  trusted launcher (`sys/unix/agent_runner.c`). The game publishes what a player
  sees and what it is waiting for, as JSON (`doc/agent-interface.md`).
- **SDK:** a fully typed Python package, `sdk/nhsdk`. `Game` is the raw tier:
  read the screen, press keys, answer prompts and menus. Sessions keep a game
  alive between scripts and save and restore characters.
- **Loop:** a folder per bot with a lab log (`bots/`), markdown knowledge
  (`learnings/`), and a guide for agents (`CLAUDE.md`).

```sh
pip install -e 'sdk[check]'
nhsdk build
nhsdk new mybot && nhsdk start mybot
nhsdk run mybot bots/mybot/script.py
```

Design and decisions: `doc/nh-sdk/design.md`. NetHack's own README is
`README`, and its licence is in `dat/license`.
