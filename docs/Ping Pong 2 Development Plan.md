# Multiplayer Ping Pong: Development Plan

Dec 12, 2026 (updated Dec 13, 2026) · @Mike

The build is six epics, each a working slice you can run and check before the next starts. Every story below has acceptance criteria written so it can be tested.

## Plan at a glance

| Epic | Delivers | Needs | Stories |
|---|---|---|---|
| 1. Server foundation and lobby | Python server, WebSocket connection, join with name and color, live list of online players | none | 6 |
| 2. Invite flow | Send, accept, decline, cancel and expire invites, with status changes | 1 | 5 |
| 3. Match engine | Server-side physics, swing, scoring, serve rules and game over | 2 | 7 |
| 4. React client | All nine screens, keyboard and touch controls, canvas rendering with the art | 1 (lobby screens), 2 (invite screens), 3 (game view) | 9 |
| 5. Reconnect and edge cases | Session resume, disconnects, duplicate sessions, input limits, restart message | 3 and 4 | 5 |
| 6. Azure deployment and CI/CD | Docker image, Terraform, GitHub Actions, budget alert, deployment checks | 3 (6.1 can be tried locally earlier; the rest after the game is playable locally) | 7, plus 1 only if needed |

Epics 1 to 3 build the server and can be tested with a small script and no screens. Epic 4 starts once Epic 1 works, so the lobby screens can be built while the match engine is still in progress; the invite screens need Epic 2 and the match view needs Epic 3.

## Working agreements

Every story is built in small steps, test first (Red, Green, Refactor). Before any code, we agree what the step does and why. You write the code for the step and run the test; code is produced for you only when you ask for it. No story is generated in one piece. When we start a story it gets its own file in `stories/` with background, steps and checkboxes, and `stories/README.md` tracks progress across all stories.

A story is done when:

- every acceptance criterion passes, by an automated test where the logic is pure (physics, rules, state machines) and by a short manual check where it is not (screens, deployment)
- `ruff` passes on the server code and the server tests pass with `pytest` and the client tests with Vitest
- the doc's message protocol table still matches the code
- anything left undone is written down as a new story, not left in a comment

## Local first

Everything is built and checked on your own machine before anything touches Azure. Epics 1 to 5, and story 6.1 (the container), need no Azure account. The Azure work (6.0 and 6.2 to 6.6) starts only when the game is playable locally.

How to run it locally:

- Server: start Uvicorn from the `server` folder on port 8000, with the allowed-origins setting (story 1.6) including `http://localhost:5173`.
- Client: `npm run dev` in the `client` folder opens `http://localhost:5173`, with `VITE_WS_URL` set to `ws://localhost:8000/ws`. Locally it is plain `ws://`, because there is no certificate.
- Two players: open two separate browser tabs or windows. Do not duplicate a tab, because that copies the stored session and the server would replace one of them with `session_replaced`.
- Automated checks: `pytest` for the server and `npm test` (Vitest) for the client. Scripts that play a match, such as the smoke test in story 6.6, take the server address as a setting, so they run against `http://localhost` first.
- Container: story 6.1 builds and runs the image locally with `docker run`.

Checkpoint, "playable locally": Epics 1 to 5 are done, two browsers play a full match, a dropped connection resumes, and the input limits work. Only then start 6.0.

What can only be checked on Azure: scale to zero and the cold-start wake time, whether an open socket keeps the replica awake, a browser on the Static Web Apps address reaching the `wss://` address with the origin check on, OIDC sign-in, the Terraform apply and the pipeline, the free-tier usage and budget alert, CPU limits at 0.25 vCPU (local numbers will differ), and the final connection cap.

Story format: **As a** player, **I want** something, **so that** a reason. Criteria use Given / When / Then. Messages named in the criteria are those in the Message protocol section of the solution design.

## Epic 1: Server foundation and lobby

Goal: players can connect, pick a name and color, and see each other online. Checked with a small Python test client; no screens yet.

### 1.1 Project skeleton

**As a** developer, **I want** a runnable server project with tests and linting, **so that** every later story starts from a working base.

- Given a fresh clone, when I run `pip install -r requirements.txt` and start Uvicorn, then `GET /health` returns 200 with `{"status": "ok"}`.
- Given the repo, when I run `pytest`, then at least one test runs and passes.
- Given the repo, when I run `ruff check`, then it reports no errors.
- The layout separates the web layer, the lobby, the match code and the pure physics module, so physics can be tested without a server. It lives in one repository with server, client, infra and .github/workflows folders.
- Steps and checklist: [stories/1.1-project-skeleton.md](stories/1.1-project-skeleton.md).

