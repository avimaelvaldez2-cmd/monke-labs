# Monke Labs

A Gorilla-Tag-style VR horror game that runs in the browser. Climb and swing around a sunny grove, then go down into the dark lab: find 3 fuses, power the generator and escape by elevator before the monsters catch you. Or be the monster yourself and hunt the monkes.

Play: https://avimaelvaldez2-cmd.github.io/monke-labs/

Open the link in the Meta Quest Browser and press **Play in VR**. It also plays on a computer (WASD, mouse, E to use, F for the flashlight) and on phones.

## The game
- **Monke Grove (spawn):** a treehouse with the computer (room code, name, color), a mirror, the server board and credits. The bunker door leads down to the lab.
- **The Lab:** the power fails as soon as you arrive. Find 3 fuses in the dark, plug them into the generator, then ride the elevator out.
- **Monsters:** every round three specimens are loose in the lab (the elevator tells you which). Each one has its own power:
  - **The Stalker:** hunts by sight and sound. Shine your flashlight in its face to slow it down.
  - **The Crawler:** hides in vents and lockers and bursts out when you get close.
  - **The Shade:** a wraith of smoke. When it sees you it kills every light nearby, your flashlight too.
  - **The Screecher:** rears up and shrieks. Anyone in earshot freezes for a few seconds.
  - **The Mimic:** looks like another monke, sometimes with a friend's name. It walks up to you, then shows its face.
  - **Porcelain:** a cracked doll that can't move while anyone is looking at it. Look away and it comes for you.
  - **The Weaver:** a giant spider that spins webs where you're about to walk. Get stuck and it comes running.
  - **The Watcher:** slow, covered in eyes. When it looks, every monster in the lab learns where you are.
- **Be the Monster:** walk down the path toward the bunker. Eight specimen tanks line it; press the button on a tank to become that monster, then go through the bunker door to hunt. Touch a monke with your claws to catch it. You see in the dark and monkes glow warm. If nobody else is in the lab, bot monkes come down the elevator for you to hunt. The **Be a Monke** button by the sign changes you back.
- **VR:** move by pushing off with your hands. Fingers follow trigger, grip and thumb. X toggles the flashlight, Y leaves the lab. As a monster, X, A or B uses your power instead (Q or F on a computer, POWER on a phone).

## Graphics
All lighting is baked ahead of time with a path tracer: soft shadows, light bouncing between surfaces, sun and sky, glowing panels and flickering light groups. The headset only has to draw it, so it stays smooth on Quest. Moving things (monkes, monsters) pick up the baked light from light probes. The flashlight lights surface detail live.

The baked maps live in `maps/`, the sound effects in `sounds/`. `index.html` needs both folders next to it.

## Playing with friends
Online play goes through free public relay servers, so it works on any network with no setup. Everyone who opens the page lands in the same public grove. To play privately, type the same room code at the treehouse computer.

## Credits
The monke player model is from the "simons brother pack" by **Gray!?**, **Tomzap27** and **Klombogt**. The credit also shows in game on the treehouse credits sign.

## Fonts
The menus use Lilita One and Nunito (both SIL Open Font License, see `fonts/`), embedded in the page.
