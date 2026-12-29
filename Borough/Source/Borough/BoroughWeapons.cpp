#include "BoroughPlay.h"
#include "BoroughSound.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"

using BoroughDuel::Move;
using BoroughDuel::Weapon;
using BoroughDuel::Kind;
using BoroughDuel::Stroke;

// Interpolate the arm about the shoulder, then the blade about the moving
// hand. Interpolating the tip alone shortens the weapon between wide poses.
FBladeSample FBladeSample::Between(const FBladeSample& Next,float Alpha,bool Thrust) const
{
    if (Alpha<=0) return *this;
    if (Alpha>=1) return Next;
    const auto Arc=[Alpha](const FVector& From,const FVector& To)
    {
        const double A=From.Size(), B=To.Size();
        if (FMath::Min(A,B)<.01) return FMath::Lerp(From,To,Alpha);
        return FVector::SlerpNormals(From/A,To/B,Alpha)*FMath::Lerp(A,B,double(Alpha));
    };
    const FVector Pivot=FMath::Lerp(Shoulder,Next.Shoulder,Alpha);
    const FVector Hand=Thrust ? FMath::Lerp(Grip,Next.Grip,Alpha)
                               : Pivot+Arc(Grip-Shoulder,Next.Grip-Next.Shoulder);
    return {Pivot,Hand,Hand+Arc(Tip-Grip,Next.Tip-Next.Grip),FMath::Lerp(Age,Next.Age,Alpha)};
}

FVector ABoroughPawn::TipPosition() const
{
    const FVector Grip=GetMesh()->GetSocketLocation(TEXT("blade"));
    const FVector Edge=GetMesh()->GetSocketLocation(TEXT("blade_end"))-Grip;
    if (Duel.Equipped==Weapon::Axe) return Grip+Edge*(79./97.);
    if (Duel.Equipped==Weapon::Hammer) return Grip+Edge*(86./97.);
    if (Look==1) return Grip+Edge*(80./97.)+GetMesh()->GetSocketLocation(TEXT("spine_edge"))-Grip;
    if (Look==3) return Grip+Edge*(93./97.);
    return Grip+Edge;
}

FVector ABoroughPawn::SparkOrigin() const
{
    if (Duel.Equipped==Weapon::Sword) return TipPosition();
    return GetMesh()->GetSocketLocation(Weighty(Duel.Equipped) ? TEXT("hand_l") : TEXT("hand_r"))
        +GetActorForwardVector()*7;
}

FVector ABoroughPawn::AimPoint(const FVector& Origin) const
{
    if (HasFocus() && ObscuredTime<=0) return FocusPoint();
    const FVector Eye=Camera->GetComponentLocation();
    const FVector Forward=Camera->GetForwardVector();
    const FVector Far=Eye+Forward*4500;
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(this);
    FHitResult Hit;
    if (!GetWorld()->LineTraceSingleByChannel(Hit,Eye,Far,ECC_Visibility,Params)) return Far;
    // At grappling distance the sword may already extend past the near face
    // of a capsule. Aim at its centre, never fire back into the caster.
    if (auto* Target=Victim(Hit); Target && FVector::DotProduct(Hit.ImpactPoint-Origin,Forward)<45)
        return Target->GetActorLocation()+FVector(0,0,25);
    return FVector::DotProduct(Hit.ImpactPoint-Origin,Forward)>0 ? Hit.ImpactPoint : Far;
}

// Called on the game thread after the final locomotion and action pose has been applied.
// Both the weapon and the cast origin therefore follow the actual animated hand.
void ABoroughPawn::WeaponPose()
{
    if (bFoe || !GetWorld() || Foes.IsEmpty()) return;
    if (Duel.Equipped==Weapon::Bow) BowPose();
    if (Duel.Action==Move::Slash || Duel.Action==Move::Slam)
    {
        const FVector Grip=GetMesh()->GetSocketLocation(TEXT("blade"));
        const FVector Tip=TipPosition();
        const FBladeSample Blade{GetMesh()->GetSocketLocation(TEXT("arm_r")),Grip,Tip,Duel.Age};
        UpdateTrail(Blade);
        if (Duel.Action==Move::Slash && (Duel.Blade!=Stroke::Thrust || CutTargets.IsEmpty())) SweepBlade(Blade);
    }
    else if (!TrailSamples.IsEmpty()) ClearTrail();
    if (Sparks.IsValidIndex(Charge))
        UpdateSpark(SparkOrigin());
    StepEffects(GetWorld()->GetDeltaSeconds());
}

