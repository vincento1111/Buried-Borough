#include "BoroughPlay.h"
#include "BoroughArt.h"
#include "BoroughSound.h"
#include "Components/PointLightComponent.h"

using BoroughDuel::Role;

bool ABoroughPawn::DressScavenger()
{
    const TCHAR* Parts[]={TEXT("Coat"),TEXT("Belt"),TEXT("Mask"),TEXT("Scarf"),TEXT("Mantle"),
        TEXT("Thigh"),TEXT("Boot"),TEXT("Shoe"),TEXT("Shoulder"),TEXT("Sleeve"),TEXT("Bracer"),
        TEXT("Glove"),TEXT("Mace"),TEXT("Cuirass"),TEXT("Pauldron")};
    TArray<UStaticMesh*> Meshes;
    for (const TCHAR* Name:Parts)
    {
        const FString Path=FString::Printf(TEXT("/Game/Kestrel/SKV_%s.SKV_%s"),Name,Name);
        auto* Asset=LoadObject<UStaticMesh>(nullptr,*Path);
        if (!Asset || !Asset->GetMaterial(0)) return false;
        Meshes.Add(Asset);
    }
    // Keep the original joint pivots so each module follows its hit response
    // and the collision capsule stays independent of the visible costume.
    auto Fit=[&](UStaticMeshComponent* Part,int Id)
    {
        Part->SetStaticMesh(Meshes[Id]);
        Part->SetMaterial(0,Meshes[Id]->GetMaterial(0));
        Part->SetVisibility(true);
    };
    for (auto& Piece:Rig) Piece->SetVisibility(false);
    Fit(Rig[0],0); Fit(Rig[1],1); Fit(Rig[2],2);
    Fit(Rig[4],3); Fit(Rig[5],4);
    for (int I=0;I<14;++I) Fit(Rig[I+6],5+I%7);
    Fit(Rig[20],12);
    if (Duty!=Role::Scavenger)
    {
        const FString Set=Duty==Role::Archer ? TEXT("Bow") : Duty==Role::Mage ? TEXT("Ash") : TEXT("Horn");
        auto Item=[&](int I,const FString& Name)
        {
            const FString Path=FString::Printf(TEXT("/Game/Kestrel/SKV_%s.SKV_%s"),*Name,*Name);
            auto* Asset=LoadObject<UStaticMesh>(nullptr,*Path);
            if (!Asset || !Asset->GetMaterial(0)) return false;
            Fit(Rig[I],Meshes.Add(Asset));
            return true;
        };
        if (!Item(2,Set+TEXT("Mask")) || !Item(4,Set+TEXT("Scarf")) || !Item(5,Set+TEXT("Mantle"))) return false;
        if (Ranged(Duty) && !Item(20,Duty==Role::Archer?TEXT("Longbow"):TEXT("Censer"))) return false;
    }
    Fit(Plates[0],13); Fit(Plates[2],14); Fit(Plates[3],14);
    UE_LOG(LogTemp,Display,TEXT("Borough scavenger fitted %d models"),Meshes.Num());
    return true;
}

