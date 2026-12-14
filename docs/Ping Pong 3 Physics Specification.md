# Multiplayer Ping Pong: Physics Specification

Dec 12, 2026 (updated Dec 13, 2026) · @Mike

The server simulates a flat 2D ball and two paddles at 60 steps per second. This spec gives the rules and formulas exactly, so the physics module can be written and tested without a network. Every value here is decided, except the table size, which is a working value. All of them can still be tuned in playtesting, and they are all listed, with the same status, in the solution design's Game spec values table.

## Scope and coordinates

The physics module moves the ball and the two paddles, judges swings, and reports points. It has no network code and no clock of its own: it is given the time step and the inputs, and returns the new state and events. The arc and shadow of the ball on screen are cosmetic and are not simulated. The ball and paddle are also drawn somewhat larger than their physics sizes (see the UI Specification); hits use only the values in this document.

- Units: table units for distance (the table is 100 wide by 150 long), seconds for time, units per second for speed.
- Origin: top-left corner of the table, x to the right (0 to 100), y downward (0 to 150).
- The server uses one view for everyone. Player 1 defends the bottom end and player 2 the top. The inviter is player 1, and a rematch keeps the same sides. The client turns the picture 180 degrees for player 2 (x becomes 100 minus x, y becomes 150 minus y) so each player sees themselves at the bottom, with their own left on the left. A move direction sent by a client is as seen on that client's screen, so the server flips it for player 2 before step 1.
- Each player has a **paddle line**: a horizontal line the ball must cross to be returned. Player 1's is at y = 135 and player 2's at y = 15 (15 units in from each end).
- Time is counted in fixed steps of 1/60 s. Wall-clock time never enters the physics, so a test can run any number of steps instantly.
- Both paddles start each match at x = 50 and keep their positions between points.

## Constants

The server sends all of these to the clients in the `match_start` config, so none are fixed in the client.

| Name | Value | Status |
|---|---|---|
| Table width by length | 100 by 150 units | Working value |
| Step | 1/60 s (state sent every 2nd step, about 30 per second) | Decided |
| Paddle width | 14 units | Decided |
| Paddle speed | 100 units/s | Decided |
| Paddle line (player 1, player 2) | y = 135, y = 15 | Decided |
| Ball radius | 2.5 units | Decided |
| Ball start speed | 80 units/s | Decided |
| Speed-up per return | x 1.08 | Decided |
| Maximum ball speed | 200 units/s | Decided |
| Swing hit window | 0.150 s | Decided |
| Swing cooldown | 0.300 s, counted from the swing start | Decided |
| Hit reach | 10 units each side of the paddle centre | Decided |
| Maximum return angle | 55 degrees from straight | Decided |
| Timing bonus | Up to +10% speed on a return, rising evenly with how late in the hit window the ball crosses (q from 0 to 1) | Decided |
| Serve ball offset | 8 units in front of the serving paddle line | Decided |
| Serve timeout | 10 s, then the ball launches by itself | Decided |
| Pause after a point | 1.0 s | Decided |
| Countdown before a match | 3 s | Decided |
| Points to win | 11 | Decided |
| Win margin | 2 points | Decided |

## Step order

Each step covers the time from t to t + 1/60 s and does these things in this order. The order matters, because tests and the server must agree on it.

1. Apply the inputs received since the last step: set each paddle's direction (-1, 0 or 1) and handle any `swing` (see Paddles and swing).
2. Move each paddle by direction x 100 x step, then clamp it inside the table.
3. Update the swing flags: mark a paddle as swinging for the state message while its window is open at the end of the step. This only sets the flag. Window and cooldown decisions in steps 1 and 4 compare times with the swing start time directly (see Paddles and swing), so the order of this step does not affect a hit.
4. Move the ball by its velocity x step. If its path crosses a paddle line this step, judge the crossing (see Hit detection) and, on a hit, give the ball its new velocity for the rest of the step.
5. Check for a point: the ball centre has reached an end edge (y at or below 0, or at or above 150) or a side edge (x below 0 or above 100). Who scores depends on whether the ball already crossed the defender's paddle line without a return (see Serve and scoring).
6. Return the new state and any events (hit, point, game over). The match loop decides when to send `state`, and sends a hit message to both players for each hit event.

