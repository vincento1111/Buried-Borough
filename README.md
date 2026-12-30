# Buried Borough

See the [lore and world guide](Lore.md) for the royal city, monthly tax, mob loans and ascending dungeon. The play instructions below describe the current prototypes.

Open [The First Toll](Play%20First%20Toll.cmd) to fight the Bell Hound as the Road Duelist in the flooded street. See the [controls and build notes](Art/Style%20Studies/The%20First%20Toll.md) or [watch a short gameplay capture](Art/Style%20Studies/Playable/FirstToll.mp4). This encounter uses its own build and settings.

Double-click **Play Borough.cmd** or its desktop shortcut to start in fullscreen. Use **Alt+Enter** to toggle windowed mode and **Alt+F4** to quit. The shortcut uses DirectX 11 because the DirectX 12 renderer sometimes stalled during offscreen startup on the test PC. To try DirectX 12, run `& '.\Play Borough.cmd' dx12` from PowerShell.

After changing the game, run `Tools\PackageDemo.ps1` from PowerShell to refresh that build. To test source changes without repackaging, run `& '.\Play Borough.cmd' editor` in PowerShell. This slower route also runs if the standalone build is missing. Unreal can show a black window for a minute or two while it scans assets in that mode.

### Background builds

Use PowerShell 7 to run `Tools\Verify.ps1`, `Tools\PackageDemo.ps1` and `Tools\CheckDemo.ps1`. The scripts share one Windows job capped at 20% of total CPU and 8 GiB of committed memory. They run below normal priority and build with one compiler at a time. Each reports peak memory on exit. The limits apply to these tasks and their children. Your normal game, editor session and other apps keep their own settings.

`Tools\CheckDemo.ps1` runs the packaged combat tests at simulated 30, 60, 120, 144 and 240 FPS without graphics or audio. For another background task such as the small combat test, use `& '.\Tools\RunLimited.ps1' -File 'Tests\Run.cmd'`. Keep graphics previews for when you're finished playing Hearthstone.

You start in **The Bell Market**, a safe area where no one can attack. Walk straight ahead with **W** into the blue portal in the middle of the square. It takes you to one of three entrances in **The Buried Borough**, the first dungeon floor. Press **P** to return to the market. The next crossing takes you somewhere different.

In the market your gear rides on your back. **W** gives you a relaxed walk, **Ctrl + W** a jog and **Shift + W** a sprint. Your character draws their weapon as you arrive. You can walk, jump or start fighting during the draw. Press **P** to see your character put their gear away.

Press **I** to compare the painted scene with and without the ink pass. The toggle affects silhouette and crease lines and the grouping of light and dark tones. It leaves the HUD and its key frames alone.

The market and characters appear when play starts. Opening the project in the editor initially shows an empty level. Press Play to enter the market.

## Pick a fighter

Press a number between attacks. Switching keeps your health, stamina, mana and cooldowns. Each fighter has a starting outfit. **Tab** changes just the outfit.

| Key | Fighter | Left mouse | Right mouse | Q | F |
|---|---|---|---|---|---|
| 1 | Road Duelist | Sword combo | Guard | Shield bash | Pulse around you |
| 2 | Fen Hunter, the Breaker | Axe or hammer | Guard | Ground slam | Pull the enemy closer |
| 3 | Ash Veil, the Ranger | Shoot | Zoom and aim | Fan of three arrows | Frost arrow |

Use **X** with the Breaker to swap between axe and war hammer. Pull a target into slam range with **F**, then press **Q**. As the Ranger, try **F** at range to slow the scavenger for 2.7 seconds, then close in for a fan shot. The slam and fan shot have a 2.2 second cooldown. Each fighter's **F** spell takes 3.5 seconds to recharge.

**E** casts Spark with every fighter. Watch the charge at the tip of a sword, on the shield hand with an axe or hammer, or in the free hand when carrying a bow.

## Make a character

Stand in the Bell Market and press **V**. Click the arrows to pick a face, skin tone, hairstyle, hair color and build. Try **Tab** to change clothes or **7** to see Base Form. The first five outfits include headgear you can show or hide. Changing the face, hair or coloring lifts a visible headpiece so you can see your choice. The hair color control is inactive with a shaved head.

Drag the character to turn, scroll to zoom, or use **F** to switch between portrait and full body. Keyboard controls use the up and down arrows to select a row and left and right to change the value. **Enter** or **V** saves the whole look. **Esc** restores the look you had when you opened the wardrobe.

