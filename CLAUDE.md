# Ping Pong: project instructions for Claude

Multiplayer browser ping pong. Python FastAPI + asyncio WebSocket server (one
Uvicorn worker, in-memory state), React/Vite client with canvas rendering,
Pydantic message models, pytest, ruff. Planned hosting: Azure Container Apps +
Static Web Apps, Terraform from GitHub Actions. These instructions add to the
user's global `~/.claude/CLAUDE.md` (shortcuts, teaching mode, working style).

## How to work with Mike on this project

- **Mike writes all the backend code himself.** Teach, explain, review. Write
  code only when he uses a trigger: `pmc` (full code) or `pmco` (outline). The
  full list is in the Shortcuts section below. Scaffolding (empty folders and
  files) is always fine.
- **Describe every step in as much detail as possible**: what to do, why, the
  expected result (including the expected Red failure), common mistakes.
- **One small piece at a time.** He works "segment by segment"; give only the
  next sub-step.
- **Strict TDD**: Red, Green, Refactor. Show the test failing for the right
  reason before writing the code that fixes it.
- **Print statements in his style**, in app code and tests: plain English, no
  log levels, just before the action. Data goes in an f-string with the file
  name as a prefix: `print(f"parse.py: Parsing client message: {text}")`.
  Simple ones are plain: `print("Accepting WebSocket connection")`.
- **Develop and test locally first.** Epics 1 to 5 and story 6.1 run locally;
  Azure work waits for the "playable locally" checkpoint.
- Keep the docs in sync when a decision changes. Surface design conflicts as
  one multiple-choice question at a time.
- Commit only when asked (`cmc`), push only when he says so.

## Shortcuts

Mike types these instead of full requests. They apply on top of the rules above.
A shortcut with no target (just `pmc` or `pmco`) means the sub-step you most
recently gave him. A typo such as `rpmc` or `pmpc` means `rmpc`.

| Shortcut | What to do |
|---|---|
| `pmc <thing>` | Write the full code for `<thing>`. Show the Red first when it is a fix for a test. |
| `pmco <thing>` | Write an outline: `pass` bodies and TODO comments, no logic. |
| `rmpc` | Write only his print statements and their comments, in his print style. Do not touch the logic. If nothing is missing, say so and change nothing. |
| `rmt` | Run the tests (and `ruff check`), with a timeout so a hung WebSocket test cannot block. Report the real output: the count, and the reason for any failure. |
| `rmc` | Review his code: bugs first, then style and ruff, then what is good. Do not edit it. |
| `cmc` | Commit his changes. Check ruff and pytest first and say if either fails. Separate commits for code and for docs when both changed. Do not add a Co-Authored-By or any attribution line. After committing, show the full commit message in the chat reply. Never push. |
| `umtc` | Update his tracker and context: tick the finished boxes in the current story file (only what is verified, after a fresh pytest and ruff run), tick the story in `docs/stories/README.md` once it is done, and refresh "Where we are" below. Do not commit. |
| `pm-comments` | Add comments to existing code explaining WHY each non-obvious line or block is there, and correct comments that are wrong. Do not change any code. With no target, the file he is working in. |

## Layout

```
ping_pong/
├── docs/        four design docs (.md), images, mockups, paddles, swing-clip,
│                table-ball-room, and stories/
├── docs/stories/  README.md is the tracker; one file per story (1.1 to 6.7)
└── server/
    ├── app/
    │   ├── main.py      creates the FastAPI app, includes the routers
    │   ├── web/         HTTP and WebSocket routes (health.py, ws.py) and the
    │   │                origin rules (origins.py)
    │   ├── protocol/    messages.py (24 Pydantic models), parse.py
    │   ├── config.py    Config class (rules, name limit, palette, default color)
    │   ├── lobby/       names.py, colors.py, player.py, lobby.py (Lobby: join, snapshot, broadcast, remove)
    │   ├── match/       (empty so far)
    │   └── physics/     pure maths; must NOT import web, lobby or match
    ├── tests/           conftest.py (client fixture), web/, protocol/, lobby/ and
    │                    test_config.py (unique test file names, no __init__)
    ├── pytest.ini       testpaths = tests, pythonpath = .
    ├── ruff.toml        line-length 130, py314, rules E F I B UP
    └── requirements.txt every dependency pinned (Python 3.14)
```

Design docs, all in `docs/`: Solution Design (protocol tables are the source of
truth), Development Plan, Physics Specification, UI Specification. The
protocol tables must still match `messages.py` at the end of every story.

## Commands (run from `server/` with the venv active)

```
python3 -m venv .venv && source .venv/bin/activate   # first time only
pip install -r requirements.txt
pytest            # add -s to see the print output, -v for test names
ruff check        # do not use --fix blindly: it deletes unused imports
uvicorn app.main:app --reload
```

A WebSocket test that never gets a reply HANGS (the test client has no
timeout). When running such tests yourself, wrap them in
`subprocess.run(..., timeout=N)`; macOS has no `timeout` command.

## Conventions and decisions already made

- Messages: one Pydantic class per type, `type` is a one-value `Literal` with
  that value as default; unions are discriminated by `type`; parse with the
  `TypeAdapter`s in `messages.py`. `from` is stored as `from_id` with alias
  `"from"` (serialised by alias, so `model_dump_json()` writes `from`).
