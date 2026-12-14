# Multiplayer Ping Pong: UI Specification

Dec 12, 2026 (updated Dec 13, 2026) · @Mike

This is what a developer needs to build the nine screens exactly as mocked up: the named values, the parts of each screen and their states, the text, the images and the motion. The mockups, the swing clip and the asset previews show how it should look; this doc gives the numbers and rules behind them.

## Design tokens

The look is a dark room with one blue table. Use these names in the client's CSS variables so a value can change in one place. The font is Inter (weights 400, 500, 600, 700), with the system sans-serif as the fallback.

**Colors**

| Token | Value | Used for |
|---|---|---|
| `--bg-deep` | #0B0E13 | Page edge and vignette |
| `--bg` | #121821 | Main background |
| `--bg-spot` | #2A3445 | Centre of the background spotlight |
| `--panel` | #161D28 | Lobby rows, score panel |
| `--panel-raised` | #1A2230 | Popups, your own lobby row |
| `--border` | #263041 | Panel and row borders |
| `--border-strong` | #4A5668 | Secondary buttons, key caps |
| `--text` | #E8ECF1 | Main text |
| `--text-muted` | #A9B4C4 | Secondary text and hints |
| `--text-faint` | #8996A8 | Disabled labels, control hints |
| `--primary` | #2563EB | Primary button |
| `--focus` | #5B9BFF | Focus ring, selected input border |
| `--status-available` | #3FB950 | Available dot |
| `--status-busy` | #F5B942 | Playing a match dot |
| `--status-pending` | #8996A8 | Answering or sending an invite (grey ring) |
| `--table-felt` | #3482E6 to #2160BE to #153F8A | Table (image, for reference) |

**Paddle palette** (the server stores the name only)

| Name | Swatch color |
|---|---|
| red | #D32F2F |
| black | #1E1E21 |
| green | #2E9E55 |
| purple | #8E5BD9 |
| orange | #F08A24 |
| pink | #E8579B |

**Type scale** (Inter)

| Token | Size / weight | Used for |
|---|---|---|
| `--fs-score` | 44 / 700 (56 on game over) | Score digits |
| `--fs-title` | 32 to 36 / 600 | Screen titles |
| `--fs-popup-title` | 24 / 600 | Popup headings |
| `--fs-body` | 16 / 400 | Body text, inputs, buttons |
| `--fs-row` | 15 / 600 | Player names |
| `--fs-small` | 14 / 400 | Hints, secondary text |
| `--fs-caption` | 13 / 400 | Status words, helper text |

**Shape and spacing**

- Radius: 6 (key caps), 10 (inputs, small buttons), 12 (large buttons), 14 (rows, panels), 20 (popups), 999 (pills).
- Spacing steps: 4, 8, 12, 16, 24, 32 px. Screen padding is 28 px top and 32 px sides on desktop.
- Popup shadow: 0 30px 70px rgba(0, 0, 0, 0.6). Dimming layer behind a popup: rgba(7, 9, 13, 0.72).
- Borders are 1 px, except the selected input (2 px) and selected swatch (3 px white ring).

## Components

Sizes are for desktop; phone adjustments are under Responsive rules.

