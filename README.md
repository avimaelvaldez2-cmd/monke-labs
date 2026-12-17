# Monke Labs

A Gorilla-Tag-style VR horror game that runs in the browser. Climb and swing around a sunny grove, then go down into the dark lab: find 3 fuses, power the generator and escape by elevator before the monsters catch you. Or play **Be the Monster** (one player hunts everyone else across four maps and four modes), or **Don't Splash** (cross a flooded pool without making a sound).

Play: https://avimaelvaldez2-cmd.github.io/monke-labs/

Open the link in the Meta Quest Browser and press **Play in VR**. It also plays on a computer (WASD, mouse, E to use, F for the flashlight) and on phones.

## Menus
- **Home screen:** the logo, **Play** and **Play in VR**, Settings, How to play, your monke's name and color, the server status, and cards for the three modes. Clicking a card starts you next to that mode's door.
- **VR home:** in VR you start by the campfire in the grove with the menu in front of you. Point a controller at it and pull the trigger. It has Play, start-at-a-door buttons, Settings (sound, music, voice chat, turning, graphics), the players in your room (with mute buttons) and the VR controls. **Y** opens the same menu while you play, with Resume, a button to leave the lab, match, lobby or pool you're in, and the VR home screen.

## The game
- **Monke Grove (spawn):** a treehouse with the computer (room code, name, color), a mirror, the server board and credits. The bunker door leads down to the lab. The green **Be the Monster** door on the west side leads to the Monster Lobby, and the blue pool house on the east side is **Don't Splash**. On the south side is the mining camp: the lift down to **Monke Mines**, the ore grinder and the **Monke Mart** shop. Music plays while you're in the grove.
- **The Lab:** the power fails as soon as you arrive. Find 3 fuses in the dark, plug them into the generator, then ride the elevator out.
- **Monsters:** every round three specimens are loose in the lab (the elevator tells you which). They're all horror gorillas, each with its own look and power: they knuckle-walk when they prowl, stand up and beat their chests when they spot you, gallop when they chase and rear up to grab, and each has its own move when it uses its power.
  - **The Stalker:** a starved, ashen gorilla with very long arms and needle teeth. Hunts by sight and sound. Shine your flashlight in its face to slow it down.
  - **The Crawler:** a small, shaggy ape with six red eyes that scuttles low like a spider. Hides in vents and lockers and bursts out when you get close.
  - **The Shade:** a black gorilla whose lower half is smoke, with a violet glow and slit eyes. When it sees you it kills every light nearby, your flashlight too.
  - **The Screecher:** a red-brown ape with a huge jaw and a throat sac that glows when it screams. Rears up and shrieks. Anyone in earshot freezes for a few seconds.
  - **The Mimic:** looks like another monke, sometimes with a friend's name. It walks up to you, then shows its face.
  - **Porcelain:** a cracked china gorilla with a painted doll face. It can't move while anyone is looking at it. Look away and it comes for you.
  - **The Weaver:** a gorilla's top half on a giant spider's body. Spins webs where you're about to walk. Get stuck and it comes running.
  - **The Watcher:** a tall, slow, golden ape whose face is a cluster of eyes, with more on its chest and palms. When it looks, every monster in the lab learns where you are.
- **VR:** move by pushing off with your hands. Fingers follow trigger, grip and thumb. X toggles the flashlight, Y opens the menu. As a monster, X, A or B uses your power instead (Q or F on a computer, POWER on a phone).