In the serve phase the ball is held in front of the serving paddle and steps 4 and 5 are skipped until the serve launches. A match is always in one of five phases: countdown, serve, rally (ball in play), point pause (the 1.0 s after a point) and paused (a player's connection has dropped). The server sends the current phase in each state message; when a match pauses it sends one state with phase paused and then none until play resumes.

## Paddles and swing

**Movement.** A paddle's x changes by direction x 100 x step each step, and is clamped to 7 to 93 (half the paddle width in from each side). There is no acceleration: direction 0 stops it at once. Paddles move only along their own paddle line. The client runs the same movement rule for its own paddle so it can draw it at once; the server's position is the one that decides hits.

**Swing.** A swing is a small state machine with three states.

| State | Meaning | Moves to |
|---|---|---|
| Ready | No swing active; a `swing` can start | Window, when `swing` arrives |
| Window | Hit window open for 0.150 s from the swing start | Cooldown, when the window ends |
| Cooldown | Window closed; swings are ignored until 0.300 s after the swing start | Ready, at 0.300 s |

- A swing starts at the time of the step in which it is applied (step 1). Its window covers times from the swing start up to, but not including, start + 0.150 s.
- The swing state is stored as one value, the swing start time. At a time T (the start of the step, for a new swing in step 1), the window is open when start is at or before T and T is before start + 0.150 s, and a new swing is accepted when T is at or after start + 0.300 s. Ready, Window and Cooldown are names for these time ranges, not values that a timer has to update, so no step has to run before the ball is judged.
- A `swing` received in the Window or Cooldown state is ignored. It is not queued and costs nothing.
- A swing with no ball in reach does nothing. There is no penalty beyond the cooldown.
- A swing is accepted in every phase except paused, when nothing is processed. Only the serving player's swing in the serve phase launches the ball. In any other phase it just starts the window and cooldown, so a swing made in the countdown or the point pause can still be cooling down at the start of the next phase.
- The server marks a paddle as swinging while it is in the Window state, and sends that flag in `state` so the other player's screen can play the swing animation.
- The client plays its own swing at once without waiting for the server. The server's result decides whether the ball was returned.

## Hit detection

A ball can be returned only at the moment its centre crosses the defender's paddle line, travelling toward that paddle's end. The check uses the path the ball took during the step, not just where it ended, so a fast ball cannot skip past the line between two steps.

In a step the ball moves from (x0, y0) to (x1, y1). Let L be the paddle line and dt the step. If y0 and y1 lie on opposite sides of L, the crossing happens at fraction f of the step, at x position xc:

```
f = \frac{L - y_0}{y_1 - y_0}, \qquad x_c = x_0 + f\,(x_1 - x_0), \qquad t_c = t + f\,dt
```

The ball is **returned** when all three are true:

- it is moving toward that paddle's end (down for player 1, up for player 2)
- that paddle's swing is in the Window state at time t_c, meaning the swing start is at or before t_c and t_c is before start + 0.150 s
- the distance |x_c - paddle x| is at most 10 units

Otherwise the ball is **not** returned and carries on past the line. The point goes to the player who hit it last, wherever the ball then leaves the table (see Serve and scoring).

On a return, the ball takes its new velocity (see Return angle and speed) and covers the rest of the step, (1 - f) x dt, in that direction. The ball is then moving away from the paddle line, so it cannot be hit twice by the same crossing.

Paddle x used in the test is the paddle's position after step 2 of the same step. There is no lag compensation in v1: a swing is judged against the server's own clock, not against where the ball was when the key was pressed.

## Return angle and speed

On a return, the new speed and direction come from where the ball met the paddle and how late in the swing it arrived.

The contact offset o runs from -1 (far left edge of the reach) to +1 (far right edge), with 0 at the paddle centre. With reach R = 10 and maximum angle θmax = 55 degrees:

```
o = \mathrm{clamp}\!\left(\frac{x_c - x_{paddle}}{R},\,-1,\,1\right), \qquad \theta = o\,\theta_{max}
```

The speed rises by 8% on each return, and a well-timed swing adds up to 10% more, up to the cap. Timing quality q is how far into the hit window the ball crosses the line: 0 at the moment the swing starts, rising evenly to just under 1 when the window is about to close. A late crossing means the paddle is near the end of its forward sweep, which is the best contact, so q = 1 gives the full bonus. The velocity follows from the speed and the angle:

```
q = \frac{t_c - t_{swing}}{0.150}, \qquad s_{new} = \min\!\left(s_{max},\; 1.08\,(1 + 0.10\,q)\,s\right), \qquad v_x = s_{new}\sin\theta, \qquad v_y = \mp\, s_{new}\cos\theta
```

v_y is negative (up the table) for a return by player 1 and positive (down) for player 2. The angle is measured from straight along the table, so a centre hit goes straight and an edge hit goes out at 55 degrees.

The ball starts each serve at 80 units/s. With no timing bonus the first return makes it 86.4, and the best-timed first return makes it about 95.0. The serve launch itself has no bonus. The speed resets to 80 at every serve. Because a ball hit near the edge is angled, it can reach a side edge before the other paddle line; the hitter then loses the point (see Serve and scoring). This is deliberate. With no side bounce, a paddle at the centre of the table keeps the ball on the table only up to about 22 degrees, an offset of about 0.4, so a hit more than about 4 units from the paddle centre is a risky shot.

## Serve and scoring

**Serve.** Before each point the ball is held 8 units in front of the serving player's paddle line, at the paddle's x, and moves with the paddle. When the serving player sends `swing` and the swing starts, the ball launches straight toward the opponent at 80 units/s (angle 0). This swing counts as a swing for cooldown purposes but is not a return, so the speed does not rise. If the serving player has not swung after 10 seconds, the ball launches by itself.

**Who serves.** The first server is chosen at random. The serve passes to the other player every 2 points, counted over the whole game.

**A point ends** in one of three ways, and the point goes to the player who did **not** lose it:

| What happens | Point goes to |
|---|---|
| The ball crosses the defender's paddle line without a return, then leaves the table by any edge (the end edge or a side edge) | The player who hit it last (the server, if it was an unreturned serve), because the defender missed a good shot |
| The ball centre leaves the table through a side edge (x below 0 or above 100) before it has crossed the defender's paddle line | The player who did not hit it last, because the shot was out |
| A player leaves or the 10 s reconnect time runs out | The other player, by forfeit |

After a point the ball stops, both players get `point` with the new score, and play pauses for 1.0 s before the next serve. Paddles keep their positions.

**Winning.** A game is won by the first player to reach 11 points with a lead of at least 2. At 10-10 or higher, play continues until one player leads by 2, with no upper limit. The server then sends `match_end`.

**Pause and resume.** When a player's connection drops, the match pauses and the current point is cancelled. The score does not change, the ball goes back to its held position in front of the same server, the speed returns to 80, and any open swing window or cooldown ends. Paddles keep their positions. When the player returns, the server sends `welcome` (with `resumed` true), `match_start` and `state`, then runs the 3 s countdown, and the point starts again from the serve, including the 10 s serve timeout. A drop during the 1.0 s pause after a point only holds that pause: when the player returns (after welcome, match_start and state) the rest of the pause runs out and the next serve follows, with no extra countdown. No time passes in the physics while the match is paused, and the phase stays paused until the countdown starts (or, after a drop in a point pause, until the pause continues).

## Worked examples

Each row is a test case with a stated result. Speeds are in units/s, and results are rounded to two decimals.

| # | Case | Given | Expected |
|---|---|---|---|
| 1 | Speed after returns | Serve at 80; n returns, each with q = 0 (no timing bonus) | n=1: 86.40; n=2: 93.31; n=10: 172.71; n=11: 186.53; n=12: 200 (uncapped 201.45) |
| 2 | Centre return | Contact offset 0, speed after return 86.40 | vx = 0; vy = 86.40 away from the paddle |
| 3 | Half-way return | Offset 0.5 (angle 27.5 degrees), speed 86.40 | vx = 39.90; vy magnitude 76.64 |
| 4 | Edge return | Offset 1 (angle 55 degrees), speed 86.40 | vx = 70.77; vy magnitude 49.56. Offset -1 gives vx = -70.77 |
| 5 | Reach limit | Ball crosses 10.0 from paddle centre / 10.1 from it, window open | 10.0: returned (offset 1). 10.1: not returned |
| 6 | Fast ball | Ball at y 133.5 moving down at 200, line at 135, one step | Ball ends the step at y 136.83 but crossed at f = 0.45, t_c = t + 0.0075 s; with window open and x in reach it is returned |
| 7 | Window timing | Swing starts at t = 1.000 s | Crossing at 1.149 s: returned. Crossing at 1.150 s: not returned |
| 8 | Cooldown | Swing at 1.000 s | A swing at 1.250 s is ignored. A swing at 1.300 s starts a new window |
| 9 | Paddle clamp | Paddle x 92, direction +1, one step | x = 93 (92 + 1.67 would pass the limit) |
| 10 | Serve launch | Player 1 serving, paddle x 50 | Ball held at (50, 127); on swing it moves at (0, -80) |
| 11 | Side exit | Player 1 returns at offset 1 (55 degrees) with the paddle at x = 80 and the ball crossing at x = 90, speed after return 86.40 (q = 0) | Ball reaches x = 100 after about 0.141 s, before it reaches player 2's line; the shot was out, so the point goes to player 2 |
| 12 | Winning scores | Final scores | 11-9: game over. 11-10: play on. 12-10: game over. 14-12: game over |
| 13 | Mid-window timing | First return at speed 80, ball crosses 75 ms after the swing start (q = 0.5) | New speed 90.72 (80 x 1.08 x 1.05) |
| 14 | Best timing | First return at speed 80, q = 1 (the limit as the window closes) | New speed 95.04 (80 x 1.08 x 1.10); at q = 0.99 it is 94.95 |
| 15 | Bonus at the cap | Incoming speed 190, q = 1 | New speed 200 (uncapped 225.72) |
| 16 | Resume after a drop | Score 8-7, ball mid-table at speed 150, player 2 drops during the rally and returns 6 s later | Score still 8-7; ball held in front of the same server at speed 80; no swing window open; 3 s countdown, then the serve |
| 17 | Player 2 controls | Player 2 holds Left on their own screen (the client sends direction -1); paddle x 50, one step | The server flips it to +1: x = 51.67 (50 + 1.67) |
| 18 | Missed ball, side exit | Player 1 returns; the ball crosses player 2's line unreturned at x = 96 moving right, and reaches x = 100 before the end edge | Point to player 1: player 2 missed a good shot |

## Open items

Values to confirm or tune in playtesting:

- All values in the constants table are decided; the ones most likely to need tuning are the paddle lines, the serve offset, the serve timeout and the pause after a point.
- Decided: a ball leaving through a side edge before it crosses the defender's paddle line scores for the player who did not hit it last. A ball that crosses the line unreturned scores for the hitter, wherever it leaves the table, as in real table tennis. Bouncing off the side edges was considered and not chosen.
- Decided: the 55 degree maximum angle stays as a deliberate risk. From the table centre the playable part of the reach is about 4 units each side of the paddle centre, so playtesting may still lower the angle.
- In v1 touch players get the same swing window as keyboard players; a wider window for touch is a possible later change.

Left out of v1 on purpose:

- Lag compensation (judging a swing against where the ball was when the key was pressed). It is deferred: story 6.6 plays with 100 ms of added delay, and lag compensation is built only if that feels unfair.
- Spin, table bounce, the net and ball height. The arc and shadow on screen are cosmetic.
- Paddle acceleration or any effect of paddle speed on the ball.