Changing the hairstyle or hair color brings the camera closer and slightly above eye level. Turn the head in profile to see the fine strands at the temples, then rotate to the back to see the layers at the nape.

[Side sweep before and after](Art/Character%20Studies/Hair/HairCompare.png) · [Three angles](Art/Character%20Studies/Hair/HairProof.png) · [Topknot and short curls](Art/Character%20Studies/Hair/HairCuts.png)

The four builds have the same reach, speed and combat attributes. Changing loadout with **1**, **2** or **3** still equips its starting outfit and keeps your chosen face, hair and build.

[Wardrobe in the market](Art/Character%20Studies/Tailor%20-%20Wardrobe.png) · [Face and hair examples](Art/Character%20Studies/Tailor%20-%20Faces.png) · [Outfit comparison](Art/Character%20Studies/Tailor%20-%20Outfits.png)

## Inspect the character

Press **1** to see the detailed Road Duelist in the regular demo. **Tab** once from that outfit switches to the bare-handed Wayfarer and keeps the sword. **2** equips the axe and **X** switches between axe and hammer. Try the dungeon walk and run while holding **C** to see the elbow absorb the stride. You can now zoom to 65 cm on every outfit.

[Road Duelist front and back](Art/Character%20Studies/Road%20Duelist/Roadcoat.png) · [Bare hands and gloves](Art/Character%20Studies/Road%20Duelist/Grips.png)

Press **7** for Base Form, an adult male wearing charcoal boxer briefs. In the market you can see his back and shoulders without equipment. Hold **C** while stationary to see him face the camera with his arms slightly spread. Walk or jump to test the joints. Release **C** to resume the usual camera. In the dungeon your weapon returns for combat. **Tab** cycles through all seven looks and saves your choice.

Hold **C** to orbit while standing or moving. Hold the right mouse button during orbit and drag to pan. Scroll to zoom. Release **C** to face your original heading. Try turning on the spot with **C** released to see the head turn and the feet step. Press **H** to hide or show the key guide.

| Outfit | Character | Silhouette |
|---|---|---|
| 01 | Bell Warden | Fluted plate, red crest and tower shield |
| 02 | Ash Veil | Deep hood and split scarf |
| 03 | Fen Hunter | Antler mask, furs and bone trim |
| 04 | Tide Oracle | Brass halo and layered robes |
| 05 | Road Duelist | Blue half-mantle, fluted shoulder plates, red silk scarf and swept sword guard |
| 06 | Wayfarer | Linen shirt, rolled sleeves and a crossbody strap |
| 07 | Base Form | Barefoot with fitted boxer briefs |

For a clear view of footwork, use **Tab** to pick the Wayfarer. Hold **C** and orbit to the side. Jump twice from a standstill, then try it while sprinting. The loaded foot pushes off, the opposite knee drives forward and that leg takes the landing. **WASD** lets you steer in the air.

## Fight the group

**Click the mouse wheel** to lock onto an enemy near the centre of your view. A gold diamond marks their chest. **A / D** circle the target. **W / S** close the gap or back away. Scroll **up** to select the next enemy to the right, **down** for the left. Click the wheel again to unlock.

Arrows and Spark aim at the selected target when you release them. The shots can still miss a moving target or hit cover. If your target falls, you pick up another visible opponent ahead. Breaking sight for more than a moment releases the lock. Hold **C** to inspect your character and zoom with the wheel. Release **C** to resume tracking.

Approach the bell or shoot any enemy to draw out four defenders. The red scavenger has a heavy club and the orange raider rushes in with quick swings. The green archer moves sideways to find a clear shot. The violet mage charges an orange firebolt at the tip of a staff. Both commit to a direction before firing. Sidestep the shot or guard while facing it. Enemy projectiles stop at bodies and walls.

| Enemy | Health | Pursuit speed | Damage | Listen for |
|---|---:|---:|---:|---|
| Scavenger | 170 | 3.15 m/s | 38 heavy, 19 quick | A heavy foot plant before the overhead club swing |
| Raider | 126 | 4.06 m/s | 15 | A short equipment rattle before the rush ends in a swing |
| Archer | 88 | 2.65 m/s | 13 | Wood bending under tension, then the string releasing |
| Ash mage | 96 | 2.45 m/s | 18 | A low rush of flame before the firebolt |

You jog at 3.85 m/s. Sprint to open a gap against the raider. A quick swing takes 0.36 seconds to land, an overhead takes 0.73 seconds, and a stagger break buys you 0.48 seconds. The archer commits to a direction 0.19 seconds before release, the mage 0.32 seconds before release.