### 1.2 WebSocket endpoint and message models

**As a** client developer, **I want** one WebSocket endpoint with typed messages, **so that** both sides agree on the protocol.

- Given the server is running, when a client connects to `/ws`, then the connection is accepted.
- Given a connected client, when it sends JSON with a known `type` and valid fields, then it is parsed into the matching Pydantic model.
- Given a connected client, when it sends invalid JSON, an unknown `type` or missing fields, then it receives `error` with code `bad_message` and the connection stays open.
- The message models match the Message protocol tables in the solution design.

### 1.3 Join the lobby

**As a** player, **I want** to join with a name and a paddle color, **so that** others can see and invite me.

- Given a connected client, when it sends `hello` with a valid name and a palette color, then it receives `welcome` with a `player_id` and a `session_token`.
- The `welcome` message also carries `rules` (points to win and win margin), so the lobby and invite texts can show the real rules before any match starts.
- Given a name already used by an online player (compared without regard to case), when a second client sends `hello` with it, then it receives `error` with code `name_taken` and is not added to the lobby.
- Given a name that, after the server trims it and collapses repeated spaces, is empty, has no letter or digit, is longer than 16 characters, or contains characters other than letters, digits, spaces, hyphens and underscores, then `hello` is refused with `error` code `invalid_name`. Letters are ASCII in v1, and uniqueness compares the cleaned name.
- Given a color that is not one of the six palette IDs, then the server uses red, the default, and does not store the value it was sent.
- Given a client that has not sent `hello`, when it sends any other message, then it receives `error` with code `not_joined` and nothing changes.

### 1.4 Live lobby list

**As a** player, **I want** to see who is online and their status, **so that** I know whom I can invite.

- Given players are online, when a player joins, leaves or changes status, then every connected player receives a `lobby` message with the full list of player_id, name, color and status.
- Given a new player has just joined, then their first message after `welcome` is the current `lobby` list, which includes themselves.
- Statuses are one of `idle`, `inviting`, `invited` and `playing`.
- Given four players online, then each receives all four entries and no data about matches in progress other than the status.

### 1.5 Heartbeat and disconnect cleanup

**As a** player, **I want** people who closed their browser to disappear from the lobby, **so that** I do not invite someone who is gone.

- Given a connected player, then the server sends `ping` about every 15 seconds in the lobby and every 3 seconds during a match, and expects `pong`. After match_end is sent, the 15-second rate applies again.
- Given a player who is not in an active match (in the lobby, or at the game-over popup) sends nothing but `pong` for 10 minutes, then the server closes the socket with `error` code `idle_timeout` and removes the player, and everyone receives an updated lobby list; an opponent at the popup receives `rematch_update` with status `left`. A player in an active match is exempt. A test with a controllable clock covers this.
- Given a player who does not answer within 30 seconds, or whose socket closes, then they are removed from the lobby and everyone receives an updated `lobby` list.
- Given a lobby player disconnects, then there is no grace period: they are removed at once. (The 10-second grace applies only during a match; see Epic 5.)
- A test starts two clients, closes one, and checks the other sees the list shrink.

### 1.6 Origin check

**As the** owner, **I want** the server to accept only my site, **so that** other pages cannot open sockets to it.

- Given the allowed origins are the production site and `http://localhost:5173`, when a browser connects with another `Origin` header, then the connection is refused.
- Given a connection from an allowed origin, then it is accepted.
- Given a connection with no `Origin` header, then it is refused. The test client, the smoke test and the load test send an allowed `Origin` header.
- The allowed origins come from an environment variable, not from code.
- Static Web Apps preview environments are not allowed.

## Epic 2: Invite flow

Goal: one player can invite another, who can accept, decline or let it expire. Checked with two test clients.

### 2.1 Send an invite

**As a** player, **I want** to invite someone who is available, **so that** we can start a match.

- Given two idle players A and B, when A sends `invite` with `to` set to B, then A's status becomes `inviting`, B's becomes `invited`, and B receives `invite_incoming` with A's id, name and `expires_in` of 15, and A receives invite_sent with to set to B and expires_in of 15.
- Given a player is not idle (`inviting`, `invited` or `playing`), when someone invites them, then the sender receives `error` with code `player_busy` and nothing changes.
- Given A is already `inviting`, when A sends another `invite`, then it is refused with `player_busy`. A player has at most one outgoing invite.
- Given A invites themselves or an id that does not exist, then A receives an `error` with code `invalid_target` and nothing changes.
- Every status change produces a new `lobby` message to everyone.

### 2.2 Accept an invite

**As an** invited player, **I want** to accept, **so that** the match starts.