void ABoroughPawn::SweepBlade(const FBladeSample& Blade)
{
    const float Phase = Duel.Phase();
    if (BladePhase<0 || Phase<BladePhase)
    {
        PreviousBlade=Blade;
        BladePhase=Phase;
    }
    // Sweep only through the striking part of each clip. Intermediate blade poses
    // fill the fan between two frames at low FPS without broadening a thrust.
    constexpr float Start=.275f, Stop=.65f;
    if (Phase>=Start && BladePhase<Stop && Phase>BladePhase && Duel.Released)
    {
        const float A=FMath::Max(0.f,(Start-BladePhase)/(Phase-BladePhase));
        const float B=FMath::Min(1.f,(Stop-BladePhase)/(Phase-BladePhase));
        const bool Thrust=Duel.Blade==Stroke::Thrust;
        const float Radius = Thrust ? 6.f : Weighty(Duel.Equipped) ? 15.f : 10.f;
        const FVector OldEdge=PreviousBlade.Tip-PreviousBlade.Grip, Edge=Blade.Tip-Blade.Grip;
        const double Angle=FMath::Acos(FVector::DotProduct(OldEdge.GetSafeNormal(),Edge.GetSafeNormal()));
        const double Span=FVector::Distance(PreviousBlade.Grip,Blade.Grip)+Angle*Edge.Size();
        const int Steps=FMath::Clamp(FMath::CeilToInt(Span*(B-A)/Radius),1,48);
        FCollisionQueryParams Params;
        Params.AddIgnoredActor(this);
        for (const auto& HitAlready:CutTargets) Params.AddIgnoredActor(HitAlready);
        for (int I=0;I<=Steps;++I)
        {
            const float Fraction=FMath::Lerp(A,B,float(I)/Steps);
            const auto Pose=PreviousBlade.Between(Blade,Fraction,Thrust);
            const FVector Base=Pose.Grip, Point=Pose.Tip;
            const FVector Axis=(Point-Base).GetSafeNormal();
            // Penetrate only bodies already struck by this arc. The first
            // solid wall still stops the blade, and thrusts stop at one body.
            for (int J=0;J<Foes.Num();++J)
            {
                FHitResult Hit;
                if (!GetWorld()->SweepSingleByChannel(Hit,Base+Axis*9,Point,FQuat::Identity,
                    ECC_Visibility,FCollisionShape::MakeSphere(Radius),Params)) break;
                auto* Target=Victim(Hit);
                if (!Target || !CanSee(Target,true) || CutTargets.Contains(Target)) break;
                CutTargets.Add(Target);
                Params.AddIgnoredActor(Target);
                const Kind K=Duel.Equipped==Weapon::Sword ? Kind::Sword :
                    Duel.Equipped==Weapon::Axe ? Kind::Axe : Kind::Hammer;
                const FVector Tangent=(Blade.Tip-PreviousBlade.Tip).GetSafeNormal();
                const FVector Forward=GetActorForwardVector();
                FVector Motion=Forward;
                if (Duel.Blade==Stroke::Forehand) Motion=-GetActorRightVector()+Forward*.35;
                if (Duel.Blade==Stroke::Backhand) Motion= GetActorRightVector()+Forward*.35;
                if (Duel.Blade==Stroke::Cleave) Motion=-FVector::UpVector+Forward*.37;
                if (Duel.Blade==Stroke::Rise) Motion=FVector::UpVector+Forward*.37;
                Target->ReceiveStrike(this,Attack(K,Duel.Power),GetActorLocation(),Motion+Tangent*.46,Hit.ImpactPoint);
                if (Duel.Blade==Stroke::Thrust) return;
            }
        }
    }
    PreviousBlade=Blade;
    BladePhase=Phase;
}

