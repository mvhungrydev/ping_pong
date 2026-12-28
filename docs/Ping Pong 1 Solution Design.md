# Multiplayer Ping Pong: Solution Design

Dec 12, 2026 (updated Dec 13, 2026) · @Mike

## Overview and goals

A browser game where online players see a live lobby, invite each other to table tennis, and play a real-time match, hosted entirely on Azure free-tier services.

- Players enter a name and see everyone online with their current status.
- One player invites another; the invitee gets an on-screen popup and can accept or decline.
- A match is first to 11 points, win by 2, played with the arrow keys and the space bar.
- Hosting stays inside Azure's free monthly grants.

Out of scope for v1: accounts or login, spectators, chat, saved stats or leaderboards, automatic matchmaking and sound.

Companion documents: [Development Plan](Ping%20Pong%202%20Development%20Plan.md) (stories and acceptance criteria), [Physics Specification](Ping%20Pong%203%20Physics%20Specification.md) (rules, formulas and test cases) and [UI Specification](Ping%20Pong%204%20UI%20Specification.md) (tokens, components, screens, copy, assets and motion). Where this document and a companion differ on a detail, the companion is newer.

## Decisions log

Every choice made so far, in one place.

| Area | Decision |
|---|---|
| Transport | WebSockets carrying JSON messages |
| Backend | Python, FastAPI, asyncio, one Uvicorn worker |
| Frontend | React with Vite, plain JavaScript; game drawn on a canvas |
| Client hosting | Azure Static Web Apps (Free); the client connects straight to the server's wss URL |
| Server hosting | Azure Container Apps (Consumption), one container, one replica |
| Origin check | The server accepts WebSocket connections only from the production site and the local dev server (localhost); preview environments cannot play. A connection with no Origin header is refused, so the test, smoke and load scripts send an allowed Origin |
| Infrastructure as code | Terraform, run from GitHub Actions; state in HCP Terraform (free tier) |
| Python tooling | pip with requirements.txt, pytest, ruff |
| State | In memory only; no database |
| Authority | Server runs all physics and scoring |
| Ball model | Pure 2D; cosmetic arc and shadow only |
| Controls | Left and Right arrows move; space bar swings |
| Scoring | First to 11, win by 2; serve alternates every 2 points |
| Missed swing | No penalty beyond the cooldown |
| Return speed | 8% faster per return, plus up to 10% more for a swing where the ball arrives late in the hit window |
| Scoring edges | A ball that crosses the defender's paddle line without a return scores for the hitter, wherever it leaves the table; a ball leaving a side edge before that line scores for the player who did not hit it last |
| After a match | Players keep the playing status until they leave the game-over popup; a forfeiting player is idle at once |
| Player 2 view | The picture is turned 180 degrees, not mirrored; a move direction is as seen on the sender's own screen and the server flips it for player 2 |
| Menus and art | Menus are mouse and touch only (Enter submits the name field). Ball and paddle art are drawn larger than their physics sizes |
| Reconnect | 10 s grace period during a match; none in the lobby |
| Identity | No accounts; unique display name per connected player. Names are trimmed, repeated spaces are collapsed, a name needs at least one letter or digit, and uniqueness ignores case |
| Spectators | Out of scope |
| Idle players | A player not in an active match (in the lobby or at the game-over popup) is disconnected after 10 minutes with no message other than `pong`, with error `idle_timeout`; a player in an active match is exempt |
| Latency | No lag compensation in v1. Story 6.6 plays with 100 ms of added delay, and lag compensation is built only if that feels unfair |
| Connection cap | Applies to every connection, including a player returning to a held seat |
| Stored secrets | No Azure keys are stored in GitHub (OIDC); the one stored secret is the HCP Terraform token (plus a read-only image pull token only if the image is made private) |

## Tech stack

A Python server in a container and a React client on Static Web Apps, both deployed with Terraform.

