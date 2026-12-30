# Wardrobe

The seven Fit meshes start with [Base Form](../Form/README.md) and its Warden bind pose. Each garment uses the visible skin of that figure. Covered triangles are removed so they cannot poke through the clothes. The five headpieces and three hair meshes follow the head bone of the current outfit. Shaved uses the scalp on the body mesh. Skin and hair have separate material instances.

The neutral shape is Original and Athletic. Each outfit carries three face targets (Hawk, Granite and Willow) and three build targets (Lithe, Brawny and Stout). Each selection sets at most one face and one build weight to 1. The build targets alter the cloth and the body at the same time and leave weapon sockets, weapon geometry, foot height and collision unchanged.

## Face and long side sweep

Visage.py subdivides the face before the shape targets are applied. It fits the cornea, eyebrows, lashes and short beard to the resulting surface. The Features slot uses M_Features for those details, including a smooth eye and matte facial hair. The original Skin slot retains the complexion controls. FaceAtlas.py bakes Visage_C and Visage_N into a window of the existing UVs. The colour map stores roughness in alpha. The left corner of Iris_C supplies a white sample with higher roughness for the filaments.

Parted.py combs the Side sweep from an offset part down to the ears and collar. Supporting layers share the same fibre atlas as the short styles. Groom.py bakes free length and radial angle into UV1 on all three hairstyles. BoroughPortrait.cpp drives two damped springs and a turning response. M_Locks applies those offsets to the flexible portions, with the scalp and roots pinned. Helmets keep their rigid materials.

Visage.py builds Blink and four eye rotations after the face and grip shapes. The upper lid closes over the lower one and carries the eyelashes. The runtime varies blink intervals and moves both eyes toward the same fixation point. Test the packaged character with `Tools\CheckDemo.ps1 -GaitTest` or `-PortraitFilm`. The latter captures the real wardrobe, turn, sprint and stop at 30 Hz. The HeadSource pass saves a separate editable Blender study for inspecting the mesh, rig and shapes. Runtime physics and the camera controller remain in Unreal.

Use the Visage, Duelist, Bodies and Sweep passes of Wardrobe.ps1, then HeadImport to update those assets together. The HeadDraft and HeadProof passes render the exported Duelist under studio lights. For HeadCompare, first save the previous Fit_Duelist.fbx and Locks_Sweep.fbx to Borough/Saved/Hair/Prior. To see the cooked assets in the market, use `Tools\CheckDemo.ps1 -HeadPreview` after packaging.

All seven outfits share grip poses. The Wayfarer and Base Form keep a continuous skin surface. BareHands.py uses the original finger joint weights to bake each pose. Hands.py defines the finger paths and glove shells. Relax opens both hands and CurlL and CurlR flex them with each stride. The neutral pose fits a sword. HaftGrip accommodates the larger axe and hammer handles. BowGrip and ShieldGrip fit the two upright handles. StringHand engages while drawing the bow. OpenR and OpenL release one hand independently.

The animation proxy in BoroughAnim.cpp solves the elbow and wrist against the handle after the combat and movement clips blend. The walking carry uses character space. During an attack the authored weapon path drives the grip. The finger shapes fit these modeled weapons only.

Roadcoat.py defines the detailed Road Duelist. Guilder.py bakes the 4096 × 4096 colour, normal and packed surface maps under Borough/Saved/Guilder. The importer saves them into the wardrobe content folder. Use the Duelist and Finish passes to regenerate the model and maps, then Import. The Portraits and Grips passes render CPU previews of the exported FBXs. Use `Tools\CheckDemo.ps1 -GaitTest` to measure hilt travel and grip alignment on the imported characters.

## Hair

Groom.py builds three head-bound meshes for the regular wardrobe using the same head bone and material slot. The covered scalp, overlapping curved strips and thin silhouette strands follow the same skull surface. U runs across each strip, V runs from the root to the tip. HairAtlas.py generates a 2048 × 2048 RGBA pigment and coverage atlas and a matching tangent normal atlas in Borough/Saved/Hair. The 16 strips go from dense to sparse. Keep tile zero opaque for the scalp and individual silhouette strands.

ImportStrands.py builds M_Locks. Its cutouts use a 0.32 threshold, and the second tangent gives the direction of the sheen. Keep the Dye parameter so the existing wardrobe choices work. Shaved and helmets use the original visibility and swap logic. The First Toll uses a separate character mesh.

Use the RefitHair pass of Wardrobe.ps1 to rebuild and import just the three hairstyles, textures and material. For iteration use HairAtlas to bake maps, Hair to export geometry and HairImport to update Unreal. HairProof and HairCuts render the exported FBXs under studio lighting on the CPU. HairDraft and HairCutsDraft render smaller proofs. For HairCompare, save a copy of the previous Locks_Sweep.fbx as Borough/Saved/Hair/Old_Sweep.fbx before re-exporting. The comparison uses the previous Falcon material on the left. The portrait renders also use the Duelist's Guilder maps, generated by the Finish pass.

## Regeneration

Use RefitDuelist, RefitWayfarer or RefitHunter to regenerate and import just that outfit with existing materials. Use the full Import pass when changing materials. Changes to BareHands.py affect both the Wayfarer and Base Form. Changes to Hands.py also require regenerating the gloved outfits and The First Toll character.

In PowerShell 7 run `& '.\Tools\Warriors\Wardrobe.ps1'` to regenerate the FBXs and import them in Unreal. Individual passes include Model for all meshes, Garments for the six costumes, Study for the body wearing fitted boxer briefs, Hair for the three hairstyles, Props for hair and headgear, Import for the assets and materials, and Faces or Fits for CPU previews of the exported geometry. The source data is the same as for Base Form. The script runs under the shared background limits.

After rebuilding use `& '.\Tools\Verify.ps1' -Rates @(30,60,144)` for the headless checks and `& '.\Tools\Verify.ps1' -WardrobePreview` for screenshots of changing a face, build and outfit in the market. The renderer skips this pass while Hearthstone or the demo is running. The images go in the project's Saved/Screenshots folder.

Appearance settings are stored in the Borough.Wardrobe section of GameUserSettings.ini. The outfit index uses the existing Borough.Camera setting to preserve older profiles.
