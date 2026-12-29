#include "BoroughPlay.h"
#include "Camera/CameraComponent.h"
#include "ProceduralMeshComponent.h"

namespace
{
    constexpr int32 Segments=16, Strips=3;
    constexpr int32 VertexCount=(Segments+1)*2*Strips;
    constexpr float Lifetime=.077f;
}

void ABoroughPawn::MakeTrail()
{
    BladeTrail=NewObject<UProceduralMeshComponent>(this);
    BladeTrail->SetupAttachment(GetRootComponent());
    BladeTrail->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    BladeTrail->SetCanEverAffectNavigation(false);
    BladeTrail->SetCastShadow(false);
    BladeTrail->SetVisibility(false);
    BladeTrail->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Art/M_SteelTrail.M_SteelTrail")));
    BladeTrail->RegisterComponent();
    TArray<FVector> Vertices;
    TArray<FLinearColor> Colors;
    TArray<int32> Indices;
    Vertices.SetNumZeroed(VertexCount);
    Colors.SetNumZeroed(VertexCount);
    for (int32 Strip=0;Strip<Strips;++Strip)
        for (int32 I=0;I<Segments;++I)
        {
            const int32 V=2*(Strip*(Segments+1)+I);
            Indices.Append({V,V+1,V+2,V+2,V+1,V+3});
        }
    BladeTrail->CreateMeshSection_LinearColor(0,Vertices,Indices,{},{},Colors,{},false,false);
    TrailSamples.Reserve(24);
}

void ABoroughPawn::ClearTrail()
{
    TrailSamples.Reset();
    if (BladeTrail) BladeTrail->SetVisibility(false);
}

void ABoroughPawn::UpdateTrail(const FBladeSample& Blade)
{
    if (!BladeTrail) return;
    const float T=Duel.Phase(), Now=Blade.Age;
    const bool Thrust=Duel.Blade==BoroughDuel::Stroke::Thrust;
    if (bInTown || (Duel.Action!=BoroughDuel::Move::Slash && Duel.Action!=BoroughDuel::Move::Slam) || T>.72f)
    {
        if (TrailSamples.Num()) ClearTrail();
        return;
    }
    if (T>=.23f && T<=.61f && (TrailSamples.IsEmpty() || Now>TrailSamples.Last().Age))
    {
        // Fill low-frame-rate gaps on the same curved path used for contact.
        if (!TrailSamples.IsEmpty())
        {
            const FBladeSample Last=TrailSamples.Last();
            const int Pieces=FMath::Clamp(FMath::RoundToInt(120.f*(Now-Last.Age)),1,8);
            for (int I=1;I<Pieces;++I)
                TrailSamples.Add(Last.Between(Blade,float(I)/Pieces,Thrust));
        }
        TrailSamples.Add(Blade);
    }
    if (TrailSamples.Num()<2) return;
    const float Start=FMath::Max(Now-Lifetime,TrailSamples[0].Age);
    const float End=TrailSamples.Last().Age;
    if (Start>=End) { ClearTrail(); return; }
    while (TrailSamples.Num()>3 && TrailSamples[2].Age<Start)
        TrailSamples.RemoveAt(0,1,EAllowShrinking::No);

    // Sample a fixed time window in world space. A fast swing leaves a
    // longer arc than a slow one, independently of render frame rate.
    const FTransform Local=BladeTrail->GetComponentTransform().Inverse();
    const FVector Eye=Camera->GetComponentLocation();
    TArray<FVector> Vertices;
    TArray<FLinearColor> Colors;
    Vertices.Reserve(VertexCount);
    Colors.Reserve(VertexCount);
    for (int32 Strip=0;Strip<Strips;++Strip)
    {
        const float Position=Strip==1 ? .78f : .985f;
        const float Width=Strip==0 ? 1.16f : Strip==1 ? .56f : 4.1f;
        const float Opacity=Strip==0 ? .62f : Strip==1 ? .32f : .073f;
        const float Fade=FMath::Clamp(1-(Now-End)/Lifetime,0.f,1.f);
        auto Point=[&](int32 I)
        {
            const auto& P=TrailSamples[FMath::Clamp(I,0,TrailSamples.Num()-1)];
            return FMath::Lerp(P.Grip,P.Tip,Position);
        };
        int32 Index=0;
        FVector Previous=FVector::ZeroVector;
        for (int32 I=0;I<=Segments;++I)
        {
            const float U=float(I)/Segments;
            const float Age=FMath::Lerp(Start,End,U);
            while (Index+2<TrailSamples.Num() && TrailSamples[Index+1].Age<Age) ++Index;
            const float Duration=TrailSamples[Index+1].Age-TrailSamples[Index].Age;
            const float Part=(Age-TrailSamples[Index].Age)/Duration;
            const FVector A=Point(Index), B=Point(Index+1);
            const FVector In=(B-Point(Index-1))*.5, Out=(Point(Index+2)-A)*.5;
            FVector P=FMath::CubicInterp(A,In,B,Out,Part);
            const FVector Direction=FMath::CubicInterpDerivative(A,In,B,Out,Part);
            FVector Across=FVector::CrossProduct(Direction,Eye-P).GetSafeNormal();
            if (FVector::DotProduct(Across,Previous)<0) Across=-Across;
            Previous=Across;
            const float Shape=FMath::Sin(PI*U);
            const float Speed=FMath::SmoothStep(260.f,Thrust?1000.f:1750.f,float((B-A).Size()/Duration));
            const float Alpha=Speed*Fade*Opacity*Shape;
            if (Thrust && Strip==1) P+=Across*5;
            const FVector Edge=Across*Width*Shape*Speed;
            Vertices.Add(Local.TransformPosition(P-Edge));
            Vertices.Add(Local.TransformPosition(P+Edge));
            const FLinearColor Ice(.64f,.87f,1.f,Alpha);
            Colors.Add(Ice);
            Colors.Add(Ice);
        }
    }
    BladeTrail->UpdateMeshSection_LinearColor(0,Vertices,{},{},Colors,{},false);
    BladeTrail->SetVisibility(true);
}