| Layer | Choice | Notes |
|---|---|---|
| Server | FastAPI, asyncio, Uvicorn (1 worker) | Native WebSocket support; one async task per match; rejects WebSocket origins not on its allowed list |
| Message validation | Pydantic models | Defines the protocol; malformed messages are rejected |
| Game logic | Pure Python module | No network code, so pytest can test the physics directly |
| Client | React with Vite, plain JavaScript | Lobby and popups in React; game on a canvas via requestAnimationFrame |
| Client config | VITE_WS_URL build variable | Holds the server's wss URL; a connecting state with retry covers server cold starts |
| Client state | React hooks and Context | No extra state library |
| Client tests | Vitest | Tests the client's pure logic, such as own-paddle easing and held-key handling; run in CI |
| Python tooling | pip, requirements.txt, pytest, ruff |  |
| Server container | Single-stage Python slim Dockerfile | No Node and no static files in the image |
| Client hosting | Azure Static Web Apps (Free) | 100 GB bandwidth a month and a free certificate; linked backends need the Standard plan, so they are not used |
| Image registry | GitHub Container Registry | Azure Container Registry has no free tier (confirm at setup) |
| Infrastructure | Terraform (azurerm provider) | Resource group, Log Analytics, Container Apps environment and app, static web app; state in HCP Terraform (free tier). The workspace runs in Local execution mode, so GitHub Actions runs Terraform with its OIDC credentials and HCP only holds the state |
| CI/CD | GitHub Actions | Terraform plan on pull requests and apply on merge; one job builds and pushes the server image; one builds React and deploys it with the Static Web Apps action; Azure login by OIDC. The server image is tagged with the commit SHA, which is passed to Terraform as a variable, and the Static Web Apps deploy token is read at run time after the OIDC login, so it is not stored |
| Logging | Container Apps logs | Application Insights skipped to avoid charges |

## Architecture and Azure hosting

![architecture · static site and 1 container, 2 supporting services](images/image1.png)