- Given B has a pending invite from A, when B sends `invite_response` with `accept` true, then both players' statuses become `playing` and both receive `match_start`.
- `match_start` includes the opponent, `your_side`, `your_color`, `opponent_color` and the `config` with table size, timings, points to win, win margin and countdown. your_side is 1 or 2, and player 1 defends the bottom end. The inviter is player 1 and the invitee is player 2; a rematch keeps the same sides.
- Given a response that names a player who has not invited B, or an invite that has already ended, then it is ignored with an `error` with code `no_invite` and nothing changes.

### 2.3 Decline an invite

**As an** invited player, **I want** to decline, **so that** I can carry on without playing.

- Given B has a pending invite from A, when B sends `invite_response` with `accept` false, then A receives `invite_update` with status `declined`.
- After a decline, A and B are both `idle` again and a new `lobby` message is sent.

### 2.4 Cancel an invite

**As an** inviter, **I want** to withdraw my invite, **so that** I am not stuck waiting.

- Given A has an outgoing invite to B, when A sends `invite_cancel`, then B receives `invite_update` with status `cancelled` and B's popup can close.
- After a cancel, A and B are both `idle`.
- Given A has no outgoing invite, when A sends `invite_cancel`, then nothing changes.

### 2.5 Invite expiry and disconnects

**As a** player, **I want** old invites to clear themselves, **so that** nobody is left in a stuck state.

- Given an invite is not answered within 15 seconds, then both players receive `invite_update` with status `expired` and return to `idle`.
- Given the inviter disconnects while the invite is pending, then the invite is cancelled and the invitee's popup closes.
- Given the invitee disconnects while the invite is pending, then the inviter receives `invite_update` with status `cancelled` and returns to `idle`.
- Given two players invite the same third player at nearly the same moment, then the first invite processed wins and the second sender receives `player_busy`.
- A test with a controllable clock checks the 15-second expiry without waiting in real time.

## Epic 3: Match engine

Goal: two test clients can play a full match on the server. The physics is a pure Python module, tested without any network. Numbers and rules come from the Physics Specification, which builds on the Game spec values table in the solution design.

### 3.1 Physics core

**As a** developer, **I want** ball and paddle movement in a pure module, **so that** I can test the game rules without a server.

- Given a ball with a velocity, when the simulation steps at 60 Hz (a step of 1/60 s), then its position moves by velocity times the step.
- Given a paddle with direction -1, 0 or 1, then it moves at 100 units/s and is clamped so it stays inside the table width. A direction sent by a client is as seen on its own screen, so the match layer flips it for player 2 before moving the paddle.
- The module imports nothing from the web layer, and a test runs it with no event loop.
- Table size, speeds and timings are read from one config object, not written into the functions.
- Given a match starts, then both paddles are at x = 50, and they keep their positions between points.

### 3.2 Swing window and cooldown

**As a** player, **I want** a swing to have a short hit window and then a pause, **so that** timing matters.

- Given a paddle that is not in cooldown, when `swing` arrives, then a 150 ms hit window opens and the paddle is marked as swinging.
- Given a swing started at time t, then the paddle cannot start another until t plus 300 ms.
- Given `swing` arrives during the cooldown, then it is ignored and costs nothing more.
- A swing with no ball in reach has no other effect and no penalty.
- Given a `swing` arrives in the countdown, serve, rally or point pause phase, then it starts a window and cooldown as usual; only the serving player's swing in the serve phase also launches the ball (story 3.4). Nothing is processed while the match is paused.

### 3.3 Hit detection and return

**As a** player, **I want** to return the ball when I time my swing well, **so that** the rally continues.

- Given the ball reaches a paddle's line while that paddle's window is open and the ball is within 10 units of the paddle's centre across the table, then the ball is returned toward the other side.
- Given the window is closed, or the ball is further than the reach, then the ball is not returned.
- Given a ball is returned, then both players receive `hit` with the player who hit it, the contact x and y and the new speed, sent when the return happens and not with the next `state`.
- The window and cooldown are judged by comparing times with the swing start time, not by timers that tick (see the Physics Specification), so a crossing at 1.149 s after a swing at 1.000 s counts even when the window closes within the same step.
- The return angle depends on where the ball meets the paddle: centre sends it straight, an edge sends it at a wider angle, up to a set limit (55 degrees from straight). The wide angle is a deliberate risk: from a paddle at the centre of the table only a hit within about 4 units of the paddle centre keeps the ball on the table.
- Each return multiplies the ball speed by 1.08, starting at 80 units/s and capped at 200 units/s. A well-timed swing adds up to 10% more: the bonus grows evenly from 0 when the ball crosses just as the swing starts to 10% when it crosses as the 150 ms window closes (see the Physics Specification).
- Tests cover: hit at centre, hit at edge, window just open, window just closed, a ball moving fast enough to skip past the line in one step, a crossing in a step in which the window closes, the timing bonus at the start, middle and end of the window and at the speed cap, and a `hit` message for each return.