| Component | Size and style | States |
|---|---|---|
| Primary button | Height 50 (Join lobby 52), radius 12, `--primary` fill, white text 16 / 600 | Default; hover slightly lighter; pressed slightly darker; disabled at 40% opacity with no pointer; focus shows a 2 px `--focus` ring |
| Secondary button | Same size, transparent fill, 1 px `--border-strong`, `--text` | Same states as primary |
| Small button (Invite, Leave) | Height 40 or 36, radius 10 | Same states |
| Text input | Height 48, radius 10, fill #0F141B, 16 text, 1 px `--border-strong` | Default; focus 2 px `--focus` border; error 2 px red border (#E5534B) with a message below; filled |
| Color swatch | 46 px circle, 2 px light border, gap 14 | Default; hover brighter border; selected: 3 px white ring, a check mark and the name shown in text below; focus ring |
| Lobby row | Height 64, radius 14, `--panel`, 1 px `--border`, padding 0 16. Avatar circle 36 in the player's paddle color, name 16 / 600, status below it | Others: Available (Invite button), Playing a match, Answering an invite, Sending an invite (label instead of a button). Your row: `--panel-raised` with a `--focus` border and the text "(you)" |
| Status label | 8 px dot plus a word, 13 text | Available (green dot), Playing a match (amber ring icon), Answering an invite and Sending an invite (grey ring icon). Never color alone |
| Popup | Width 400, padding 32, radius 20, `--panel-raised`, 1 px #33425A, centred, over the dimming layer | Opens with a fade and scale; closes on its action or on the server's message |
| Countdown ring | 76 px circle: a blue arc on a faint track, seconds in the centre | Counts down from 15 in 1 s steps; the arc shrinks smoothly |
| Score panel | Width 320, padding 20 22, radius 16, `--panel`. Two rows: color dot 30, name 17 / 600, score 44 / 700 | The score pops (scale 1.35 for 150 ms) when it changes |
| Key cap | Height 26 to 30, radius 6, 1 px `--border-strong`, fill #222B39 | Static hint |
| Swing button (touch) | 140 by 84, radius 42, `--primary`, "Swing" 20 / 700 | Pressed state darker; disabled during cooldown at 50% opacity |
| Spinner | 52 to 56 px ring, blue arc | Rotates once per second; amber arc on the reconnecting popup |

## Screens 1 to 5

All screens are 960 by 680 on the mockup canvas and fill the window in the build. The background is the dark room (`--bg` with a soft `--bg-spot` spotlight) behind everything.

### 1. Connecting

- Layout: centred column with the wordmark (ball icon and "Table Tennis Online") at the top, a spinner, a heading, a line of explanation and an attempt pill.
- Shows after Join is pressed while the socket opens, after a drop, and at once on a page load that has a stored session to resume.
- Retry delay grows from 1 s up to 10 s. The pill shows "Connecting, attempt n". After 12 failed attempts in a row (about two minutes) the spinner stops, the heading changes to the "can't reach the server" text and a Try again button restarts the retries.
- Leaves when welcome arrives: to the lobby, or back to the match if a seat is being resumed. After a lobby drop the client rejoins by an automatic hello with the stored name, color and token. If hello is refused (name_taken, invalid_name or lobby_full), the screen goes to name entry with that error.
- After session_replaced, rate_limited, idle_timeout or Leave the client does not reconnect by itself: it shows that message and stays there (name entry after Leave). After idle_timeout the message comes with a Rejoin button, which returns to name entry with the name and color filled in.

### 2. Name entry

- Layout: two columns. Left (520 wide): wordmark, title, one line of explanation, name field, color swatches, Join lobby button and a controls hint at the bottom. Right: the decorative table image with a red and a black paddle.
- The name field is focused on load. Enter submits.
- Join lobby is disabled while the name is empty. Pressing it (or Enter) opens the connection and shows the Connecting screen; nothing connects before that.
- Errors from the server (`name_taken`, `invalid_name`, lobby_full, not_joined) appear under the field in the error color, and the field keeps its text.
- The selected color is named in text under the swatches. Red is selected by default.

### 3. Lobby

- Layout: header row (wordmark on the left, your name pill and a Leave button on the right), title "Lobby" with the online count, then the list (612 wide) and a "How a match works" panel (264 wide) on the right.
- The list shows your row first, then others in the order the server sends. Each update replaces the list in place without moving the page.
- Only an Available player has an Invite button. Pressing it sends `invite` and opens the waiting screen.
- Empty state: "No one else is online yet." under your row.
- The online count includes you.
- Notices last 4 s. They cover invite results (see screen 5) and "The match ended.", shown after a server restart or an expired match result.

### 4. Incoming invite

- Layout: the lobby behind the dimming layer and a centred popup: countdown ring, "Theo wants to play", a line about the rules, then Decline (secondary) and Accept (primary) side by side.
- Opens on `invite_incoming`; the ring starts at `expires_in` (15 s).
- Accept and Decline send `invite_response` and close the popup. If the server sends `invite_update` first (cancelled or expired), the popup closes by itself.
- The popup has no keyboard shortcuts; Accept and Decline are clicked.

