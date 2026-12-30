# Buried Borough sound auditions

Open [Listen.html](Listen.html) locally to compare sword sounds. It opens with Swing C, Hit B and Block C selected. The comparison reel plays the original, A, B and C in order.

The approved WAVs in Clips feed the Iron bank through [Sword.py](../Sword.py). The normal cut uses C-Swing, the unarmored sword strike uses B-Hit and the shield uses C-Block. The first take of each is unchanged. The two extra Slice and Guard takes vary the pitch and tone for repeated contacts. The separate Hit group is for blunt impacts.

To rebuild these seven clips, run `python Tools/Foley/Sword.py` from the project root with NumPy installed. Use `& '.\Tools\Verify.ps1' -ImportSwordAudio` in PowerShell 7 to import them into Unreal and run headless checks. The full BuildIron script also includes these choices.

For the auditions, run Make.py or Ambience.py from this folder with NumPy, lameenc and miniaudio installed. Make.py reads the archived original takes so rebuilding the Iron bank preserves the comparison. Ambience.py combines two new location recordings with Iron's bell. Beyond-the-Bell is a 15-second transition preview, separate from the playable assets.
