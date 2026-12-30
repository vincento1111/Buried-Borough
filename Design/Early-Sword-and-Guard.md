# Buried Borough | Early sword and shield

**Implementation handover · Road Duelist · First playtest proposal**

The player should feel the foot plant, the edge accelerate, and the weight settle. Each finish gives the player a choice between continuing the attack, covering up and moving away. The shield must read from the normal rear camera with the HUD off.

Start with **forehand → backhand → guard** against the solo scavenger. Prove that the second swing grows out of the first and that a change of mind produces a trustworthy block. Then finish all five exits. The numbers below are starting values for playtesting. No gameplay changes have been made by this document.

## What the player can do

- Tap left mouse once for one cut. Tap repeatedly for a fixed chain. Holding left mouse keeps the existing charge and auto-release behaviour. Holding right mouse requests guard.
- A committed cut must finish its dangerous arc, even on a miss. **Block can take back the next swing that is waiting in the queue. It cannot take back a swing that has already started.**
- Keep the camera and lock-on responsive throughout. Let the player aim early, make a small correction between cuts and walk out of recovery. No early feint, instant reversal, perfect-block bonus, automatic gap closer or new heavy branches in this pass.
- Tune the player’s sword. Keep the existing damage, stagger, bleed, charging costs, hitstop, bash, dodge, enemy tells and other weapons as controls for comparison. Keep the ability to fight in the air. Protect both the regular dungeon and The First Toll, which share code.

## Choreography

Directions are the fighter’s own. The sword is in the right hand, the shield on the left. Start left foot forward, knees soft, weight slightly back. Shield low and turned out far enough to leave the chest visibly open. Keep the tip outside the right leg. The eyes stay on the threat as the chest turns.

Show pressure moving from the rear foot through the pelvis and ribs. Let the shoulder overtake the braking hips, then let the wrist and blade catch up. The motion starts on the press. Spend time loading and catching the weapon, with the quickest movement through the target. Leave the shield arm free to counterbalance without accidentally showing the guarded silhouette.

### 1 · Forehand — take space

**Strike.** Load the right heel and carry the hilt outside the right shoulder. Push off the right toes. As the left boot lands, rotate the belt, then drive the shoulder through a descending right-to-left diagonal. Let the blade finish outside the left thigh, forward of the shield rim. The left knee catches the weight.

**Continue.** Let the blade tip finish its arc. Turn the edge over while the hands stay left. The coiled left hip powers the return. The right boot gathers under the hip.

**Cover.** Keep the left boot planted. The right wrist rolls the point down and out below the shield. Push the shield forward above the blade while the right elbow draws back underneath. Check this crossing closely for clipping.

### 2 · Backhand — punish a second target

**Strike.** Make the smallest gathering step. Push off the loaded left leg and unwind the belt to the right. Pull the elbow across the ribs and whip the edge left-to-right at chest height. Finish wide on the right, with a slight lift. This is the quickest beat of the chain.

**Continue.** Fold the right elbow toward the ribs, turning the tip directly toward the opponent. Let the right heel take the weight again. Avoid a circular flourish between the sweep and the thrust.

**Cover.** The sword has already cleared the shield. Leave it out to the right as the left shoulder comes forward and the knees settle. This should feel like the easiest natural stopping point.

### 3 · Thrust — spend reach

**Strike.** Show the point lining up. Drive from the rear toes, lengthen the left step and extend the sword shoulder behind the point. Keep the wrist straight and a little give in the elbow. The left knee absorbs the deepest lunge. A sidestep should beat this attack.

**Continue.** Pull the point straight out along its entry line. Bring the rear foot under the body. The returning elbow lifts the hilt past the right ear into the overhead. Keep the tip away from the face.

**Cover.** Pull the elbow back as the shield slides into the open line. Keep the front foot where it landed and bring the hips back over the stance. Avoid snapping the capsule backwards.

### 4 · Cleave — drive down

**Strike.** Rise briefly with the sword above the right shoulder, its outline clear of the head. Step short, drop the hips and pull the hilt down through the opponent. Let the torso fold over the lead thigh. Brake the point above the ground, low on the right.