- `parse_client_message(text)` raises `BadMessage` for every kind of bad input.
  The WebSocket loop catches it inside the loop and replies with
  `error` / `bad_message` and a fixed sentence, never echoing client input.
- Settings live in the `Config` class (`app/config.py`): rules, name limit,
  palette, default color and `allowed_origins`. `main.py` is the only place
  that reads environment variables (`ALLOWED_ORIGINS`), builds one `Config`,
  and keeps it on `app.state.config`. Tests pass their own `Config`; do not
  use `monkeypatch.setattr` on `app.state` (pytest 9.2 deletes the attribute
  on undo because `State` keeps its values in an inner dict).
- `/ws` refuses a connection before `accept()` (close code 1008) unless its
  `Origin` header is exactly in the allowed set; no header means refused. The
  `client` fixture in `tests/conftest.py` sends an allowed `Origin`.
- Every class property gets a comment saying what it holds, with a sample value
  (Mike's style: `self.sender = sender  # This is the websocket, i.e sender=<Ann's
  websocket>`). Use made-up names such as Ann and Ben. It applies to new classes
  and, as it gets done, to the existing ones.
- Every parameter and class property is written with a type hint, so its shape
  is clear: `self.players: dict[str, Player] = {}`, `self.player: Player | None
  = player`. Use `X | None` when a value can be missing, and the protocol types
  `Color` and `PlayerStatus` where they fit. The sample-value comment stays to
  the right. A connection is typed as `Sender` (`app/protocol/sender.py`), a
  `Protocol` that both FastAPI's WebSocket and the test fakes fit. Give a
  variable read from `app.state` a hint (`lobby: Lobby = ...`), or hovering
  shows nothing. Route functions get no `->` (FastAPI reads it as a response
  model).
- Imports are absolute from `app` (`from app.web.health import router`).
- `/health` is a plain `def`; WebSocket handlers are `async def`.
- `.venv/`, caches and `.DS_Store` are gitignored. No secrets in the repo.
- Game values (from the docs): table 100 by 150 units, server physics at
  60 Hz, state at about 30 Hz, first to 11 win by 2, 55 degree max return
  angle, swing window 150 ms and cooldown 300 ms.

## Where we are

- Story 1.1 (project skeleton): done. Mike still has to tick the last
  Definition of done box (explain why physics must not import web).
- Story 1.2 (WebSocket endpoint and message models): done and ticked (30 tests
  pass, ruff clean). `send_message` in `app/protocol/send_message.py` turns any
  server model into JSON and `ws.py` uses it. `tests/protocol/test_tables.py`
  checks the field names of all 24 messages, the nested shapes (the "Nested
  shapes" table in the Solution Design) and the value sets of `error.code`,
  `state.phase`, `invite_update.status`, `match_end.reason` and
  `rematch_update.status`. Decisions are in the story Notes: a lobby player is
  `player_id`; `move.dir` is a strict integer (-1, 0, 1); extra fields in client
  messages are ignored; field types and the `Color` and `PlayerStatus` sets are
  not in the table test.
- Story 1.3 (join the lobby): done and ticked (110 tests pass, ruff clean).
  `clean_name`, `clean_color`, `Config`, `Player`, `Lobby.join` and the `/ws`
  wiring: `hello` joins, any other message before it gets `not_joined`, and a
  second hello on a joined connection gets `bad_message`. The shared `Config`
  and `Lobby` live on `app.state`; `tests/web/conftest.py` puts fresh ones on
  the app before each test. Decisions are in the story Notes.
- Story 1.6 (origin check): done and ticked (114 tests pass, ruff clean). It
  was taken before 1.4 and 1.5 because it only needs 1.2. `parse_allowed_origins`
  and `is_origin_allowed` are in `app/web/origins.py`; `Config.allowed_origins`
  holds the set; `main.py` is the only place that reads `ALLOWED_ORIGINS`;
  `ws.py` refuses before `accept()` with close code 1008; the `client` fixture
  in `tests/conftest.py` sends an allowed `Origin`. The preview-environment
  criterion is proven by exact-match tests with made-up addresses (check the
  real address format in Epic 6).
- Story 1.4 (live lobby list): done and ticked (135 tests pass, ruff clean).
  `Lobby.snapshot()` builds the list; `Player.sender` holds the connection's
  sender (the WebSocket, a fake in tests, or `None`); `Lobby.broadcast()` is
  async and guards each send separately; `Lobby.remove(player_id)` ignores an
  unknown id. `ws.py` awaits `broadcast()` after a successful `join`, so the
  first message after `welcome` is the list, and a `finally` after the receive
  loop removes the player and broadcasts when the connection ends (skipped for
  a connection that never joined). The `client` fixture uses `with
  TestClient(...)` so broadcasts across connections do not hang, and an autouse
  `test_banner` fixture prints the test name before and after each test. The
  status-change part of criterion 1 is owned by stories 2.1, 2.3 and 2.5.
- **Next story: 1.5 (heartbeat and disconnect cleanup).** The `finally` in
  `ws.py` already removes a player when the socket closes; what is left is the
  30 s silent-drop detection (ping and pong) and the idle timeout.
- Known and harmless: pytest prints a `StarletteDeprecationWarning` about
  `httpx`; the mockup pages reference a missing `support.js`.
