#include "BoroughPlay.h"
#include "BoroughSound.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"

using BoroughDuel::Role;
using BoroughDuel::Move;
using BoroughDuel::Kind;

void ABoroughMode::SetFoes(bool Enabled)
{
    const FVector Stations[]={{480,0,0},{227,254,0},{753,-570,0},{860,546,0}};
    check(Hero->Foes.Num()==UE_ARRAY_COUNT(Stations));
    for (int I=0;I<Hero->Foes.Num();++I)
    {
        auto* Enemy=Hero->Foes[I].Get();
        const bool Active=Enabled && (!bSolo || I==0);
        Enemy->SetActorHiddenInGame(!Active);
        Enemy->SetActorEnableCollision(Active);
        Enemy->SetActorTickEnabled(Active);
        if (!Active)
        {
            Enemy->GetCharacterMovement()->StopMovementImmediately();
            Enemy->GetCharacterMovement()->DisableMovement();
            Enemy->ClearEffects();
            for (auto& Spark:Enemy->Sparks)
            {
                Spark.Life=0;
                Spark.Orb->SetVisibility(false);
                Spark.Glow->SetIntensity(0);
            }
            Enemy->Impact->SetIntensity(0);
            continue;
        }
        const FVector Origin=Stations[I];
        Enemy->ResetAt(Origin,(Hero->GetActorLocation()-Origin).Rotation().Yaw,false);
        Enemy->ShowPlate(bPlate && !Ranged(Enemy->Duty));
    }
}

int32 ABoroughMode::LivingFoes() const
{
    int32 Count=0;
    for (const auto& Foe:Hero->Foes) Count+=Foe->ActiveTarget()?1:0;
    return Count;
}

const TCHAR* ABoroughPawn::EnemyName() const
{
    if (Hound) return TEXT("BELL HOUND");
    switch (Duty)
    {
        case Role::Raider: return TEXT("RAIDER");
        case Role::Archer: return TEXT("ARCHER");
        case Role::Mage: return TEXT("ASH MAGE");
        default: return TEXT("SCAVENGER");
    }
}

ABoroughPawn* ABoroughPawn::Victim(const FHitResult& Hit) const
{
    auto* P=Cast<ABoroughPawn>(Hit.GetActor());
    return P && bFoe!=P->bFoe && P->ActiveTarget() ? P : nullptr;
}

bool ABoroughPawn::CanSee(const ABoroughPawn* Target,bool bIgnoreFoes) const
{
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(this);
    Params.AddIgnoredActor(Target);
    if (bIgnoreFoes)
        for (const auto& Enemy:(bFoe?Quarry->Foes:Foes)) Params.AddIgnoredActor(Enemy);
    return !GetWorld()->LineTraceTestByChannel(GetActorLocation(),Target->GetActorLocation(),ECC_Visibility,Params);
}

ABoroughPawn* ABoroughPawn::PickFocus(float ViewYaw,int Direction) const
{
    // For a wheel turn, walk a circular list sorted by bearing. Use spawn order
    // to separate enemies directly behind one another, even during a camera pan.
    struct FCandidate { ABoroughPawn* Pawn; double Bearing; };
    TArray<FCandidate,TInlineAllocator<4>> Ring;
    ABoroughPawn* Best=nullptr;
    double Score=1.e6;
    for (const auto& Foe:Foes)
    {
        if (!Foe->ActiveTarget()) continue;
        const FVector Delta=Foe->GetActorLocation()-GetActorLocation();
        const double Distance=Delta.Size2D();
        const double Bearing=Delta.Rotation().Yaw;
        const double Angle=FMath::Abs(FMath::FindDeltaAngleDegrees(double(ViewYaw),Bearing));
        if (Direction && Foe==FocusTarget)
        {
            Ring.Add(FCandidate{Foe.Get(),Bearing});
            continue;
        }
        if (Distance>2250. || (!Direction && Angle>65.) || !CanSee(Foe,true)) continue;
        if (Direction) Ring.Add(FCandidate{Foe.Get(),Bearing});
        const double Cost=Angle+.005*Distance;
        if (Cost<Score) { Best=Foe.Get(); Score=Cost; }
    }
    if (Direction && Ring.Num())
    {
        Ring.StableSort([](const FCandidate& A,const FCandidate& B){return A.Bearing<B.Bearing;});
        const int32 Current=Ring.IndexOfByPredicate([this](const FCandidate& C){return C.Pawn==FocusTarget;});
        if (Current!=INDEX_NONE) return Ring[(Current+Direction+Ring.Num())%Ring.Num()].Pawn;
    }
    return Best;
}