### 5. Waiting for a reply

- Layout: the lobby behind the dimming layer and a centred popup: spinner, "Waiting for Theo", "Your invite was sent. It expires in n seconds if there is no answer." and a Cancel invite button.
- Cancel sends `invite_cancel` and closes the popup.
- The countdown starts from `expires_in` in `invite_sent`; the client does not assume 15 s.
- If the server cancels the invite (for example the invitee disconnected), `invite_update` with `cancelled` closes the popup and the lobby shows "Invite cancelled" for 4 s. The invitee's popup just closes, with no notice.
- On `invite_update` with declined or expired, the popup closes and the lobby shows a short notice for 4 s ("Theo declined" or "Invite expired"). On `match_start` it is replaced by the match.

## Screens 6 to 9

### 6. Match

- Layout (desktop): the table image on the left in a tall frame (scaled to fit the window height and keeping its 2:3 shape; in the 960 by 680 mockup the frame is 408 by 588 including the net-post and shadow margin, and the table inside it is 360 by 540), the score panel and controls hint on the right. Nothing covers the play area.
- The table is drawn from the server's logical 100 by 150 units, so 1 unit is 3.6 px at the desktop mockup size (the art is drawn at 4.2 px per unit). The scale is `table height in px / 150`.
- Your paddle is always at the bottom. For the second player the picture is turned 180 degrees (x becomes 100 minus x, y becomes 150 minus y), and the left and right keys still mean the left and right of their own screen.
- Paddles use their palette colors. If both colors match, your own paddle gets a 2 px light outline.
- The ball is drawn with its shadow offset below it. Cosmetic arc: height 16 units rising to the bounce at 70% of the way across, then a 5 unit hop; it does not affect hits.
- The score panel shows both names, color dots, scores, the line "Your serve" or "Theo serves", and the key caps (move, swing).
- Before the first serve a large 3, 2, 1 countdown shows over the table centre.
- After a point the score pops and a label ("Point: Maya") shows under the table for 1 s.

### 7. Opponent reconnecting

- The match view stays behind the dimming layer, with a centred popup: amber spinner, "Theo lost connection" and "The match is paused. If Theo is not back in n seconds, you win by forfeit."
- The number counts down from the grace value in opponent_status (10). There is no button; the popup closes when `opponent_status` says connected (then the 3, 2, 1 countdown runs, unless the drop came in the pause after a point) or when `match_end` arrives.
- When it is your own connection that drops, the Connecting screen is shown instead.

### 8. Game over

- A centred popup over the dimmed final match view: "GAME OVER" in small caps, "Maya wins" (32 / 700), the score from match_end (56 / 700, for example 11 : 8), the line "Maya vs Theo", then Back to lobby (secondary, sends leave_match) and Rematch (primary).
- If the reason is forfeit or timeout, a line states it ("Theo left the match" or "Theo lost connection"). If you are the player who lost the connection, the timeout line reads "You lost connection". If you returned after losing your seat, only Back to lobby is shown, and it does not send leave_match.
- After you press Rematch the button becomes "Waiting for Theo" and is disabled. If the opponent leaves, Rematch is removed and the line says so.
- When the opponent offers (`rematch_update` with `offered`), the line reads "{name} wants a rematch" and Rematch stays enabled. An offer lasts 20 s; if `expired` arrives, the line reads "No answer to the rematch" and only Back to lobby remains.
- If you lost, the heading reads "Theo wins" and everything else is the same.

### 9. Match on a phone (390 by 844 portrait)

- Top bar (height about 44 from the top): opponent dot, name and score on the left, "First to {points}" in the middle, your score, name and dot on the right (score 30 / 700, name 15 / 600).
- The table is centred between the bar and the controls, at most 300 by 450 px (the same 2:3 shape as everywhere else), and shrinks to fit shorter screens. The controls area fills the bottom 284 px. On a 390 by 844 screen the budget is 44 px safe area, 44 px bar, 472 px for the table and its gaps, and 284 px controls, so a 450 px table has about 11 px above and below. The mockup draws the table smaller (about 265 by 397 inside a 300 by 432 frame); the numbers here win.
- Controls: the left half of the area is "Hold to move left", the right half "Hold to move right", divided by a dashed line. A Swing button (140 by 84) sits in the centre. Holding a half sends `move`; releasing sends `move` 0.
- The Swing button is disabled and dimmed during the 0.3 s cooldown.
- Popups on a phone are full width with 16 px side margins.

