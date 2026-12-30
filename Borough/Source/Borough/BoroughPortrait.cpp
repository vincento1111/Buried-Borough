#include "BoroughPortrait.h"
#include "BoroughPlay.h"
#include "Components/SkeletalMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
// Two damped responses run in world space so turning around doesn't rotate
// the previous frame's momentum with the character. Substep at low frame rates.
template<class T>
void AdvanceSpring(T& Offset,T& Rate,const T& Goal,double Frequency,double Damping,double Dt)
{
    Rate+=((Goal-Offset)*(Frequency*Frequency)-Rate*(2.*Damping*Frequency))*Dt;
    Offset+=Rate*Dt;
}

void HairParameter(UMaterialInstanceDynamic* Mat,FName Id,const FVector& Value)
{
    Mat->SetVectorParameterValue(Id,FLinearColor(float(Value.X),float(Value.Y),float(Value.Z)));
}
}

void FBoroughHair::Step(float Dt,const FVector& Velocity,double Facing,float Gait)
{
    if (Dt<=0) return;
    if (!bReady || Dt>.2f)
    {
        *this=FBoroughHair{};
        LastTravel=Velocity;
        LastFacing=Facing;
        bReady=true;
    }
    const double Slice=FMath::Min(double(Dt),.08);
    const double Turn=FMath::FindDeltaAngleDegrees(LastFacing,Facing)/Slice;
    const FVector Change=(Velocity-LastTravel).GetClampedToMaxSize(760.);
    LastTravel=Velocity;
    LastFacing=Facing;
    const double Heading=FMath::DegreesToRadians(Facing);
    const double C=FMath::Cos(Heading),S=FMath::Sin(Heading);
    const double Pace=FMath::Clamp(Velocity.Size2D()/660.,0.,1.15);
    const double Beat=2.*UE_DOUBLE_PI*Gait;
    // Drag persists through a run. Impulses carry the ends through a sudden
    // halt, a jump or a landing. The side sway is tied to actual footfalls.
    FVector Drag=(-.0047*Velocity.GetClampedToMaxSize(810.));
    Drag.Z=.57*Pace*Pace-.0027*Velocity.Z+.76*Pace*FMath::Sin(2.*Beat-.7);
    Drag+=FVector(-S,C,0.)*(.82*Pace*FMath::Sin(Beat-.37));
    const double WantSpin=FMath::Clamp(-Turn*.0078,-2.62,2.62);
    FlowSpeed-=Change*.035;
    TipSpeed-=Change*.067;
    const int32 Count=FMath::Max(1,FMath::CeilToInt(Slice*180.));
    const double H=Slice/Count;
    for (int32 I=0;I<Count;++I)
    {
        AdvanceSpring(Flow,FlowSpeed,Drag*.69,27.,.74,H);
        AdvanceSpring(Tips,TipSpeed,Drag*.67+Flow*.52,18.5,.57,H);
        AdvanceSpring(Spin.Z,SpinSpeed,WantSpin,24.,.59,H);
    }
    Spin.X=C;
    Spin.Y=S;
    Flow=Flow.GetClampedToMaxSize(3.2);
    Tips=Tips.GetClampedToMaxSize(4.65);
    Spin.Z=FMath::Clamp(Spin.Z,-2.95,2.95);
}

