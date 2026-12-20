# Story tracker

One file per story, with the acceptance criteria, background and steps as checkboxes. Tick a story here when its file says it is done. Stories and criteria are in the [Development Plan](../Ping%20Pong%202%20Development%20Plan.md). The steps for later stories were written ahead of time, so adjust them when you reach the story.

Local first: Epics 1 to 5 and story 6.1 are built and checked on your machine. Azure work starts at 6.0, after the "playable locally" checkpoint described in the Development Plan.


## Epic 1: Server foundation and lobby

- [x] [1.1 Project skeleton](1.1-project-skeleton.md)
- [ ] [1.2 WebSocket endpoint and message models](1.2-websocket-endpoint-and-message-models.md)
- [ ] [1.3 Join the lobby](1.3-join-the-lobby.md)
- [ ] [1.4 Live lobby list](1.4-live-lobby-list.md)
- [ ] [1.5 Heartbeat and disconnect cleanup](1.5-heartbeat-and-disconnect-cleanup.md)
- [ ] [1.6 Origin check](1.6-origin-check.md)

## Epic 2: Invite flow

- [ ] [2.1 Send an invite](2.1-send-an-invite.md)
- [ ] [2.2 Accept an invite](2.2-accept-an-invite.md)
- [ ] [2.3 Decline an invite](2.3-decline-an-invite.md)
- [ ] [2.4 Cancel an invite](2.4-cancel-an-invite.md)
- [ ] [2.5 Invite expiry and disconnects](2.5-invite-expiry-and-disconnects.md)

## Epic 3: Match engine

- [ ] [3.1 Physics core](3.1-physics-core.md)
- [ ] [3.2 Swing window and cooldown](3.2-swing-window-and-cooldown.md)
- [ ] [3.3 Hit detection and return](3.3-hit-detection-and-return.md)
- [ ] [3.4 Serve, points and winning](3.4-serve-points-and-winning.md)
- [ ] [3.5 Match loop and updates](3.5-match-loop-and-updates.md)
- [ ] [3.6 Game over and rematch](3.6-game-over-and-rematch.md)
- [ ] [3.7 Leave a match](3.7-leave-a-match.md)

## Epic 4: React client

- [ ] [4.1 Project setup and connection](4.1-project-setup-and-connection.md)
- [ ] [4.2 Name entry](4.2-name-entry.md)
- [ ] [4.3 Lobby](4.3-lobby.md)
- [ ] [4.4 Invite popup and waiting](4.4-invite-popup-and-waiting.md)
- [ ] [4.5 Match view](4.5-match-view.md)
- [ ] [4.6 Game over](4.6-game-over.md)
- [ ] [4.7 Controls: keyboard and touch](4.7-controls-keyboard-and-touch.md)
- [ ] [4.8 Swing animation and hit effects](4.8-swing-animation-and-hit-effects.md)
- [ ] [4.9 Own-paddle prediction](4.9-own-paddle-prediction.md)

## Epic 5: Reconnect and edge cases

- [ ] [5.1 Resume a match after a dropped connection](5.1-resume-a-match-after-a-dropped-connection.md)
- [ ] [5.2 Reconnect screens on the client](5.2-reconnect-screens-on-the-client.md)
- [ ] [5.3 Duplicate sessions](5.3-duplicate-sessions.md)
- [ ] [5.4 Input limits](5.4-input-limits.md)
- [ ] [5.5 Server restart](5.5-server-restart.md)

## Epic 6: Azure deployment and CI/CD

- [ ] [6.0 Accounts and sign-in setup](6.0-accounts-and-sign-in-setup.md)
- [ ] [6.1 Container image](6.1-container-image.md)
- [ ] [6.2 Terraform infrastructure](6.2-terraform-infrastructure.md)
- [ ] [6.3 Continuous integration](6.3-continuous-integration.md)
- [ ] [6.4 Deployment pipeline](6.4-deployment-pipeline.md)
- [ ] [6.5 Cost guard](6.5-cost-guard.md)
- [ ] [6.6 Deployment verification](6.6-deployment-verification.md)
- [ ] [6.7 Lag compensation (only if story 6.6 shows it is needed)](6.7-lag-compensation.md)