## Copy deck

All UI text in one place. `{name}` and `{n}` are filled in by the client. Server error codes map to the messages below; an unknown code shows the generic one. Match texts take the points to win, win margin and countdown from the match_start config; the lobby and invite texts take the points and margin from rules in the welcome message.

| Key | Text | Where |
|---|---|---|
| app.name | Table Tennis Online | Wordmark |
| connecting.title | Waking the server | Connecting |
| connecting.body | The game server sleeps when no one is playing. It can take up to a minute to start. | Connecting |
| connecting.attempt | Connecting, attempt {n} | Connecting |
| name.title | Pick a name and a paddle | Name entry |
| name.body | No account needed. Players online can see your name and invite you to a match. | Name entry |
| name.label | Your name | Name entry |
| name.helper | Names must be unique among players online. | Name entry |
| color.label | Paddle color | Name entry |
| color.selected | Selected: {color}. If your opponent picks the same color, your own paddle is outlined. | Name entry |
| name.join | Join lobby | Name entry |
| hint.controls | Controls: left and right arrows to move, space to swing. | Name entry |
| error.name_taken | That name is already in use. Try another. | Name entry |
| error.invalid_name | Use 1 to 16 letters, digits, spaces, hyphens or underscores, with at least one letter or digit. | Name entry |
| error.lobby_full | The lobby is full right now. Try again in a minute. | Name entry |
| error.player_busy | That player is not available right now. | Lobby notice |
| error.session_replaced | You joined from another tab, so this one was disconnected. | Connecting |
| error.rate_limited | You were disconnected for sending too many messages. Reload the page to rejoin. | Connecting |
| error.idle_timeout | You were disconnected after 10 minutes without activity. | Connecting |
| connecting.rejoin | Rejoin | Connecting button |
| error.bad_message | Something went wrong. Please reload the page. | Any |
| error.not_joined | Please enter a name to join first. | Name entry |
| error.invalid_target | That player is no longer online. | Lobby notice |
| error.no_invite | That invite is no longer available. | Lobby notice |
| error.not_in_match | That match has already ended. | Lobby notice |
| error.generic | Something went wrong. Please try again. | Any |
| lobby.title | Lobby | Lobby |
| lobby.count | {n} players online (1 player online) | Lobby |
| lobby.empty | No one else is online yet. | Lobby |
| lobby.you | (you) | Lobby row |
| status.idle | Available | Lobby row |
| status.playing | Playing a match | Lobby row |
| status.invited | Answering an invite | Lobby row |
| status.inviting | Sending an invite | Lobby row |
| lobby.invite | Invite | Lobby row |
| lobby.leave | Leave | Lobby header |
| lobby.howto.title | How a match works | Lobby panel |
| lobby.howto.body | First to {points} points, win by {margin}. Invite someone who is available and wait for their answer. | Lobby panel |
| invite.incoming.title | {name} wants to play | Popup |
| invite.incoming.body | First to {points} points, win by {margin}. The invite expires when the timer runs out. | Popup |
| invite.accept / invite.decline | Accept / Decline | Popup |
| invite.waiting.title | Waiting for {name} | Popup |
| invite.waiting.body | Your invite was sent. It expires in {n} seconds if there is no answer. | Popup |
| invite.cancel | Cancel invite | Popup |
| notice.declined | {name} declined | Lobby notice |
| notice.expired | Invite expired | Lobby notice |
| notice.cancelled | Invite cancelled | Lobby notice |
| match.rules | First to {points}, win by {margin} | Match |
| match.serve.you / match.serve.them | Your serve / {name} serves | Match |
| match.point | Point: {name} | Match |
| match.hint.keys | arrows move, space swings (shown as key caps) | Match |
| match.hint.touch | Hold to move left / Hold to move right | Phone |
| match.swing | Swing | Phone button |
| reconnect.title | {name} lost connection | Overlay |
| reconnect.body | The match is paused. If {name} is not back in {n} seconds, you win by forfeit. | Overlay |
| over.label | GAME OVER | Popup |
| over.winner | {name} wins | Popup |
| over.reason.forfeit | {name} left the match | Popup |
| over.reason.timeout | {name} lost connection | Popup |
| over.reason.timeout.self | You lost connection | Popup |
| over.lobby / over.rematch | Back to lobby / Rematch | Popup |
| over.waiting | Waiting for {name} | Popup button |
| over.left | {name} left | Popup line |
| over.offered | {name} wants a rematch | Popup line |
| over.expired | No answer to the rematch | Popup line |
| connecting.failed.title | We can't reach the game server | Connecting |
| connecting.failed.body | Check your internet connection, then try again. | Connecting |
| connecting.retry | Try again | Connecting button |
| match.ended | The match ended. | Lobby notice |
| rotate.title | Please rotate your device | Full-screen message |
| rotate.body | This game works in portrait mode on touch screens. If you are in a match, it keeps running. | Full-screen message |