### 3.4 Serve, points and winning

**As a** player, **I want** clear scoring rules, **so that** every match ends fairly.

- Given a serve, when the serving player sends `swing`, then the ball launches toward the opponent at 80 units/s. If the serving player has not swung after 10 seconds, the ball launches by itself.
- Given the ball passes a paddle's line without a return, then it carries on, and the player who hit it last scores the point wherever the ball leaves the table (for an unreturned serve, that is the server).
- Given the ball leaves the table through a side edge before it crosses the defender's paddle line, then the player who did not hit it last scores. (See the Physics Specification.)
- Given a point, then both players receive `point` with the winner and the new score, followed by a 1.0 s pause before the next serve.
- The serve passes to the other player every 2 points.
- A player wins at 11 or more points with a lead of at least 2; a test covers 11-9, 11-10 (play continues) and 14-12.

### 3.5 Match loop and updates

**As a** player, **I want** my match to run smoothly and separately from others, **so that** play is fair.

- Given a match starts, then a 3-second `countdown` (3, 2, 1) runs before the first serve, with countdown sent once a second while state shows phase countdown.
- Given a match is in progress, then the server steps physics at 60 Hz and sends `state` about 30 times a second to the two players only.
- `state` carries the time, ball position, both paddles (position and swinging flag), score, who is serving and the phase (countdown, serve, rally, point pause or paused; on a pause one state with phase paused is sent, then none until play resumes).
- Given two matches run at once, then each has its own state and task, and a message in one never reaches the other match's players.
- A test runs two matches together and checks that scores and positions stay separate.

### 3.6 Game over and rematch

**As a** player, **I want** to see the result and choose what happens next, **so that** I can play again or leave.

- Given a win condition is met, then both players receive `match_end` with the winner, the final score and reason `score`.
- Given both players send `rematch`, then a new match starts with the same two players and the score at 0-0.
- Given only one player sends `rematch` and the other leaves, then the waiting player is told the opponent left and the player who left becomes idle; the waiting player stays playing until they go back to the lobby.
- Given one player sends `rematch`, then the other receives `rematch_update` with status `offered`, and an unanswered offer ends after 20 seconds with `rematch_update` status `expired` to both. A test with a controllable clock covers the 20-second expiry.
- Given a player leaves the game-over popup, or their connection drops while it is open, then the opponent receives `rematch_update` with status `left`.
- Given a match has ended, then both players stay playing, so nobody can invite them, until each goes back to the lobby. Given a player goes back to the lobby (by sending leave_match), then their status becomes `idle` and the lobby list updates.

### 3.7 Leave a match

**As a** player, **I want** to quit a match, **so that** I am not trapped in it.

- Given a match is in progress, when a player sends `leave_match`, then the opponent receives `match_end` with reason `forfeit` and the score at that moment, and wins.
- After a forfeit, the player who left is idle at once and the lobby list updates. The opponent stays playing, with the game-over popup open, until they go back to the lobby.
- Given the game-over popup is open, when a player sends `leave_match`, then they become idle, the opponent receives `rematch_update` with status `left`, and no `match_end` is sent.
- A player who is in neither a match nor a game-over popup cannot send `leave_match`; it returns an `error` with code `not_in_match` and changes nothing.

## Epic 4: React client

Goal: all nine screens from the mockups work against the real server, with the real art. Built with Vite and plain JavaScript. The server sends all game constants, so the client hardcodes none of them.

### 4.1 Project setup and connection

**As a** player, **I want** the site to connect on its own and tell me what is happening, **so that** a slow server start does not confuse me.

