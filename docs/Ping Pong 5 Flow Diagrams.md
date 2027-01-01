# Multiplayer Ping Pong: Flow Diagrams

Every flow in the application, built and planned, in one place. Sources: the
[Solution Design](Ping%20Pong%201%20Solution%20Design.md) (protocol and
behaviour), the [Physics Specification](Ping%20Pong%203%20Physics%20Specification.md)
(step order), the [Development Plan](Ping%20Pong%202%20Development%20Plan.md)
(stories) and the code in `server/app/`. Where they differ on a detail, the
Solution Design protocol tables win.

Markers: **[built]** exists in code today, **[1.4]** is the story in progress,
**[planned: 2.1]** is a story not started yet. The function-level view of the
lobby code is diagram 9.

The diagrams run from the big picture to the details, in seven groups:

| Group | Diagrams |
|---|---|
| Big picture | 1 system overview, 2 player journey, 3 server layers |
| Foundations | 4 data model, 5 message catalogue |
| Connection and lobby | 6 `/ws` flow, 7 origin check and token, 8 join and live list, 9 lobby code walkthrough, 10 heartbeat and leaving |
| Invites | 11 invite flow |
| Match | 12 phases, 13 match loop, 14 physics geometry and scoring, 15 game over and rematch, 16 reconnect and duplicate sessions |
| Client | 17 client architecture, 18 screens in detail |
| Quality, delivery and tracking | 19 test fixtures, 20 infrastructure and pipeline, 21 story dependency map, 22 open questions |

Sub-diagrams: 6.1 limits and the connection cap, 6.2 cold start, 14.1 lag
compensation, and 20.1 to 20.7 inside the infrastructure diagram. Diagram 9 is the
function-level view of the lobby code.

Most are ASCII and read anywhere. Diagrams 2, 4, 11, 12 and 16 are Mermaid and
render as pictures in a Mermaid-capable preview.

---

## 1. System overview

```
┌──────────────────────┐   load page    ┌───────────────────────────────┐
│ Browser (React/Vite) │ ─────────────► │ Azure Static Web Apps (Free)  │
│  screens, canvas,    │ ◄───────────── │  serves the built client only │
│  sessionStorage      │                └───────────────────────────────┘
│  (token,name,color,  │
│   in_match flag)     │   ONE WebSocket per player (wss://, JSON text)
│                      │ ═══════════════════════════════════════════════╗
└──────────────────────┘                                                ║
                                                                        ▼
┌───────────────────────────────────────────────────────────────────────────┐
│ Azure Container App: 1 container, 1 replica, 1 Uvicorn worker (in memory) │
│                                                                           │
│  /health (plain def)      /ws  websocket_endpoint  (async)                │
│                              │                                            │
│   app.state.config ◄─────────┤ origin check, parse, route by message type │
│   app.state.lobby  ◄─────────┤                                            │
│                              ▼                                            │
│   Lobby ── players{id→Player}, invites, heartbeat                         │
│   Match (one asyncio task each) ── physics (pure, no network)             │
│   (who owns the matches is decided in story 3.5)                          │
│                                                                           │
│  Logs ─► Container Apps logs / Log Analytics                              │
└───────────────────────────────────────────────────────────────────────────┘
        ▲ image (tag = commit SHA)                ▲ terraform apply
        │                                         │
   GitHub Container Registry ◄── GitHub Actions ──┴── HCP Terraform (state)
                                  (OIDC sign-in to Azure, no stored keys)
```

---

## 2. Connection lifecycle: the whole player journey

```mermaid
stateDiagram-v2
    [*] --> NameEntry: page load, no stored session
    [*] --> Connecting: page load with a stored session (resume)
    NameEntry --> Connecting: press Join lobby (the socket opens now)
    Connecting --> Connecting: server asleep, retry with backoff
    Connecting --> CannotReach: 12 failed attempts in a row
    CannotReach --> Connecting: Try again
    Connecting --> Refused: bad Origin (close 1008)
    Connecting --> NameEntry: hello refused (name_taken, invalid_name, lobby_full)
    Connecting --> Lobby: welcome (status idle)
    Connecting --> Match: welcome resumed true, seat back
    Connecting --> GameOver: welcome resumed false plus match_end (info only)

    Lobby --> Waiting: I send invite (inviting)
    Lobby --> IncomingInvite: invite_incoming (invited)
    Waiting --> Lobby: declined, expired or cancelled
    IncomingInvite --> Lobby: I decline, or expired, or cancelled
    Waiting --> Match: accepted (playing)
    IncomingInvite --> Match: I accept (playing)

    Lobby --> NameEntry: Leave button
    Lobby --> NameEntry: idle_timeout, session_replaced or rate_limited (message shown, no auto reconnect)
    Lobby --> Connecting: socket drops, auto rejoin with token
    Match --> Connecting: MY socket drops, auto rejoin with token

    Match --> Reconnecting: opponent drops (10 s grace)
    Reconnecting --> Match: opponent back, 3-2-1, new serve
    Reconnecting --> GameOver: grace ran out (timeout)
    Match --> GameOver: win condition, or the opponent forfeits
    Match --> Lobby: I send leave_match (forfeit, I am idle at once)
    GameOver --> Match: both send rematch
    GameOver --> Lobby: Back to lobby (leave_match)
```

Refused is a dead end: the browser never gets a socket. Screen details are in
diagram 18.

---

## 3. Server layers and who may import whom

```
main.py ──► web/ws.py, web/health.py        HTTP + WebSocket edge
   │           │
   │           ├──► protocol/   messages.py (24 models), parse.py, send_message.py
   │           ├──► web/origins.py
   │           └──► lobby/ , match/   (through app.state)
   │
   ├──► config.py     rules, limits, palette, allowed origins
   ├──► lobby/        names, colors, player, lobby  (players, invites, broadcast)
   ├──► match/        match loop, phases, rematch   [planned: Epic 3]
   └──► physics/      pure maths: step(), swing, hits, scoring  [planned: 3.1-3.4]

Rule: physics imports NONE of web, lobby or match, and has no network code
      (so pytest can run any number of steps with no network and no clock).

Known smell: config.py imports DEFAULT_ORIGIN from web/origins.py, so config
depends on the web layer. There is no import cycle; moving DEFAULT_ORIGIN into
config.py would remove the smell.
```

