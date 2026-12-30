#include "BoroughAnim.h"
#include "BoroughPlay.h"
#include "BoroughSound.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "TwoBoneIK.h"

namespace
{
enum EClip { Idle, Walk, Back, Run, Left, Right, StepLeft, StepRight, Retreat, Sprint,
             TownIdle, TownWalk, TownBack, TownRun, TownLeft, TownRight, TownStepLeft, TownStepRight, TownRetreat, TownSprint,
             EvadeFront, EvadeBack, EvadeLeft, EvadeRight, Stagger, Death, LeapL, LeapR, BoundL, BoundR,
             Slash, Backhand, Thrust, Cleave, Rise, Bash, Guard, Spark, Draw, Channel, Palm, Loose, Count };
constexpr const TCHAR* Names[] = {
    TEXT("Idle"), TEXT("March"), TEXT("Back"), TEXT("Jog"), TEXT("Left"), TEXT("Right"),
    TEXT("StepLeft"), TEXT("StepRight"), TEXT("Retreat"), TEXT("Sprint"),
    TEXT("TownIdle"),TEXT("Promenade"),TEXT("TownBack"),TEXT("TownJog"),TEXT("TownLeft"),TEXT("TownRight"),
    TEXT("TownStepLeft"),TEXT("TownStepRight"),TEXT("TownRetreat"),TEXT("TownSprint"),
    TEXT("BurstFront"), TEXT("BurstBack"), TEXT("BurstLeft"), TEXT("BurstRight"),
    TEXT("Stagger"), TEXT("Death"), TEXT("LeapL"), TEXT("LeapR"), TEXT("BoundL"), TEXT("BoundR"), TEXT("Slash"), TEXT("Backhand"),
    TEXT("Thrust"), TEXT("Cleave"), TEXT("Rise"), TEXT("Bash"), TEXT("Guard"), TEXT("Spark"), TEXT("Draw"),
    TEXT("Channel"),TEXT("Palm"),TEXT("Loose")
};
static_assert(TownSprint-TownIdle==Sprint-Idle);
static_assert(UE_ARRAY_COUNT(Names) == Count);
static_assert(Bash-Slash==int(BoroughDuel::Stroke::Count));

// Match the pose and the distance per cycle. Keep the two walks fully grounded.
float RunningBlend(float Speed)
{
    return FMath::SmoothStep(185.f,353.f,Speed);
}
float SprintBlend(float Speed)
{
    return FMath::SmoothStep(410.f,620.f,Speed);
}

struct FSample
{
    UAnimSequence* Sequence = nullptr;
    float Weight = 0;
    double Time = 0;
};

// Ground the blended pose, after the pelvis has turned. This rig faces +Y in
// mesh space. All five boots have the same sole, 9 cm below the ankle.
void PlantFoot(FCompactPose& Pose, FName AnkleName, float Side, float Support, float Weight, float Shortfall,
    float StrideOffset=0, float Step=0, float Beat=0, float Sign=0)
{
    const auto& Bones=Pose.GetBoneContainer();
    const auto Ankle=Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bones.GetReferenceSkeleton().FindBoneIndex(AnkleName)));
    if (!Pose.IsValidIndex(Ankle)) return;
    const auto Knee=Pose.GetParentBoneIndex(Ankle);
    const auto Hip=Pose.GetParentBoneIndex(Knee);
    const auto Pelvis=Pose.GetParentBoneIndex(Hip);
    const FTransform& Base=Pose[Pelvis]; // parent is the stationary root
    FTransform Thigh=Pose[Hip]*Base;
    FTransform Shin=Pose[Knee]*Thigh;
    FTransform Boot=Pose[Ankle]*Shin;
    FVector Target=Boot.GetLocation();
    const double Sole=FMath::Min(Boot.TransformPosition(FVector(0,20,-9)).Z,
                                 Boot.TransformPosition(FVector(0,-8,-9)).Z);
    // Let the heel roll up around the toe. Only the supporting leg reaches
    // down, but keep both soles from sinking during the run-to-strike blend.
    Target.Z+=FMath::Clamp(-Sole,-7.,9.)*Weight*(Sole>0 ? Support : 1.f);
    Target.Y+=FMath::Clamp(Side*18.-Target.Y,-29.,29.)*Shortfall*Weight;
    Target.Y+=StrideOffset*Weight;
    if (Step>0)
    {
        // The airborne foot travels with the turn. Counter-rotate the planted
        // foot during the support half so the boot stays over the same tile.
        const float Cycle=FMath::Frac(Beat+(Side*Sign>0 ? .5f : 0.f));
        float Swing=FMath::Sin(2*PI*Cycle);
        const float Lift=FMath::Max(0.f,Swing);
        const float Yaw=Step*Sign*(Cycle<.5f ? -23.f*FMath::Cos(2*PI*Cycle) : 23.f-92.f*(Cycle-.5f));
        const FQuat Swivel(FVector::UpVector,FMath::DegreesToRadians(Yaw));
        Target=Swivel.RotateVector(Target)+FVector(0,0,9*Step*Lift*Lift);
        Boot.SetRotation(Swivel*Boot.GetRotation());
    }
    if (Target.Equals(Boot.GetLocation(),.025)) return;
    const FVector Pole=Shin.GetLocation();
    AnimationCore::SolveTwoBoneIK(Thigh,Shin,Boot,Pole,Target,false,1.,1.);
    Pose[Hip]=Thigh.GetRelativeTransform(Base);
    Pose[Knee]=Shin.GetRelativeTransform(Thigh);
    Pose[Ankle]=Boot.GetRelativeTransform(Shin);
}