Press **Esc** to set **Sound effects** between 0% and 100%. The default is 85%. Enemy sounds follow the camera heading from your character's position. Try orbiting with **C** while the archer draws. Plated targets ring, leather gives a shorter thud, and the shield makes a distinct clang when it stops a hit.

Gold bars above enemies fill as their attacks wind up. Watch the top of the screen for warnings about attacks from outside the camera view. Use **R** to restart the fight or **G** to restart with only the scavenger. Press **G** again to bring back the group. **Y** changes the two melee fighters' armor.

**Tap left mouse** to chain light attacks. Hold to build power, then release for a heavier swing or a faster, stronger arrow. Attacks fire automatically at full power after about 0.62 seconds of charging. Keeping left mouse down repeats the charged attack. **E** and **F** also charge, with one spell per press. The gold or blue bar below the reticle shows available power.

At full charge, damage increases by 85% and stagger doubles. Swords and bows take up to 3 extra stamina, axes and hammers up to 5. Spark takes up to 7 extra mana and F takes up to 9. The extra cost is paid on release. Charging a pulse widens it, a pull reaches farther and a frost arrow chills for longer.

Position the melee enemies side by side for a wide cut. Each swing can hit each enemy once. A thrust or arrow stops on the first enemy. Pulse and slam catch everyone in their radius. Pull chooses one visible enemy in front of you.

## Try a duel

Ordinary kills release the enemy's limbs and weapon from the current pose. A charged hammer strike carries the enemy farther than a glancing blow. A bleed kill lets the knees buckle. The existing split finish has its own animation. **R** resets the encounter and clears the fallen bodies.

Against leather armor, a sword hit deals 16 damage and adds one stack of bleed. Bleed deals 2 damage per stack every 0.7 seconds for three ticks. A fresh cut refreshes the duration, up to three stacks. An arrow deals 22 damage and a brief flinch. An axe hit deals 29 damage and 39 stagger. A hammer hit deals 34 damage and 57 stagger. At 50 stagger the scavenger's swing is interrupted. A glancing hit briefly delays the attack. Weapon contact briefly holds the animation while the player can keep looking around.

For the split finish, select **2**, press **T** until the HUD shows Strength +5, and charge both sweeping axe cuts on the leather-clad scavenger. Press **Y** to compare plate armor. The horizontal sword or axe cut can finish an opponent with up to twice the strike's damage in remaining health when Strength is at least 1.5 times their Toughness and exceeds Toughness plus armor. The scavenger has 10 Toughness and either 2 or 8 armor. The effect uses the scavenger's separate upper and lower body pieces.

Tap **left mouse** for a forehand, backhand, thrust, overhead cut and rising cut in sequence. Try stepping off the centre line to see why a cut can catch a target that a thrust misses. Five light sword attacks cost 25 stamina before recovery.

The five swings take about two seconds. Each accelerates into contact and settles briefly at the end of the arc. The short trail at the blade tip follows the same curved path used for hit detection between frames. Thrusts keep a straight hand path and stop at the first opponent. A held swing makes its passing sound on release. The impact depends on the weapon and the target's armor.

Try a chain from a standstill with room ahead. The five steps carry you 98.4, 79.2, 139.2, 108 and 86.4 cm. The third strike is the longest lunge. A shield bash steps 66 cm. Walls and nearby enemies shorten these steps. Start a swing while backpedalling to give up the forward step, or jump to attack along your airborne path.

Press **E** while moving to throw a Spark. The bolt leaves the sword tip or your hand after 0.16 seconds. Your stride slows through the throw and recovers during the follow-through. Try it while strafing, walking, jogging and jumping.

In the dungeon, jog with **WASD**, hold **Left Ctrl** to walk or **Left Shift** to sprint. Tap **Space** to jump and **Left Alt** to dodge in the movement direction. Without a movement key, you step back. Use **Swap keys** in the pause menu if you prefer Space to dodge. Approach the scavenger near the bell tower or aim at him and cast **E** to draw him over.

Jump while sprinting for a lower, faster leap in the movement direction. You can slash, guard, bash, fire a spark or dodge during a jump. Normal stamina costs and action recovery still apply. You get one airborne dodge per jump.