---

## 4. Class and data model  [built unless marked]

What the objects are, and which one holds which.

```mermaid
classDiagram
    class Config {
        points_to_win = 11
        win_margin = 2
        max_name_length = 16
        palette : list of 6 colors
        default_color = red
        allowed_origins : set
    }
    class Lobby {
        config : Config
        players : dict id to Player
        join(raw_name, raw_color, sender) JoinResult
        snapshot() LobbyMessage
        broadcast() async
        remove(player) planned 1.4 step 4
        invites planned Epic 2
    }
    class Player {
        id
        name
        color
        token : secret, left out of repr
        sender : websocket or fake
        status : idle, inviting, invited, playing
    }
    class JoinResult {
        reply : Welcome or Error
        player : Player or None
    }
    class LobbyMessage {
        type = lobby
        players : list of LobbyPlayer
    }
    class LobbyPlayer {
        player_id
        name
        color
        status
    }
    class Message {
        type : Literal
    }
    Lobby --> Config : reads settings
    Lobby "1" o-- "0..*" Player : players dict
    Lobby ..> JoinResult : join returns
    Lobby ..> LobbyMessage : snapshot builds a COPY
    LobbyMessage "1" *-- "0..*" LobbyPlayer
    JoinResult --> Player
    LobbyMessage --|> Message
    Message <|-- Welcome
    Message <|-- Error
    Message <|-- Hello
    Message <|-- State
```

In `messages.py` the protocol class is called `Lobby`. `lobby.py` imports it as
`LobbyMessage` so it does not clash with the `Lobby` class, and this diagram uses
the alias. `remove` is planned for story 1.4 step 4; its name is not decided.

Runtime object graph, with the shared parts on `app.state`:

```
FastAPI app
  └─ app.state
       ├─ config ─► Config                     (built once in main.py)
       └─ lobby  ─► Lobby ─ config ──────────► (same Config)
                      └─ players
                           ├─ "Xa9..": Player(name=Ann, sender=wsA) ◄─ one per connection
                           └─ "Qe2..": Player(name=Ben, sender=wsB)

Each /ws call (one per connection) has its OWN local `player` variable,
pointing at the Player object that connection created (or None).

snapshot() copies only (player_id, name, color, status) into LobbyPlayer objects:
   token and sender NEVER leave the Player.
```

Message models (`protocol/messages.py`): every one is a Pydantic class whose
`type` is a one-value Literal. Client messages form the `ClientMessage`
discriminated union (Hello, Invite, InviteCancel, InviteResponse, Move, Swing,
Rematch, LeaveMatch, Pong). Server messages form `ServerMessage` (Welcome, Error,
Lobby, InviteSent, InviteIncoming, InviteUpdate, MatchStart, Countdown, State,
Point, Hit, OpponentStatus, MatchEnd, RematchUpdate, Ping). Nested shapes without
a `type`: Rules, LobbyPlayer, MatchConfig, Ball, Paddle, Paddles, Score.

```
text from client ──► parse_client_message ──► one of the 9 client classes
                          │ bad text / bad type / bad fields
                          └─► BadMessage (callers never see Pydantic)

server object ──► send_message(websocket, message) ──► message.model_dump_json()
                  only needs websocket.send_text      (from_id written as "from")
                  ─► so a fake sender works in tests
```

---

## 5. Message catalogue: who sends what, and when

```
 CLIENT ──────────────────────────────►          ◄────────────────────────── SERVER
 
 LOBBY
  hello{name,color,token?}                        welcome{player_id,token,resumed,rules}
                                                  error{code,message}
                                                  lobby{players[]}            every change
                                                  ping / (client: pong)       heartbeat
 INVITES
  invite{to}                                      invite_sent{to,expires_in}      to inviter
  invite_cancel                                   invite_incoming{from,name,expires_in} to invitee
  invite_response{from,accept}                    invite_update{declined|expired|cancelled}
 MATCH
  move{dir -1|0|1}     (only while playing)       match_start{opponent,your_side,colors,config}
  swing                (only while playing)       countdown{n}                3,2,1
                                                  state{t,ball,paddles,score,serving,phase} ~30/s
                                                  hit{by,x,y,speed}           at the moment of a return
                                                  point{winner,score}
                                                  opponent_status{connected,grace}
 END OF MATCH
  rematch                                         match_end{winner,reason,score}
  leave_match                                     rematch_update{offered|left|expired}

 error codes: name_taken invalid_name player_busy lobby_full session_replaced
              rate_limited bad_message not_joined invalid_target no_invite
              not_in_match idle_timeout
```

Which messages are valid in which state of a connection:

| Connection state | Accepted | Anything else |
|---|---|---|
| Not joined | `hello` | everything else, even `pong` today, gets `not_joined` (story 1.5 may change this for `pong`) |
| Idle in lobby | `invite`, `pong`, `hello` (refused: `bad_message`) | `move`/`swing` ignored; `invite_response`/`invite_cancel` with nothing pending: `no_invite` |
| Inviting | `invite_cancel`, `pong` | a second `invite`: `player_busy` |
| Invited | `invite_response`, `pong` | |
| Playing | `move`, `swing`, `leave_match`, `pong` | |
| Game-over popup | `rematch`, `leave_match`, `pong` | `move`/`swing` ignored |

The first row is what the code does today. The other rows are read from the story
acceptance criteria; the `no_invite` cases in particular are inferred from the
error list and must be confirmed in Epic 2.

---

## 6. Server: what `/ws` does with every connection  [built + planned]