// The props are skinned to their own bones. Solve their chest-relative mounts
// after layering so running, jumping, turning and drawing never shake them loose.
void BackMount(FCompactPose& Pose, FName Name, const FTransform& Mount, float Weight)
{
    const auto& Bones=Pose.GetBoneContainer();
    const auto Find=[&](FName Key)
    {
        return Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Bones.GetReferenceSkeleton().FindBoneIndex(Key)));
    };
    const auto Item=Find(Name), Chest=Find(TEXT("chest"));
    if (!Pose.IsValidIndex(Item) || !Pose.IsValidIndex(Chest)) return;
    FTransform Hand=FTransform::Identity;
    for (auto Parent=Pose.GetParentBoneIndex(Item); Parent!=Chest; Parent=Pose.GetParentBoneIndex(Parent))
    {
        if (!Pose.IsValidIndex(Parent)) return;
        Hand=Hand*Pose[Parent];
    }
    Pose[Item].BlendWith(Mount.GetRelativeTransform(Hand),Weight);
}

// The weapon, fingers and sweep markers share a grip frame. Resolve the elbow
// against the desired wrist after layering, so legs can keep their full stride.
void SeatHand(FCompactPose& Pose,FCompactPoseBoneIndex Item,const FTransform& Carry,
              float Steady,float Contact,bool Upright)
{
    const auto Hand=Pose.GetParentBoneIndex(Item);
    const auto Fore=Pose.GetParentBoneIndex(Hand);
    const auto Arm=Pose.GetParentBoneIndex(Fore);
    FTransform Parent=FTransform::Identity;
    for (auto P=Pose.GetParentBoneIndex(Arm); Pose.IsValidIndex(P); P=Pose.GetParentBoneIndex(P))
        Parent=Parent*Pose[P];
    FTransform Sleeve=Pose[Arm]*Parent, Elbow=Pose[Fore]*Sleeve, Wrist=Pose[Hand]*Elbow;
    FTransform Grip=Pose[Item]*Wrist;
    Grip.BlendWith(Carry,Steady);
    // The local Y axis passes through the hollow of the fist. The bow and
    // buckler have vertical handles, the sword and haft run along the blade.
    FQuat Palm=Grip.GetRotation();
    if (Upright) Palm=Palm*FQuat(FVector::ForwardVector,PI*.5);
    Palm=FQuat::Slerp(Wrist.GetRotation(),Palm,Contact).GetNormalized();
    const FVector Offset=Palm.RotateVector(Pose[Item].GetTranslation());
    const FVector Target=Grip.GetLocation()-Offset;
    const FVector Pole=FMath::Lerp(Elbow.GetLocation(),Sleeve.GetLocation()+
        FVector(Upright?15.:-32.,Upright?-48.:-30.,-23.),Steady);
    AnimationCore::SolveTwoBoneIK(Sleeve,Elbow,Wrist,Pole,Target,false,1.,1.);
    Wrist.SetRotation(Palm);
    // At full extension honour the length of the arm. Keep the handle seated.
    Grip.SetLocation(Wrist.GetLocation()+Offset);
    Pose[Arm]=Sleeve.GetRelativeTransform(Parent);
    Pose[Fore]=Elbow.GetRelativeTransform(Sleeve);
    Pose[Hand]=Wrist.GetRelativeTransform(Elbow);
    Pose[Item]=Grip.GetRelativeTransform(Wrist);
}