void FBoroughEyes::Step(float Dt,bool Alert,bool Dead,float Speed,float Yaw,float Pitch)
{
    if (Dead)
    {
        Aim*=FMath::Exp(-11.f*Dt);
        Blink=FMath::Lerp(Blink,1.f,1.f-FMath::Exp(-8.f*Dt));
        return;
    }
    // A quick downstroke and a short seal, then a slower release. Vary the
    // next interval independently of combat RNG and of the running cycle.
    BlinkIn-=Dt;
    if (BlinkIn<=-Duration)
    {
        const bool Repeat=!bDouble && !Alert && Random.FRand()<.112f;
        BlinkIn+=Duration+(Repeat ? .132f : Random.FRandRange(2.28f,5.75f)+(Alert?.87f:0.f));
        Duration=Random.FRandRange(.185f,.249f);
        bDouble=Repeat;
    }
    const float Phase=-BlinkIn/Duration;
    Blink=FMath::SmoothStep(0.f,.315f,Phase)*(1.f-FMath::SmoothStep(.487f,1.f,Phase));
    GlanceIn-=Dt;
    if (GlanceIn<=0)
    {
        if (bReturn)
        {
            Glance={Random.FRandRange(-.116f,.116f),Random.FRandRange(-.103f,.137f)};
            GlanceIn=Random.FRandRange(1.09f,2.79f);
        }
        else
        {
            const float Side=Random.FRand()<.5f ? -1.f : 1.f;
            Glance={Side*Random.FRandRange(.38f,.76f),Random.FRandRange(-.39f,.32f)};
            GlanceIn=Random.FRandRange(.53f,1.31f);
        }
        bReturn=!bReturn;
    }
    const float Attention=Alert ? 0.f : 1.f-.86f*FMath::SmoothStep(35.f,471.f,Speed);
    const FVector2D Desired=Glance*Attention+FVector2D(
        FMath::Clamp(Yaw/46.f,-.87f,.87f),FMath::Clamp(Pitch/37.f,-.68f,.63f));
    // Both eyes share a fixation. Small glances settle in a few frames.
    Aim=FMath::Lerp(Aim,Desired.GetClampedToMaxSize(1.),double(1.f-FMath::Exp(-36.f*Dt)));
}

void ABoroughPawn::StepPortrait(float Dt)
{
    const FVector WearerVelocity=GetVelocity();
    const float Facing=GetActorRotation().Yaw+HeadYaw;
    const FBoroughHair Before=Hair;
    Hair.Step(Dt,WearerVelocity,Facing,Gait);
    if (Headdress->IsVisible() && !ShowingCap())
    {
        HairParameter(HairColour,TEXT("PriorHairFlow"),Before.Flow);
        HairParameter(HairColour,TEXT("PriorHairTips"),Before.Tips);
        HairParameter(HairColour,TEXT("PriorHairSpin"),Before.Spin);
        HairParameter(HairColour,TEXT("HairFlow"),Hair.Flow);
        HairParameter(HairColour,TEXT("HairTips"),Hair.Tips);
        HairParameter(HairColour,TEXT("HairSpin"),Hair.Spin);
    }
    const bool Locked=HasFocus();
    const bool Alert=Locked || bZoom || Duel.Guard || Duel.Action!=BoroughDuel::Move::Idle;
    float Yaw=HeadYaw, Pitch=HeadPitch;
    if (Locked)
    {
        const FVector Origin=GetActorLocation()+FVector(0,0,74);
        const FRotator Toward=(FocusPoint()+FVector(0,0,41)-Origin).Rotation();
        Yaw=FMath::FindDeltaAngleDegrees(Facing,float(Toward.Yaw))*3.8f;
        Pitch=(Toward.Pitch-HeadPitch)*4.2f;
    }
    Eyes.Step(Dt,Alert,Duel.Action==BoroughDuel::Move::Dead,WearerVelocity.Size2D(),Yaw,Pitch);
    auto* Model=GetMesh();
    const float Open=1.f-Eyes.Blink;
    const float X=Eyes.Aim.X*Open;
    const float Y=Eyes.Aim.Y*Open;
    Model->SetMorphTarget(TEXT("Blink"),Eyes.Blink);
    Model->SetMorphTarget(TEXT("LookLeft"),FMath::Max(0.f,-X));
    Model->SetMorphTarget(TEXT("LookRight"),FMath::Max(0.f,X));
    Model->SetMorphTarget(TEXT("LookUp"),FMath::Max(0.f,Y));
    Model->SetMorphTarget(TEXT("LookDown"),FMath::Max(0.f,-Y));
}