```
browser opens /ws
   │
   ▼
websocket_endpoint
   │
   ├─ Origin in config.allowed_origins?            [built: 1.6]
   │     no/missing ─► close(1008) BEFORE accept ─► end
   ├─ accept()                                     [built]
   ├─ connection cap reached?                      [planned: 5.4]
   │     yes ─► the socket IS accepted, hello is answered with
   │            lobby_full, then the server closes it (diagram 6.1)
   ├─ player = None (this connection's own state)  [built]
   │
   └─ try: loop forever                            [built]
        │
        ├─ text = await receive_text()
        ├─ size > 1 KB?            ─► close                       [planned: 5.4]
        ├─ > 60 msgs/s for 2 s?    ─► error rate_limited, close   [planned: 5.4]
        ├─ parse_client_message(text)
        │     BadMessage ─► error bad_message (loop continues)    [built]
        │     > 3 bad in 10 s ─► close                            [planned: 5.4]
        │
        └─ route by message.type
             hello  (player None)      ─► JOIN flow (diagram 8)   [built]
             hello  (already joined)   ─► error bad_message       [built]
             any other, player None    ─► error not_joined        [built]
             pong                      ─► mark alive; does NOT reset the
                                          idle clock            [planned: 1.5]
             invite / invite_cancel /
             invite_response           ─► INVITE flows (diagram 11) [planned: Epic 2]
             move / swing              ─► into the player's Match  [planned: 3.5]
                                          (how it reaches the match task is
                                           decided in story 3.5)
             rematch / leave_match     ─► MATCH-END flows (diagram 15) [planned: 3.6, 3.7]
        │
        └─ finally / except WebSocketDisconnect
             remove player, cancel invites, start grace if in match,
             broadcast lobby                                   [planned: 1.4 step 4, 1.5]
```

### 6.1 Limits and the connection cap  [planned: 5.4]

```
per connection
   message over 1 KB ─────────────────────────► refused, socket closed
   more than 60 messages a second for 2 s ────► error rate_limited, closed
   more than 3 invalid messages in 10 s ──────► socket closed
   move / swing from a player not in a match ─► ignored (no error)

connection cap (a setting, starts at 50; story 6.6 sets the final value)
   new socket ─► accepted ─► hello ─► is the server at the cap?
        yes ─► error lobby_full ─► server closes the socket;
               the client shows it on name entry and does NOT retry by itself
        no  ─► normal join (diagram 8)
   The cap also applies to a returning player, so it is set with room to spare.
```

### 6.2 Cold start: the first player wakes the server  [planned: Epic 6]

```
replica scaled to zero (nobody online)
   player loads the page ─► Static Web Apps serves it; the game server stays asleep
   player presses Join ─► the client opens the socket ─► Container Apps starts a replica
        client shows CONNECTING ("waking the server"), retries 1 s growing to 10 s
        12 failed tries in a row (about 2 minutes) ─► "can't reach the server" + Try again
        replica ready ─► socket accepted ─► hello ─► welcome ─► lobby
   a page load WITH a stored session connects at once, without a Join press

open item, checked in story 6.6: does an open WebSocket keep the replica awake?
   hold one open for about 10 minutes and watch the replica count;
   one candidate fix if it drops to 0: the client calls GET /health about every 20 s
```

---

## 7. Origin check and session token lifecycle

Origin check  [built: 1.6]

```
 ALLOWED_ORIGINS env var ─► main.py: os.environ.get  (the ONLY place that reads it)
        │ None (unset)        │ "a,b ,c,"              │ "" (set but empty)
        ▼                     ▼                        ▼
 {DEFAULT_ORIGIN}      {"a","b","c"} trimmed,    set() : nothing allowed
 localhost:5173        empties dropped
        └──────────────► Config.allowed_origins ─► app.state.config

 per connection:  origin = websocket.headers.get("origin")   (None if missing)
                  origin in allowed_origins ?        exact string match only
                    yes ─► accept()
                    no  ─► close(1008) BEFORE accept  (handshake itself fails)
   look-alikes, other ports, trailing slash, upper-case host, no header: all refused
```

Session token  [built: issued in 1.3; resume planned 5.1, 5.3, 5.5]

```
 join()  ──► token = secrets.token_urlsafe(16)  (held on Player, never printed,
              │                                   never in a snapshot)
              ▼ welcome.session_token
 client stores in sessionStorage: token, name, color, in_match flag
              │
   socket drops, or page reloads
              ▼
 client sends hello{name,color,session_token}
              │
   server: token known?
     ├─ yes, seat in a match, within 10 s ─► take the seat back, welcome(resumed true)
     ├─ yes, old socket still open ────────► old gets session_replaced + closed;
     │                                        new one owns the seat (no name_taken)
     ├─ match lost < 60 s ago ─────────────► welcome(resumed false) + same match_end
     └─ no (restart, expired, never valid) ─► treated as a NEW join;
                                              if client had in_match: lobby notice
                                              "The match ended."
```

---

## 8. Join the lobby and the live list  [built: 1.3, 1.4 steps 1-3]

```
Client                       ws.py                      Lobby (shared)
  │ hello{name,color,token?}   │                            │
  │ ─────────────────────────► │ join(name,color,websocket) │
  │                            │ ─────────────────────────► │ clean_name ─ None? ─► Error invalid_name
  │                            │                            │ same name (casefold)? ─► Error name_taken
  │                            │                            │ clean_color, new id + token
  │                            │                            │ players[id] = Player(sender=websocket)
  │                            │ ◄───────────────────────── │ JoinResult(reply, player)
  │ ◄───────────────────────── │ send reply (welcome|error) │
  │                            │ if player: broadcast()     │
  │                            │ ─────────────────────────► │ snapshot() → LobbyMessage (copy,
  │ ◄══════════════════════════════════════════════════════ │   no token, no sender)
  │ lobby{players[]}   (to EVERYONE online, joiner too)      │ for p in list(players.values()):
  │                                                           │   try await send_message(p.sender)
  │                                                           │   except: print, carry on
```

Token resume (`hello` with a stored `session_token`) is planned in 5.1 and 5.3:
a known token takes over the seat instead of being reported as `name_taken`.

---

## 9. Lobby code walkthrough  [built: 1.3, 1.4 steps 1-3]

The same flows as diagrams 6, 8 and 4, but at function level: which function
calls which, in the code as it stands today. Step 4 (leaving) is marked where it
will go.

### 9.1 Who owns what at startup

```
main.py  (runs once, at startup)
  │
  ├─ parse_allowed_origins(os.environ.get("ALLOWED_ORIGINS"))  ── origins.py
  │        └─► set of allowed origins
  ├─ config = Config(allowed_origins=...)                   ── config.py
  │        └─► app.state.config
  ├─ app.state.lobby = Lobby(config)                        ── lobby/lobby.py
  │        └─► ONE shared Lobby: self.players = {}  (id → Player)
  └─ app.include_router(ws_router)                          ── web/ws.py
```