## Asset manifest

All images are pre-rendered, top-down, with transparent backgrounds except the room. Sizes are in pixels and are 2x the size shown on screen, so they stay sharp on high-resolution displays. The images are PNG only in v1. All images are preloaded before the match view opens.

| File | Size | Used for |
|---|---|---|
| `table.png` | 840 x 1260 | The table, drawn at 420 x 630 as art, shown at 360 x 540 in the desktop mockup and scaled to the window |
| `net.png` | 960 x 96 | The net, drawn over the table and under the ball when it is low |
| `ball.png` | 80 x 80 | The ball, drawn at 40 x 40 at the mockup size, about 11 units across at the mockup scale of 3.6 px per unit. The physics ball is 5 units across (radius 2.5), so the picture is drawn about twice as large to read well; hits ignore the picture |
| `ball-shadow.png` | 80 x 48 | Soft shadow under the ball, offset below it |
| `room.png` | 1080 x 1600 | Background of the match view, scaled to cover the window |
| `paddle-{color}.png` | 400 x 600 | Static paddle for name entry and swatches; six colors (red, black, green, purple, orange, pink) |
| `{color}-a{0..8}.png` | 305 x 202 | Right-sweep swing frames, 9 per color |
| `{color}-b{0..8}.png` | 307 x 204 | Left-sweep swing frames, 9 per color |

Other notes:

- Swing frames are drawn so that frame 0 is the resting paddle. Anchor each set at the blade centre of its frame 0 (right sweep: 157, 77; left sweep: 153, 70, in frame pixels) so the paddle sweeps around that point.
- The opponent's paddle uses the same frames, turned 180 degrees.
- The blade is drawn about 16 units wide on the table, a little wider than the 14-unit paddle. The server's paddle width of 14 and the reach of 10 are what decide hits, not the picture.
- The font file is Inter, loaded from the site's own files, not a third-party host.
- There is no sound in v1, so there are no audio assets.

## Motion

The swing clip shows these effects working together. Match motion runs at the display's frame rate, interpolating between server snapshots (about 30 per second); your own paddle is also predicted locally (Development Plan story 4.9).

| Effect | Trigger | Timing | Detail |
|---|---|---|---|
| Swing | Space or Swing button | 150 ms forward, 150 ms back | 9 frames across the first 150 ms, then back to frame 0 across the next 150 ms. Starts on the same frame as the key press. A second press during the 300 ms is ignored |
| Swing set | Ball position when the swing starts | n/a | Ball right of the paddle: right-sweep frames. Left: left-sweep frames. Chosen once at the start and kept until the swing ends |
| Opponent swing | `swinging` flag in `state` | Same as above | Plays when the flag turns on; no prediction |
| Paddle nudge | A `hit` message | 80 ms | Paddle moves 4 px toward the net and back |
| Ball squash | A `hit` message | 60 ms | Ball drawn 25% wider and shorter |
| Hit ring | A `hit` message | 250 ms | White ring, 3 px line, grows from 10 to 44 px while fading out |
| Ball trail | Ball in play | Continuous | 14 recent positions, fading; brighter and longer as speed rises toward 200 units/s |
| Ball shadow | Ball in play | Continuous | Shadow stays on the table surface and fades slightly as the ball's arc rises |
| Score pop | Score changes | 150 ms | Digit scales to 1.35 and back |
| Point label | A point | 1 s | Text under the table fades out over the last 0.5 s |
| Popup | Open and close | 150 ms | Fade in with a small scale from 0.96 to 1; fade out on close |
| Countdown ring | Invite popups | 15 s | Arc shrinks smoothly; the number changes each second |
| Spinner | Connecting, waiting, reconnecting | 1 s per turn | Linear rotation |
| Reduced motion | The system "reduce motion" setting | n/a | Not handled in v1; the ball trail and hit ring still play |