// Snapshot player state on the game thread. Evaluation only reads immutable clips
// and this proxy's samples, including during parallel animation updates.
struct FKnightProxy final : FAnimInstanceProxy
{
    explicit FKnightProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}
    FSample Samples[Count];
    int32 ResetCount = -1;
    float Footwork = 0;
    float StrikePhase = 0, Shortfall = 0;
    float LeadExtension = 0, RearExtension = 0;
    float Stowed = 0;
    bool HideGear = false;
    float InspectPose = 0;
    float LowPoint = 0;
    float Steady=0,Contact=0,Stride=0,Pace=0;
    bool Bracer=false;
    float ArmSpread = 21;
    FSample AirLegs;
    float AirLean=0, AirBrake=0, AirDrift=0, AirLead=1;
    FVector2D AirDirection=FVector2D::ZeroVector;
    FSample Follow;
    int32 PreviousUpper = -1;
    bool Linked = false;
    BoroughDuel::Weapon Gear=BoroughDuel::Weapon::Sword;
    float Yaw=0, Pitch=0, Step=0, Beat=0, Sign=0, Bank=0;
    float Drive=0, SideForce=0, Load=0;
    FVector PrevVelocity=FVector::ZeroVector;
    virtual void PreUpdate(UAnimInstance* Instance, float Dt) override
    {
        FAnimInstanceProxy::PreUpdate(Instance,Dt);
        auto* Hero = Cast<ABoroughPawn>(Instance->TryGetPawnOwner());
        if (!Hero || Hero->Clips.Num()!=Count) return;
        using BoroughDuel::Move;
        const auto& Duel = Hero->Duel;
        HideGear=Hero->HideEquipment();
        if (Duel.Stop>0 && ResetCount==Hero->ResetCount) return;
        Gear=Duel.Equipped;
        Yaw=Hero->HeadYaw;
        Pitch=Hero->HeadPitch;
        Step=Hero->PivotWeight;
        Beat=Hero->PivotPhase;
        Sign=Hero->Pivot>=0 ? 1.f : -1.f;
        Bank=Hero->Pivot;
        const FVector Local = Hero->GetActorTransform().InverseTransformVectorNoScale(Hero->GetVelocity());
        const float Speed = Local.Size2D();
        const float Moving = FMath::SmoothStep(0.f,120.f,Speed);
        const float Running = RunningBlend(Speed/Duel.SpeedScale());
        const float Sprinting = SprintBlend(Speed/Duel.SpeedScale());
        const bool Reset = ResetCount != Hero->ResetCount;
        const FVector Accel=Reset ? FVector::ZeroVector :
            Hero->GetActorTransform().InverseTransformVectorNoScale((Hero->GetVelocity()-PrevVelocity)/FMath::Max(.001f,Dt));
        PrevVelocity=Hero->GetVelocity();
        const bool Free=Duel.Action==Move::Idle && Hero->GetCharacterMovement()->IsMovingOnGround();
        const float Drop=Hero->bToll && Free && !Duel.Guard ? 1.f-.56f*Moving:0.f;
        LowPoint=Reset ? Drop:FMath::FInterpTo(LowPoint,Drop,Dt,Drop==0 ? 34.f:9.f);
        const bool ShowForm=HideGear && Hero->bInspecting && Free && Speed<2 && Hero->LandingTime<=0;
        ArmSpread=Hero->bWardrobe ? 11.f : 21.f;
        InspectPose=ShowForm ? FMath::FInterpTo(InspectPose,1.f,Dt,13.f) : 0.f;
        const float AlphaLean=Reset?1.f:1.f-FMath::Exp(-13.f*Dt);
        Drive=FMath::Lerp(Drive,Free?float(FMath::Clamp(Accel.X/3500.,-1.,1.)):0.f,AlphaLean);
        SideForce=FMath::Lerp(SideForce,Free?float(FMath::Clamp(Accel.Y/3500.,-1.,1.)):0.f,AlphaLean);
        Load=FMath::Lerp(Load,!Duel.Released && Duel.Chargeable()?Duel.Load():0.f,
            Reset?1.f:1-FMath::Exp(-25.f*Dt));
        float Target[Count] = {};
        float Phase[Count] = {};
        auto Direction = [](FVector V)
        {
            return float(FMath::Abs(V.Y) / FMath::Max(.001,FMath::Abs(V.X)+FMath::Abs(V.Y)));
        };
        const float Side = Direction(Local);
        Target[Idle] = 1-Moving;
        Target[Local.Y < 0 ? Left : Right] = Side*Moving*Running;
        Target[Local.Y < 0 ? StepLeft : StepRight] = Side*Moving*(1-Running);
        const float Forward = Moving*(1-Side);
        Target[Local.X<0 ? Back : Walk] = Forward*(1-Running);
        Target[Retreat]=Local.X<0 ? Forward*Running : 0;
        Target[Run]=Local.X>=0 ? Forward*Running*(1-Sprinting) : 0;
        Target[Sprint]=Local.X>=0 ? Forward*Running*Sprinting : 0;
        Phase[Idle] = Phase[Guard] = Hero->Breathing;
        // All directions share a planted-foot phase even when reversing or starting a cast.
        for (int I=Walk; I<=Sprint; ++I) Phase[I]=Hero->Gait;
        const float Equip=Hero->DrawPhase();
        Stowed=1-FMath::SmoothStep(.295f,.36f,Equip);
        Bracer=Hero->bToll;
        Contact=HideGear ? 0.f : FMath::SmoothStep(.29f,.38f,Equip);
        Stride=2*PI*Hero->Gait;
        const float SpeedAlpha=Reset ? 1.f:1-FMath::Exp(-16.f*Dt);
        Pace=FMath::Lerp(Pace,.63f*Running+.37f*Sprinting,SpeedAlpha);
        // Even while stationary the bow's tall grip needs a little forward
        // cant. Keep some of the idle's breathing motion in the elbow.
        const float Support=Gear==BoroughDuel::Weapon::Bow ? .65f+.35f*Moving:Moving;
        const float Carry=Free && !Duel.Guard && !HideGear && Hero->LandingTime<=0 ?
            Support*FMath::SmoothStep(.78f,1.f,Equip):0.f;
        Steady=FMath::Lerp(Steady,Carry,Reset ? 1.f:1-FMath::Exp(-(Free && !Duel.Guard?21.f:48.f)*Dt));
        if (Steady<.001f) Steady=0;
        if (Equip<.53f)
        {
            for (int I=Idle;I<=Sprint;++I)
            {
                Target[TownIdle+I]=Target[I];
                Phase[TownIdle+I]=Phase[I];
                Target[I]=0;
            }
        }
        if (!Duel.CanStride())
        {
            float T = Duel.Phase();
            for (float& Value : Target) Value = 0;
            switch (Duel.Action)
            {
                case Move::Roll:
                {
                    const FVector D = Hero->DodgeDirection;
                    Target[D.X >= 0 ? EvadeFront : EvadeBack] = 1-Direction(D);
                    Target[D.Y >= 0 ? EvadeRight : EvadeLeft] = Direction(D);
                    break;
                }
                case Move::Stunned: Target[Stagger] = 1; break;
                case Move::Dead: Target[Death] = 1; T = FMath::Min(1.f,Hero->FallTime/.8f); break;
                default: Target[Idle] = 1; break;
            }
            for (int I=EvadeFront; I<=Death; ++I)
                if (Target[I]>0) Phase[I] = T;
        }
        const bool InAir = Hero->GetCharacterMovement()->IsFalling();
        AirLegs = {};
        const float AirBlend=Reset ? 1.f : 1.f-FMath::Exp(-11.f*Dt);
        const FVector2D Desired=InAir ? FVector2D(-Local.Y,Local.X).GetClampedToMaxSize(480.)/480. : FVector2D::ZeroVector;
        AirDirection=FMath::Lerp(AirDirection,Desired,AirBlend);
        AirLean=AirBrake=AirDrift=0;
        if ((InAir || Hero->LandingTime>0) && Duel.Action!=Move::Dead && Duel.Action!=Move::Stunned)
        {
            const int32 AirClip = (Hero->bBound ? BoundL : LeapL)+(Hero->bPushLeft?0:1);
            const float Initial = Hero->bBound ? Hero->BoundSpeed : Hero->LeapSpeed;
            const float Arc = FMath::Clamp(.5f-.5f*float(Local.Z)/Initial,0.f,1.f);
            const float Land = 1.f-Hero->LandingTime/Hero->LandingDuration;
            const float Weight = InAir ? FMath::SmoothStep(0.f,.115f,Arc) :
                1.f-FMath::SmoothStep(.19f,Speed>250.f?.75f:1.f,Land);
            Phase[AirClip] = InAir ? .75f*Arc : .75f+.25f*Land;
            AirLead=Hero->bPushLeft ? -1.f : 1.f;
            const float Float=InAir ? FMath::Sin(PI*Arc) : 0.f;
            AirDrift=Float*AirDirection.X;
            AirBrake=Float*FMath::Min(0.,AirDirection.Y);
            AirLean=Float*AirDirection.Y;
            if (Duel.CanStride())
            {
                for (float& Value : Target) Value *= 1.f-Weight;
                Target[AirClip] = Weight;
            }
            // Keep the jump arc below the waist through swings, spells and evades.
            AirLegs.Sequence = Hero->Clips[AirClip];
            AirLegs.Time = Phase[AirClip]*AirLegs.Sequence->GetPlayLength();
            AirLegs.Weight = Weight;
        }
        int32 Upper = -1;
        if (Duel.Action==Move::Slash || Duel.Action==Move::Slam) Upper = Slash+int(Duel.Blade);
        if (Duel.Action==Move::Bash) Upper = Bash;
        if (BoroughDuel::Spell(Duel.Action))
            Upper = Gear==BoroughDuel::Weapon::Sword ? Channel : Gear==BoroughDuel::Weapon::Bow ? Spark : Palm;
        if (BoroughDuel::Archer(Duel.Action)) Upper = Loose;
        if (Duel.Guard) Upper = Guard;
        if (Upper>=0)
        {
            Target[Upper]=1;
            if (Upper!=Guard) Phase[Upper]=Duel.Phase();
        }
        // The grasp at .33 matches the back mounts. Use the same clip in
        // reverse when returning to town and let the existing stride continue.
        Phase[Draw]=Equip;
        Target[Draw]=FMath::SmoothStep(0.f,.21f,Equip)*(1-FMath::SmoothStep(.79f,1.f,Equip));
        // A held or queued attack takes us from the outgoing stroke directly into
        // the next preparation. Return to the regular timeline before the hit window.
        const bool Sword = Duel.Action==Move::Slash;
        const bool Stepping = Sword || Duel.Action==Move::Bash || Duel.Action==Move::Slam;
        StrikePhase = Stepping ? Duel.Phase() : 0.f;
        const float Travel = Duel.StepAt(StrikePhase);
        const float Blocked = Travel>0 ? FMath::Clamp(1.f-Hero->StepTaken/Travel,0.f,1.f) : 0.f;
        Shortfall = Stepping ? FMath::Lerp(Shortfall,Blocked,1.f-FMath::Exp(-38.f*Dt)) : 0.f;
        const auto* StepData=Duel.Footwork();
        LeadExtension=StepData ? StepData->AnkleOffset(StrikePhase,true)*(1-Blocked) : 0;
        RearExtension=StepData ? StepData->AnkleOffset(StrikePhase,false)*(1-Blocked) : 0;
        if (Reset || Upper!=PreviousUpper)
        {
            Linked = !Reset && Sword && Follow.Sequence==Hero->Clips[Upper] && Follow.Weight>.65f;
            PreviousUpper=Upper;
            if (Linked || Reset) Follow={};
        }
        constexpr float LinkPhase=.15f;
        if (Sword && Linked && Phase[Upper]<.29f)
            Phase[Upper]=FMath::Lerp(LinkPhase,.29f,Phase[Upper]/.29f);
        if (Sword && Hero->bChainRequested && Duel.Phase()>.65f)
        {
            Follow.Sequence=Hero->Clips[Slash+int(Duel.NextBlade)];
            const float Want=FMath::SmoothStep(.65f,.975f,Duel.Phase());
            Follow.Weight=FMath::Min(Want,Follow.Weight+12.f*Dt);
            // Let the shoulders keep winding into the next stroke as the
            // rear foot catches up. Don't freeze a single preparation pose.
            Follow.Time=FMath::Lerp(.045f,LinkPhase,Follow.Weight)*Follow.Sequence->GetPlayLength();
            Phase[Upper]=.65f+.45f*(Duel.Phase()-.65f);
        }
        else Follow.Weight *= FMath::Exp(-28.f*Dt);
        const float Alpha = Reset ? 1.f : 1-FMath::Exp(-(Duel.CanStride() ? 17.f : 37.f)*Dt);
        ResetCount = Hero->ResetCount;
        Footwork = FMath::Lerp(Footwork,Moving,Alpha);
        for (int I=0; I<Count; ++I)
        {
            auto& Sample = Samples[I];
            Sample.Sequence = Hero->Clips[I];
            const float Fade = (I<Slash || Reset) ? Alpha : 1-FMath::Exp(-(Target[I]>0 ? 41.f : 25.f)*Dt);
            Sample.Weight = FMath::Lerp(Sample.Weight,Target[I],Fade);
            if (I==Draw) Sample.Weight=Target[I];
            if (Linked && I>=Slash && I<=Rise) Sample.Weight=Target[I];
            if (Target[I]>0 || I<=TownSprint || I==Guard)
                Sample.Time = Phase[I]*Sample.Sequence->GetPlayLength();
        }
    }

    virtual bool Evaluate(FPoseContext& Output) override
    {
        Output.ResetToRefPose();
        FPoseContext Source(Output);
        FAnimationPoseData Data(Source);
        float Sum = 0;
        for (int I=0; I<Slash; ++I)
        {
            const auto& Sample = Samples[I];
            if (Sample.Weight<.001f || !Sample.Sequence) continue;
            Sum += Sample.Weight;
            Sample.Sequence->GetAnimationPose(Data,FAnimExtractContext(Sample.Time));
            const float Fraction = Sample.Weight/Sum;
            for (auto Index : Output.Pose.ForEachBoneIndex())
                Output.Pose[Index].BlendWith(Source.Pose[Index],Fraction);
        }
        const auto& Bones = Output.Pose.GetBoneContainer();
        const auto& Ref = Bones.GetReferenceSkeleton();
        const int32 Spine = Ref.FindBoneIndex(TEXT("spine"));
        const int32 Hips = Ref.FindBoneIndex(TEXT("hips"));
        auto Layer = [&](const FSample& Pose, float UpperWeight, float HipWeight, float LegWeight)
        {
            if (FMath::Max3(UpperWeight,HipWeight,LegWeight)<.001f || !Pose.Sequence) return;
            Pose.Sequence->GetAnimationPose(Data,FAnimExtractContext(Pose.Time));
            for (auto Index : Output.Pose.ForEachBoneIndex())
            {
                const int32 MeshBone = Bones.MakeMeshPoseIndex(Index).GetInt();
                const bool Upper = MeshBone == Spine || Ref.BoneIsChildOf(MeshBone,Spine);
                const float W = MeshBone==Hips ? HipWeight : Upper ? UpperWeight : LegWeight;
                Output.Pose[Index].BlendWith(Source.Pose[Index],W);
            }
        };
        // Spine and clavicle transforms are relative to the animated pelvis.
        // Keep the entire chain on every strike, even at full strafe speed.
        // Only the legs blend back toward the gait between foot plants.
        float StrikeWeight = Follow.Weight;
        for (int I=Slash; I<Count; ++I)
        {
            const auto& Sample=Samples[I];
            const float W=Sample.Weight;
            if (W<.001f || !Sample.Sequence) continue;
            if (I<=Bash)
            {
                StrikeWeight=FMath::Max(StrikeWeight,W);
                const float T=Sample.Time/Sample.Sequence->GetPlayLength();
                const float Plant=FMath::SmoothStep(.05f,.3f,T)*(1-FMath::SmoothStep(.54f,.85f,T));
                Layer(Sample,W,W,W*(1-Footwork*(1-.73f*Plant)));
            }
            else
            {
                const float Lower=I==Guard ? 0.f : W*(1-Footwork);
                Layer(Sample,W,Lower,Lower);
            }
        }
        Layer(Follow,Follow.Weight,Follow.Weight,Follow.Weight*(1-.8f*Footwork));
        Layer(AirLegs,0.f,AirLegs.Weight*(1-StrikeWeight),AirLegs.Weight);
        if (StrikeWeight>.001f && AirLegs.Weight<1 && StrikePhase>0)
        {
            const float Weight=StrikeWeight*(1-AirLegs.Weight)*FMath::SmoothStep(0.f,.15f,StrikePhase)
                *(1-FMath::SmoothStep(.82f,1.f,StrikePhase));
            const float Lead=FMath::SmoothStep(.32f,.445f,StrikePhase)*(1-FMath::SmoothStep(.63f,.78f,StrikePhase));
            const float Rear=1-FMath::SmoothStep(.36f,.51f,StrikePhase);
            const float Shorten=Shortfall*(1-Footwork);
            PlantFoot(Output.Pose,TEXT("foot_l"),1,Lead,Weight,Shorten,LeadExtension);
            PlantFoot(Output.Pose,TEXT("foot_r"),-1,Rear,Weight,Shorten,RearExtension);
        }
        const auto BoneIndex=[&](FName Name) {
            return Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Ref.FindBoneIndex(Name)));
        };
        auto Swivel=[&](FName Name,float Twist,float Nod,float Tilt)
        {
            const auto I=BoneIndex(Name);
            FQuat Parent=FQuat::Identity;
            for (auto P=Output.Pose.GetParentBoneIndex(I);Output.Pose.IsValidIndex(P);P=Output.Pose.GetParentBoneIndex(P))
                Parent=Output.Pose[P].GetRotation()*Parent;
            const auto Rotation=FQuat(FVector::UpVector,FMath::DegreesToRadians(Twist))
                *FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Nod))
                *FQuat(FVector::RightVector,FMath::DegreesToRadians(Tilt));
            auto& Node=Output.Pose[I];
            Node.SetRotation((Parent.Inverse()*Rotation*Parent*Node.GetRotation()).GetNormalized());
        };
        Swivel(TEXT("hips"),Bank*6,0,-Bank*2);
        if (AirLegs.Weight>.001f)
        {
            // Balance the travelling body under the camera as the player
            // steers. Preserve the active weapon arm and its strike envelope.
            const float FreeSpine=1-StrikeWeight;
            Swivel(TEXT("spine"),-AirDrift*9*FreeSpine,(-5*AirLean-5*AirBrake)*FreeSpine,AirDrift*10*FreeSpine);
            Swivel(TEXT("head"),AirDrift*6*FreeSpine,AirLean*4*FreeSpine,-AirDrift*7*FreeSpine);
            Swivel(TEXT("thigh_l"),0,AirBrake*AirLead*21,-AirDrift*(10+4*AirLead));
            Swivel(TEXT("thigh_r"),0,-AirBrake*AirLead*21,-AirDrift*(10-4*AirLead));
        }
        // Carry inertia into the ribs, while the head keeps a steady sight line.
        Swivel(TEXT("spine"),0,-Drive*7+Load*3,-SideForce*7);
        Swivel(TEXT("chest"),Yaw*.31f,Pitch*.24f-Drive*4+Load*2,Bank*3-SideForce*3);
        Swivel(TEXT("head"),Yaw*.69f,Pitch*.76f+Drive*6-Load*4,-Yaw*.10f-Bank*3+SideForce*5);
        if (Step>.001f)
        {
            Output.Pose[BoneIndex(TEXT("hips"))].AddToTranslation(FVector(
                Step*3.4f*FMath::Sin(2*PI*Beat),0,-Step*2.7f*FMath::Square(FMath::Sin(2*PI*Beat))));
            PlantFoot(Output.Pose,TEXT("foot_l"),1,1,Step,0,0,Step,Beat,Sign);
            PlantFoot(Output.Pose,TEXT("foot_r"),-1,1,Step,0,0,Step,Beat,Sign);
        }
        if (InspectPose>.001f)
        {
            // Stand square for the turntable. Only the stationary inspection pose
            // spreads the arms. Preserve regular locomotion and combat timing.
            Source.ResetToRefPose();
            for (auto Index : Output.Pose.ForEachBoneIndex())
                Output.Pose[Index].BlendWith(Source.Pose[Index],InspectPose);
            Swivel(TEXT("arm_l"),0,0,-ArmSpread*InspectPose);
            Swivel(TEXT("arm_r"),0,0,ArmSpread*InspectPose);
        }
        using BoroughDuel::Weapon;
        if (LowPoint>.001f)
        {
            // Hold the blade low and outside the right knee between strikes. The
            // sweep marker inherits the same transform as the visible weapon.
            Swivel(TEXT("arm_r"),0,2*LowPoint,9*LowPoint);
            Swivel(TEXT("arm_l"),0,0,-12*LowPoint);
            const float Stance=7*LowPoint*(1-Footwork);
            Swivel(TEXT("thigh_l"),0,0,-Stance);
            Swivel(TEXT("thigh_r"),0,0,Stance);
            Swivel(TEXT("fore_r"),-9*LowPoint,-17*LowPoint,9*LowPoint);
            Swivel(TEXT("fore_l"),6*LowPoint,-24*LowPoint,-11*LowPoint);
            const auto I=BoneIndex(TEXT("blade"));
            FQuat Component=Output.Pose[I].GetRotation();
            for(auto Parent=Output.Pose.GetParentBoneIndex(I);Output.Pose.IsValidIndex(Parent);Parent=Output.Pose.GetParentBoneIndex(Parent))
                Component=Output.Pose[Parent].GetRotation()*Component;
            const FQuat Swing=FQuat::FindBetweenNormals(Component.GetAxisY(),FVector(-.65,.58,-.491).GetSafeNormal());
            const FQuat Part=FQuat::Slerp(FQuat::Identity,Swing,LowPoint);
            auto& Node=Output.Pose[I];
            Node.SetRotation((Node.GetRotation()*Component.Inverse()*Part*Component).GetNormalized());
        }
        if (Contact>.001f)
        {
            // Grip positions are in the moving character's frame, not world
            // space. The elbow absorbs the shoulder's counter-swing. Only a
            // small rise and delayed tip motion reach the hand on each step.
            const bool Bow=Gear==Weapon::Bow;
            const bool Heavy=BoroughDuel::Weighty(Gear);
            const double Roll=FMath::Sin(Stride-.57f);
            const double Rise=-FMath::Cos(2*Stride-1.6f);
            const double Weight=Steady*Contact;
            if (!Bow)
            {
                const double Lift=Heavy ? .72:1.;
                const FVector Hold(-33.4-2.7*Pace-1.6*Roll,4.5+8.5*Pace+2.7*Roll*Lift,
                    79.8+3.4*Pace+(1.3+Pace)*Rise*Lift-(Heavy?1.2:0.));
                const FVector Axis=FVector(-.48-.075*Pace-.027*Roll,1.,
                    (Heavy?-.39:-.31)+.08*Pace+.039*Lift*FMath::Sin(2*Stride-.13f)).GetSafeNormal();
                SeatHand(Output.Pose,BoneIndex(TEXT("blade")),
                    FTransform(FRotationMatrix::MakeFromYZ(Axis,FVector::UpVector).ToQuat(),Hold),Weight,Contact,false);
            }
            if (!Bracer)
            {
                const FVector Hold(32+4*Pace+1.6*Roll,31+9*Pace-3*Roll,101+7*Pace+2.7*Rise);
                const FRotator Angle=Bow?FRotator(-18+2*Rise,17+2*Roll,19):FRotator(3+2*Rise,32+3*Roll,16);
                SeatHand(Output.Pose,BoneIndex(Bow?TEXT("bow"):TEXT("shield")),
                    FTransform(Angle,Hold),Weight,Contact,true);
            }
        }
        if (Gear==Weapon::Bow)
        {
            // In combat the buckler rests flush against the back. In town
            // leave room underneath for the bow's limbs and string.
            const FVector Seat=FMath::Lerp(FVector(3,-11,-9),FVector(9,-27,-10),Stowed);
            BackMount(Output.Pose,TEXT("shield"),FTransform(FRotator(0,-90,0),Seat),1);
            if (Stowed>.0001f) BackMount(Output.Pose,TEXT("bow"),FTransform(FRotator(38,0,0),FVector(-4,-24,-10)),Stowed);
        }
        else if (Stowed>.0001f)
        {
            BackMount(Output.Pose,TEXT("blade"),FTransform(FRotator(0,-90,55),FVector(-27,-21,23)),Stowed);
            BackMount(Output.Pose,TEXT("shield"),FTransform(FRotator(0,-90,0),FVector(9,-29,-10)),Stowed);
        }
        // These are independent rigid skin groups. Leave grip and aim markers untouched.
        const FName Props[]={TEXT("sword"),TEXT("axe"),TEXT("hammer"),TEXT("bow")};
        for (int I=0;I<4;++I)
            if (HideGear || int(Gear)!=I) Output.Pose[BoneIndex(Props[I])].SetScale3D(FVector::ZeroVector);
        if (HideGear) Output.Pose[BoneIndex(TEXT("shield"))].SetScale3D(FVector::ZeroVector);
        return true;
    }
};
}

