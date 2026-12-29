#include "BoroughPlay.h"
#include "BoroughSound.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"

using BoroughDuel::Move;
using BoroughSound::Cue;

void ABoroughPawn::BuildHound()
{
    auto* Skin=LoadObject<USkeletalMesh>(nullptr,TEXT("/Game/Kestrel/Toll/BellHound.BellHound"));
    checkf(Skin,TEXT("The Bell Hound must be cooked with the First Toll"));
    MaxLife=165;
    GetCapsuleComponent()->SetCapsuleRadius(89);
    Hound=NewObject<UPoseableMeshComponent>(this);
    Hound->SetupAttachment(GetRootComponent());
    Hound->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    // Keep the jaws inside striking range without burying the shoulders
    // in the Duelist during the last few frames of the pounce.
    Hound->SetRelativeLocation(FVector(-26,0,-91));
    Hound->SetRelativeScale3D(FVector(1.13));
    Hound->SetSkinnedAssetAndUpdate(Skin);
    Hound->BoundsScale=1.5;
    Hound->RegisterComponent();
    Hound->AddTickPrerequisiteActor(this);
    Hound->RefreshBoneTransforms();
    for (int I=0;I<Hound->GetNumBones();++I)
        AnimalBind.Add(Hound->GetBoneTransformByName(Hound->GetBoneName(I),EBoneSpaces::ComponentSpace));
    UE_LOG(LogTemp,Display,TEXT("Toll Hound %d bones. Face %s, paw %s"),AnimalBind.Num(),
        *AnimalBind[Hound->GetBoneIndex(TEXT("mask"))].GetLocation().ToString(),
        *AnimalBind[Hound->GetBoneIndex(TEXT("forePL"))].GetLocation().ToString());
}

void ABoroughPawn::Hunt(float Dt)
{
    if (!Quarry->ActiveTarget() || !ActiveTarget()) return;
    const auto Offset=Quarry->GetActorLocation()-GetActorLocation();
    const float Distance=Offset.Size2D();
    const auto TurnTo=[this,Offset,Dt](float Rate){
        SetActorRotation(FRotator(0,FMath::FixedTurn(GetActorRotation().Yaw,Offset.Rotation().Yaw,Dt*Rate),0));
    };
    if (!bAwake)
    {
        if (Distance>378 || !CanSee(Quarry)) return;
        WakeGroup();
        BoroughSound::At(GetWorld(),Cue::Bell,.27f,GetActorLocation());
        Pause=.34;
    }
    const bool Heavy=Duel.Action==Move::Heavy;
    if (Duel.Action!=Move::Idle)
    {
        if (Heavy && Duel.Age<.29f) TurnTo(200);
        return;
    }
    TurnTo(360);
    Pause-=Dt;
    const bool Leap=Pattern%3==0;
    const FVector Forward=Offset.GetSafeNormal2D();
    const bool Sight=CanSee(Quarry);
    if (!Sight || Distance>(Leap?289:196))
    {
        AdvancingStep(Forward,Distance>480 ? 493:376);
        return;
    }
    if (Pause>0 || Duel.Flinch>0 || FVector::DotProduct(GetActorForwardVector(),Forward)<.93)
    {
        if (Distance<174 && Pattern>0 && Pause>.1)
            AdvancingStep(Forward*-.76+GetActorRightVector()*(Pattern%2?.63:-.63),155);
        return;
    }
    // A long crouch and the first toll signal a pounce, then two short bites.
    if (Duel.Begin(Leap?Move::Heavy:Move::Quick))
    {
        ++Pattern;
        Pause=Leap?.62f:.42f;
        BoroughSound::At(GetWorld(),Leap?Cue::Bell:Cue::Brace,Leap?.41f:.48f,GetActorLocation());
    }
}