- Given a fresh clone, when I run `npm install` and `npm run dev`, then the site opens on `http://localhost:5173`.
- Given the client project, when I run `npm test`, then Vitest runs at least one test and passes.
- Given the server URL in `VITE_WS_URL`, when a player presses Join, then it opens a WebSocket to that address. A page that loads with a stored session (a reload during a match or in the lobby) opens it at once, to resume or rejoin.
- Given the socket is not yet open, then the Connecting screen shows "Waking the server" with the attempt number, and retries with a growing delay.
- Given the socket opens, then hello is sent, and when welcome arrives the Connecting screen is replaced by the lobby (or by the match, if a seat is resumed). Given hello is refused with name_taken, invalid_name or lobby_full, then name entry returns with that message.
- Given the server sends `ping`, then the client replies with `pong` at once.
- Given the socket has failed to open 12 times in a row (about two minutes), then the Connecting screen says the server cannot be reached and offers a Try again button, which starts the retries again.
- Given the socket drops later, then the Connecting screen returns and retries. Once it reconnects, a player who was in the lobby is sent back to it by an automatic hello with the stored name, color and session token (the token lets the new socket take over one that still lingers, so a silent drop does not cause name_taken); if the name was taken meanwhile, they see name entry with the name_taken message.
- Given the server closes the socket after `session_replaced`, `rate_limited` or `idle_timeout`, or the player pressed Leave, then the client does not reconnect by itself. After `session_replaced` or `rate_limited` it shows that message and stays there until the page is reloaded; after `idle_timeout` it shows that message with a Rejoin button, which returns to name entry with the name and color filled in; after Leave it shows name entry.

### 4.2 Name entry

**As a** player, **I want** to enter a name and choose a paddle color, **so that** I can join the lobby.

- Given the name entry screen, then I see a name field, six color swatches (red, black, green, purple, orange, pink), the selected color named in text, and a Join lobby button.
- Given I submit a valid name, then `hello` is sent with my name and color once the socket is open (the Connecting screen shows while it opens), and on `welcome` the lobby opens.
- Given the server replies `name_taken` or `invalid_name`, then the message appears next to the field and I can change it and retry.
- Given I joined, then the session token from `welcome` is stored in `sessionStorage`, together with the name, the color and an `in_match` flag, which is set on `match_start` and cleared when the game-over popup closes or the player sends `leave_match`.
- The Join button is disabled while the name is empty.

### 4.3 Lobby

**As a** player, **I want** to see who is online and invite someone, **so that** I can start a match.

- Given `lobby` messages, then the list updates at once: name, a status dot with a word (Available, Playing a match, Answering an invite, Sending an invite), and your own row marked "(you)".
- Given a player is Available, then their row has an Invite button; for other statuses it shows a label instead.
- Given I press Invite, then `invite` is sent with that player's id.
- Given the list is empty except for me, then a short message says no one else is online.
- Given `welcome` carries `rules`, then the client keeps the points to win and win margin and fills them into the lobby panel and the invite popup text.
- Leave returns me to name entry, closes the socket and clears the stored session, so nothing reconnects by itself.

### 4.4 Invite popup and waiting

**As a** player, **I want** to respond to invites and see the state of mine, **so that** I always know what is going on.

- Given `invite_incoming`, then a centered popup appears over a dimmed lobby with the sender's name, a 15-second countdown, and Accept and Decline buttons.
- Given I press Accept or Decline, then `invite_response` is sent and the popup closes.
- Given I send an invite, then a Waiting screen shows "Waiting for" the name, a countdown (starting from expires_in in invite_sent) and a Cancel button, which sends `invite_cancel`.
- Given `invite_update` with status `declined`, `expired` or `cancelled`, then the popup or waiting screen closes. A short notice on the inviter's lobby says why (declined, expired or cancelled), and the invitee's popup just closes with no notice.
- Given `match_start`, then any open popup or waiting screen closes and the match view opens.

### 4.5 Match view

**As a** player, **I want** to see the table, the ball, both paddles and the score clearly, **so that** I can play.

- Given `match_start`, then the match view loads the art (table, net, ball, ball shadow, room, paddles in the two chosen colors) and shows the countdown. The art follows the UI Specification's asset manifest, is kept in the client's assets folder as PNG, and is preloaded before the match view opens; a file that fails to load shows an error message instead of an empty table.
- Given `state` messages, then the canvas draws the table scaled to fit the window at any size, with my paddle at the bottom. For the second player the view is turned 180 degrees (x becomes 100 minus x, y becomes 150 minus y) so they also see themselves at the bottom. Left and right keys always mean the left and right of their own screen.
- Given snapshots arrive at about 30 per second, then the client interpolates between them so motion is smooth at 60 frames per second.
- The score panel sits beside the table on wide screens and above it on portrait phones, shows both names and scores and who serves, and never covers the play area.
- Given both players chose the same color, then both paddles keep it and my own paddle is outlined.
- The ball's arc and shadow are cosmetic and do not change where hits are judged.

### 4.6 Game over

**As a** player, **I want** to see who won and decide what next, **so that** I can play again or leave.