## Responsive rules and accessibility

**Responsive rules**

| Window | Layout |
|---|---|
| Wider than 800 px, any height | Desktop layout: table on the left, score panel on the right (name entry: two columns; lobby: list and help panel) |
| 800 px or narrower, or portrait | Phone layout: score in a top bar, table centred below it, touch controls in the bottom 284 px; popups full width with 16 px side margins; name entry and lobby become one column |
| Short windows | The table scales down to fit the height; the score panel never overlaps it |

- The table keeps its 2:3 shape at every size and is centred in its area. The scale is table height in px divided by 150.
- Touch controls show when the device has a touch screen; the keyboard hint shows otherwise. The name-entry hint follows the same rule: the keyboard text on keyboard devices, the touch text (Hold to move left / right, Swing button) on touch devices. Both can be active on a laptop with a touch screen.
- Minimum supported width is 360 px.
- Touch devices work in portrait only. On a device whose main input is touch (a coarse pointer), a window wider than it is tall shows a full-screen "Please rotate your device" message instead of the app, on every screen. The socket stays open; if a match is running, the client sends `move` 0 when the message appears, and play continues without that player's input until they rotate back. Laptops with a touch screen are not affected, because their main input is a mouse or trackpad.
- Page scrolling is switched off during a match so the arrows, space and touch drags do not move the page.

**Accessibility in v1**

- Contrast: main text on the dark background is about 15:1, muted text on panels about 8:1, and white text on the primary button 5.2:1. All are above the 4.5:1 minimum.
- Lobby status uses a word and an icon as well as color. Paddle colors always appear with their name in text on the name entry screen.
- Buttons and swatches are native or properly labelled controls, with a visible focus ring. Swatches have labels such as "Red paddle, selected". Menus are mouse and touch only in v1, so Tab order is not designed or tested.
- Popups are modal: clicks outside them do nothing until the player accepts, declines or the timer ends.
- The game itself needs fast timing, so it is not designed for screen readers. The lobby and menus should still read sensibly in one.
- Not planned for v1: reduced-motion handling, a colorblind palette option, and playing with other input devices.

## Open items

- **Controls settled:** in a match, left and right arrows move the paddle and space swings. Menus, the lobby and popups are mouse and touch only; the one exception is Enter in the name field, which submits it. This matches the solution design.
- **Values I set that the mockups do not show:** the error color #E5534B, the hover and pressed shades of buttons, the 800 px breakpoint, the 360 px minimum width, the 4 s lobby notice, and the 150 ms popup fade. Change them freely.
- **Swing art:** the four extra colors were recolored by script from the red frames. Check them in the clip before they ship.
- **Final wording:** the copy deck is a first pass. Every server error code in the protocol now has a message.
- **Ball shadow:** `ball-shadow.png` (80 x 48, a soft dark ellipse at up to 50% opacity) is now in the table-ball-room folder. Check how it looks under the ball on the table, and adjust its opacity if it is too strong or too faint.
- **Frame sizes:** the right-sweep frames in the files are 305 x 202 and the left-sweep frames are 307 x 204, and the manifest now says so. Keep each set's anchor point with its own set.
- **Touch swing window:** v1 uses the same 150 ms window for keyboard and touch. A wider window for touch players is a possible later change; it would need a touch flag in hello.
- **Left out of v1:** sound, reduced-motion handling, a light theme, and any chat or emoji.