void ABoroughPawn::PoseHound(float Dt)
{
    if (AnimalBind.Num()<24) return;
    const float Speed=GetVelocity().Size2D();
    const bool Attack=Duel.Action==Move::Heavy || Duel.Action==Move::Quick;
    const bool Dead=Duel.Action==Move::Dead;
    const bool Leap=Duel.Action==Move::Heavy;
    const float T=Attack ? Duel.Age/FMath::Max(.001f,Duel.CurrentTiming().Windup):0;
    auto S=[](float A,float B,float X){return FMath::SmoothStep(A,B,X);};
    const float Load=S(0,.41,T)*(1-S(.42,.77,T));
    const float Snap=S(.48,.92,T)*(1-S(1.02,1.51,T));
    const float Lift=(Leap?31.f:8.f)*FMath::Square(FMath::Sin(PI*S(.45,1.12,T)));
    const float Bite=S(.18,.73,T)*(1-S(.84,1.04,T));
    const float Hurt=FMath::Sin(PI*S(0,.33,HitAge))*HitPower;
    const float Stun=Duel.Action==Move::Stunned?FMath::Sin(PI*S(0,.49,Duel.Age)):0;
    const float Down=Dead?S(.04,.67,Duel.Age):0;
    const float Collapse=Dead?S(.07,.53,Duel.Age):0;
    HoundClock+=Dt;
    const float Old=HoundPhase;
    HoundPhase=FMath::Frac(HoundPhase+Dt*Speed/176.f);
    HoundPace=FMath::FInterpTo(HoundPace,Attack || Dead ? 0.f:S(8,230,Speed),Dt,15.f);
    if (HoundPace>.35 && int(Old*2)!=int(HoundPhase*2))
        BoroughSound::At(GetWorld(),Cue::Run,.24f,GetActorLocation());
    const float Breath=FMath::Sin(HoundClock*3.1)*(1-Down);
    const float Hop=Lift+6.6*HoundPace*FMath::Sin(4*PI*HoundPhase);
    const double Lean=Hurt*HitVector.Y*16.;
    const FVector Chest(-16*Load+8*Snap-12*Hurt,Lean,Hop+Breath*1.6-22*Load-19*Stun+Hurt*7);
    const FVector Hip(-9*Load-4*Hurt,Lean*.4,Hop*.73-11*Load+Breath);
    const FVector Neck=Chest+FVector(-8*Load+5*Snap,2*Breath,3*Breath-6*Load-(bAwake?0:8));
    const FVector Muzzle=Neck+FVector(-7*Hurt-3*Load+3*Snap,Lean*.45,-3*Load+3*Bite-12*Snap+4*Breath);
    const FVector BodyOrigin(0,0,85);
    const auto Roll=FRotator(-5*Down,0,-81*Down).Quaternion();
    const FVector Dropped(-25*Collapse,10*Down,-46*Collapse+4*FMath::Sin(PI*Down));
    const auto Get=[&](FName Name)->const FTransform&{return AnimalBind[Hound->GetBoneIndex(Name)];};
    auto Set=[&](FName Name,FVector Pos,FQuat Spin=FQuat::Identity){
        auto Node=Get(Name);
        Node.SetTranslation(BodyOrigin+Roll.RotateVector(Pos-BodyOrigin)+Dropped);
        Node.SetRotation((Roll*Spin*Node.GetRotation()).GetNormalized());
        Hound->SetBoneTransformByName(Name,Node,EBoneSpaces::ComponentSpace);
    };
    auto Place=[&](FName Key,FVector Shift,FRotator Ang){
        Set(Key,Get(Key).GetLocation()+Shift,Ang.Quaternion());
    };
    Place(TEXT("ribs"),Chest,FRotator(3*Breath-7*Load,Lean*.4,Lean*.31));
    Place(TEXT("rump"),Hip,FRotator(3*Load,3*HoundPace*FMath::Sin(2*PI*HoundPhase),0));
    Place(TEXT("tail"),Hip,FRotator(11*Breath+7*HoundPace,16*FMath::Sin(4*HoundClock),0));
    Place(TEXT("neck"),Neck,FRotator(9*Bite-12*Snap,Lean*.67,3*Breath));
    const FVector PivotPoint=Get(TEXT("mask")).GetLocation();
    const FQuat Tilt=FRotator(18*Bite-4*Snap+9*Hurt+2*Breath,4*Breath+Lean-(bAwake?0:20),2*Breath-6*Hurt).Quaternion();
    Set(TEXT("mask"),PivotPoint+Muzzle,Tilt);
    for (FName Name:{FName("jaw"),FName("chime")})
    {
        const auto Point=PivotPoint+Muzzle+Tilt.RotateVector(Get(Name).GetLocation()-PivotPoint);
        const float Swing=Name==TEXT("jaw")?-10+5*Breath-22*Bite+28*Snap-3*Down:
            -23*Bite+22*Snap+9*FMath::Sin(HoundClock*5+HoundPhase*PI*2);
        Set(Name,Point,Tilt*FRotator(Swing,0,0).Quaternion());
    }
    // Each foot has a stance interval and a return arc. Solve two joints in
    // the sagittal plane, then rotate the metacarpal towards the planted paw.
    for (int I=0;I<4;++I)
    {
        const bool Fore=I<2;
        const int Side=I%2;
        static const FName Keys[4][4]={
            {TEXT("foreL"),TEXT("foreBL"),TEXT("foreCL"),TEXT("forePL")},
            {TEXT("foreR"),TEXT("foreBR"),TEXT("foreCR"),TEXT("forePR")},
            {TEXT("hindL"),TEXT("hindBL"),TEXT("hindCL"),TEXT("hindPL")},
            {TEXT("hindR"),TEXT("hindBR"),TEXT("hindCR"),TEXT("hindPR")}};
        const auto& K=Keys[I];
        FVector A=Get(K[0]).GetLocation(),B=Get(K[1]).GetLocation(),C=Get(K[2]).GetLocation(),D=Get(K[3]).GetLocation();
        const float Cycle=FMath::Frac(HoundPhase+Side*.50f+(Fore?0.f:.53f));
        const float Spring=FMath::Sin(S(.36,1,Cycle)*PI);
        const float Advance=Cycle<.36?31-62*Cycle/.36:-31+62*S(.36,1,Cycle);
        const FVector Origin=A+(Fore?Chest:Hip);
        const FVector Toe=D+FVector(HoundPace*Advance+(Fore?10+18*Snap:-12*Load)+(Side?6:-6),
            (Side?1:-1)*Down*4,Lift*(Fore?1.f:1.26f)+Spring*21*HoundPace);
        const float Flex=(Fore?23:-18)*Spring*HoundPace+Snap*(Fore?20:-12);
        const FVector Ankle=Toe+FRotator(Flex,0,0).RotateVector(C-D);
        FVector Dir=Ankle-Origin;
        const double Span=FMath::Max(Dir.Length(),.01);
        Dir/=Span;
        const double L=(B-A).Length(),R=(C-B).Length();
        const double Offset=FMath::Clamp((Span*Span+L*L-R*R)/(2*Span),0.,L);
        const FVector Pole=FVector::VectorPlaneProject(Fore?-FVector::ForwardVector:FVector::ForwardVector,Dir).GetSafeNormal();
        const FVector Elbow=Origin+Dir*Offset+Pole*FMath::Sqrt(FMath::Max(1.,L*L-Offset*Offset));
        Set(K[0],Origin,FQuat::FindBetweenVectors(B-A,Elbow-Origin));
        Set(K[1],Elbow,FQuat::FindBetweenVectors(C-B,Ankle-Elbow));
        Set(K[2],Ankle,FQuat::FindBetweenVectors(D-C,Toe-Ankle));
        Set(K[3],Toe,FRotator(-Spring*16*HoundPace,0,0).Quaternion());
    }
}