Press **Esc** to pause. Mouse sensitivity defaults to 400% and goes up to 800%. Adjust field of view, camera distance and vertical look here too. At 100% render scale the 3D target matches the game viewport. Check both resolutions in the menu. Lower the scale to trade detail for frame rate. The HUD stays at the output resolution. **Esc** or **Save & resume** saves these settings on this PC. **Defaults** restores the starting values.

**Camera follow lag** controls how quickly the camera catches up as you move or stop. Try sprinting and changing direction at the default 35 ms, then at 0 ms to compare. Turning with the mouse stays immediate at every setting.

Hold **right mouse** to guard. When the club goes up, use **left mouse** to slash and **Q** to bash before the blow lands. A successful interrupt briefly stuns the scavenger. **T** resets the encounter and cycles through baseline, Strength, Endurance and Agility. Strength lets a single bash interrupt an overhead strike. The Agility preset makes walking, jogging and sprinting 10% faster.

At baseline a full sprint lasts 50 seconds. Recovery starts on the first frame without spending stamina, including while guarding. It restores 8 stamina per second when walking or resting and 5 while jogging. After exhaustion, sprinting resumes once you have 15 stamina. A jump costs 4, light sword attacks cost 4–6, and a dodge or shield bash costs 8. A block costs half the incoming damage in stamina.

Use **R** to replay the same entrance, or **P** to return to the market and reset the encounter. This build is a single-player combat test. The masked scavenger wears a fitted leather coat with a bell on the harness. Toggle **Y** to add a cuirass and spiked pauldrons. Your appearance is saved locally. Combat progress and loot reset between sessions.

All six outfits and Base Form share the Warden skeleton and animations. The model and animation scripts are in `Tools/Warriors`. The fitted figures, hairstyles and headgear are in `Borough/Content/Kestrel/Wardrobe`. The previous [KayKit Adventurers knight by Kay Lousberg](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/tree/672074b73ba276876a19e8816ecdc5241817ab47) remains in the project under [CC0](Tools/Knight/LICENSE.txt).

## Reusable market models

The Content Browser folder `/Game/BellMarket` contains 34 separate meshes. Search for `SM_Cooper` for the barrel, `SM_Pippin` for a loose apple and `SM_PippinHamp` for the filled apple basket. The two canopy meshes share the stall's origin. The house modules face local -X. Place a door on the ground floor and the window modules on upper floors. Both roof profiles fit the same 480 cm frontage.

The six pavement modules repeat at 480 × 432 cm. Keep the same rotation so the curved, staggered courses line up across seams. Setts 0–2 are dry. Setts 3–5 include wet channels. Each puddle has a fixed waterline with the color of the stones underneath baked in and screen-space reflections. Use a single level collision surface beneath the paving to keep feet and camera movement steady.

Run `Tools/Market/Surfaces.py` with NumPy to regenerate the color, roughness, metallic, emissive and normal maps. Run `Tools/Market/Kit.py` with the Blender 4.2 Python environment to regenerate the FBX files. Run `Tools/Market/ImportMarket.py` through the Unreal Python commandlet with legacy FBX and texture import to update the shared material and meshes. The level places instances in `BoroughMarket.cpp`. Collision is assigned by the level, so placing a decorative mesh alone leaves it walkable.

## Background checks

Run `& '.\Play Borough.cmd' market-preview` in PowerShell to take 11 offscreen 4K screenshots of the market, paving and dungeon encounter. The game exits automatically and saves the images in `E:\BoroughDemo\Ink\Windows\Borough\Saved\Screenshots\Windows`. Repeating this command replaces the previous captures with the same filenames.

`Tools/Warriors/Footwork.py` authors eight new clips for the shared skeleton. Run `Tools/Warriors/ImportFootwork.py` through the Unreal Python commandlet with legacy FBX import to update them. `Tools/CheckEditor.py` measures boot clearance, cycle continuity and dodge lean on the imported assets.

Run `& '.\Tools\Warriors\Forge.ps1'` to rebuild the six outfits, 26 modular enemy parts and four jump clips in `/Game/Kestrel`. Use `-Pass Surfaces`, `-Pass Models`, `-Pass Flight` or `-Pass Import` for one step. All six outfits use the original Warden skeleton. In `Flight.py`, the suffix L or R identifies the push-off foot. The opposite heel lands at frame 45 of 60. The enemy parts keep their separate pivots for the joint simulation in `BoroughRagdoll.cpp`.

`Patina.py` generates three 4096 × 4096 maps with 16 finishes. The colour and normal maps control tint and relief. The third stores occlusion, roughness, metal and glow in RGBA order. `Tailor.py` wraps these around the meshes, bakes crevice shading into the dyed vertex colours and exports one material slot per mesh. `ImportFalcon.py` assigns the shared material in Unreal.

