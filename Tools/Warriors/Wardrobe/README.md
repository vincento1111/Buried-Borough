# Wardrobe

The seven Fit meshes start with [Base Form](../Form/README.md) and its Warden bind pose. Each garment uses the visible skin of that figure. Covered triangles are removed so they cannot poke through the clothes. The five headpieces and three hair meshes follow the head bone of the current outfit. Shaved uses the scalp on the body mesh. Skin and hair have separate material instances.

The neutral shape is Original and Athletic. Each outfit carries three face targets (Hawk, Granite and Willow) and three build targets (Lithe, Brawny and Stout). Each selection sets at most one face and one build weight to 1. The build targets alter the cloth and the body at the same time and leave weapon sockets, weapon geometry, foot height and collision unchanged.

The five gloved outfits use the same finger geometry as the Road Duelist. The neutral pose wraps around a sword or hammer haft. The Relax target opens both hands in town. BowGrip closes the left hand around the riser and StringHand hooks the right fingers. These shapes move with the wrists. They do not add bones or change the weapon sockets. Wayfarer and Base Form keep the original exposed hands.

## Regeneration

In PowerShell 7 run `& '.\Tools\Warriors\Wardrobe.ps1'` to regenerate the FBXs and import them in Unreal. Individual passes include Model for all meshes, Garments for the six costumes, Study for the body wearing fitted boxer briefs, Hair for the three hairstyles, Props for hair and headgear, Import for the assets and materials, and Faces or Fits for CPU previews of the exported geometry. The source data is the same as for Base Form. The script runs under the shared background limits.

After rebuilding use `& '.\Tools\Verify.ps1' -Rates @(30,60,144)` for the headless checks and `& '.\Tools\Verify.ps1' -WardrobePreview` for screenshots of changing a face, build and outfit in the market. The renderer skips this pass while Hearthstone or the demo is running. The images go in the project's Saved/Screenshots folder.

Appearance settings are stored in the Borough.Wardrobe section of GameUserSettings.ini. The outfit index uses the existing Borough.Camera setting to preserve older profiles.
