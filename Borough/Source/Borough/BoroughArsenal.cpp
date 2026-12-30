#include "BoroughPlay.h"
#include "BoroughArt.h"
#include "BoroughSound.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/World.h"
#include "ProceduralMeshComponent.h"

using BoroughDuel::Weapon;
using BoroughDuel::Move;
using BoroughDuel::Kind;

void ABoroughPawn::Equip(Weapon Gear)
{
    Duel.Equipped=Gear;
    Duel.NextBlade=BoroughDuel::Stroke::Forehand;
    Duel.Guard=false;
    Pending=Move::Idle;
    Buffer=0;
    bLoose=false;
    ClearTrail();
    for (int I=0;I<FMath::Min(6,BowParts.Num());++I) BowParts[I]->SetVisibility(false);
    if (!bInTown) BoroughSound::Play(GetWorld(),BoroughSound::Cue::Draw,.25f);
}

const TCHAR* ABoroughPawn::WeaponName() const
{
    switch(Duel.Equipped)
    {
        case Weapon::Sword: return TEXT("Duelist    /    Sword");
        case Weapon::Axe: return TEXT("Breaker    /    Axe");
        case Weapon::Hammer: return TEXT("Breaker    /    War hammer");
        default: return TEXT("Ranger    /    Bow");
    }
}

void ABoroughPawn::ShowPlate(bool Enabled)
{
    Duel.Armor=Enabled ? 8 : 2;
    for (int I=0;I<Plates.Num();++I)
        Plates[I]->SetVisibility(Enabled && (!bScavengerKit || I==0 || I==2 || I==3));
}

void ABoroughPawn::MakeEffects()
{
    if (bFoe && !Ranged(Duty)) return;
    Lightning=NewObject<UProceduralMeshComponent>(this);
    Lightning->SetupAttachment(GetRootComponent());
    Lightning->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Lightning->SetCanEverAffectNavigation(false);
    Lightning->SetCastShadow(false);
    Lightning->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Art/M_SteelTrail.M_SteelTrail")));
    Lightning->RegisterComponent();
    if (Duty==BoroughDuel::Role::Mage) return;
    auto Make=[&](int Type,uint32 Color)
    {
        auto* Piece=NewObject<UStaticMeshComponent>(this);
        Piece->SetupAttachment(GetRootComponent());
        Piece->SetAbsolute(true,true,true);
        Piece->SetStaticMesh(BoroughArt::Shape(Type));
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Piece->SetCastShadow(false);
        Piece->SetVisibility(false);
        Piece->RegisterComponent();
        BoroughArt::Tint(Piece,Color);
        BowParts.Add(Piece);
    };
    Make(2,0xF5E1AC);
    Make(2,0xF5E1AC);
    for (int I=0;I<=(bFoe?1:int(UE_ARRAY_COUNT(Arrows)));++I)
    {
        Make(2,0xAF763E); Make(3,0xD1D8D6); Make(0,0xE2E0BE); Make(2,0x9FEDFF);
    }
}

void ABoroughPawn::ClearEffects()
{
    PullTime=SpellFX=0;
    Tethered=nullptr;
    LaunchDistance=-1;
    bLoose=false;
    for (auto& A:Arrows) A={};
    for (auto& P:BowParts) P->SetVisibility(false);
    if (Lightning) Lightning->ClearAllMeshSections();
    for (auto& S:Sparks) S.Burst=0;
}

static void Segment(UStaticMeshComponent* Part,FVector A,FVector B,double Width,double Depth=0)
{
    const FVector D=B-A;
    Part->SetWorldTransform(FTransform(FRotationMatrix::MakeFromZ(D).ToQuat(),(A+B)*.5,
        FVector(Width,Depth>0 ? Depth : Width,D.Size())*.01));
    Part->SetVisibility(true);
}