- Given `match_end`, then a popup shows the winner and final score with Rematch and Back to lobby buttons. Back to lobby sends leave_match and returns to the lobby (after a lost seat it only closes the popup; see story 5.2).
- Given I press Rematch, then `rematch` is sent and the popup says I am waiting for the opponent.
- Given the opponent leaves, then the popup says so and offers only Back to lobby.
- Given the reason is `forfeit` or `timeout`, then the popup states that reason.
- Given `rematch_update` with status `offered`, then the line reads "{name} wants a rematch" and Rematch stays enabled.
- Given `rematch_update` with status `expired`, then the line reads "No answer to the rematch" and only Back to lobby remains.
- Given the reason is timeout and I am the player who lost the connection, then the line reads "You lost connection".

### 4.7 Controls: keyboard and touch

**As a** player, **I want** simple controls on any device, **so that** I can play without setup.

- Given a keyboard, when I hold Left or Right, then `move` is sent with -1 or 1 once, and with 0 when I release. Space sends `swing`.
- Given the arrows or space are pressed on the match view, then the page does not scroll.
- Given I hold both arrows, then movement stops; given I release one, movement continues in the direction still held.
- Given a phone, when I hold the left or right half of the screen, then it sends the same `move` messages; a Swing button sends `swing`.
- Given a key is held down, then the browser's key repeat does not send duplicate messages.
- The control hint shows keyboard keys or touch instructions according to the device.
- Given a device whose main input is touch and a window wider than it is tall, then a full-screen rotate message replaces the app on every screen; if a match is running, `move` 0 is sent and the match carries on. Laptops with a touch screen are not affected.
- Given the window loses focus mid-match, then `move` 0 is sent so the paddle does not run away.
- The held-key rule (both arrows stop the paddle, releasing one resumes the other) is a pure function covered by a Vitest test.

### 4.8 Swing animation and hit effects

**As a** player, **I want** swings to look right, **so that** the game feels responsive.

- Given I press space or the swing button, then my paddle's swing starts on my screen in the same frame, without waiting for the server.
- Given a swing, then nine frames play over 150 ms and run back to rest over the next 150 ms; during this time a second swing does not restart it.
- Given the ball is on the paddle's right, then the right-sweep frames play; given it is on the left, the left-sweep frames play. The opponent's paddle is the same art turned 180 degrees.
- Given the opponent's paddle is marked swinging in `state`, then its swing animation plays on my screen.
- Given a `hit` message, then the ball squashes for about 60 ms, the hitter's paddle nudges toward the net for 80 ms, and a white ring pulses at the contact x and y from the message.
- Given the ball is faster, then its trail is longer and brighter, up to the maximum speed.
- There is no sound in v1.

### 4.9 Own-paddle prediction

**As a** player, **I want** my paddle to move the moment I press a key, **so that** the game feels responsive.

- Given I press or release an arrow, then my paddle moves on my screen in the same frame, using the paddle speed and clamp from the `match_start` config, without waiting for the server.
- Given a `state` arrives, then my drawn paddle is eased toward the server's position: a difference under 2 units is ignored, a difference up to 10 units is corrected over about 100 ms, and a larger one is snapped.
- Given I am in a countdown, serve or point pause, then prediction follows the same rules, and when the match is paused it stops.
- The opponent's paddle and the ball are never predicted; they use interpolation only.
- The server's paddle position always decides hits; prediction only changes what is drawn.
- The easing rule (under 2 units ignored, up to 10 corrected over about 100 ms, larger snapped) is a pure function covered by a Vitest test.

## Epic 5: Reconnect and edge cases

Goal: dropped connections, duplicate tabs and bad input do not break a match or the server.

### 5.1 Resume a match after a dropped connection

**As a** player, **I want** a brief drop not to lose my match, **so that** a Wi-Fi blip is not a forfeit.

- Given a player's socket drops mid-match, then the match pauses and the opponent receives `opponent_status` with `connected` false.
- `opponent_status` carries `grace`, the seconds left for the dropped player to return (10 when the pause starts), and the overlay counts down from it.
- Given the same session token reconnects within 10 seconds, when the client sends `hello` with that token, then the player gets back their seat, `opponent_status` is sent as connected, the player also receives welcome with resumed true, match_start and state, and after a 3-2-1 `countdown` the interrupted point restarts (if the drop came in the 1.0 s pause after a point, the pause just finishes and the next serve follows with no countdown) from a new serve by the same server with the score unchanged.
- Given the token does not return within 10 seconds, then the opponent wins and both players receive `match_end` with reason `timeout` and the score at that moment. The server keeps that result for 60 seconds, so a player who returns with the same token in that time receives welcome with resumed false followed by the same match_end. That player is idle at once, and the popup is informational (see story 5.2).
- Given a player in a match has not answered a `ping` for 8 seconds, then the server treats the connection as dropped and starts the same 10-second wait, so the opponent sees the reconnecting overlay within about 11 seconds of a silent drop. A test with a controllable clock covers this.
- Given both players drop at once, then each has the same 10 seconds; if neither returns, the match is closed and both are removed.
- A test with a controllable clock covers return at 9 seconds and at 11 seconds.

