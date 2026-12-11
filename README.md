# Monke Labs

A multiplayer gorilla-movement VR game that runs in the browser.

Play: https://avimaelvaldez2-cmd.github.io/monke-labs/

Open the link in the Meta Quest Browser and press **Play in VR**.

## Sound
All sound effects live in `sounds/` as MP3 files (hand taps per material, splashes, coins, monsters, ambience loops for every area and menu music). The game plays them with 3D positioning (HRTF), distance muffling and room echo that changes per area. If the folder is missing, it falls back to simple built-in sounds.

## VR
Press **Play in VR** to start on a floating island with a menu (Play, Settings, How to play, Exit VR). Point and pull the trigger, or tap buttons with your hand. In the game, the **Y button** opens the pause menu.

## Playing with friends
Online play goes through free public relay servers (EMQX, HiveMQ, Mosquitto and Eclipse), so it works on any network with no setup. Everyone who opens the page lands in the same public spawn. To play privately, type the same room code at a computer in the game.

## Fonts
The menus use Lilita One and Nunito (both SIL Open Font License, see `fonts/`), embedded in the page.

## Credits
The monke player model is from the "simons brother pack" by **Gray!?**, **Tomzap27** and **Klombogt**. The credit also shows in game on the mirror sign and the server board.
