#include "BoroughPlay.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "ProceduralMeshComponent.h"

void ABoroughPawn::StepEffects(float Dt)
{
    if (!Lightning) return;
    if (SpellFX<=0 && Charge==INDEX_NONE && !Sparks.ContainsByPredicate(
        [](const FBoroughSpark& S){return S.Life>0 || S.Burst>0;}))
    {
        if (Lightning->GetNumSections()) Lightning->ClearAllMeshSections();
        return;
    }
    const FVector Eye=(bFoe?Quarry->Camera.Get():Camera.Get())->GetComponentLocation();
    const FTransform Local=Lightning->GetComponentTransform().Inverse();
    TArray<FVector> P;
    TArray<int32> Indices;
    TArray<FLinearColor> Colors;
    FRandomStream Noise(int32(GetWorld()->GetTimeSeconds()*43.f)*37+420);
    // Two ribbons per filament, a fine white core over a wider blue penumbra.
    auto Line=[&](FVector A,FVector B,double Radius,float Alpha,bool Gold=false)
    {
        const FVector Normal=FVector::CrossProduct(A-B,A-Eye).GetSafeNormal();
        for (int Pass=0;Pass<2;++Pass)
        {
            const int N=P.Num();
            const auto Width=Normal*Radius*(Pass?3.9:1.);
            const auto Color=bFoe ? (Pass ? FLinearColor(1,.06f,.008f):FLinearColor(1,.51f,.085f)) :
                Gold ? FLinearColor(1,.51f,.12f) : Pass ? FLinearColor(.07f,.53f,1) : FLinearColor(.65f,.92f,1);
            for (FVector V : {A-Width,A+Width,B-Width,B+Width})
            {
                P.Add(Local.TransformPosition(V));
                Colors.Add(FLinearColor(Color.R,Color.G,Color.B,Alpha*(Pass?.26f:1.f)));
            }
            Indices.Append({N,N+1,N+2,N+2,N+1,N+3});
        }
    };
    auto Arc=[&](FVector A,FVector B,float NoiseCm,float Width,float Bright,int N)
    {
        FVector Prev=A;
        for (int I=1;I<=N;++I)
        {
            const float X=float(I)/N;
            const FVector Here=FMath::Lerp(A,B,X)+Noise.VRand()*NoiseCm*FMath::Sin(PI*X);
            Line(Prev,Here,Width*(1.-X*.5),Bright);
            Prev=Here;
        }
    };
    for (int I=0;I<Sparks.Num();++I)
    {
        auto& S=Sparks[I];
        const FVector Center=S.Orb->GetComponentLocation();
        if (S.Burst>0)
        {
            const float Fade=S.Burst/.168f;
            for (int J=0;J<8;++J)
            {
                const FVector Dir=(Noise.VRand()+S.Normal*.55).GetSafeNormal();
                const FVector End=Center+Dir*(22+20*(1-Fade));
                Arc(Center,End,5,.88f,Fade,5);
                if (J%2) Arc(Center+Dir*14,End+Noise.VRand()*15,3,.54f,Fade,3);
            }
            S.Burst=FMath::Max(0.f,S.Burst-Dt);
            S.Glow->SetIntensity(6600*FMath::Square(S.Burst/.168f));
        }
        else if (S.Life>0)
        {
            const FVector Tail=Center-S.Velocity.GetSafeNormal()*FMath::Clamp(((bFoe?2.84f:1.7f)-S.Life)*float(S.Velocity.Size()),7.f,83.f);
            Arc(Center,Tail,7,bFoe?3.2f:1.08f+S.Power,1,9);
            Arc(Center,Tail+Noise.VRand()*15,9,.67f,.83f,7);
            Arc((Center+Tail)*.5,Tail+Noise.VRand()*19,3,.44f,.67f,4);
        }
        else if (I==Charge)
        {
            for (int J=0;J<4;++J) Arc(Center,Center+Noise.VRand()*18,3,.63f,.9f,4);
            if (Duel.Equipped==BoroughDuel::Weapon::Sword)
                Arc(Center,FMath::Lerp(Center,GetMesh()->GetSocketLocation(TEXT("blade")),.52),4,.57f,.9f,7);
        }
    }
    if (SpellFX>0)
    {
        const float Left=SpellFX/.29f;
        if (SpellFXType==BoroughDuel::Move::Pull)
        {
            const FVector Hand=SparkOrigin();
            const FVector Where=Tethered ? Tethered->GetActorLocation()+FVector(0,0,21) : SpellEnd;
            const float Span=FVector::Dist(Hand,Where);
            const int32 Count=FMath::Clamp(FMath::RoundToInt(Span/20),5,24);
            for (int I=0;I<3;++I) Arc(Hand,Where,FMath::Min(17.f,Span*.068f),1.58f,Left,Count);
        }
        else
        {
            const bool Slam=SpellFXType==BoroughDuel::Move::Slam;
            const float Range=RadiusFX*(1-Left*Left);
            FVector Start=SpellStart+FVector(Range,0,0);
            for (int J=1;J<=54;++J)
            {
                const float Angle=2*PI*J/54;
                const FVector Dir(FMath::Cos(Angle),FMath::Sin(Angle),0);
                const FVector Next=SpellStart+Dir*Range+Noise.VRand()*3;
                Line(Start,Next,1.48,Left,Slam);
                if (J%4==0) Line(Start,Next-Dir*19+FVector(0,0,22*Left),1,Left,Slam);
                Start=Next;
            }
        }
        SpellFX=FMath::Max(0.f,SpellFX-Dt);
    }
    if (P.Num()) Lightning->CreateMeshSection_LinearColor(0,P,Indices,{},{},Colors,{},false,false);
    else Lightning->ClearAllMeshSections();
}