Use `& '.\Tools\Warriors\Forge.ps1' -Pass Board` to render all six outfits on the CPU under studio lighting. The image goes to `Borough\Saved\KestrelBoard.png`. Use `-Pass JumpBoard` to see the sprint jump from the side in `Borough\Saved\JumpStudy.png`.

`Tools/Foley/BuildIron.py` uses NumPy to edit, layer and balance the original Sound recordings in `Tools/Foley` and `Tools/Foley/Iron`. It also regenerates `CombatSounds.inl`. Run `Tools/Foley/ImportIron.py` in Unreal's Python commandlet with `-AllowCommandletAudio -DeterministicAudio -audiomixer` to update the 48 kHz mono Sound Waves in `/Game/Iron`. The former raw PCM bank is excluded from new builds.

Use `-BoroughReel -BelfryReel -SilentMix -AudioMixer -UseFixedTimeStep -fps=40 -RenderOffscreen -unattended -ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0` for the group preview. This captures the game's stereo mix while fading out its own speaker output. Swap `-BelfryReel` for `-ImpactReel` to capture a weapon showcase. Add `-SoundCheck` to omit images. For a machine without an output device, replace `-SilentMix` with `-DeterministicAudio`.

Pass the screenshot folder and destination MP4 path to `Tools/Warriors/Reel.py`. It uses the captured stereo mix if it matches the video duration. For silent renders, missing speaker layouts or timing drift it replays the logged sounds at the original frames, pitches and positions. `Tools/CreateBladeTrail.py` builds the trail and lightning material in Unreal.

The animated market portal uses `/Game/Art/M_BellGate`. After editing `Tools/BellGate.ush`, run `Tools/CreateGate.py` in the Unreal Python environment to regenerate the material before packaging.

The character exporter and the game both read `Borough/Source/Borough/StrikeSteps.inl`. Playable distances use runtime foot placement. Changes to baked distances or phase timings also require regenerating the clips with `Tools/Warriors/Models.py` and reimporting the animations.

Run `Tools\Verify.ps1` from PowerShell to check the combat rules, build the project, exercise Unreal's Python editor API and simulate player input inside the game. Add `-Render` to test pausing and capture the market, three dungeon entrances, movement poses and settings menu under `Borough\Saved\Screenshots\WindowsEditor`. The checks run without controlling the desktop.

For changes to the styled characters, regenerate the FBXs with `Tools\Warriors\Wardrobe.ps1 -Pass Model` and `Tools\Warriors\Toll.ps1 -Pass Hero`. Use `Tools\Warriors\Wardrobe.ps1 -Pass Finish` to regenerate the Duelist's texture maps. Then run `Tools\Warriors\Ink.ps1` to build the movement cycles and import the actors, animation and materials together. Use `-Pass Paint` for Toll shader changes alone. The shared outline shader lives in `Tools/Warriors/Ink.ush`. The I key switches this camera effect during play.

Run `Tools\Verify.ps1 -GaitTest` to measure both soles, hand alignment, weapon travel, wrist bend and finger curl after Unreal blends the animation. For a packaged build use `Tools\CheckDemo.ps1 -GaitTest` or `-GaitPreview` with the same stage path you used to package. The preview captures the key guide and the characters walking, running, drawing a bow and gripping each weapon.

The engine is installed at `D:\Epic Games\UE_5.7` and the local cache used by the scripts is at `D:\BoroughTools\DerivedDataCache`. For another installation, set `BOROUGH_UE` for the launcher or pass `-EngineRoot` to the verification script.

Rebuild Base Form separately with `& '.\Tools\Warriors\Study.ps1'`. Use `-Pass Model` to regenerate the clothed FBX from local sources, `-Pass Import` to refresh it in Unreal and `-Pass Board` for a CPU proof in `Borough\Saved\FormBoard.png`. See [model sources and construction](Tools/Warriors/Form/README.md) and [painted references](Art/Character%20Studies/Prompts.md).

The playable fits now come from the [wardrobe build](Tools/Warriors/Wardrobe/README.md). After changing the base or an outfit pattern, run `& '.\Tools\Warriors\Wardrobe.ps1'` to refresh the seven dressed figures and eight head pieces in `/Game/Kestrel/Wardrobe`. Use `& '.\Tools\Verify.ps1' -WardrobePreview` for market screenshots.