**Continue.** Stay compressed. Let the sword roll just outside the right knee. The legs are already loaded for the rising cut. Any return to standing here wastes the payoff.

**Cover.** Bring the shield up from the crouch first. Leave the sword low outside the knee. Recover the chest and lengthen the stance behind the shield. The player should see the effort of stopping.

### 5 · Rising cut — finish

**Strike.** Extend the ankles, knees and hips in sequence, driving a low-right to high-left diagonal. Let the rear heel lift while the lead foot stays down. End tall, blade clear above the left shoulder. Give the scarf and tip a moment to settle. No launch or jump.

**Continue.** Show the finish even if the player mashes. Let the tip travel over the head to the right while the weight returns to the rear foot. A further accepted tap starts a fresh forehand at full recovery.

**Cover.** Bend both knees. Keep the blade high while the shield comes forward, then bring the hilt outside the right temple. Do not cut back down through the shield on the way home.

### When the player stops

Each cut needs a believable solo ending. Release the tension along the shortest safe path, gather the trailing foot and settle the weapon at the right side. Blend into the requested walking direction as weight comes off the lead boot. Keep that boot anchored until it visibly lifts. Avoid a neutral pose between connected attacks, between a cut and its guard, or between a guard release and an immediate cut.

## Timing for the first build

Milliseconds of **active attack time from the start of that stroke**. The centre is the authored contact pose. The blade can touch a target before or after it. Raise and protected are the earliest times when right mouse is already held. End is when the next action can start. Distance is forward travel in open space from rest.

| Stroke | Centre | Raise | Protected | End | Step (cm) | Stamina |
|---|---:|---:|---:|---:|---:|---:|
| Forehand | 220 | 400 | 500 | 540 | 65 | 5 |
| Backhand | 180 | 360 | 460 | 500 | 35 | 5 |
| Thrust | 230 | 450 | 550 | 600 | 105 | 4 |
| Cleave | 330 | 550 | 650 | 720 | 52 | 6 |
| Rise | 280 | 600 | 700 | 780 | 43 | 5 |

Five clean taps take **3.14 s** and move **3.00 m** unopposed. The current base timings total 1.975 s and the steps total 5.112 m. Shorter steps leave the player room to decide whether to chase. The thrust alone closes a full metre. Preserve the existing 38 ms uncharged sword hitstop on contact. Holds, hitstop and flinch can increase real elapsed time.

**Reference exchange.** Start a forehand as a scavenger starts a 730 ms overhead. A held block can cover at 500 ms. A second attack begins at 540 ms and puts the earliest cover at 1,000 ms from the first press. That extra cut is a real gamble. A simultaneous 360 ms quick swing can punish the opener. These comparisons assume frontal range, enough energy and uninterrupted clocks. Confirm in a controlled test, then with hitstop, flinch and stagger enabled.

**Balance check.** At the current idle recovery rate of 8 stamina/s, 3.14 s can restore almost the entire 25-point chain cost. Log actual net cost at rest and on the move. Keep spending unchanged for the first comparison. If sustained mashing becomes free, try capping recovery at 3/s during sword attacks in a separate tuning pass.

## Movement and animation rules

1. **Load.** During the windup before normalized clip phase .275, allow up to 25° of correction from the starting facing, 12° on thrust, rate limited to 240°/s. A chained stroke starts from the previous facing. Keep camera aim independent. Apply the limit to lock-on too. Use the existing charge pose when held and avoid creeping toward the target during a prolonged hold.
2. **Plant and cut.** Gate the authored step by ground contact. Land the lead foot near phase .435, just before the .46 centre. From .275 through .65 hold facing and let the authored step own forward travel. Ease ordinary lateral and retreat speed toward 20% of jog through the plant. Blend out incoming sprint momentum. Preserve the existing reduction of forward step when starting backward. Do not layer a full jog on top of a lunge.
3. **Recover.** From .65 blend movement back to the requested pace by the end, or to the guarded walk when covering. Restore turning progressively as the rear foot gathers. Keep a queued thrust readable by limiting how far the hips can rotate into it. No retargeting through a live arc. Shorten the actual step against a body or wall and discard unused travel. Continue to suppress ground travel on takeoff and after landing from an aerial strike.
4. **Link.** Once the damaging sweep has ended, blend toward the next stroke’s preparation if a legal continuation is queued. Match the wrist path, hip rotation and foot support described above. Keep the outgoing leg support while the next shoulder loads. A preview must never advance the next step, hit anything, spend stamina or play a second whoosh. Resume the next authored timeline before its sweep opens. If block replaces the preview, blend from the current evaluated pose.