// Joint positions use the character's local space, with the ground at -90 cm.
void ABoroughPawn::MakeRig()
{
    using namespace BoroughArt;
    const uint32 Steel = bFoe ? 0x684436 : 0x788897;
    const uint32 Edge = bFoe ? 0xAD7A4F : 0xD6AC66;
    const uint32 Cloth = bFoe ? 0x9E3F29 : 0x245264;
    const uint32 Leather = 0x422C24;
    auto Part = [&](int Type, uint32 Color)
    {
        auto* C = NewObject<UStaticMeshComponent>(this);
        C->SetStaticMesh(Shape(Type));
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        C->SetupAttachment(GetRootComponent());
        C->RegisterComponent();
        Tint(C,Color);
        return C;
    };
    if (bToll && bFoe) BuildHound();
    else if (bFoe || !MakeKnight())
    {
    Rig.Add(Part(1,Steel)); // chest
    Rig.Add(Part(2,Leather));
    Rig.Add(Part(1,bFoe ? 0x40342C : Steel));
    Rig.Add(Part(0,0x15151A));
    Rig.Add(Part(2,Cloth));
    Rig.Add(Part(0,Cloth)); // mantle
    for (int I=0; I<2; ++I)
    {
        Rig.Add(Part(2,0x383232)); // thigh
        Rig.Add(Part(2,Leather));
        Rig.Add(Part(0,0x251F1F));
        Rig.Add(Part(1,Steel)); // pauldron
        Rig.Add(Part(2,Cloth));
        Rig.Add(Part(2,Steel));
        Rig.Add(Part(1,Leather));
    }
    Rig.Add(Part(0,bFoe ? Leather : 0xD1D8D6)); // blade
    Rig.Add(Part(0,Edge));
    Rig.Add(Part(2,Edge)); // buckler
    Rig.Add(Part(2,Cloth));
    Rig.Add(Part(1,Edge));
    Rig.Add(Part(0,Edge)); // helmet ridge
    for (int I=0;I<8;++I) Rig.Add(Part(0,Edge));
    Rig.Add(Part(0,Cloth));
    Rig.Add(Part(0,Cloth));
    if (bFoe)
    {
        Plates.Add(Part(1,0x59677D));
        Plates.Add(Part(2,0xCCA067));
        for (int I=0;I<2;++I) Plates.Add(Part(1,0x8293AA));
        for (int I=0;I<2;++I) Plates.Add(Part(0,0xD5A452));
        bScavengerKit=DressScavenger();
        ShowPlate(false);
    }
    }
    auto Light = [&](USceneComponent* Parent)
    {
        auto* L = NewObject<UPointLightComponent>(this);
        L->SetupAttachment(Parent);
        L->SetCastShadows(false);
        L->SetAttenuationRadius(330);
        L->SetIntensity(0);
        L->RegisterComponent();
        return L;
    };
    Impact = Light(GetRootComponent());
    Impact->SetAbsolute(true,false,false);
    if (!bFoe || Duty==Role::Mage)
    {
        // A new windup can start while previous throws are still in flight.
        for (int I=0;I<(bFoe?1:5);++I)
        {
            FBoroughSpark& Shot=Sparks.AddDefaulted_GetRef();
            Shot.Orb=Part(1,bFoe?0xFF8836:0x9FEDFF);
            Shot.Orb->SetAbsolute(true,true,false);
            Shot.Orb->SetCastShadow(false);
            Shot.Orb->SetVisibility(false);
            Shot.Glow=Light(Shot.Orb);
            Shot.Glow->SetLightColor(bFoe?FLinearColor(1,.125f,.014f):FLinearColor(.06f,.55f,1));
        }
        if (bFoe) return;
        for (int I=0;I<32;++I)
        {
            auto* Rune = Part(0,I%2 ? 0x7ABFD4 : 0xF5E1AC);
            Rune->SetAbsolute(true,true,true);
            Rune->SetCastShadow(false);
            PortalShards.Add(Rune);
        }
        PortalLight = Light(GetRootComponent());
        PortalLight->SetAbsolute(true,false,false);
        PortalLight->SetLightColor(FLinearColor(.07f,.67f,1));
        PortalLight->SetAttenuationRadius(480);
    }
}

void ABoroughPawn::AnimateArrival()
{
    if (!PortalLight) return;
    const float T = ArrivalTime/2.4f;
    PortalLight->SetWorldLocation(PortalBase+FVector(0,0,96));
    PortalLight->SetIntensity(8800*T*T);
    for (int I=0; I<PortalShards.Num(); ++I)
    {
        auto* Rune = PortalShards[I].Get();
        Rune->SetVisibility(T>0);
        if (T<=0) continue;
        const double A = I*PI/16. + T*(I%2 ? 1 : -1);
        const double Radius = I%2 ? 108 : 82;
        const double Height = I%2 ? 6 : 8 + (1-T)*(50+34*(I%5));
        const FVector Loc = PortalBase+FVector(FMath::Cos(A)*Radius,FMath::Sin(A)*Radius,Height);
        Rune->SetWorldTransform(FTransform(FRotator(0,A*180/PI,0), Loc,
            FVector(.045,.29,I%2 ? .024 : .10)*T));
    }
}