Browsers load the React app from Azure Static Web Apps, then open one WebSocket each straight to the Container App. Container Apps runs between zero and one replica, which keeps the game inside the free monthly grant of 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests ([Container Apps billing](https://learn.microsoft.com/azure/container-apps/billing)). The Static Web Apps Free plan has its own limits and no overage billing ([quotas](https://learn.microsoft.com/azure/static-web-apps/quotas)).

- Loading the page never wakes the game server; the client connects only when a player presses Join, or at once when the page loads with a stored session to resume.
- Static Web Apps' linked-backend feature needs the Standard plan and does not carry WebSockets, so the client connects to the Container App's own URL instead.
- The server checks the `Origin` header on `/ws` against an allowed list set by an environment variable.
- One replica and one Uvicorn worker, because lobby and match state live in memory. The replica scales to zero when idle, and the client shows a "waking the server" state while it starts.
- At 0.25 vCPU and 0.5 GiB, the free grants cover about 200 replica-hours a month.
- GitHub Container Registry holds the image, since Azure Container Registry has no free tier (confirm at setup).
- A budget alert of about $1 in Cost Management guards against surprise charges.

## Players and invite flow

Players have no accounts: they enter a display name, and the server issues a player ID and a session token.

- Names must be unique among connected players; a duplicate is rejected with `name_taken`. The server trims the name, collapses repeated spaces and requires at least one letter or digit; uniqueness compares the cleaned name without regard to case.
- The server sends the full lobby list to everyone on every join, leave or status change.
- The server pings each socket about every 15 s and drops any that stop answering. During a match it pings every 3 s, and a player who has not answered for 8 s is treated as disconnected, so the 10 s grace period starts promptly.
- A player who is not in an active match (in the lobby, or at the game-over popup) and sends nothing but `pong` for 10 minutes is disconnected with error `idle_timeout`. The client shows the message and a Rejoin button and clears the session token, keeping the name and color for the Rejoin form. A player in an active match is exempt. This stops an abandoned tab from keeping the replica awake and using up the free monthly hours.
- A player can have one outgoing invite at a time, and only `idle` players can be invited.
- An invite expires after about 15 s; both sides are told.
- The server handles messages one at a time, so if accept and cancel arrive together, the first one processed wins.

| Status | Meaning | Can be invited |
|---|---|---|
| idle | In the lobby, free | Yes |
| inviting | Has sent an invite and is waiting | No |
| invited | Has an incoming invite popup open | No |
| playing | In a match | No |

## Match lifecycle and reconnect

A match is first to 11 points, win by 2, and a dropped connection gets a 10 s grace period.

1. Countdown: 3 s after both players accept.
2. Serve: the serving player presses space to launch the ball.
3. Rally: the ball is in play until someone misses.
4. Point: the score updates after a short pause.
5. Back to serve, or game over when the win condition is met.

The serve alternates every 2 points. A missed swing has no penalty beyond its cooldown. After game over, either player can offer a rematch, which the other is told about and which stays open for 20 s; otherwise both return to the lobby. Both players keep the playing status until they leave the game-over popup, so nobody can invite them in the meantime; a player who forfeits is idle at once. A player whose connection drops while the popup is open counts as having left, and the opponent is told.

Reconnect:

- The client keeps a random session token in `sessionStorage`, together with the name, the color and an `in_match` flag that is set when a match starts and cleared when the game-over popup closes or the player sends `leave_match`.
- If a socket drops mid-match, the server pauses the match, tells the opponent the player is reconnecting, and starts a 10 s timer.
- If the same token returns in time, the match resumes after a short 3-2-1 countdown (a drop during the pause after a point only holds that pause, with no countdown), and the interrupted point restarts from a new serve by the same server with the score unchanged. The returning client gets welcome (marked resumed), match_start and state to rebuild its screen. If not, the opponent wins and both players get match_end with reason timeout. The server keeps that result for 60 s: a player who returns later with the same token gets welcome (resumed false) followed by the same match_end, so the client can show the game-over popup. That player is idle at once and the popup is informational: Back to lobby is handled by the client with no leave_match, and there is no rematch. If the server restarted, or the 60 s result has expired, welcome (resumed false) arrives with no match_end, so the client, which stored the `in_match` flag, goes to the lobby, clears the flag and shows one lobby notice that the match ended.
- In the lobby there is no grace period: a closed socket removes the player at once, and a silent drop is noticed within 30 s. Unless the player pressed Leave or was closed with session_replaced, rate_limited or idle_timeout, the client rejoins on its own with hello carrying the name, color and stored token; if the old socket still lingers, the token lets the new one take over, so the name is not reported as taken.

## Controls and swing mechanic

Left and Right arrows move the paddle sideways, and the space bar swings it. The table is drawn top-down with each player at the bottom of their own screen.

- The client sends only changes: a move direction (-1, 0 or 1) and a swing event. The direction is as seen on the sender's own screen, so -1 always means toward the left of their screen; the server flips it for player 2.
- The page cancels the browser's default action for the arrows and space so the page does not scroll.
- A swing opens a hit window of about 150 ms, followed by a cooldown of about 300 ms.
- The ball is returned only if it is inside the paddle's reach while the window is open; otherwise it is a miss.
- The return angle depends on where the ball meets the paddle; a return is faster the later in the 150 ms hit window the ball arrives, up to 10% extra (see the Physics Specification).
- The ball speeds up slightly with each return.

All timings are starting values to tune in playtesting. A possible later addition is lag compensation: the server judges a swing against where the ball was when the key was pressed, using a short buffer of recent positions. It is deferred: story 6.6 plays with 100 ms of added delay, and lag compensation is built only if that feels unfair.

Touch controls are included in v1, and touch devices are supported in portrait only: in landscape the app shows a "rotate your device" message. Holding the left or right half of the screen sends `move`, and an on-screen swing button sends `swing`. These are the same messages the keyboard uses, so the server does not change. In v1 touch players get the same swing window as keyboard players; a wider window is a possible later change and would need a touch flag in hello.

## Game simulation

The server owns the game: it runs physics at 60 Hz and sends state to both clients at about 30 Hz.

- The ball is a pure 2D object. The arc and shadow seen on screen are cosmetic; no height is simulated.
- Positions use a fixed logical table size (for example 100 by 150 units, set in the game spec). The client scales to any window.
- The client interpolates between state snapshots so motion looks smooth, and it also moves your own paddle at once, using the same speed rule, while gently correcting toward the server's position; the opponent and the ball are never predicted.
- The server sends one canonical view; the client turns it 180 degrees for player 2 (x becomes 100 minus x, y becomes 150 minus y) so each person sees themselves at the bottom, with their own left on the left.
- Physics lives in a pure Python module with no network code, so pytest can test it directly.
- Constants such as table size and swing timing arrive in the `match_start` config, so the client hardcodes none of them.

## Game spec values

The server sends every value below to the clients in the `match_start` config, so any of them can change on the server alone.

| Parameter | Value | Status |
|---|---|---|
| Table (width by length) | 100 by 150 units | Working value, adjustable |
| Paddle width | 14 units | Decided |
| Paddle move speed | 100 units/s | Decided |
| Ball radius | 2.5 units | Decided |
| Ball starting speed | 80 units/s | Decided |
| Speed-up per return | 8% | Decided |
| Maximum ball speed | 200 units/s | Decided |
| Swing hit window | 150 ms | Decided |
| Swing cooldown | 300 ms | Decided |
| Hit reach | 10 units | Decided |
| Maximum return angle | 55 degrees from straight | Decided |
| Timing bonus | Up to +10% speed, rising evenly across the hit window | Decided |
| Paddle lines | y = 135 and y = 15 | Decided |
| Serve ball offset | 8 units in front of the serving paddle line | Decided |
| Serve timeout | 10 s, then the ball launches by itself | Decided |
| Pause after a point | 1.0 s | Decided |
| Points to win | 11 | Decided |
| Win margin | 2 points | Decided |
| Countdown before a match | 3 s | Decided |

At 8% per return the ball passes 170 units/s after 10 returns, so the ball is capped at 200 units/s, which it reaches after about 12 returns.

## Message protocol

Every message is JSON shaped like `{"type": "...", ...fields}`, defined once as Pydantic models on the server.

Client to server:

| Type | Fields | Purpose |
|---|---|---|
| hello | name, color (optional; an unknown or missing color becomes red), session_token (optional) | Join the lobby, or resume a seat with a stored token. A second hello on a connection that has already joined gets error bad_message and changes nothing: one socket is one player |
| invite | to | Invite an idle player |
| invite_cancel | none | Withdraw the outgoing invite |
| invite_response | from, accept | Accept or decline an incoming invite |
| move | dir (-1, 0, 1) | Set paddle direction, as seen on the sender's own screen |
| swing | none | Start a swing |
| rematch | none | Offer or accept a rematch |
| leave_match | none | Forfeit a match in progress, or leave the game-over popup; either way return to the lobby |
| pong | none | Heartbeat reply |

Server to client:

| Type | Fields | Purpose |
|---|---|---|
| welcome | player_id, session_token, resumed, rules | Confirms the join; rules carries the points to win and win margin so the lobby texts can show them |
| error | code, message | Codes: name_taken, invalid_name, player_busy, lobby_full, session_replaced, rate_limited, bad_message, not_joined, invalid_target, no_invite, not_in_match, idle_timeout |
| lobby | players: list of player_id, name, color, status | Full lobby list, sent on every change |
| invite_sent | to, expires_in | Tells the inviter the invite was delivered and how long it lasts |
| invite_incoming | from, name, expires_in | Shows the invite popup |
| invite_update | status | Declined, expired or cancelled |
| match_start | opponent, your_side, your_color, opponent_color, config | Starts the match; config carries table size, timings, points to win, win margin and countdown; your_side is 1 or 2 (the inviter is player 1, and a rematch keeps the sides), and player 1 defends the bottom end |
| countdown | n | Sent once a second (3, 2, 1) while state shows phase countdown |
| state | t, ball, paddles (x and swinging), score, serving, phase (countdown, serve, rally, point_pause or paused) | About 30 per second during a match; while paused, one state with phase paused and then none until play resumes |
| point | winner, score | A point was scored |
| hit | by (1 or 2), x, y, speed | A return happened at this contact point and new speed; sent at the moment of the return, not with the next state; x and y are in the canonical view (the client turns them 180 degrees for player 2); drives the ball squash, hit ring and paddle nudge |
| opponent_status | connected, grace | Drives the reconnecting overlay; grace is the seconds left for the dropped player to return (10 when the pause starts) |
| match_end | winner, reason, score | Reason is score, forfeit or timeout |
| rematch_update | status (offered, left, expired) | The opponent offered a rematch, left, or the 20 s offer ran out |
| ping | none | Heartbeat |

Nested shapes used inside those messages (these have no `type` field):

| Shape | Fields | Used in |
|---|---|---|
| rules | points_to_win, win_margin | welcome |
| player | player_id, name, color, status | each entry of lobby players |
| ball | x, y | state |
| paddle | x, swinging | state, inside paddles |
| paddles | p1, p2 (each a paddle) | state |
| score | p1, p2 | state, point, match_end |
| config | table_width, table_length, paddle_width, paddle_speed, ball_radius, ball_start_speed, speed_up, max_ball_speed, swing_window_ms, swing_cooldown_ms, hit_reach, max_return_angle, timing_bonus, paddle_line_1, paddle_line_2, serve_offset, serve_timeout_s, point_pause_s, points_to_win, win_margin, countdown_s | match_start |

The config fields are the Game spec values table above, one field per value; the table and paddle lines each give two. Names ending in `_ms` are milliseconds and names ending in `_s` are seconds. `speed_up` and `timing_bonus` are fractions, so 0.08 means 8%.

## Interface design

A realistic top-down table tennis look: a classic blue table with white lines, spotlit in a dark room, built from pre-rendered images.

| Screen | What it shows |
|---|---|
| Connecting | "Waking the server" message with automatic retry while the container starts. It appears after Join is pressed, because the client opens its connection only then (or at once on a page load that has a stored session to resume) |
| Name entry | Name field, paddle color swatches and Join button; shows the name_taken error |
| Lobby | Simple list of online players: name, status dot and Invite button; your own row is marked |
| Invite popup | Centered popup over a dimmed lobby: who invited you, Accept and Decline, and a 15 s countdown |
| Waiting | After you invite someone: "Waiting for" their name, a Cancel button and the countdown |
| Match | Table centered in a tall frame, scoreboard panel beside it, and a controls hint |
| Reconnecting | Overlay when the opponent drops, with the 10 s timer |
| Game over | Winner, final score, Rematch and Back to lobby |

Decided so far:

- Style: semi-realistic pre-rendered images for the table, paddles, ball and background. No sound in v1.
- Colors: blue table in a dark room with a soft spotlight, and a white ball.
- Typography: a clean sans-serif web font such as Inter.
- Paddle color: each player picks from a fixed palette of 6 (red, black, green, purple, orange, pink) on the name entry screen. The server stores a palette ID and ignores anything else; a missing or unknown value becomes red, which is also the default selection.
- If both players pick the same color, both paddles keep it and your own paddle is outlined.
- Lobby: a plain list, not cards.
- Match screen: score and match info beside the table on wide screens, and above or below it on portrait phones; never over the play area.
- Controls: left and right arrows with space on keyboards; on phones, hold the left or right half of the screen to move and tap a swing button. A hint on the match screen shows the right controls for the device.
- Game over: winner and final score, with Rematch and Back to lobby buttons.
- Accessibility in v1: lobby status is shown with a word or icon as well as color. Reduced-motion and keyboard-operable menus are not planned for v1.

Nothing here blocks the build. The final screen wording gets settled during implementation.

Nine screen mockups drawn from these decisions are on the [screen mockups canvas](mockups/source/): connecting, name entry, lobby, incoming invite, waiting for a reply, match, opponent reconnecting, game over, and match on a phone. Names, scores and countdown values on them are placeholders, and the mockups show the red and black paddle sprites with the table, net and ball still as vector stand-ins. The final pre-rendered art is described below and has not yet been placed in the mockups.

The swing animation is shown in a [sample clip](swing-clip/index.html), a scripted rally that uses the spec values. Pressing space starts the swing on the player's own screen at once. The 9 swing frames play over the 150 ms swing window and run back to rest over the next 150 ms, which is the 300 ms cooldown. A ball on the paddle's right plays the right-sweep frames and a ball on its left plays the left-sweep frames; the opponent's paddle is the same art turned 180 degrees. A return squashes the ball for 60 ms and pulses a white ring; there is no sound in v1. The server marks each paddle as swinging in its state updates so the other player sees the swing.

The game art is done. The [paddle assets](paddles/index.html) and [swing frames](swing-clip/index.html) come in six colors (red, black, green, purple, orange, pink). The [table, net, ball and room background](table-ball-room/index.html) are pre-rendered top-down images at 2x size. The font is Inter. There is no sound in v1.

## Edge cases and open items

Proposed handling for the awkward cases, followed by what is still undecided.

| Case | Handling |
|---|---|
| Two players invite the same person at once | First invite processed wins; the second gets player_busy |
| Invite expires | Both sides are told and return to idle |
| Inviter disconnects with an invite pending | Invite is cancelled and the invitee's popup closes |
| Invitee disconnects with an invite pending | Inviter is told the invite was cancelled |
| Name already in use | Join rejected with name_taken |
| Same session token connects from a second tab | Newest connection takes the seat; the older socket is closed |
| Both players drop mid-match | Match is discarded after the grace period |
| Server restarts | Live matches end; clients reconnect to the lobby |
| Connection with no Origin header | Refused at the WebSocket handshake; the test, smoke and load scripts send an allowed Origin |
| Lobby or game-over-popup player sends nothing for 10 minutes | Disconnected with idle_timeout; the client shows the message and a Rejoin button |
| Player returns after the 60 s match result has expired | welcome (resumed false) with no match_end; the client shows that the match ended |
| Connection from an origin not on the allowed list | Refused at the WebSocket handshake |
| First player arrives while the server is asleep | After Join is pressed the client shows a connecting state and retries with backoff until the container wakes |
| Server already holds the maximum number of connections | The socket is accepted, hello gets error lobby_full, then the server closes it; the client shows the message on name entry and does not retry by itself. This applies to a player returning to a held seat too, so the cap is set with room to spare |

Open items:

- Verify in the first deployment that an open WebSocket keeps the replica awake under scale-to-zero: hold a socket open for about 10 minutes and check the replica count.
- Verify in the first deployment that a browser on the Static Web Apps domain can open the wss connection to the Container App with the origin check on. If it cannot, fall back to serving the client from the container.
- CI/CD is decided: GitHub Actions runs Terraform, builds and pushes the server image, and deploys the client. Still to do at setup: confirm HCP Terraform's current free-tier terms and configure Azure OIDC.
- Load-test the connection cap in the first deployment: the cap is a setting that starts at 50, which could mean 25 matches at about 30 state messages a second each on 0.25 vCPU. Run simulated matches, then set the cap from the result.
- Play a match with 100 ms of added delay each way in the first deployment (story 6.6) and decide whether lag compensation is needed.