Every connection reads `websocket.app.state.lobby`, so all connections see the
same players. `player` (inside the endpoint) is per connection.

### 9.2 One connection, start to finish (`ws.py`)

```
browser opens ws://.../ws
        │
        ▼
websocket_endpoint(websocket)
  │
  ├─ origin = websocket.headers.get("origin")
  ├─ is_origin_allowed(origin, app.state.config.allowed_origins)   origins.py
  │      ├─ NOT allowed ─► websocket.close(1008) ─► return   (before accept)
  │      └─ allowed
  ├─ websocket.accept()
  ├─ player = None                       ◄── this connection's own state
  ├─ shared_lobby = app.state.lobby
  │
  ├─ try:  while True:
  │     │
  │     ├─ text = await websocket.receive_text()
  │     │
  │     ├─ message = parse_client_message(text)                    parse.py
  │     │      └─ raises BadMessage ─► send_message(Error bad_message)
  │     │                               (loop carries on)
  │     │
  │     ├─ message.type == "hello" and player is not None
  │     │      └─► send_message(Error bad_message "Already joined")
  │     │
  │     ├─ message.type == "hello"
  │     │      ├─ result = shared_lobby.join(name, color, websocket)   [see 9.3]
  │     │      ├─ await send_message(websocket, result.reply)   welcome OR error
  │     │      └─ if result.player is not None:
  │     │             ├─ player = result.player
  │     │             └─ await shared_lobby.broadcast()               [see 9.4]
  │     │
  │     ├─ player is None (any other message)
  │     │      └─► send_message(Error not_joined)
  │     │
  │     └─ any other message from a joined player: no reply yet
  │                                  (later stories add each type here)
  │
  └─ except WebSocketDisconnect ─► print, end quietly     (outside the loop)
         └─ step 4 will remove `player` from the lobby and broadcast here
```

### 9.3 `Lobby.join` (plain def, no await)

```
Lobby.join(raw_name, raw_color, sender)
  │
  ├─ clean_name(raw_name, config.max_name_length)          names.py
  │      └─ None ─► JoinResult(Error invalid_name, None)
  ├─ for player in self.players.values():  same name (casefold)?
  │      └─ yes ─► JoinResult(Error name_taken, None)
  ├─ clean_color(raw_color, config.palette, config.default_color)   colors.py
  ├─ player_id = secrets.token_urlsafe(8)
  ├─ token     = secrets.token_urlsafe(16)
  ├─ Player(id, name, color, token, sender)                player.py
  ├─ self.players[player_id] = new_player
  └─ JoinResult(reply=Welcome(player_id, session_token, rules), player=new_player)
```

No `await` between the name check and the store, so two joins can never slip
between the "is the name free?" check and the save.

### 9.4 `Lobby.broadcast` (async)

```
await Lobby.broadcast()
  │
  ├─ snapshot = self.snapshot()
  │      └─ [LobbyPlayer(player_id, name, color, status) for each player]
  │         └─► LobbyMessage(players=entries)     a copy: no token, no sender
  │
  └─ for player in list(self.players.values()):   ◄ copy: the loop awaits
         ├─ player.sender is None ─► skip
         └─ try: await send_message(player.sender, snapshot)   send_message.py
            except Exception ─► print, carry on  (one dead socket ≠ stop all)
```

---

## 10. Heartbeat, idle timeout and leaving  [planned: 1.4 step 4, 1.5]

```
                      ┌────────────── every 15 s (lobby) / 3 s (match) ──────────────┐
server heartbeat task │  send ping ───────────────────────────────► client           │
                      │  client replies pong                                         │
                      └──────────────────────────────────────────────────────────────┘
   no pong for 30 s (lobby)  or  8 s (match) ─► treat as disconnected
   after match_end is sent, the 15 s lobby rate applies again (story 1.5)

idle clock (per player NOT in an active match):
   any message except pong resets it
   10 min with nothing but pong ─► error idle_timeout ─► close ─► same cleanup
   (a player in an active match is exempt)

cleanup when a socket closes (ANY cause):
   ├─ in lobby ............ remove at once (no grace) ─► broadcast lobby
   ├─ invite pending ...... cancel it, free the other side (diagram 11)
   ├─ in active match ..... pause match, start 10 s grace (diagram 16)
   └─ at game-over popup .. counts as leaving ─► opponent gets rematch_update "left"
```

---

## 11. Invite flow  [planned: Epic 2]

Statuses: `idle` → `inviting` / `invited` → `playing`. Only `idle` can be invited.
Every status change is followed by a `lobby` broadcast.

```mermaid
sequenceDiagram
    participant A as Inviter A
    participant S as Server (Lobby)
    participant B as Invitee B

    A->>S: invite {to: B}
    alt B not found, or B is A
        S-->>A: error invalid_target
    else A or B not idle
        S-->>A: error player_busy
    else both idle
        Note over S: A=inviting, B=invited, start 15 s timer
        S-->>A: invite_sent {to B, expires_in 15}
        S-->>B: invite_incoming {from A, name, expires_in 15}
        S->>A: lobby (everyone)
    end

    alt B accepts
        B->>S: invite_response {from A, accept true}
        Note over S: A and B = playing, create Match (diagram 12)
    else B declines
        B->>S: invite_response {accept false}
        S-->>A: invite_update declined
        Note over S: both back to idle
    else A cancels
        A->>S: invite_cancel
        S-->>B: invite_update cancelled
    else 15 s pass
        S-->>A: invite_update expired
        S-->>B: invite_update expired
    else A disconnects
        S-->>B: invite_update cancelled (popup closes)
    else B disconnects
        S-->>A: invite_update cancelled
    end
```

Two players inviting the same person at once: the server handles one message at
a time, so the first processed wins and the second gets `player_busy`. Accept and
cancel arriving together: the first processed wins, the later one gets `no_invite`.

---

## 12. Match lifecycle and phases  [planned: Epic 3]