void ABoroughPawn::ShowArrow(int32 Index,const FVector& Tip,const FVector& Axis,bool Frost)
{
    const int32 I=2+4*Index;
    Segment(BowParts[I],Tip-Axis*86,Tip-Axis*6,1.26);
    Segment(BowParts[I+1],Tip-Axis*9,Tip,3.8);
    Segment(BowParts[I+2],Tip-Axis*82,Tip-Axis*69,1.2,4.7);
    if (Frost) Segment(BowParts[I+3],Tip-Axis*68,Tip-Axis*11,2.4);
    else BowParts[I+3]->SetVisibility(false);
}

void ABoroughPawn::AimBow(const FVector& Hand,const FVector& Fingers,float Draw)
{
    const FTransform Grip=Rig[20]->GetComponentTransform();
    const FVector A=Grip.TransformPosition(FVector(-14,0,69));
    const FVector B=Grip.TransformPosition(FVector(-14,0,-69));
    const bool Drawing=Duel.Action==Move::BowDraw && Duel.Age<Duel.CurrentTiming().Windup;
    const FVector Nock=FMath::Lerp((A+B)*.5,Fingers,Drawing?FMath::SmoothStep(.1f,.6f,Draw):0.f);
    Segment(BowParts[0],A,Nock,.72);
    Segment(BowParts[1],Nock,B,.72);
    if (Drawing && Draw>.46f)
    {
        const FVector Axis=(Hand-Nock).GetSafeNormal();
        ShowArrow(0,Nock+Axis*86,Axis,false);
    }
    else for (int I=2;I<6;++I) BowParts[I]->SetVisibility(false);
}

void ABoroughPawn::BowPose()
{
    if (BowParts.IsEmpty()) return;
    if (HideEquipment())
    {
        for (int I=0;I<6;++I) BowParts[I]->SetVisibility(false);
        return;
    }
    const FVector A=GetMesh()->GetSocketLocation(TEXT("nock_a"));
    const FVector B=GetMesh()->GetSocketLocation(TEXT("nock_b"));
    const FVector Grip=GetMesh()->GetSocketLocation(TEXT("bow"));
    // The hand bone is at the wrist. Seat the string between the bent index
    // and middle fingers of the Ranger's StringHand pose, in wrist space.
    const FTransform Wrist=GetMesh()->GetSocketTransform(TEXT("hand_r"));
    const FVector Fingers=Wrist.TransformPosition(FVector(1.42,2.77,-12.8));
    const bool Drawing=Archer(Duel.Action) && Duel.Age<Duel.CurrentTiming().Windup;
    const float T=Duel.Phase();
    const float Weight=Drawing ? FMath::SmoothStep(.13f,.29f,T) : 0;
    const FVector Rest=(A+B)*.5;
    const FVector Nock=FMath::Lerp(Rest,Fingers,Weight);
    Segment(BowParts[0],A,Nock,.38);
    Segment(BowParts[1],Nock,B,.38);
    // Rest the shaft above the bow hand, clear of the four curled fingers.
    const FVector Shelf=Grip+(A-B).GetSafeNormal()*5.4;
    const FVector Shaft=(Shelf-Nock).GetSafeNormal();
    if (Weight>.58f) ShowArrow(0,Nock+Shaft*86,Shaft,Duel.Action==Move::Frost);
    else for (int I=2;I<6;++I) BowParts[I]->SetVisibility(false);
    if (!bLoose) return;
    bLoose=false;
    if (bInTown || !Archer(Duel.Action)) return;
    const bool Fan=Duel.Action==Move::Volley;
    const FVector Target=AimPoint(Grip);
    const double Speed=3400.+800.*Duel.Power;
    const double Seconds=FVector::Dist(Target,Grip)/Speed;
    const FVector Direction=(Target-Grip+FVector(0,0,115*Seconds*Seconds)).GetSafeNormal();
    for (int J=Fan?-1:0;J<=(Fan?1:0);++J)
    {
        for (auto& AShot:Arrows)
        {
            if (AShot.Life>0) continue;
            AShot.Tip=Grip;
            AShot.Velocity=Direction.RotateAngleAxis(7*J,FVector::UpVector)*Speed;
            AShot.Power=Duel.Power;
            AShot.Life=1.36f;
            AShot.Type=Fan ? Kind::Volley : Duel.Action==Move::Frost ? Kind::Frost : Kind::Arrow;
            break;
        }
    }
    BoroughSound::Play(GetWorld(),BoroughSound::Cue::Bow,.67f+.15f*Duel.Power);
}

