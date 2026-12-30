# The First Toll

A playable study of [the encounter painting](F%20-%20The%20first%20toll.png) in Unreal Engine 5.7. The Road Duelist and the Bell Hound share the same bronze bell profile. The scarf, white forelock and hooked shoulder plate distinguish the Duelist from behind.

Open **The First Toll** on the desktop or [Play First Toll.cmd](../../Play%20First%20Toll.cmd). **Play Borough** still opens the Bell Market with the wardrobe and the original dungeon.

[Compare the old and new builds](Playable/index.html) or [compare the painting with the new game view](Playable/index.html#compare). The new frame was captured at 720p with software rendering. The earlier capture runs at 1080p. The [nine-second gameplay clip](Playable/FirstToll.mp4) shows the earlier build with scripted inputs and sound muted.

## Play

Take a moment at the starting position. The Hound will watch you until you get close or land a hit. Try holding **C**, dragging with the right mouse button and scrolling to inspect the Duelist. Release **C** to return to the chase camera.

| Input | Action |
| --- | --- |
| WASD, Shift, Ctrl | Move, sprint, walk |
| Middle mouse | Lock onto the Hound or release it |
| Left mouse | Cut, or hold and release for a heavy strike |
| Right mouse | Guard |
| Q | Bash with the guard on your forearm |
| E | Cast Spark from the sword |
| F | Pulse |
| Space, Left Alt | Jump, dodge. Settings can swap these two |
| H | Toggle combat indicators |
| I | Toggle ink contours and shading |
| R | Reset the encounter and camera |
| Esc | Pause and adjust settings |
| Alt + F4 | Quit |

Watch the shoulders. The long crouch signals a pounce. Strafe once the Hound commits, or guard as the jaws close. It can follow with two shorter bites.

This scene has one fixed outfit and weapon set. There is no loot, progression or character transfer. It has separate settings from the market demo. To get back to the original framing after a settings change, set the field of view to 75 and camera distance to 260 in the Esc menu, then press **R** after resuming.

## Rebuild

The scene is assembled by `ATollStreet` and `ABoroughMode::StartToll` on the existing entry map when launched with `-FirstToll`. The Warden skeleton drives the Duelist. The Hound uses its own skinned mesh and an articulated pose with independent leg targets, jaw, clapper, spine and tail. The water surface intersects individual stone meshes. Footfalls drive local wakes, and the scarf tails follow two constrained chains.

Run these from the project root in PowerShell 7. The first command is only needed after editing character geometry or materials.

```powershell
& '.\Tools\Warriors\Toll.ps1' -Pass All
& '.\Tools\Verify.ps1' -TollTest -Rates @(30,60,144)
& '.\Tools\Verify.ps1' -TollPreview
& '.\Tools\PackageDemo.ps1' -Stage 'E:\BoroughDemo\FirstToll'
& '.\Tools\CheckDemo.ps1' -FirstToll -TollPreview -TollFilm
```

The packaged tests run at five simulated frame rates. The optional views and 30 fps movie use the game camera with scripted controller input. The render passes skip while Hearthstone or the demo is running. Captures go in `E:\BoroughDemo\FirstToll\Windows\Borough\Saved\Screenshots\Windows`.