```mermaid
stateDiagram-v2
    [*] --> Countdown: match_start, 3 s (countdown 3,2,1)
    Countdown --> Serve: countdown over
    Serve --> Rally: serving player swings (or 10 s serve timeout)
    Rally --> PointPause: point scored (point msg)
    PointPause --> Serve: after 1.0 s, if nobody has won
    PointPause --> Ended: win condition met (11, lead by 2)
    Rally --> Ended: forfeit (leave_match)
    Countdown --> Ended: forfeit (leave_match)
    Serve --> Ended: forfeit (leave_match)
    PointPause --> Ended: forfeit (leave_match)

    Countdown --> Paused: a player's socket drops
    Serve --> Paused: a player's socket drops
    Rally --> Paused: a player's socket drops
    PointPause --> Paused: drop (only holds the pause)
    Paused --> Countdown: player back in 10 s (new serve, score kept)
    Paused --> PointPause: drop was in the point pause, rest of pause runs
    Paused --> Ended: 10 s ran out, opponent wins (timeout)
    Ended --> [*]: match_end sent, see diagram 15
```

Who serves: first server random, then alternates every 2 points (whole game).
First to 11, win by 2, no upper limit. A forfeit can happen in any phase except
paused (a leave during the pause is handled when play resumes or the grace ends).

Open question: the docs do not say whether `match_end` waits for the 1.0 s pause
after the winning point. This diagram assumes it does (diagram 22).

---

## 13. The match loop: one asyncio task per match  [planned: 3.1 to 3.5]

```
every 1/60 s (fixed step; wall-clock never enters physics):

  Match task
    │  1. apply queued inputs     ◄── move{dir}, swing  (from /ws; P2 dir flipped)
    │  2. move paddles (dir x 100 x dt), clamp to 7..93
    │  3. set swinging flags (window open at end of step)
    │  4. move ball; if it crossed a paddle line this step:
    │        returned?  = moving toward paddle
    │                     AND swing window open at crossing time t_c
    │                     AND |x_c - paddle_x| <= 10
    │        yes ─► new velocity (angle = offset x 55 deg,
    │               speed x 1.08 x (1 + 0.10q), cap 200) ─► event "hit"
    │        no  ─► ball carries on past the line
    │  5. point check (end edge / side edge / unreturned crossing)
    │        ─► event "point" ─► score, serving, win check
    │  6. return (new state, events)            physics/ stops here: pure
    ▼
  match loop (network side)
    ├─ every 2nd step ─► send `state` to the TWO players only (about 30 Hz)
    ├─ each hit event ─► send `hit` to both, immediately
    ├─ point event    ─► send `point`
    ├─ win / forfeit  ─► send `match_end`
    └─ socket dropped ─► phase = paused, one `state`, `opponent_status`
                         {connected false, grace 10}; no more state until resume

  phases: countdown ─► `countdown{n}` once a second (3, 2, 1) while state shows
          phase countdown; serve ─► ONLY the serving player's swing launches the
          ball, and after 10 s it launches by itself; a swing in any other phase
          just starts the window and cooldown. Player 1 is the inviter, and a
          rematch keeps the sides.

Swing state machine (per paddle), stored as ONE value: swing start time
   Ready ──swing──► Window (0.150 s) ──► Cooldown (until 0.300 s) ──► Ready
   swings during Window or Cooldown are ignored (not queued)

Client side, in parallel  [planned: Epic 4]
   keydown/up ─► send move{dir} only when it CHANGES   (space ─► swing)
   own paddle: predicted at once, gently corrected to server position
   opponent + ball: interpolated between state snapshots, never predicted
   player 2: whole picture turned 180 degrees (x→100-x, y→150-y)
   hit message ─► ball squash 60 ms + white ring + paddle nudge
```

---

## 14. Physics geometry and scoring  [planned: 3.1 to 3.4]

