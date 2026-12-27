# Virtual Ping Pong

A multiplayer table tennis game for the browser. Players enter a name, see who is online, invite each other, and play a real-time match. The server runs all the physics and scoring, so both players always see the same game.

Project started 2026-12-12. README updated 2026-12-26.

## How it plays

- **Lobby:** players enter a name and pick a paddle color. Everyone online appears in a live list with a status: idle, inviting, invited or playing.
- **Invites:** one player invites an idle player. The invitee gets a popup and can accept or decline. An invite expires after about 15 seconds.
- **Match:** first to 11 points, win by 2. The table is seen top-down, with each player at the bottom of their own screen. The serve alternates every 2 points.
- **Controls:** Left and Right arrows move the paddle, and the space bar swings. A swing opens a 150 ms hit window, followed by a 300 ms cooldown. A return is faster the later in the window the ball arrives. On phones, holding the left or right half of the screen moves, and an on-screen button swings (portrait only).
- **Dropped connection:** a match pauses for a 10 second grace period, and the player can return with the same session token.
- **Rematch:** after game over, either player can offer one. It stays open for 20 seconds.

Out of scope for version 1: accounts or login, spectators, chat, saved stats or leaderboards, automatic matchmaking and sound.

## How it works

- The server owns the game: physics at 60 Hz, state sent to both clients at about 30 Hz.
- Messages are JSON over one WebSocket per player. There are 9 client-to-server and 15 server-to-client message types, defined once as Pydantic models.
- The ball is pure 2D. The arc and shadow on screen are cosmetic.
- The client interpolates between server snapshots. It moves your own paddle immediately and corrects it gently toward the server's position. The opponent and the ball are never predicted.
- All game values (table size, speeds, timings, points to win) come from the server in the `match_start` message, so the client hardcodes none of them.
- State lives in memory only. There is no database, and one server process handles every match.

## Tech stack

| Layer | Choice |
|---|---|
| Server | Python, FastAPI, asyncio, Uvicorn (one worker) |
| Messages | Pydantic models, discriminated by `type` |
| Game logic | A pure Python module with no network code, tested directly with pytest |
| Client | React with Vite, plain JavaScript, the game drawn on a canvas |
| Tests and lint | pytest, ruff (client logic: Vitest) |
| Planned hosting | Azure Container Apps for the server and Azure Static Web Apps for the client, inside the free monthly grants |
| Planned delivery | Terraform and GitHub Actions |

## Design documents

All four are in [docs/](docs/). The protocol tables in the Solution Design are the source of truth for the messages.

| Document | What it covers |
|---|---|
| [Solution Design](docs/Ping%20Pong%201%20Solution%20Design.md) | Goals, decisions log, tech stack, architecture, invite flow, match lifecycle and reconnect, controls, game values, the message protocol, edge cases |
| [Development Plan](docs/Ping%20Pong%202%20Development%20Plan.md) | Six epics broken into stories with acceptance criteria, and the local-first approach |
| [Physics Specification](docs/Ping%20Pong%203%20Physics%20Specification.md) | Coordinates, constants, step order, paddles and swing, hit detection, return angle and speed, serve and scoring, worked examples |
| [UI Specification](docs/Ping%20Pong%204%20UI%20Specification.md) | Design tokens, components, the nine screens, copy deck, asset manifest, motion, responsive rules and accessibility |

## Progress

Work is split into stories, one file each in [docs/stories/](docs/stories/). The tracker, [docs/stories/README.md](docs/stories/README.md), shows what is done.

| Epic | Scope |
|---|---|
| 1 | Server foundation and lobby |
| 2 | Invite flow |
| 3 | Match engine |
| 4 | React client |
| 5 | Reconnect and edge cases |
| 6 | Azure deployment and CI/CD |

Epics 1 to 5 and story 6.1 are built and checked locally first. Azure work starts after the "playable locally" checkpoint.

## Layout

| Path | What it holds |
|---|---|
| `CLAUDE.md` | Project instructions for Claude (workflow, conventions, current status) |
| `server/` | Python FastAPI WebSocket server (Python 3.14, pytest, ruff, pinned `requirements.txt`) |
| `server/app/main.py` | Creates the FastAPI app and includes the routers |
| `server/app/web/` | HTTP and WebSocket routes (`health.py`, `ws.py`) |
| `server/app/protocol/` | Message models (`messages.py`), parsing (`parse.py`), sending (`send_message.py`) |
| `server/app/lobby/` | Empty so far |
| `server/app/match/` | Empty so far |
| `server/app/physics/` | Empty so far; pure maths, must not import web, lobby or match |
| `server/tests/` | pytest tests: `web/` and `protocol/` (unique test file names, no `__init__`) |
| `docs/` | The four design documents as Markdown |
| `docs/images/` | Images used by the documents |
| `docs/mockups/source/` | Screen mockup source (nine screens, `.dc.html`) with `canvas.json` |
| `docs/paddles/` | Six paddle colors (PNG) and a preview page |
| `docs/table-ball-room/` | Table, net, ball, ball shadow and room art (PNG) and a preview page |
| `docs/swing-clip/` | Swing animation sample clip (open `index.html`) with 108 swing frames |
| `docs/stories/` | One file per story with steps and checkboxes, plus `README.md` as the progress tracker |

## Run the server

From `server/`, with the virtual environment active:

```
python3 -m venv .venv && source .venv/bin/activate   # first time only
pip install -r requirements.txt
pytest            # add -s to see the print output, -v for test names
ruff check
uvicorn app.main:app --reload
```

The server listens for WebSocket connections on `/ws`, and `/health` is a plain HTTP check.