### 5.2 Reconnect screens on the client

**As a** player, **I want** to see when someone drops and when I do, **so that** I know the game is waiting.

- Given `opponent_status` with `connected` false, then an overlay over the dimmed table says the opponent lost connection and counts down 10 seconds.
- Given the opponent returns, then the overlay closes and the countdown runs before play.
- Given my own socket drops mid-match, then the client reconnects by itself with the stored token, shows the Connecting screen, and returns to the match if the seat is still held.
- Given the seat has been lost and I return within 60 seconds, then welcome with resumed false is followed by match_end with reason timeout, and I see the game-over popup with the reason ("You lost connection"). The popup shows only Back to lobby, which the client handles without sending `leave_match`, and there is no rematch.

### 5.3 Duplicate sessions

**As a** player, **I want** only one live connection per session, **so that** two tabs cannot fight over one paddle.

- Given a session token is in use, when a second socket sends `hello` with the same token, then the new socket takes over and the old one receives `error` with code `session_replaced` and is closed.
- Given a second tab joins without a token and with a name already online, then it receives `name_taken`.
- Given a name is freed because its owner left, then it can be used again straight away.

### 5.4 Input limits

**As the** owner, **I want** the server to protect itself, **so that** one bad client cannot disrupt others.

- Given a message over 1 KB, then it is refused and the socket is closed.
- Given a client sends more than 60 messages per second for 2 seconds in a row, then it receives `error` with code `rate_limited` and is closed.
- Given more than 3 invalid messages in 10 seconds, then the socket is closed.
- Given the server already holds the maximum number of connections (a setting that starts at 50; story 6.6 sets the final value), then the socket is accepted, hello is answered with error code lobby_full and the server closes it; the client shows the lobby-full message on name entry and does not retry by itself. The cap applies to a returning player too, so story 6.6 sets it with room to spare.
- A swing or move that arrives from a player not in a match is ignored.

### 5.5 Server restart

**As a** player, **I want** a clear message if my match ended while I was away (for example after a server restart), **so that** I know why I was sent back.

- Given the container restarts or scales to zero and back, then every stored session token is unknown to the new server.
- Given a client sends `hello` with an unknown token, then it is handled as a new join with the name and color it sent.
- Given a match was in progress when the server restarted, then the client, which stored an `in_match` flag, sees welcome with resumed false and no match_end, goes to the lobby, clears the flag and shows one lobby notice that the match ended. The same message is shown when the 60 s result has expired, so the client does not claim that the server restarted.

## Epic 6: Azure deployment and CI/CD

Goal: pushing to the main branch updates the live game, and everything stays inside the Azure free tier. The server runs on Azure Container Apps and the client on Static Web Apps (Free). Infrastructure is Terraform run from GitHub Actions, with state in HCP Terraform.

### 6.0 Accounts and sign-in setup

**As the** owner, **I want** the accounts and sign-ins set up once, **so that** the pipeline can deploy without any stored passwords. This is a prerequisite for 6.2 and 6.4. Do it once the game is playable locally (see Local first).

- Given an Azure subscription on the free tier, then a resource group for the game exists, and the budget in 6.5 can be attached to it.
- Given an app registration in Microsoft Entra with a federated credential for this GitHub repository (main branch and pull requests), then GitHub Actions can sign in to Azure by OIDC, and the app has only the roles it needs on that resource group.
- Given an HCP Terraform organization and workspace, then Terraform runs from GitHub Actions with its state stored there. The workspace uses Local execution mode, so GitHub Actions runs Terraform with its OIDC credentials and HCP only stores the state. The HCP API token is stored as a GitHub secret and is the only stored secret unless the image is private (see below). The current free-tier terms are confirmed first.
- Given the GitHub repository, then Actions are enabled, the main branch requires the checks from 6.3, and the container image package is public so Container Apps can pull it without credentials. If you prefer a private image, a read-only pull token is stored as a secret instead.
- Non-secret values (subscription, tenant and client ids) are kept in repository variables, not in code, and the steps are written in a short setup note in the repo.

### 6.1 Container image

**As the** owner, **I want** the server packaged as a container, **so that** it runs the same everywhere.

- Given the repo, when I run `docker build`, then a single-stage Python slim image builds with only the server code and its requirements.
- Given the image runs locally with the allowed origins set, then `/health` returns 200 and a test client can join the lobby.
- The container runs one Uvicorn worker, because lobby and match state live in memory.
- The image holds no secrets, and settings come from environment variables.