## Guard and input contract

**One queue slot.** Keep the latest accepted follow-up. For light attacks accept a fresh press in the final 230 ms of the current stroke, including the end boundary. Hold an accepted tap until that boundary, even across hitstop. Ignore earlier extra taps. Never build a backlog. Keep the existing explicit dodge, skill and cast priorities and their normal eligibility. A repeated held charge remains lower priority than an explicit request.

**Change of mind.** Resolve held right mouse before starting any queued sword cut, including on the frame the old cut ends. Discard the pending slash, stop its preview and suppress further light inputs and automatic repeats while guarding. Require a fresh left press after releasing guard. An already committed held attack still releases normally. Releasing right mouse before raising begins withdraws the request. A discarded slash never comes back.

**Raise.** From neutral, start immediately. From a cut, start at the later of the request and its Raise marker, after the last damaging sample. Spend 100 ms of active time raising the shield. Keep this progress across the end of the slash. For example, requesting at 510 ms on forehand gives protection at 610 ms, even though the stroke ends at 540 ms. A hold during hitstop is remembered, with no free progress. Use threshold crossings with leftover frame time.

**Protection.** At 100 ms, the shield covers the upper torso and the existing frontal guard rule becomes active together. Protection can overlap the harmless tail of the cut. Forbid outgoing damage during protection. Use the fighter’s facing, existing frontal test and stamina payment. Keep the usual guard break on insufficient stamina. A late raise takes a normal hit. Check the precise boundary on both sides. Game rules own eligibility, independent of render rate.

**Read from behind.** Raise the left rim above the shoulder outline, tuck the chin behind it, advance the left shoulder and pull the sword back outside the right hip. Drop the pelvis roughly 6–8 cm and widen the rear foot with a short visible brace. Keep the opponent visible over the rim. Use a bent-knee shuffle at the current guarded walk speed, 175 cm/s at base agility. Carry the lowered pelvis through the walk. Keep airborne leg animation in the air.

**Impact.** A light block folds the elbow and bumps the rim back, settling in about 100 ms. A heavy block compresses the ribs, hips and rear knee for about 200 ms. Keep the shield between the fighter and the blow. Use the existing clang and contact flash. No extra stun or root pushback on successful blocks. A break flings the rim out and exposes the chest into the existing stun. Show no successful-block cue on a break or rear hit.

**Release and reset.** Protection ends on release. Lower over about 120 ms and allow a fresh attack as soon as the current action is eligible. Pull the sword into the first load while the shield opens. After guard begins to rise, an interruption into stun, a different action, an equipment change, encounter reset, death or a return to town, clear the sword sequence. If no follow-up starts by the end of a stroke, the next tap is a forehand. Clear stale guard/preview state on interruption. Releasing guard partway through the lift gives no residual protection. Preserve explicit bash and dodge from guard, dropping protection when those actions begin.

## Implementation map for the main chat

Read the current checkout first, including uncommitted changes. Paths below describe the inspected working copy. Preserve unrelated work. Prefer one owner for runtime combat and the affected tests.