## Be the Monster
Go through the green door on the west side of the grove into the **Monster Lobby**.
- **Pick your monster:** eight specimen tanks line the left wall. Press a tank's button; if you're picked as the monster, you become that one. Your hands turn into its big clawed gorilla hands, and everyone else sees you as the full monster, arms following your real hands.
- **Monster chance:** everyone starts with a random chance that grows while you play. When a match starts, the game picks the monster by those chances (higher chance, more likely). After you've been the monster, yours goes back to 0%. The big board by the lift shows everyone's chance.
- **Vote for a map:** Backrooms (endless yellow rooms), Halls (a school at night), Caves (crystals and an old mine) or Facility (the lab with the power cut). Most votes wins; no votes picks one at random.
- **Vote for a mode:**
  - **Classic:** one monster hunts everyone.
  - **Two Monsters:** two monsters hunt together (an AI monster fills in if there aren't enough players).
  - **Infection:** caught monkes turn into monsters until nobody is left.
  - **Shapeshifter:** the monster looks like a normal monke until it reveals its monster (it's revealed automatically with a minute left).
- **Start:** a match starts 30 seconds after someone is in the lobby, or 5 seconds after anyone presses **START**.
- **The match:** 3 minutes. Monkes win if anyone is still uncaught when the timer runs out; the monster wins by catching everyone. The monster is released 8 seconds after the monkes. Bot monkes fill in when there are fewer than 4 monkes.
- **Monster cam:** if you're caught (or arrive mid-match), you go back to the lobby and can watch the match on the big screen, which follows the monster.

### Cheese pull
Like the cheese pulls in Gilla: as a monster, grab a monke's head with one claw and its body with the other and pull them apart. The neck stretches out into strings like melted cheese until it snaps and the head comes off; the monster holds the pieces up for a moment like a trophy.
- **VR:** squeeze **GRIP** before your claw touches a monke (an open claw still catches it the normal way, a gripping claw grabs). Grab the head with one hand and the body with the other, then pull your hands apart. The further apart, the faster it snaps.
- **Computer:** hold the **right mouse button** (or **G**) with a monke in front of you to grab it with both claws; keep holding to pull, and click to yank it faster.
- **Phone:** hold **GRAB**; tap **USE** to yank.
- **Breaking free:** a grabbed monke can escape before the snap: shake your arms in VR, mash WASD and Space on a computer, or mash JUMP and flick the stick on a phone. One claw is easier to escape than two. After breaking free you can't be grabbed or caught for a couple of seconds, so run. Bots struggle too.
- Both players see the race: the monster's meter shows the pull and how close the monke is to breaking free, and the monke's shows its struggle and its neck. Everyone nearby (and anyone watching the monster cam) sees who got cheese pulled, and the monster cam swings around to the side to show it.

## Don't Splash
Walk into the blue pool house on the east side of the grove. It's a horror obby in huge, bright, white-tiled poolrooms, inspired by the Roblox game Don't Splash.

- **Waiting room:** stand on **NARROW**, **MIX** or **BIG** to vote for the course. The round starts when the 36-second clock runs out, or 5 seconds after everyone has voted.
- **The course:** a flooded hall 48 m wide and 220 m long, in five rooms laid out fresh every round: a pillar hall, a broken walkway, sinking tiles, moving platforms, and a memory bridge where only one tile in each row of five is real (the safe path lights up every 14 seconds). Paths wind across each room, with extra platforms off to the side. Reach the EXIT within 7 minutes.
- **The Listener:** a tall, hairless, wet white ape with no eyes and huge ears. Blind, but the moment anyone touches the water (falling in, wading, a hand dipped in it in VR) it comes running straight at them, from anywhere in the hall. It keeps chasing while they're in the water, and for a few seconds after their last splash, then searches where it last heard them. One Listener hunts groups of up to 3, two hunt bigger groups. The screen goes red when it's close enough to grab you, even mid-jump over its head.
- **Death room:** caught players watch a big screen that shows what a living player sees, switching to the next player every 30 seconds. The waiting room has the same screen. Everyone goes back to the waiting room when the round ends.

## Monke Mines
Mine ore, grind it into coins, spend the coins at Monke Mart.
- **The lift:** step into the cage on the south side of the grove and wait a moment. It takes you down to Monke Mines, a big cave under the grove; the same lift brings you back up.
- **Mining:** you start with a **wooden pickaxe**, which comes out when you reach the mine. Ore grows in the cave walls: coal and copper in the upper tunnels, iron and gold in the deep caverns, glowing green Monkite and diamonds in the grottos at the far end. Better ore needs a better pickaxe. In VR, swing the pickaxe at the ore. On a computer, aim at it and hold the mouse button (or E); on a phone, aim and hold **USE**. Mined ore grows back after a minute or so. Your flashlight works down there (F, or X in VR).
- **Your backpack:** ore goes into your backpack until it's full. The coins and backpack meter show at the top right (in VR, raise your left hand in front of your face, or press Y).
- **The grinder:** next to the lift. Its screen lists what you're carrying and what it's worth. Press the big red button to grind it all into coins.
- **Monke Mart:** the stall next to the grinder. Point at an item (or touch it in VR) to pick it, then press it again to buy it.
  - **Pickaxes:** Stone (120 coins, mines iron), Iron (450, gold), Gold (1,500, Monkite), Diamond (5,000, diamonds). Each one also hits harder.
  - **Backpacks:** Satchel (150, holds 25), Backpack (600, 60), Big Pack (2,000, 150), Mega Pack (6,000, 400). You wear it on your back.
  - **Hats:** party hat, miner helmet, chef hat, propeller cap, top hat, viking helmet, crown, halo. **Faces:** shades, mustache, mine goggles, monocle, neon visor. Press an item you own to wear it or take it off. Friends see what you wear, and so does the treehouse mirror.
- Coins, ore and everything you buy are saved in your browser.

## Graphics
All lighting is baked ahead of time with a path tracer: soft shadows, light bouncing between surfaces, sun and sky, glowing panels and flickering light groups. The headset only has to draw it, so it stays smooth on Quest. Moving things (monkes, monsters) pick up the baked light from light probes. The flashlight lights surface detail live.

The baked maps live in `maps/`, the sound effects in `sounds/`. `index.html` needs both folders next to it.

## Playing with friends
Send your friends this link: https://avimaelvaldez2-cmd.github.io/monke-labs/ (the menu's **Copy link** button copies it). Everyone lands in room PUBLIC. For your own room, everyone types the same code at the treehouse computer. A message shows when a friend joins or leaves, and the server board in the grove lists who's in your room and where they are.

Online play goes through free public relay servers, so there's no server to run. A very locked-down network (some schools) can block them.

This website is the one place to play: solo, with friends, in VR and with voice chat. The old claude.ai link is now only a page with a Play button that opens this website, because Claude pages can't connect to the relay servers, use the microphone or start VR.

## Voice chat
Turn it on in Settings (or with the menu's **Voice chat** button), then go to your own room with your friends: everyone types the same code at the treehouse computer. Voice is off in room PUBLIC, so strangers can't talk to you.

- You hear friends from where their monke is: louder up close, quieter far away, and only when you're in the same place (the grove, the lab, the Poolrooms...). Sound waves over a monke's head show who's talking.
- **V** mutes your mic (the left stick click in VR). The pause menu lists everyone in the room with a **Mute** button, and Settings has a voice volume.
- Headphones stop echo.
- Voice goes straight between players' browsers (WebRTC); the relay servers only carry the hello between them. A very strict network can block it.

## Credits
The monke player model is from the "simons brother pack" by **Gray!?**, **Tomzap27** and **Klombogt**. The credit also shows in game on the treehouse credits sign.

## Sound and music
The sound effects and music are free CC0 / public-domain recordings from the [Free SFX Library](https://github.com/Robj1925/free-sfx-library): its plinkfx, lavender CC0 (with Kenney's impact sounds), Red Eclipse ambience, sfx-kit and soundkit packs, trimmed and mixed for the game. Credit isn't required, but thanks to everyone who released them.

## Fonts
The menus use Lilita One and Nunito (both SIL Open Font License, see `fonts/`), embedded in the page.