### 6.2 Terraform infrastructure

**As the** owner, **I want** the Azure resources defined in code, **so that** I can recreate them at any time.

- Given a clean Azure subscription, when Terraform applies, then it creates a resource group, a Log Analytics workspace, a Container Apps environment, the Container App, and a Static Web App on the Free plan.
- The Container App uses 0.25 vCPU and 0.5 GiB, a minimum of 0 and a maximum of 1 replica, with HTTP ingress.
- The allowed origins setting is the Static Web App's address plus localhost for development.
- Terraform state is stored in HCP Terraform's free tier. Before setup, its current free-tier terms are confirmed.
- Applying twice in a row makes no changes the second time. The server image tag is a Terraform variable set to the commit SHA, so each deployment creates a new revision.

### 6.3 Continuous integration

**As a** developer, **I want** checks to run on every pull request, **so that** broken code does not reach main.

- Given a pull request, then GitHub Actions runs `ruff`, the server tests, the client tests and the client build, and the pull request shows pass or fail.
- Given the pull request changes infrastructure files, then it also runs `terraform plan` and shows the plan. The plan job always starts and exits at once when no infrastructure files changed, so a required check is never left pending.
- A failing check blocks the merge.

### 6.4 Deployment pipeline

**As the** owner, **I want** a merge to main to deploy, **so that** releases need no manual steps.

- Given a merge to main, then the pipeline builds the server image, tags it with the commit SHA and pushes it to GitHub Container Registry, runs `terraform apply` with that tag, and deploys the client with the Container App's `wss://` address as `VITE_WS_URL`.
- The pipeline signs in to Azure with OIDC, so no Azure passwords or keys are stored in GitHub. The Static Web Apps deploy token is read with the Azure CLI after sign-in, so it is not stored either; the HCP token is the one stored secret.
- Given a failed step, then nothing later runs and the failure is visible in the Actions log.
- After a successful run, loading the live site shows name entry, and pressing Join shows the Connecting screen and then the lobby.

### 6.5 Cost guard

**As the** owner, **I want** early warning about charges, **so that** the free tier stays free.

- Given the subscription, then a budget of 1 US dollar exists with an email alert at 50 and 100 percent.
- Logging goes to Container Apps logs only; Application Insights is not enabled.
- A note records the monthly replica-hours (about 200 at the planned size) against the free grant, with the steps to check usage in the portal.

### 6.6 Deployment verification

**As the** owner, **I want** the open questions about the live setup answered by test, **so that** I know the free-tier design works.

- Given a socket is held open for about 10 minutes with no other traffic, then the replica count stays at 1. If it drops to 0, the fix is decided then (one candidate: a client `GET /health` about every 20 seconds).
- Given a browser on the Static Web Apps address, then it can open the `wss://` connection to the Container App with the origin check on. If it cannot, the fallback is serving the client from the container.
- The smoke, load and latency scripts take the server address as a setting, so they are written and run against a local server first (the latency check needs no Azure) and then run again against the live server. The checks above that need Azure wait for the deployment.
- Given a smoke-test script, when it runs against the live server, then two test clients join, invite, accept and play one point, and the script exits with success.
- Given the container has scaled to zero, when a player visits and presses Join, then the Connecting screen appears and the game loads once the server is awake; the observed wake time is written down.
- Given a load-test script that runs 10 simulated matches (20 clients) for 5 minutes against the live server, then the replica's CPU stays under about 70% and `state` messages keep arriving about every 33 ms. The connection cap from story 5.4 is set from this result, and lowered if the test fails.
- Given two test clients play a match with 100 ms of added delay each way, when a player swings as the ball reaches their paddle on their own screen, then at least 8 of 10 swings return the ball. If fewer do, story 6.7 is built before release.

### 6.7 Lag compensation (only if story 6.6 shows it is needed)

**As a** player, **I want** a swing judged against what I saw when I pressed the key, **so that** timing feels fair at normal internet delay.

- Given the server keeps a buffer of the last 250 ms of ball positions, when `swing` arrives, then the server judges the swing against the ball position at the time the key was pressed, at most 150 ms back.
- The `swing` message carries the client's estimate of the server time when the key was pressed. The server clamps it to the allowed range, so a client cannot claim an earlier time.
- Given 100 ms of added delay each way, when a player swings as the ball reaches their paddle on their own screen, then at least 8 of 10 swings return the ball.
- Tests cover a swing sent at the current server time (no change from today), one sent 100 ms late, and one with a time outside the allowed range.
- The Physics Specification and the message protocol are updated first, because this changes the rule that a swing is judged against the server's own clock.
