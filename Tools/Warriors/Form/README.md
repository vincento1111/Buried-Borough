# Base Form

This is the seventh look in Buried Borough. Equipment follows the same hand and weapon bones as the other six costumes. Market and idle inspection hide props and the bowstring. The figure wears opaque boxer briefs with no hidden body under the fabric. The sleeves and armour from the other outfits have not been fitted to this body.

## Source art

* The foundation uses the [MakeHuman core mesh, adult targets and joint data](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data). The core art is [CC0](https://static.makehumancommunity.org/about/license.html). The source files credit Manuel Bastioni, Data Collection AB, Joel Palmius and Jonas Hauquier. The project reads the data files directly.
* The skin uses MargaretToigo's Light Skin Male Bronze colour and Mindfront's Aksel normal map from [MakeHuman Skins 02](https://static.makehumancommunity.org/assets/assetpacks/skins02.html). Both are [CC0](https://creativecommons.org/publicdomain/zero/1.0/). The original UV coordinates are preserved across the exposed face, torso and limbs.
* Hair, brows, eyes, stubble shading, clothing, the retargeting to the Warden skeleton and the gameplay inspection pose were built for this demo. The painted sheets in `Art/Character Studies` are visual references.

## Rebuilding

Run `Tools\Warriors\Study.ps1` from PowerShell 7. The default run fetches missing data, generates the mesh with Blender Python and imports the skeletal mesh and material through the Unreal Python commandlet. The individual passes are Source, Surface, Fit, Model, Board, Portrait and Import. All use the project's shared resource limits. The Surface pass extracts both required textures from the CC0 archive. Board and Portrait render the local FBX on the CPU.

The runtime assets are `/Game/Kestrel/Study` and `/Game/Kestrel/Form/M_Study`. The cloth, hair, eyes and gear use the shared Falcon atlas. The skin uses its own material slot with baked vertex shading. Both slots must remain assigned when reimporting.