The server view (same for everyone; player 2's client turns it 180 degrees):

```
   x=0                      x=100
 y=0 ┌──────────────────────────┐   ◄── end edge (P2's end)
     │                          │
     │                          │
y=15 │ ─ ─ ─ ─ paddle ─ ─ ─ ─ ─ │   ◄── P2 paddle line (P2 defends the TOP)
     │       [====P2====]       │        paddle x clamped to 7..93
y=23 │           ●              │   P2's serve ball, 8 in front of its line (by symmetry)
     │                          │
     │                          │   ball: pure 2D, radius 2.5, serve speed 80 u/s
     │                          │
y=127│           ●              │   P1's serve ball, 8 in front of its line (spec example 10)
y=135│ ─ ─ ─ ─ paddle ─ ─ ─ ─ ─ │   ◄── P1 paddle line (P1 defends the BOTTOM)
     │       [====P1====]       │        P1 is the inviter; a rematch keeps the sides
y=150└──────────────────────────┘   ◄── end edge (P1's end)
      x<0 or x>100 = side edge: no bounce, the ball is out
      only the SERVING player's ball is held; both are drawn for reference
```

Crossing and return (one physics step, ball moves (x0,y0) → (x1,y1), line L):

```
 y0 and y1 on opposite sides of L?  ── no ─► nothing to judge this step
        │ yes
        ▼
  f   = (L - y0) / (y1 - y0)          fraction of the step when it crosses
  x_c = x0 + f (x1 - x0)              where it crosses
  t_c = t + f dt                      when it crosses
        │
        ▼ returned only if ALL THREE:
   1. moving TOWARD that paddle's end  (down for P1, up for P2)
   2. swing window open at t_c         (start <= t_c < start + 0.150)
   3. |x_c - paddle_x| <= 10
        │
   yes  ▼                                             no ▼
  offset o = clamp((x_c - paddle_x)/10, -1, 1)     ball carries on past the
  angle  θ = o × 55°                               line, marked "missed"
  q      = (t_c - swing_start) / 0.150
  speed  = min(200, 1.08 × (1 + 0.10 q) × speed)
  vx = speed sin θ ;  vy = ∓ speed cos θ  (P1 up, P2 down)
  ball covers the rest of the step, (1-f) dt, in the new direction
```

Who gets the point:

```
 after step 4, is the ball centre off the table?
   (y <= 0 or y >= 150 : end edge      x < 0 or x > 100 : side edge)
        │
        ├─ it already crossed the defender's line UNRETURNED ("missed")
        │       └─► point to the player who HIT IT LAST (server, if a serve)
        │           — wherever it leaves the table
        │
        └─ not crossed yet, left by a SIDE edge
                └─► point to the player who did NOT hit it last (shot was out)

 (a ball cannot reach an end edge without first crossing a paddle line)

 forfeit / 10 s reconnect timeout ─► point (and match) to the other player

 after a point: ball stops, `point` sent, 1.0 s pause, paddles keep positions
 win check: >= 11 points AND lead >= 2 (no upper limit) ─► match_end
 serve passes to the other player every 2 points, counted over the whole game
```

Swing timing (the single stored value is the swing START time):

```
 time ─►  start        start+0.150           start+0.300
          ├── Window ───┼──── Cooldown ───────┤ Ready ─►
          │ hits OK     │ swings ignored      │ new swing accepted
          │ swinging    │                     │
          │ flag true   │ flag false          │
 q: 0 ───────────────► 1  (later in the window = faster return, up to +10%)
```

### 14.1 Lag compensation  [planned: 6.7, only if story 6.6 shows it is needed]

```
v1 (today's plan): a swing is judged against the server's own clock and the
   ball position the server has now.

if story 6.6 fails (fewer than 8 of 10 swings return the ball with 100 ms of
added delay each way):
   server keeps a short buffer of recent ball positions
   swing arrives ─► find where the ball was when the key was pressed
                 ─► judge the return against that position
```

---

## 15. Game over, rematch and leaving  [planned: 3.6, 3.7]

```
match_end {winner, reason: score | forfeit | timeout, score}
      │   both players stay `playing` (cannot be invited)
      ▼
 Game-over popup ─────────────────────────────────────────────────────
   │
   ├─ I send rematch ──► opponent gets rematch_update "offered"
   │       ├─ opponent also sends rematch ─► NEW match, same sides, 0-0
   │       ├─ 20 s pass ─► rematch_update "expired" to both   (what happens next: diagram 22)
   │       └─ opponent leaves ─► rematch_update "left"
   │
   ├─ I send leave_match ─► I become idle, lobby broadcast,
   │                        opponent gets rematch_update "left"  (no match_end)
   └─ my socket drops while popup open ─► counts as leaving (same as above)

leave_match DURING a live match = forfeit:
   opponent gets match_end reason "forfeit" and wins; I am idle at once;
   opponent stays `playing` until they leave the popup.

leave_match when in neither match nor popup ─► error not_in_match, no change.

Returning after a timeout loss (within 60 s, same token):
   welcome(resumed false) + the same match_end ─► informational popup,
   player idle at once, Back to lobby needs no leave_match, no rematch.
   After 60 s or a server restart: welcome(resumed false), no match_end ─►
   client (which stored in_match) goes to the lobby and shows one notice.
```

---

## 16. Reconnect and duplicate sessions  [planned: Epic 5]

```mermaid
sequenceDiagram
    participant P as Dropping player
    participant S as Server
    participant O as Opponent

    Note over P,S: socket drops mid-match
    Note over S: a silent drop (no pong for 8 s) is treated the same, so the opponent sees the overlay within about 11 s
    Note over S: if both players drop, each gets the same 10 s, and if neither returns the match is closed and both are removed
    S->>S: phase = paused, current point cancelled, start 10 s timer
    S-->>O: state (phase paused)
    S-->>O: opponent_status {connected false, grace 10}
    P->>S: new socket, hello {name, color, session_token}
    alt token known and within 10 s
        S-->>P: welcome {resumed true}
        S-->>P: match_start
        S-->>P: state
        S-->>O: opponent_status {connected true}
        Note over S: 3-2-1 countdown, new serve, same score
    else 10 s expire first
        S-->>O: match_end {winner O, reason timeout}
        Note over S: keep result 60 s, player idle
    end

    Note over P,S: same token from a SECOND tab
    P->>S: hello {same token}
    S-->>P: (old socket) error session_replaced, closed
    Note over S: newest connection takes the seat, no name_taken
    P->>S: hello {no token, name in use}
    S-->>P: error name_taken

    Note over P,S: server restarted or scaled to zero
    P->>S: hello {unknown token}
    S-->>P: treated as a NEW join (welcome resumed false)
```

---

## 17. Client (React) architecture  [planned: Epic 4]

```
index / App
  │
  ├─ Connection context ── one WebSocket to VITE_WS_URL (a build variable),
  │                        retry with backoff, reads/writes sessionStorage
  │                        (token, name, color, in_match)
  │
  ├─ State (hooks + Context, no extra library):  screen, players, invite, match
  │
  └─ Current screen (chosen from the state that server messages update)
        Connecting ─ NameEntry ─ Lobby ─ IncomingInvite (popup)
        Waiting ─ Match (canvas, requestAnimationFrame) ─ Reconnecting (overlay)
        GameOver (popup)          "rotate your device" in landscape on phones

message in (welcome, lobby, invite_*, match_start, state, hit, point,
            opponent_status, match_end, rematch_update, error, ping)
      ─► update state ─► screen changes / canvas redraw
user input (Join, Invite, Accept, arrows, space, touch halves, swing button)
      ─► message out (hello, invite, invite_response, move, swing, rematch,
                      leave_match, pong)

Pure logic (own-paddle easing, held-key handling) sits in plain modules with
Vitest tests, run in CI. The names here (Connection context, Current screen)
are illustrative: the docs fix the approach (hooks and Context), not the names.
```

---

## 18. Client screens in detail  [planned: Epic 4, from the UI Specification]

The numbers in the boxes are the UI Specification's screen numbers, not the order
of the flow.

```
                      ┌──────────────┐
   page load ────────►│ (stored      │── yes ─► Connecting (resume)
                      │  session?)   │
                      └──────┬───────┘
                             │ no
                             ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 2 NAME ENTRY   name field (focused, Enter submits), 6 color swatches,         │
│                "Join lobby" (disabled while empty), controls hint             │
│                errors under the field: name_taken invalid_name lobby_full     │
│                not_joined (field keeps its text)                              │
└───────────────┬─────────────────────────────────────────────────────────────┘
        Join lobby │ opens the socket (nothing connects before this)
                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 1 CONNECTING   spinner, "Connecting, attempt n", retry 1 s growing to 10 s    │
│                after 12 failures: "can't reach the server" + Try again        │
│                no auto-reconnect after session_replaced / rate_limited /      │
│                idle_timeout (message + Rejoin) / Leave                        │
└───────────────┬─────────────────────────────────────────────────────────────┘
      welcome    │                   hello refused ─► back to NAME ENTRY + error
                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ 3 LOBBY   header: wordmark, your name pill, Leave                             │
│           list: your row first (marked "(you)"), others in server order       │
│           statuses with a word + icon: Available / Playing a match /          │
│           Answering an invite / Sending an invite                             │
│           Invite button only on Available rows                                │
│           empty: "No one else is online yet."   notices last 4 s              │
└───┬───────────────────────────────────┬─────────────────────────────────────┘
    │ press Invite (sends `invite`)     │ invite_incoming arrives
    ▼                                   ▼
┌───────────────────────────┐   ┌──────────────────────────────┐
│ 5 WAITING (popup)         │   │ 4 INCOMING INVITE (popup)    │
│ spinner, "Waiting for X", │   │ countdown ring from          │
│ countdown from            │   │ expires_in, Decline | Accept │
│ invite_sent.expires_in    │   │ no keyboard shortcuts        │
│ [Cancel invite]           │   └───┬─────────────┬────────────┘
└───┬───────────┬───────────┘       │Accept       │Decline, or server sends
    │cancel /   │match_start        │(match_start)│invite_update: popup closes
    │declined / │                   │             ▼
    │expired    │                   │           LOBBY (no notice for the invitee)
    ▼           ▼                   ▼
  LOBBY   ┌────────────────────────────────────────────────────────────────┐
 (notice) │ 6 MATCH   table (scaled = table px height / 150, 2:3 shape),    │
          │ score panel (score pops 150 ms), "Your serve"/"X serves",       │
          │ key caps; P2 picture turned 180°; 3-2-1 over the table          │
          │ "Point: Name" label 1 s    phone: top bar + controls area +     │
          │ Swing button (disabled during 0.3 s cooldown)                   │
          └──────┬──────────────────────┬───────────────────────────────────┘
   opponent drops │                      │ match_end
                  ▼                      ▼
   ┌──────────────────────────┐   ┌──────────────────────────────────────┐
   │ 7 OPPONENT RECONNECTING  │   │ 8 GAME OVER (popup)                  │
   │ amber spinner, countdown │   │ "X wins", score, reason line         │
   │ from opponent_status.    │   │ [Back to lobby] sends leave_match    │
   │ grace; no button         │   │ [Rematch] → "Waiting for X" (disabled)│
   │ connected ─► back to 6   │   │ offered: "X wants a rematch"         │
   │ match_end ─► 8 GAME OVER │   │ expired: only Back to lobby          │
   └──────────────────────────┘   │ returned-after-timeout: only Back to │
   MY socket drops ─► CONNECTING   │ lobby, and it sends NO leave_match   │
                                   └───────────────┬──────────────────────┘
                                                   ▼ LOBBY (or a new MATCH on rematch)

 From the LOBBY, the Leave button ─► NAME ENTRY (socket closed, no auto reconnect).

 9 MATCH ON A PHONE (390x844 portrait): hold left/right half = move, release =
   move 0, Swing button = swing. Landscape shows "rotate your device".
```

---

## 19. Test fixture chain  [built]

```
pytest.ini: testpaths = tests, pythonpath = .

                      tests/conftest.py
                        client fixture  (function scope: one per test)
                        with TestClient(app, headers={"origin": DEFAULT_ORIGIN}):
                            yield test_client
                        └─ the `with` gives ALL connections one shared event loop
                           (so a broadcast from one socket's handler can reach another)
                                   │ used by tests in tests/web/
                                   ▼
                      tests/web/conftest.py
                        fresh_lobby  (autouse: runs for every test in web/)
                        app.state.config = Config()
                        app.state.lobby  = Lobby(config)
                        └─ NO monkeypatch on app.state (pytest 9.2 deletes the attribute)

 test in tests/web/   ──► client.websocket_connect("/ws") ─► real ws.py ─► fresh Lobby
 test in tests/lobby/ ──► Lobby(Config()) directly, no app, no sockets:
                            fake senders (RecordingSender, FailingSender)
                            asyncio.run(lobby.broadcast()) for the async method
 test in tests/protocol/ ► pure: parse, messages, field tables
 test in tests/ (config) ► pure: Config defaults

 Rule for hangs: a websocket test with no reply HANGS (no timeout in the client).
 Run such tests under subprocess.run(..., timeout=N).
```

TDD loop per sub-step: write the test, run it, see it **fail for the right reason**
(Red), write the smallest code that passes (Green), run `pytest` and `ruff check`,
tidy (Refactor).

---

## 20. Infrastructure and delivery pipeline  [planned: Epic 6]

### 20.1 Pipeline at a glance: pull request and merge

```
Pull request                                    Merge to main
────────────                                    ─────────────
ruff                                            build server image
server tests (pytest)                             tag = commit SHA
client tests (Vitest)                             push ─► GitHub Container Registry
client build                                           │
terraform plan (always starts; exits at once           ▼
   when no infra files changed)                 terraform apply  (OIDC sign-in,
      │                                            image tag = SHA, state in HCP)
      ▼                                                │
 any check fails ─► merge blocked                      ▼ output: Container App wss:// URL
 (branch protection on main)                    build client with VITE_WS_URL = that URL
                                                       │
                                                       ▼ token read by Azure CLI (not stored)
                                                deploy to Static Web Apps
                                                       │
                                                       ▼
                                                verification (6.6): socket keeps replica
                                                awake, wss works from the SWA origin,
                                                smoke test, load test, 100 ms lag play

Any failed step stops everything after it. Concurrency: runs queue, never overlap.
Stored secrets: only the HCP Terraform token. No Azure keys anywhere.
```

### 20.2 Terraform layout

Proposed layout (story 6.2 leaves this to decide; this follows the standing
`envs/` convention):

```
infra/
├── modules/                     all reusable logic, each exactly 3 files
│   ├── <module>/main.tf         every resource for that scope
│   ├── <module>/variables.tf    inputs
│   └── <module>/outputs.tf      exports ("# (none)" if nothing)
└── envs/
    ├── dev/   main.tf  backend.tf  terraform.tfvars (NOT committed; example is)
    └── prod/  same shape. Only VALUES differ between envs, never structure.
 .terraform.lock.hcl is committed.
```

### 20.3 Resources and how they depend on each other (no cycle)

```
 Resource group ───────┬──────────────────────────────┐
       │               │                              │
       ▼               ▼                              ▼
 Log Analytics ─► Container Apps        Static Web App (Free)
 workspace        environment                  │ output: default address
                       │                       │
                       ▼                       │
                  Container App ◄──────────────┘
                  0.25 vCPU / 0.5 GiB, min 0 max 1 replica, HTTP ingress
                  image  = ghcr.io/<repo>:<var.image_tag = commit SHA>
                  env    ALLOWED_ORIGINS = SWA address + localhost
                       │ output: wss:// address
                       ▼
                 (not fed back into Terraform: the pipeline passes it to the
                  client BUILD as VITE_WS_URL, after apply)

 State: HCP Terraform workspace, Local execution mode (HCP only stores state)
 Budget: 1 US dollar, email at 50% and 100% (6.5). Logs: Container Apps logs only.
```

### 20.4 GitHub OIDC trust chain (no Azure secret stored anywhere)

```
 GitHub Actions job
   permissions: id-token: write
        │ 1. asks GitHub for a short-lived ID token
        ▼
 GitHub OIDC issuer ── token claims "subject" = this repo + (main branch | pull request)
        │ 2. job presents token to Microsoft Entra
        ▼
 Entra app registration with a FEDERATED CREDENTIAL that trusts exactly that subject
        │ 3. Entra issues an Azure access token
        ▼
 Azure, roles only on the game's resource group
   ids (subscription, tenant, client) live in repository VARIABLES (not secret)
   the one stored secret: HCP Terraform API token
```

### 20.5 Rules around the pipeline

- Branch protection: the pull request checks (ruff, pytest, Vitest, the client
  build and terraform plan) are required on `main`. A failing check blocks the
  merge.
- The plan job always starts and exits at once when no infrastructure files
  changed, so a required check is never left pending.
- A failed step stops every later step. A concurrency group queues runs, so two
  applies never overlap.
- Optional extras from the standing template (gitleaks, bandit, checkov, trivy)
  are not in story 6.3. Decide and record later.

### 20.6 Container image (story 6.1)

```
single-stage python:slim, requirements first (layer cache), then app code,
non-root user, .dockerignore (.venv, caches), ONE uvicorn worker
(two workers = two separate lobbies), listens on 0.0.0.0, no secrets,
settings from env vars (ALLOWED_ORIGINS, connection cap).
```

### 20.7 Deployment verification (story 6.6)

```
after a successful deploy, in this order (the scripts send an allowed Origin):
  1 idle socket for about 10 minutes ──► does the replica count stay at 1?
        no ─► decide the fix then (candidate: client GET /health every ~20 s)
  2 browser on the Static Web Apps address ──► can it open wss:// with the
    origin check on?   no ─► fallback: serve the client from the container
  3 smoke script ──► 2 test clients join, invite, accept, play one point, exit 0
  4 visit while scaled to zero ──► Connecting screen, then the game loads;
    write the wake time down
  5 load test ──► 10 matches (20 clients) for 5 minutes: CPU under about 70%
    and state messages about every 33 ms; set the connection cap from the result
  6 lag play ──► 100 ms added each way; at least 8 of 10 swings return the ball
    fewer ─► build story 6.7 before release
```

---

## 21. Story dependency map

Taken from each story's "Needs" line. `A ─► B` means B needs A.

```
Epic 1   1.1 ─► 1.2 ─► 1.3 ─► 1.4 ─► 1.5
                  └──► 1.6 (origin check, needs only 1.2)

Epic 2   1.4 ─► 2.1 ─► 2.2 ─► 2.3 ─► 2.4 ─► 2.5      (2.5 also needs 1.5)

Epic 3   3.1 ─► 3.2 ─► 3.3 ─► 3.4 ─► 3.5 ─► 3.6 ─► 3.7
         (3.1 needs 2.2 only for the match config; the physics code itself
          needs nothing and can start any time. 3.5 also needs 2.2.)

Epic 4   4.1 (needs 1.3, 1.5) ─► 4.2 ─► 4.3 (also 1.4) ─► 4.4 (also 2.1-2.5)
         4.1 + 3.5 ─► 4.5 ─► 4.7 ─► 4.8 (also 3.3) and 4.9
         4.5 + 3.6 + 5.2 ─► 4.6

Epic 5   3.5 + 3.6 + 1.5 ─► 5.1 ─► 5.2 (also 4.5, 4.6) and 5.5 (also 4.1)
         1.3 + 5.1 ─► 5.3        1.2 + 1.3 ─► 5.4

Epic 6   (after the "playable locally" checkpoint)
         6.0 (no deps) ─┐
         1.1-1.6 ─► 6.1 ┼─► 6.2 ─► 6.5
                        │    └────┐
                        └─► 6.3 ──┴─► 6.4 ─► 6.6 ─► 6.7 (only if 6.6's lag check fails)

Done: 1.1  1.2  1.3  1.6        In progress: 1.4 (steps 1-3 done, step 4 next)
```

---

## 22. Open questions in the source docs

Not decided here. Each needs a decision by you, then the docs and this file agree.

1. **Rematch expiry.** The Solution Design says an unanswered 20 s rematch offer
   ends with "both return to the lobby". The UI Specification and story 3.6 say
   both get `rematch_update` "expired" and the popup stays, with only Back to
   lobby left. Diagram 15 follows neither.
2. **Circular story dependency.** Story 4.6 needs 5.2 (for the lost-seat case)
   and story 5.2 needs 4.6. One of the two links has to go, or the lost-seat part
   of 4.6 moves into 5.2.
3. **Win timing.** The Physics Specification does not say whether `match_end`
   is sent at once after the winning point or after the 1.0 s point pause.
   Diagram 12 assumes after the pause.
4. **Who owns matches** and how a `move` or `swing` reaches a match task is not
   decided (story 3.5). Diagrams 1, 6 and 13 show it loosely.
5. **`pong` before `hello`.** Today it gets `not_joined`. Story 1.5 should say
   whether that stays.
6. **Invite edge cases.** `no_invite` for an `invite_response` or `invite_cancel`
   with nothing pending is inferred, not written in a story.
