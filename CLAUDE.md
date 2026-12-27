# Ping Pong: project instructions for Claude

Multiplayer browser ping pong. Python FastAPI + asyncio WebSocket server (one
Uvicorn worker, in-memory state), React/Vite client with canvas rendering,
Pydantic message models, pytest, ruff. Planned hosting: Azure Container Apps +
Static Web Apps, Terraform from GitHub Actions. These instructions add to the
user's global `~/.claude/CLAUDE.md` (shortcuts, teaching mode, working style).

## How to work with Mike on this project

- **Mike writes all the backend code himself.** Teach, explain, review. Write
  code only when he uses a trigger: `pmc <thing>` (full code), `pmco <thing>`
  (outline with `pass` bodies and TODO comments). Scaffolding (empty folders
  and files) is always fine. Other shortcuts: `rmt` (run tests), `rmc` (review),
  `cmc` (commit my code), `pm-comments`.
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

## Layout

```
ping_pong/
├── docs/        four design docs (.md), images, mockups, paddles, swing-clip,
│                table-ball-room, and stories/
├── docs/stories/  README.md is the tracker; one file per story (1.1 to 6.7)
└── server/
    ├── app/
    │   ├── main.py      creates the FastAPI app, includes the routers
    │   ├── web/         HTTP and WebSocket routes (health.py, ws.py)
    │   ├── protocol/    messages.py (24 Pydantic models), parse.py
    │   ├── lobby/       (empty so far)
    │   ├── match/       (empty so far)
    │   └── physics/     pure maths; must NOT import web, lobby or match
    ├── tests/           web/ and protocol/ (unique test file names, no __init__)
    ├── pytest.ini       testpaths = tests, pythonpath = .
    ├── ruff.toml        line-length 88, py314, rules E F I B UP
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
- **Next story: 1.3 (join the lobby)**, the first with real behaviour: in-memory
  lobby state and the `hello` handler.
- Shortcuts so far: `pmc`, `pmco`, `rmpc` (his prints only), `rmt`, `rmc`,
  `cmc`, `umtc` (update tracker and context), `pm-comments`.
- Known and harmless: pytest prints a `StarletteDeprecationWarning` about
  `httpx`; the mockup pages reference a missing `support.js`.