void ABoroughPawn::Pose(float Dt)
{
    if (Hound) { PoseHound(Dt); return; }
    if (Rig.IsEmpty()) { StepKnight(Dt); return; }
    using BoroughDuel::Move;
    const Move Act = Duel.Action;
    if (bFoe && bScavengerKit && Act==Move::Dead && !Duel.Split)
    {
        StepRagdoll(Dt);
        return;
    }
    const float T = Duel.Age;
    const auto Times = Duel.CurrentTiming();
    const float Phase = FMath::Clamp(T/FMath::Max(.01f,Times.Total),0.f,1.f);
    auto Ease = [](float X) { return FMath::SmoothStep(0.f,1.f,X); };
    const float Falling = Act == Move::Dead ? Ease(T/.56f) : 0;
    const float Roll = Act == Move::Roll ? FMath::Sin(PI*Phase) : 0;
    const FVector VelocityLocal = GetActorTransform().InverseTransformVectorNoScale(GetVelocity());
    const float Pace = FMath::Clamp(float(VelocityLocal.Size2D()/350),0.f,1.35f)*(1-Roll);
    const int32 Footfall = int32(Stride/PI+.5f);
    Stride += Dt*float(VelocityLocal.Size2D())*FMath::Lerp(.032f,.024f,FMath::Clamp(Pace,0.f,1.f));
    if (int32(Stride/PI+.5f) != Footfall && Act == Move::Idle)
        BoroughSound::At(GetWorld(),Pace>.82f?BoroughSound::Cue::Run:BoroughSound::Cue::Step,
            bFoe ? .18f : .20f,GetActorLocation());
    const FVector Motion = VelocityLocal.GetSafeNormal2D();
    const float Rock = Act == Move::Stunned ? FMath::Sin(Phase*PI) : 0;
    // Pivot about the belt. The ribs recoil first, the chin follows, and a
    // small counter-motion returns the weight to the bracing foot.
    const auto KickAt=[&](float Delay)
    {
        const float X=FMath::Max(0.f,HitAge-Delay);
        return HitPower*(Ease(X/.057f)*(1-Ease((X-.057f)/.226f))
            -.15f*Ease((X-.19f)/.1f)*(1-Ease((X-.29f)/.13f)))*(1-Falling);
    };
    const float Kick=KickAt(0), Chin=KickAt(.024f);
    const FVector Blow=HitVector*Kick;
    const float Brace=KickAt(.045f);
    Breathing=FMath::Fmod(Breathing+Dt*2.7f,2*PI);
    const float Breath=Act==Move::Idle ? FMath::Sin(Breathing)*(1-FMath::Min(Pace,1.f)):0;
    const float Bob = 2*Pace*FMath::Abs(FMath::Sin(Stride)) - 35*Roll - Rock*10 + Breath*.8f;
    const float Push = Act == Move::Bash ? FMath::Sin(Phase*PI) : 0;
    const float Magic = Act == Move::Cast ? FMath::Sin(Phase*PI) : 0;
    const bool bAttack = Act == Move::Slash || Act == Move::Quick || Act == Move::Heavy;
    const float Ready = bAttack ? Ease(T/Times.Windup) : 0;
    const float Swing = bAttack ? Ease((T-Times.Windup+.09f)/.18f) : 0;
    const float Recover = bAttack ? 1-Ease((T-Times.Windup-.09f)/(Times.Total-Times.Windup-.09f)) : 0;
    const float Wind = Ready*Recover;
    const float Twist = Wind*(1-2*Swing);
    const bool Bow=Duty==Role::Archer;
    const bool Mage=Duty==Role::Mage;
    const float Load=(Act==Move::BowDraw || Act==Move::Kindle) ? T/Times.Windup : 0;
    const float Aim=Ease(Load/.70f)*(1-Ease((Load-1.11f)/.46f));
    const float Draw=Ease((Load-.19f)/.73f)*(1-Ease((Load-1.f)/.065f));
    const float Cast=Ease((Load-.76f)/.26f)*(1-Ease((Load-1.06f)/.48f));
    const float Plant=bAttack?Ease((T/Times.Windup-.43f)/.56f)*Recover:0;
    const FVector Core(6*Pace + Push*12 - Rock*14+Blow.X*7+Plant*9,Blow.Y*8,Bob+Blow.Z*10-5*Brace-Plant*5);
    const FRotator Top(-Pace*6-Roll*52+Rock*17-Blow.X*19+Blow.Z*24-(bScavengerKit?6+Breath:0)+Aim*7-Cast*13,
        42*Twist+Blow.Y*37+Breath*2+(Bow?56*Aim:Mage?22*Aim-45*Cast:0),Blow.Y*21+Breath*1.35);
    auto Torso = [&](FVector P) { return Core + Top.RotateVector(P); };
    const FQuat Fall = FRotator(Falling*86,0,0).Quaternion();
    auto Set = [&](int I,FVector P,FVector Size,FRotator Rot = FRotator::ZeroRotator)
    {
        const bool Legs=(I>=6 && I<=8) || (I>=13 && I<=15);
        if (I==2 || I==3 || I==25)
        {
            P+=HitVector*(Chin-Kick)*13;
            Rot+=FRotator((-HitVector.X+HitVector.Z)*11,HitVector.Y*16,HitVector.Y*16)*Chin;
        }
        FVector Loc=Fall.RotateVector(P)-FVector(0,0,64*Falling);
        FQuat Rotation=Fall*Rot.Quaternion();
        if (Duel.Split)
        {
            const double Side=HitVector.Y<0 ? -1. : 1.;
            const float Slide=Ease(T/.48f);
            const float Drop=Ease((T-.09f)/.44f);
            const float Crumple=Ease((T-.13f)/.58f);
            if (Legs)
            {
                Rotation=FRotator(-85*Crumple,0,0).Quaternion()*Rot.Quaternion();
                Loc=FRotator(-85*Crumple,0,0).RotateVector(P)+FVector(18,-Side*24,-73)*Crumple;
            }
            else
            {
                const FQuat Tilt=FRotator(Slide*9,Side*Slide*38,Side*Drop*83).Quaternion();
                Loc=Tilt.RotateVector(P)+FVector(-49*Slide,Side*66*Slide,
                    18*FMath::Sin(PI*Slide)-66*Drop+6*FMath::Sin(PI*Ease((T-.53f)/.17f)));
                Rotation=Tilt*Rot.Quaternion();
            }
            Loc.Z=FMath::Max(Loc.Z,-82.);
        }
        auto* Part=I>=36 ? Plates[I-36].Get():Rig[I].Get();
        FVector Scale=Size*.01;
        if (bScavengerKit)
        {
            if (!Part->IsVisible()) return;
            Scale=FVector::OneVector;
            if (I>=6 && I<=19)
            {
                constexpr double Length[]={46,45,0,0,33,32,0};
                const double Bind=Length[(I-6)%7];
                if (Bind>0) Scale.Z=FMath::Max(.63,Size.Z/Bind);
            }
        }
        Part->SetRelativeTransform(FTransform(Rotation,Loc,Scale));
    };
    auto Bone = [&](int I,FVector A,FVector B,float Width)
    {
        Set(I,(A+B)*.5,FVector(Width,Width,(B-A).Size()+3),bScavengerKit ?
            FRotationMatrix::MakeFromZX(A-B,FVector::ForwardVector).Rotator() :
            FRotationMatrix::MakeFromZ(B-A).Rotator());
    };
    Set(0,Torso({0,0,29}),{36,52,62},Top);
    Set(1,Torso({0,0,7}),{37,44,12},Top);
    Set(2,Torso({0,0,68}),{30,30,38},Top+FRotator(Breath*2,-Twist*27-(Bow?54*Aim:12*Aim),Breath*3));
    Set(3,Torso({12,0,69}),{6,23,6},Top);
    Set(4,Torso({0,0,53}),{40,47,10},Top);
    if (Plates.Num() && Plates[0]->IsVisible())
    {
        Set(36,Torso({3,0,29}),{42,60,54},Top);
        Set(37,Torso({0,0,12}),{44,52,7},Top);
        for (int I=0;I<2;++I)
        {
            const double S=I==0 ? -1.:1.;
            Set(38+I,Torso({1,30*S,44}),{31,26,32},Top);
            Set(40+I,Torso({23,S*6,33}),{2,3,18},Top+FRotator(0,0,-S*32));
        }
    }
    const FRotator Drape = Top+FRotator(-13-8*Pace,0,0);
    const FVector Cape = Torso({-22,0,14});
    Set(5,Cape,{6,43,78},Drape);
    auto OnCape = [&](double X,double Y,double Z){return Cape+Drape.RotateVector({X,Y,Z});};
    for (int I=0;I<2;++I)
    {
        const double S = I==0 ? -1 : 1;
        Set(26+I,OnCape(-3.3,18*S,0),{1.1,1.3,78},Drape);
        Set(28+I,OnCape(-3.3,6*S,16),{1.1,1.7,17},Drape+FRotator(0,0,-S*45));
        Set(30+I,OnCape(-3.3,6*S,4),{1.1,1.7,17},Drape+FRotator(0,0,S*45));
        Set(34+I,OnCape(0,13*S,-12),{4,24,57},Drape+FRotator(0,0,-S*10));
    }
    Set(32,OnCape(-3.3,0,1),{1.1,1.8,31},Drape);
    Set(33,OnCape(-3.3,0,-33),{1.1,43,2.4},Drape);
    Set(25,Torso({0,0,84}),{21,4,8},Top);
    FVector Nock=FVector::ZeroVector;
    for (int I=0; I<2; ++I)
    {
        const int J=6+7*I;
        const float Side = I==0 ? -1.f : 1.f;
        const float Wave = Side*FMath::Sin(Stride)*Pace;
        const float Lift = FMath::Max(0.f,Side*FMath::Cos(Stride))*Pace;
        const FVector Hip(Blow.X*4,Side*11+Blow.Y*6,Core.Z);
        const bool Catch=HitVector.Y*Side>=0;
        const FVector Foot = FVector(bScavengerKit ? -Side*(1-FMath::Min(Pace,1.f))*11 : 0,Side*14,-81+Lift*16) + Motion*(Wave*29)
            +(Catch ? FVector(-15,HitVector.Y*16,7)*Brace:FVector::ZeroVector)
            +FVector(-Side*23*Plant,Side*3*Plant,I==0?10*FMath::Sin(PI*Plant):0);
        const FVector Knee = (Foot+Hip)*.5 + FVector(7+Lift*14+Roll*18,0,2);
        Bone(J,Hip,Knee,19);
        Bone(J+1,Knee,Foot,16);
        Set(J+2,Foot+FVector(6,0,-1),{29,17,15},FRotator(0,Side*12,0));
        const FVector Shoulder = Torso({0,Side*22,43});
        FVector Hand = Torso({19-Wave*9,Side*34,8});
        if (bScavengerKit) Hand+=FVector(5+3*Breath,-Side*6,(I==0?13:7)+Breath*2);
        Hand+=FVector(-16*Brace,Side*Brace*12,(5+HitVector.Z*17)*Chin);
        if (Bow)
        {
            if (I==0)
            {
                Hand=FMath::Lerp(Hand,Core+FVector(79,6,56),Aim);
                Set(20,Hand,{1,1,1},FRotator(0,0,18-24*Aim+Blow.Y*29));
            }
            else
            {
                const FVector Rest=Core+FVector(62,6,56);
                Hand=FMath::Lerp(Hand,Rest,Aim);
                Hand=FMath::Lerp(Hand,Core+FVector(5,10,57),Draw);
                Hand+=FVector(-26,22,-7)*Cast*(1-Draw);
                Nock=Hand;
            }
        }
        else if (Mage)
        {
            if (I==1)
            {
                Hand+=FVector(-19*Aim+37*Cast,10*Aim-19*Cast,25*Aim-6*Cast);
                Set(20,Hand,{1,1,1},FRotator(-9+17*Aim-72*Cast+Blow.X*22,0,-8+Blow.Y*20));
            }
            else Hand+=FVector(20*Aim,-12*Aim,31*Aim-14*Cast);
        }
        else if (I==1)
        {
            Hand += FVector(Wind*31, Twist*23, Wind*(Act==Move::Heavy ? 70-58*Swing : 29));
            Hand += FVector(Magic*42,-Magic*18,Magic*32);
            const float Pitch = Act == Move::Heavy ? 28+Wind*(88-145*Swing) : 27+Twist*24;
            const FRotator Blade(Pitch-29*Brace,14+Twist*77+Blow.Y*25,0);
            Set(20,Hand+Blade.Vector()*43,bFoe ? FVector(86,12,12) : FVector(86,4,8),Blade);
            Set(21,Hand+Blade.Vector()*(bFoe ? 73 : 9),bFoe ? FVector(22,18,18) : FVector(5,6,25),Blade);
        }
        else
        {
            const float Guard = Duel.Guard ? 1 : Push;
            Hand += FVector(Guard*22+Push*32,Guard*18,Guard*23);
            if (!bFoe)
            {
                const FRotator Shield = FRotationMatrix::MakeFromZ(FVector(.45+Guard,-1+Guard,0)).Rotator();
                const FVector Out = Shield.RotateVector(FVector::UpVector);
                Set(22,Hand+Out*9,{51,51,6},Shield);
                Set(23,Hand+Out*13,{45,45,5},Shield);
                Set(24,Hand+Out*16,{16,16,16});
            }
            else for (int K=22;K<=24;++K) Rig[K]->SetVisibility(false);
        }
        const FVector Elbow = (Hand+Shoulder)*.5+FVector(-12,Side*6,-7)
            +(Bow && I==1 ? FVector(-15,8,13)*Aim:FVector::ZeroVector);
        Set(J+3,Shoulder,{25,24,24},Top);
        Bone(J+4,Shoulder,Elbow,16);
        Bone(J+5,Elbow,Hand,14);
        Set(J+6,Hand,{13,13,16});
    }
    if (Bow) AimBow(Rig[20]->GetComponentLocation(),GetActorTransform().TransformPosition(Nock),Draw);
    if (Mage) AimFire(Rig[20]->GetComponentTransform().TransformPosition(FVector(0,0,69)),Aim);
}