void ABoroughPawn::UpdateFocus(float Dt,float ViewYaw,bool Toggle,int Direction)
{
    ABoroughPawn* Previous=FocusTarget;
    if (bInTown || Duel.Life<=0 || (Toggle && Previous)) FocusTarget=nullptr;
    else if (Toggle || (Previous && !Previous->ActiveTarget())) FocusTarget=PickFocus(ViewYaw,0);
    else if (Previous && Direction) FocusTarget=PickFocus(ViewYaw,Direction);
    if (Previous!=FocusTarget) ObscuredTime=0;
    if (!FocusTarget) return;
    ObscuredTime=CanSee(FocusTarget,true) ? 0.f : ObscuredTime+Dt;
    if (ObscuredTime>.42f || FVector::DistSquared2D(GetActorLocation(),FocusTarget->GetActorLocation())>2600.*2600.)
    {
        FocusTarget=nullptr;
        ObscuredTime=0;
    }
}

ABoroughPawn* ABoroughPawn::BestTarget(float Range,float Dot) const
{
    ABoroughPawn* Best=nullptr;
    double Score=-1.e6;
    for (const auto& Foe:Foes)
    {
        if (!Foe->ActiveTarget()) continue;
        const FVector Offset=Foe->GetActorLocation()-GetActorLocation();
        const double Distance=Offset.Size();
        const double Alignment=FVector::DotProduct(GetActorForwardVector(),Offset.GetSafeNormal2D());
        const double Priority=Alignment*2.7-Distance/Range+(HasFocus() && Foe==FocusTarget ? 8. : 0.);
        if (Alignment<Dot || Distance>Range || Priority<=Score || !CanSee(Foe)) continue;
        Score=Priority;
        Best=Foe.Get();
    }
    return Best;
}

void ABoroughPawn::WakeGroup()
{
    for (const auto& Ally:Quarry->Foes)
        if (Ally->ActiveTarget()) Ally->bAwake=true;
}

// Keep a flanking direction around obstacles until the direct route opens up.
void ABoroughPawn::AdvancingStep(FVector Direction,float Speed)
{
    FVector Step=Direction.GetSafeNormal2D();
    for (const auto& Ally:Quarry->Foes)
    {
        if (Ally.Get()==this || !Ally->ActiveTarget()) continue;
        const FVector Gap=GetActorLocation()-Ally->GetActorLocation();
        if (Gap.SizeSquared2D()<164*164)
            Step+=Gap.GetSafeNormal2D()*(1.45*FMath::Clamp((164.-Gap.Size2D())/92.,0.,1.));
    }
    Step=Step.GetSafeNormal2D();
    FHitResult Hit;
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(this);
    Params.AddIgnoredActor(Quarry);
    const FVector P=GetActorLocation();
    if (GetWorld()->SweepSingleByChannel(Hit,P,P+Step*108,FQuat::Identity,ECC_Visibility,
        FCollisionShape::MakeSphere(35),Params))
    {
        const FVector Along=FVector::CrossProduct(Hit.ImpactNormal,FVector::UpVector).GetSafeNormal();
        if (Turn==0) Turn=FVector::DotProduct(Along,Step)<0?-1.f:1.f;
        Step=Along*Turn;
    }
    else Turn=0;
    GetCharacterMovement()->MaxWalkSpeed = Speed*(Duel.Chill>0?.4f:1.f);
    AddMovementInput(Step,1,true);
}