FAnimInstanceProxy* UBoroughAnim::CreateAnimInstanceProxy() { return new FKnightProxy(this); }
void UBoroughAnim::DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) { delete Proxy; }

const TCHAR* ABoroughPawn::LookName(int32 Index)
{
    static const TCHAR* Labels[] = { TEXT("Bell Warden"),TEXT("Ash Veil"),TEXT("Fen Hunter"),TEXT("Tide Oracle"),TEXT("Road Duelist"),TEXT("Wayfarer"),TEXT("Base Form") };
    static_assert(UE_ARRAY_COUNT(Labels)==LookCount);
    return Labels[Index];
}

void ABoroughPawn::Wear(int32 Index)
{
    if (!Outfits.IsValidIndex(Index) || Index==Look) return;
    Customize(Appearance,Index);
}

bool ABoroughPawn::MakeKnight()
{
    if (bToll)
    {
        Outfits.Add(LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Kestrel/Toll/RoadDuelist.RoadDuelist")));
        if (!Outfits[0]) return false;
        Look=4;
    }
    else for (const TCHAR* Id : {TEXT("Warden"),TEXT("Veil"),TEXT("Hunter"),TEXT("Oracle"),TEXT("Duelist"),TEXT("Wayfarer"),TEXT("Study")})
    {
        auto* Outfit = LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Kestrel/Wardrobe/Fit_%s.Fit_%s"),Id,Id));
        if (!Outfit || (!Outfits.IsEmpty() && Outfit->GetSkeleton()!=Outfits[0]->GetSkeleton())) return false;
        Outfits.Add(Outfit);
    }
    auto* Skin = Outfits[0].Get();
    for (int I=0;I<Count;++I)
    {
        const bool NewGait=I==Walk || I==TownWalk || I==Run || I==TownRun || I==Sprint || I==TownSprint || (I>=EvadeFront && I<=EvadeRight);
        const bool JumpClip=I>=LeapL && I<=BoundR;
        const FString Asset=NewGait || JumpClip ? FString(Names[I]):FString::Printf(TEXT("Warden_Anim_Armature_%s"),Names[I]);
        const FString Folder=JumpClip ? TEXT("/Game/Kestrel/") : NewGait ? TEXT("/Game/Arsenal/Movement/") : TEXT("/Game/Arsenal/");
        auto* Clip = LoadObject<UAnimSequence>(nullptr,*(Folder+Asset+TEXT(".")+Asset));
        if (!Clip || Clip->GetSkeleton()!=Skin->GetSkeleton()) return false;
        Clips.Add(Clip);
    }
    GetMesh()->SetSkeletalMesh(Skin);
    GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    GetMesh()->SetRelativeLocationAndRotation(FVector(0,0,-91),FRotator(0,-90,0));
    GetMesh()->SetRelativeScale3D(FVector(1));
    // Sample the phase after this frame's input and capsule step. Evaluating
    // the previous phase lets the planted foot ride along with a fast lunge.
    GetMesh()->AddTickPrerequisiteActor(this);
    GetMesh()->SetAnimInstanceClass(UBoroughAnim::StaticClass());
    if (!bToll && !LoadWardrobe()) return false;
    MakeTrail();
    GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
    GetMesh()->RegisterOnBoneTransformsFinalizedDelegate(
        FOnBoneTransformsFinalizedMultiCast::FDelegate::CreateUObject(this,&ABoroughPawn::WeaponPose));
    return true;
}

void ABoroughPawn::StepKnight(float Dt)
{
    using BoroughDuel::Move;
    if (Duel.Action == Move::Dead) FallTime += Dt;
    Breathing = FMath::Fmod(Breathing + Dt*.72f,1.f);
    if (Headdress && !bToll && !bFoe && Dt>0 && Duel.Stop<=0) StepPortrait(Dt);
    if (Duel.Stop<=0)
    {
        const float Closing=HideEquipment() ? 0.f : FMath::SmoothStep(.19f,.36f,DrawPhase());
        const bool Bow=Duel.Equipped==BoroughDuel::Weapon::Bow;
        const bool Hook=Bow && BoroughDuel::Archer(Duel.Action) && Duel.Age<Duel.CurrentTiming().Windup;
        NockGrip=FMath::Lerp(NockGrip,Hook ? 1.f:0.f,1.f-FMath::Exp(-(Hook?46.f:32.f)*Dt));
        const float RightFree=Bow ? Closing*(1-NockGrip):0.f;
        const float LeftFree=bToll ? Closing:0.f;
        const float InMotion=FMath::SmoothStep(0.f,140.f,float(GetVelocity().Size2D()));
        const float Swing=.225f*InMotion*FMath::Sin(2*PI*Gait-.82f);
        const float Curl=.41f+.16f*InMotion+.057f*FMath::Sin(2*PI*Breathing);
        auto* Model=GetMesh();
        Model->SetMorphTarget(TEXT("Relax"),1.f-Closing);
        Model->SetMorphTarget(TEXT("OpenR"),RightFree);
        Model->SetMorphTarget(TEXT("OpenL"),LeftFree);
        Model->SetMorphTarget(TEXT("CurlL"),(1-Closing+LeftFree)*(Curl+Swing));
        Model->SetMorphTarget(TEXT("CurlR"),(1-Closing+RightFree)*(Curl-Swing));
        Model->SetMorphTarget(TEXT("ShieldGrip"),!bToll && !Bow ? Closing:0.f);
        Model->SetMorphTarget(TEXT("BowGrip"),Bow ? Closing:0.f);
        Model->SetMorphTarget(TEXT("StringHand"),Bow ? Closing*NockGrip:0.f);
        Model->SetMorphTarget(TEXT("HaftGrip"),BoroughDuel::Weighty(Duel.Equipped) ? Closing:0.f);
    }
    if (!Duel.CanStride() || GetCharacterMovement()->IsFalling()) return;
    const float Speed = GetVelocity().Size2D();
    // One gait cycle per two footfalls. Transition from a short walk to a long stride.
    const FVector Local=GetActorTransform().InverseTransformVectorNoScale(GetVelocity());
    const float Side = FMath::Abs(Local.Y)/FMath::Max(1.,FMath::Abs(Local.X)+FMath::Abs(Local.Y));
    const float Pace=Speed/Duel.SpeedScale();
    const float ForwardLength=Local.X>0 ? FMath::Lerp(244.f,304.f,SprintBlend(Pace)) : 250.f;
    const float WalkLength=FMath::Lerp(Local.X<0 ? 126.f : (bInTown ? 136.f : 148.f),84.f,Side);
    const float Length=FMath::Lerp(WalkLength,FMath::Lerp(ForwardLength,197.f,Side),RunningBlend(Pace));
    const float Next = Gait + Dt*Speed/Length;
    if (LandingTime<=0 && int32(Gait*2) != int32(Next*2))
        BoroughSound::Play(GetWorld(),Speed>285 ? BoroughSound::Cue::Run:BoroughSound::Cue::Step,
            FMath::Clamp(Speed*.00043f,.145f,.28f));
    Gait = FMath::Fmod(Next,1.f);
}