| Where | Work to do |
|---|---|
| [Duel.h](../Borough/Source/Borough/Duel.h) | Put timing, guard progress, reset and legal transitions in testable rules. Scope the timing and travel overrides to player sword slashes. Axe and hammer currently scale the same base table. Preserve their original values. Keep the old guard behaviour for other kits. `Enter` clears guard and `Advance` returns to idle, so guard progress must survive that specific transition. |
| [StrikeSteps.inl](../Borough/Source/Borough/StrikeSteps.inl) | Baked distance and phase values are shared with the animation exporter. Preserve these and give sword its own playable distances. Use the resolved step for capsule travel, ankle correction and tests. Retain the old values for the other weapons and bash. |
| [BoroughPlay.cpp](../Borough/Source/Borough/BoroughPlay.cpp) and [header](../Borough/Source/Borough/BoroughPlay.h) | Check tick order. `Advance` currently precedes `ReadKeys`, which calls `Begin` before assigning idle-only guard. Resolve pending sword/guard together at the boundary. Sample input during freezes. Use combat time for action gates. Keep `StepIntoStrike` collision sweeps and apply steering limits in `TurnBody`. Signal a successful block reaction in `ReceiveStrike` before its blocked early return. Clear new state on reset and [Equip](../Borough/Source/Borough/BoroughArsenal.cpp). |
| [BoroughWeapons.cpp](../Borough/Source/Borough/BoroughWeapons.cpp) | Keep the released blade sweep through clip phases .275–.65, once per victim, first victim only on thrust. Centre .46 is a pose marker. Never add a second damage event there. Keep trail, blade, contact and sound aligned. |
| [BoroughAnim.cpp](../Borough/Source/Borough/BoroughAnim.cpp) | Extend `Follow` and `Linked` to respect the winning input. Guard currently has zero lower-body weight. Layer guard lift over the outgoing slash using the rule clock, add grounded hips and legs, and retain gait and planted feet. Preserve grips and air layers. Avoid hard-switching the full pose when protection becomes active. |
| [Fencing.py](../Tools/Warriors/Fencing.py) and [Motion.py](../Tools/Warriors/Motion.py) | Existing `cuts`, `balance`, `strike_foot` and guard pose give the starting keys. Prefer runtime blending for the first pass. If keys need work, use a targeted export/import and verify the actual loaded clips under `/Game/Arsenal/Warden_Anim_Armature_*`. Editing Python alone leaves existing Unreal assets unchanged. Shared clips affect other loadouts. Isolate sword-specific changes when necessary. |

## Proof before sign-off

1. Extend [DuelTests.cpp](../Tests/DuelTests.cpp) and the existing input tests in `BoroughPlay.cpp`. Retarget old fixed times, travel, queued clicks, energy and strafe-speed assertions to the proposed rules. Retain coverage of contact, planted feet, charge, clip order and the forehand → bash interrupt against the overhead. Do not weaken unrelated tests.
2. At 30, 60, 120, 144 and 240 FPS, test one tap, five taps, repeated mashing, held charge, pause, guard after each cut, late raise across idle, release during lift, interrupted guard and stamina failure. Test a queued backhand at 350 ms superseded by block at 390 ms. Expect only the forehand, protection at 500 ms and no stale swing after release. Test a block requested after the backhand starts. It must wait for that cut. Allow one simulation tick for sampled input.
3. In open space check total step distance within 1 cm, then test against a wall, a close enemy, two side-by-side enemies and an offset thrust target. Check backward starts, strafe in both directions, lock-on, jump, landing, air guard, guard break, rear attacks, bow aim, axe, hammer, market and First Toll. Keep lead ankle drift below 3 cm over the stationary forehand plant on level ground.
4. In PowerShell 7 from the project root, follow [AGENTS.md](../AGENTS.md). Use the limited rules test and headless editor checks first.

   ```powershell
   & '.\Tools\RunLimited.ps1' -File 'Tests\Run.cmd'
   & '.\Tools\Verify.ps1' -Rates @(30,60,120,144,240)
   ```

5. The main integration chat owns the shared demo. For an approved demo refresh run `Tools\PackageDemo.ps1` then `Tools\CheckDemo.ps1` in PowerShell 7. Use the project limiter for other heavy tasks. Defer graphics work during Hearthstone. Headless checks cannot establish whether the pose reads.
6. When rendering is appropriate, record normal-speed rear and slow side views with HUD off. Review the first two cuts into guard, all five separate guard exits, an unguarded hit, a blocked overhead and a break. Look for an idle hitch, foot skating, crossed forearms, tip snapping, a hidden shield rim and premature damage. A viewer should identify *open, lifting, protected, broken* from the body alone. Report results, any deviations and which visual checks remain.