void ABoroughPawn::Think(float Dt)
{
    if (Duel.Action==Move::Dead || !Quarry->ActiveTarget()) return;
    const FVector Delta=Quarry->GetActorLocation()-GetActorLocation();
    const float Distance=Delta.Size2D();
    if (!bAwake && Distance<1080 && CanSee(Quarry,true)) WakeGroup();
    if (!bAwake) return;
    const FVector Forward=Delta.GetSafeNormal2D();
    const FVector Side=FVector::CrossProduct(FVector::UpVector,Forward);
    const bool Bow=Duty==Role::Archer;
    const auto Stats=BoroughDuel::Stats(Duty);
    auto Face=[&](FVector Point)
    {
        const float Old=GetActorRotation().Yaw;
        const float TurnTo=(Point-GetActorLocation()).Rotation().Yaw;
        SetActorRotation(FRotator(0,FMath::FixedTurn(Old,TurnTo,720.f*Dt),0));
    };
    if (Duel.Action!=Move::Idle)
    {
        if (Duel.Action==Move::Heavy && Duel.Age<.32f) Face(Quarry->GetActorLocation());
        if (Duel.Action==Move::BowDraw || Duel.Action==Move::Kindle)
        {
            // Commit the aim before release. After the tell the player can
            // sidestep or dash, and the missile never homes in flight.
            if (!bLocked)
            {
                Mark=Quarry->GetActorLocation()+FVector(0,0,9);
                bLocked=Duel.Age>=Duel.CurrentTiming().Windup-(Bow?.19f:.32f);
            }
            Face(Mark);
        }
        return;
    }
    Face(Quarry->GetActorLocation());
    Pause-=Dt;
    const bool Clear=CanSee(Quarry);
    if (Ranged(Duty))
    {
        const double Sign=(Pattern%2==0?1.:-1.)*(Bow?1.:-1.);
        if (Distance>1250 || !Clear)
        {
            AdvancingStep(Forward*(Distance>1000?.85:.22)+Side*Sign*(Clear?.13:.97),Stats.Pursuit);
        }
        else if (Pause<=0 && FVector::DotProduct(GetActorForwardVector(),Forward)>.94)
        {
            Mark=Quarry->GetActorLocation()+FVector(0,0,9);
            bLocked=false;
            Duel.Begin(Bow?Move::BowDraw:Move::Kindle);
            BoroughSound::At(GetWorld(),Bow ? BoroughSound::Cue::Tension:BoroughSound::Cue::Ignite,.63f,GetActorLocation());
            ++Pattern;
            Pause=Stats.Recovery;
        }
        else if (Distance<535) AdvancingStep(-Forward*.81+Side*Sign*.55,Stats.Pursuit*.87f);
        else if (Pause>.38f && Pattern>0) AdvancingStep(Side*Sign,Stats.Pursuit*.61f);
        return;
    }
    const bool Fast=Duty==Role::Raider;
    if (Distance>(Fast?178:162) || !Clear)
    {
        // Approach from different shoulders, then separate as we close.
        const float Flank=FMath::SmoothStep(145.f,330.f,Distance)*(Fast?.37f:-.17f);
        AdvancingStep(Forward+Side*Flank,Stats.Pursuit);
        return;
    }
    if (Pause>0) return;
    // Leave a short beat between the two clubs. Long windups can overlap.
    const auto Next=Fast ? Move::Quick : Pattern%3==0?Move::Heavy:Move::Quick;
    for (const auto& Ally:Quarry->Foes)
    {
        if (Ally.Get()==this || !Ally->ActiveTarget() || !Winding(Ally->Duel.Action)) continue;
        const float Remaining=Ally->Duel.CurrentTiming().Windup-Ally->Duel.Age;
        if (FMath::Abs(Remaining-BoroughDuel::GetTiming(Next).Windup)<.32f) return;
    }
    if (Duel.Begin(Next))
    {
        ++Pattern;
        Pause=Stats.Recovery;
        BoroughSound::At(GetWorld(),Next==Move::Heavy?BoroughSound::Cue::Brace:BoroughSound::Cue::Windup,
            Next==Move::Heavy?.51f:.34f,GetActorLocation());
    }
}

void ABoroughPawn::FireAtPlayer()
{
    if (!Quarry->ActiveTarget()) return;
    const bool Bow=Duty==Role::Archer;
    const float Speed=BoroughDuel::Stats(Duty).ShotSpeed;
    const FVector Start=Bow ? Rig[20]->GetComponentLocation() : Sparks[0].Orb->GetComponentLocation();
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(this);
    FHitResult Block;
    if (GetWorld()->LineTraceSingleByChannel(Block,GetActorLocation()+FVector(0,0,24),Start,ECC_Visibility,Params))
    {
        if (auto* Player=Victim(Block))
            Player->ReceiveStrike(this,BoroughDuel::Attack(Bow?Kind::Shaft:Kind::Ember),GetActorLocation(),
                Mark-Start,Block.ImpactPoint);
        return;
    }
    if (Bow)
    {
        auto& A=Arrows[0];
        A.Tip=Start;
        const float Time=FVector::Dist(Mark,Start)/Speed;
        A.Velocity=(Mark-Start+FVector(0,0,115*Time*Time)).GetSafeNormal()*Speed;
        A.Type=Kind::Shaft;
        A.Life=2.1f;
        BoroughSound::At(GetWorld(),BoroughSound::Cue::Bow,.79f,Start);
    }
    else
    {
        auto& S=Sparks[0];
        S.Life=2.8f;
        S.Orb->SetVisibility(true);
        S.Velocity=(Mark-Start).GetSafeNormal()*Speed;
        S.Orb->SetWorldRotation(S.Velocity.Rotation());
        S.Orb->SetRelativeScale3D(FVector(.32,.23,.23));
        S.Glow->SetIntensity(6200);
        BoroughSound::At(GetWorld(),BoroughSound::Cue::Fire,.71f,Start);
    }
}

void ABoroughPawn::AimFire(const FVector& Gem,float Build)
{
    auto& S=Sparks[0];
    if (S.Life>0 || S.Burst>0) return;
    const bool Channel=Duel.Action==Move::Kindle && Duel.Age<Duel.CurrentTiming().Windup;
    S.Orb->SetVisibility(Channel);
    S.Orb->SetWorldLocation(Gem);
    S.Orb->SetRelativeScale3D(FVector(.06f+.23f*Build));
    S.Glow->SetIntensity(Channel?Build*Build*8200:0);
}