void ABoroughPawn::StepArrows(float Dt)
{
    if (BowParts.IsEmpty()) return;
    FCollisionQueryParams Params;
    Params.AddIgnoredActor(this);
    for (int I=0;I<UE_ARRAY_COUNT(Arrows);++I)
    {
        auto& A=Arrows[I];
        if (A.Life<=0) continue;
        A.Life-=Dt;
        const FVector End=A.Tip+A.Velocity*Dt-FVector(0,0,115*Dt*Dt);
        A.Velocity.Z-=230*Dt;
        FHitResult Hit;
        if (GetWorld()->SweepSingleByChannel(Hit,A.Tip,End,FQuat::Identity,ECC_Visibility,
            FCollisionShape::MakeSphere(4.5f),Params))
        {
            if (auto* Target=Victim(Hit))
                Target->ReceiveStrike(this,Attack(A.Type,A.Power),Target->GetActorLocation()-A.Velocity,A.Velocity,Hit.ImpactPoint);
            else BoroughSound::At(GetWorld(),A.Type==Kind::Frost?BoroughSound::Cue::Shatter:BoroughSound::Cue::Thunk,
                .44f,Hit.ImpactPoint);
            A.Life=0;
        }
        else if (bFoe && Quarry && A.Life>0)
        {
            const auto Gap=Quarry->GetActorLocation()-A.Tip;
            if (Gap.SizeSquared()<195*195 && FVector::DotProduct(Gap,A.Velocity)>0 &&
                FVector::DotProduct(Quarry->GetActorLocation()-End,A.Velocity)<=0)
                BoroughSound::At(GetWorld(),BoroughSound::Cue::Whistle,.46f,End);
        }
        A.Tip=End;
        if (A.Life>0) ShowArrow(I+1,A.Tip,A.Velocity.GetSafeNormal(),A.Type==Kind::Frost);
        else for (int J=0;J<4;++J) BowParts[6+4*I+J]->SetVisibility(false);
    }
}

void ABoroughPawn::ArcSpell(BoroughDuel::Move Action)
{
    const bool Pull=Action==Move::Pull;
    const bool Slam=Action==Move::Slam;
    SpellFXType=Action;
    SpellFX=.29f;
    const FVector Origin=GetActorLocation();
    const FVector Ahead=GetActorForwardVector();
    SpellStart=Pull ? SparkOrigin() : Origin+Ahead*(Slam ? 108 : 0)+FVector(0,0,-80);
    Tethered=Pull?BestTarget(820.f+320.f*Duel.Power,.88f):nullptr;
    RadiusFX=Slam?158.f:305.f+116.f*Duel.Power;
    SpellEnd=SpellStart+Ahead*195;
    for (const auto& Enemy:Foes)
    {
        if (!Enemy->ActiveTarget() || (Pull && Tethered!=Enemy)) continue;
        const FVector Offset=Enemy->GetActorLocation()-Origin;
        if (!Pull && (FVector::Dist2D(Enemy->GetActorLocation(),SpellStart)>RadiusFX ||
            FMath::Abs(Offset.Z)>145 || !CanSee(Enemy,true))) continue;
        const auto K=Pull?Kind::Pull:Slam?Kind::Slam:Kind::Pulse;
        const FVector Direction=Pull ? -Offset.GetSafeNormal():Slam ? FVector(0,0,-1)+Ahead*.42:Offset.GetSafeNormal()+FVector(0,0,.4);
        Enemy->ReceiveStrike(this,Attack(K,Duel.Power),Origin,Direction,Enemy->GetActorLocation()+FVector(0,0,21));
    }
    BoroughSound::Play(GetWorld(),Slam ? BoroughSound::Cue::Slam : Pull ? BoroughSound::Cue::Pull :
        BoroughSound::Cue::Pulse,.73f+.12f*Duel.Power);
}