void ABoroughPawn::UpdateSpark(const FVector& Hand)
{
    if (!Sparks.IsValidIndex(Charge)) return;
    auto& Shot=Sparks[Charge];
    if (!bReleaseSpark && Duel.Action!=Move::Cast)
    {
        // Interrupted during the windup.
        Shot.Orb->SetVisibility(false);
        Shot.Glow->SetIntensity(0);
        Charge=INDEX_NONE;
        return;
    }
    const float Intensity=FMath::SmoothStep(0.f,.46f,Duel.Phase());
    Shot.Orb->SetWorldLocation(Hand);
    Shot.Orb->SetVisibility(true);
    Shot.Orb->SetRelativeScale3D(FVector(.035+.115*Intensity+.12*Duel.Load()));
    Shot.Glow->SetIntensity(4600*Intensity+3400*Duel.Load());
    if (!bReleaseSpark) return;
    bReleaseSpark=false;
    Charge=INDEX_NONE;
    LaunchDistance=FVector::Dist(Hand,GetMesh()->GetSocketLocation(
        Weighty(Duel.Equipped)?TEXT("hand_l"):TEXT("hand_r")));
    const FVector Aim=AimPoint(Hand);
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(this);
    FHitResult Hit;
    // If a wall or target intersects the extended sword, resolve it at once.
    const FVector Chest=GetMesh()->GetSocketLocation(TEXT("chest"));
    const bool bHit=GetWorld()->LineTraceSingleByChannel(Hit,Chest,Hand,ECC_Visibility,Params);
    if (bHit) Shot.Orb->SetWorldLocation(Hit.ImpactPoint+Hit.ImpactNormal*5);
    Shot.Power=Duel.Power;
    Shot.Velocity=(bHit ? (Hand-Chest) : (Aim-Hand)).GetSafeNormal()*(2250+650*Shot.Power);
    Shot.Life=1.65f;
    Shot.Orb->SetWorldRotation(Shot.Velocity.Rotation());
    Shot.Orb->SetRelativeScale3D(FVector(.21,.089,.089)*(1+Shot.Power*.8f));
    Shot.Glow->SetIntensity(4600);
    BoroughSound::Play(GetWorld(),BoroughSound::Cue::Bolt,.57f+.14f*Shot.Power);
}

void ABoroughPawn::Fly(float Dt)
{
    for (auto& Shot : Sparks)
    {
        if (Shot.Life<=0) continue;
        const FVector Start=Shot.Orb->GetComponentLocation();
        const FVector End=Start+Shot.Velocity*Dt;
        FCollisionQueryParams Params;
        Params.AddIgnoredActor(this);
        FHitResult Hit;
        Shot.Life-=Dt;
        if (GetWorld()->SweepSingleByChannel(Hit,Start,End,FQuat::Identity,ECC_Visibility,
            FCollisionShape::MakeSphere(14),Params))
        {
            if (auto* Target=Victim(Hit))
                Target->ReceiveStrike(this,Attack(bFoe?Kind::Ember:Kind::Spark,Shot.Power),
                    Target->GetActorLocation()-Shot.Velocity,Shot.Velocity,Hit.ImpactPoint);
            else BoroughSound::At(GetWorld(),bFoe ? BoroughSound::Cue::Burn:BoroughSound::Cue::Crack,.52f,Hit.ImpactPoint);
            Shot.Normal=Hit.ImpactNormal.IsNearlyZero() ? -Shot.Velocity.GetSafeNormal():Hit.ImpactNormal;
            Shot.Orb->SetWorldLocation(Hit.ImpactPoint+Shot.Normal*4);
            Shot.Glow->SetIntensity(6700);
            Shot.Burst=.168f;
            Shot.Life=0;
        }
        else Shot.Orb->SetWorldLocation(End);
        if (Shot.Life<=0)
        {
            Shot.Orb->SetVisibility(false);
            if (Shot.Burst<=0) Shot.Glow->SetIntensity(0);
        }
    }
}
