#include "BoroughPlay.h"
#include "BoroughSound.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"

// The enemy costumes are separate rigid meshes. Simulate their actual joints
// in world space, independently of the inactive combat capsule.
struct FBoroughRagdoll
{
    enum EJoint
    {
        HipL,KneeL,AnkleL,ShoulderL,ElbowL,HandL,
        HipR,KneeR,AnkleR,ShoulderR,ElbowR,HandR,
        Sternum,Skull,Grip,Tip,Spur,Count
    };
    static constexpr double Step=1./120.;
    struct FParticle
    {
        FVector X=FVector::ZeroVector, V=FVector::ZeroVector;
        double Radius=0, InverseMass=1;
    };
    struct FLink { int A,B; double Min,Max; };
    FParticle J[Count];
    TArray<FLink,TInlineAllocator<64>> Links;
    FTransform Start[42];
    FVector Bind[Count];
    FTransform RibFrame, PropFrame;
    double Remainder=0,Time=0,Floor=0;
    bool bLanded=false,bSleeping=false;
    int Still=0;

    void Point(int I,FVector X,double Radius,double InverseMass)
    {
        Bind[I]=X;
        J[I]={X,FVector::ZeroVector,Radius,InverseMass};
    }
    void Rod(int A,int B)
    {
        const double Length=FVector::Distance(Bind[A],Bind[B]);
        Links.Add({A,B,Length,Length});
    }
    void MinGap(int A,int B,double Gap)
    {
        Links.Add({A,B,FMath::Min(Gap,FVector::Distance(Bind[A],Bind[B])),1.e6});
    }
    FTransform Chest() const
    {
        const FVector Hips=(J[HipL].X+J[HipR].X)*.5;
        const FVector Across=J[ShoulderR].X-J[ShoulderL].X;
        const FVector Up=(J[ShoulderL].X+J[ShoulderR].X)*.5-Hips;
        return FTransform(FRotationMatrix::MakeFromZY(Up,Across).ToQuat(),Hips);
    }
    FTransform Weapon() const
    {
        return FTransform(FRotationMatrix::MakeFromXY(J[Tip].X-J[Grip].X,J[Spur].X-J[Grip].X).ToQuat(),J[Grip].X);
    }
    void Begin(BoroughDuel::Role Role,const FVector& Impulse,const FVector& Contact)
    {
        for (int S : {0,1})
        {
            const int I=6+7*S, A=S*6;
            // Each bone mesh is centred on its segment. Reconstruct the ends
            // from the live pose so even a drawn bow or bent knee transfers.
            const FTransform& Leg=Start[I];
            const FVector Half=Leg.GetUnitAxis(EAxis::Z)*((46*Leg.GetScale3D().Z-3)*.5);
            Point(A,Leg.GetLocation()+Half,11,.42);
            Point(A+1,Leg.GetLocation()-Half,9,1.);
            Point(A+2,Start[I+1].GetLocation()*2-J[A+1].X,9,1.22);
            Point(A+3,Start[I+3].GetLocation(),11,.48);
            Point(A+4,Start[I+4].GetLocation()*2-J[A+3].X,7,1.12);
            Point(A+5,Start[I+6].GetLocation(),7,1.55);
        }
        Point(Sternum,Start[0].TransformPosition(FVector(9,0,1)),12,.4);
        Point(Skull,Start[2].GetLocation(),16,.78);
        RibFrame=Chest();
        const int Core[]={HipL,HipR,ShoulderL,ShoulderR,Sternum};
        for (const int A:Core)
            for (const int B:Core)
                if (B>A) Rod(A,B);
        Rod(ShoulderL,Skull);
        Rod(ShoulderR,Skull);
        const double Neck=(Bind[Skull]-Bind[Sternum]).Size();
        Links.Add({Skull,Sternum,Neck-5.,Neck+4.});
        MinGap(Skull,HipL,60); MinGap(Skull,HipR,60);
        for (int A : {0,6})
        {
            Rod(A,A+1); Rod(A+1,A+2);
            Rod(A+3,A+4); Rod(A+4,A+5);
            MinGap(A,A+2,35); MinGap(A+3,A+5,23);
            MinGap(A+2,Sternum,38); MinGap(A+1,Sternum,36);
            MinGap(A+4,Sternum,23); MinGap(A+5,Sternum,22);
            MinGap(A+5,Skull,24); MinGap(A+5,A,16);
            MinGap(A+4,A,18); MinGap(A+5,A+1,15);
        }
        MinGap(KneeL,KneeR,18); MinGap(AnkleL,AnkleR,17);
        MinGap(KneeL,AnkleR,19); MinGap(KneeR,AnkleL,19);
        MinGap(HandL,HandR,13);
        const bool Bow=Role==BoroughDuel::Role::Archer;
        const bool Staff=Role==BoroughDuel::Role::Mage;
        const FTransform& Tool=Start[20];
        Point(Grip,Tool.TransformPosition(Bow?FVector(-12,0,-68):Staff?FVector(0,0,-84):FVector(-52,0,0)),5,1.3);
        Point(Tip,Tool.TransformPosition(Bow?FVector(-12,0,68):Staff?FVector(0,0,73):FVector(29,0,0)),Bow?5:13,.83);
        Point(Spur,Tool.TransformPosition(Bow?FVector(2,0,0):FVector(0,10,0)),4,1.);
        Rod(Grip,Tip); Rod(Grip,Spur); Rod(Tip,Spur);
        PropFrame=Weapon();
        const FVector Forward=RibFrame.GetUnitAxis(EAxis::X);
        const FVector Right=RibFrame.GetUnitAxis(EAxis::Y);
        for (int I=0;I<Count;++I)
        {
            const double Locality=FMath::Clamp(1.-(Bind[I]-Contact).Size()/107.,0.,1.);
            const double Height=FMath::Clamp((Bind[I].Z-Floor-12)/134.,0.,1.);
            J[I].V=Impulse*(.1+.63*Height+.61*Locality);
            if (I==KneeL || I==KneeR) J[I].V+=Forward*52;
            if (I==ElbowL || I==ElbowR) J[I].V-=Forward*65;
            if (I==HandL || I==HandR) J[I].V+=Right*(I==HandL?-90.:90.);
        }
        // Release the prop with hand velocity and a separate angular impulse.
        J[Grip].V=J[Bow?HandL:HandR].V+Forward*50;
        J[Tip].V=J[Grip].V+Forward*126+Right*(Bow?-89.:72.)-FVector(0,0,85);
        J[Spur].V=(J[Tip].V+J[Grip].V)*.5;
    }
    void Hinge(int Root,const FVector& Preferred)
    {
        // Prevent inverted knees and elbows without forcing a fixed animation.
        const FVector Axis=(J[Root+2].X-J[Root].X).GetSafeNormal();
        const FVector Pole=(Preferred-Axis*FVector::DotProduct(Axis,Preferred)).GetSafeNormal();
        const double Bend=FVector::DotProduct(J[Root+1].X-J[Root].X,Pole);
        if (Bend<1.)
        {
            const FVector Shift=Pole*((1.-Bend)*.32);
            J[Root+1].X+=Shift;
            J[Root+2].X-=Shift*.44;
            J[Root].X-=Shift*.16;
        }
    }
    void Simulate(UWorld& World,const FCollisionQueryParams& Query)
    {
        FVector Old[Count];
        for (int I=0;I<Count;++I)
        {
            auto& P=J[I];
            Old[I]=P.X;
            P.V.Z+=World.GetGravityZ()*Step;
            P.X+=P.V*Step;
        }
        for (int Pass=0;Pass<8;++Pass)
        {
            if (Pass<3)
            {
                const FVector Forward=Chest().GetUnitAxis(EAxis::X);
                Hinge(HipL,Forward); Hinge(HipR,Forward);
                Hinge(ShoulderL,-Forward); Hinge(ShoulderR,-Forward);
            }
            for (const FLink& Link:Links)
            {
                auto& A=J[Link.A]; auto& B=J[Link.B];
                const FVector D=B.X-A.X;
                const double L=D.Size();
                if (L<.001) continue;
                const FVector Correction=D*((L-FMath::Clamp(L,Link.Min,Link.Max))/(L*(A.InverseMass+B.InverseMass)));
                A.X+=Correction*A.InverseMass;
                B.X-=Correction*B.InverseMass;
            }
            for (auto& P:J) P.X.Z=FMath::Max(P.X.Z,Floor+P.Radius);
        }
        double Fastest=0;
        for (int I=0;I<Count;++I)
        {
            auto& P=J[I];
            FHitResult Hit;
            // The dungeon slab provides a cheap lower bound. Sweep separate
            // joints against pillars, walls, stairs and raised stonework.
            FVector Normal=FVector::ZeroVector;
            if (World.SweepSingleByChannel(Hit,Old[I],P.X,FQuat::Identity,ECC_Visibility,
                FCollisionShape::MakeSphere(P.Radius-.45),Query))
            {
                Normal=Hit.Normal;
                if (Hit.bStartPenetrating) P.X+=Normal*FMath::Min(double(Hit.PenetrationDepth)+.05,4.);
                else P.X=Hit.Location+Normal*.12;
            }
            if (P.X.Z<=Floor+P.Radius+.04)
            {
                P.X.Z=Floor+P.Radius;
                Normal=FVector::UpVector;
            }
            FVector Next=(P.X-Old[I])/Step;
            if (!Normal.IsNearlyZero())
            {
                const double Bounce=FMath::Max(0.,-FVector::DotProduct(P.V,Normal)-51.)*.126;
                Next=FVector::VectorPlaneProject(Next,Normal)*.74+Normal*Bounce;
            }
            P.V=Next.GetClampedToMaxSize(760.)*(Time<.74?.997:.973);
            Fastest=FMath::Max(Fastest,P.V.SizeSquared());
        }
        Still=Fastest<36. ? Still+1 : 0;
        Time+=Step;
        bSleeping=Still>=22 || Time>3.1;
    }
};

void ABoroughPawn::StepRagdoll(float Dt)
{
    using R=FBoroughRagdoll;
    if (!Ragdoll)
    {
        Ragdoll=MakeShared<R>();
        R& Body=*Ragdoll;
        for (int I=0;I<21;++I) Body.Start[I]=Rig[I]->GetComponentTransform();
        for (int I=0;I<Plates.Num();++I) Body.Start[36+I]=Plates[I]->GetComponentTransform();
        Body.Floor=GetActorLocation().Z-GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-1.9;
        // A delayed bleed kill has no fresh impact. Buckle under the current stance.
        if (DeathImpulse.IsNearlyZero())
        {
            DeathImpulse=GetActorForwardVector()*98.+GetVelocity()*.37;
            DeathPoint=Body.Start[1].GetLocation();
        }
        Body.Begin(Duty,DeathImpulse,DeathPoint);
        GetCharacterMovement()->StopMovementImmediately();
        GetCharacterMovement()->DisableMovement();
    }
    R& Body=*Ragdoll;
    if (Body.bSleeping || Dt<=0) return;
    FCollisionQueryParams Query;
    Query.AddIgnoredActor(this);
    if (Quarry)
    {
        Query.AddIgnoredActor(Quarry);
        for (const auto& Foe:Quarry->Foes) Query.AddIgnoredActor(Foe);
    }
    Body.Remainder+=FMath::Min(.1f,Dt);
    while (Body.Remainder+1.e-8>=R::Step && !Body.bSleeping)
    {
        Body.Simulate(*GetWorld(),Query);
        Body.Remainder-=R::Step;
    }
    if (!Body.bLanded && Body.Time>.14 &&
        FMath::Min(Body.J[R::ShoulderL].X.Z,Body.J[R::ShoulderR].X.Z)<Body.Floor+15.)
    {
        Body.bLanded=true;
        BoroughSound::At(GetWorld(),BoroughSound::Cue::Fall,.63f,Body.J[R::Sternum].X);
    }
    const FTransform ChestFrame=Body.Chest();
    const auto Set=[&](int I,FTransform T)
    {
        auto* Piece=I>=36 ? Plates[I-36].Get() : Rig[I].Get();
        if (I==5 || I==2)
        {
            FVector P=T.GetLocation();
            P.Z=FMath::Max(P.Z,Body.Floor+(I==2?16.:4.));
            T.SetLocation(P);
        }
        Piece->SetWorldTransform(T);
    };
    for (const int I : {0,1,4,5,9,16,36,38,39})
        Set(I,Body.Start[I].GetRelativeTransform(Body.RibFrame)*ChestFrame);
    const auto Swing=[&](int A,int B)
    {
        return FQuat::FindBetweenNormals((Body.Bind[B]-Body.Bind[A]).GetSafeNormal(),
            (Body.J[B].X-Body.J[A].X).GetSafeNormal());
    };
    const FVector Neck=(Body.J[R::ShoulderL].X+Body.J[R::ShoulderR].X)*.5;
    const FVector Axis=ChestFrame.GetUnitAxis(EAxis::Z);
    const FQuat Tilt=FQuat::FindBetweenNormals(Axis,(Body.J[R::Skull].X-Neck).GetSafeNormal());
    FTransform Head=Body.Start[2].GetRelativeTransform(Body.RibFrame)*ChestFrame;
    Head.SetRotation((Tilt*Head.GetRotation()).GetNormalized());
    Head.SetLocation(Body.J[R::Skull].X);
    Set(2,Head);
    for (int Side=0;Side<2;++Side)
    {
        const int Base=6+7*Side;
        for (int Offset : {0,1,4,5})
        {
            const int A=6*Side+(Offset>=4?Offset-1:Offset), B=A+1;
            const FQuat Delta=Swing(A,B);
            FTransform Limb=Body.Start[Base+Offset];
            Limb.SetRotation((Delta*Limb.GetRotation()).GetNormalized());
            Limb.SetLocation((Body.J[A].X+Body.J[B].X)*.5);
            Set(Base+Offset,Limb);
            if (Offset==1 || Offset==5)
            {
                FTransform End=Body.Start[Base+Offset+1];
                End.SetLocation(Body.J[B].X+Delta.RotateVector(End.GetLocation()-Body.Bind[B]));
                End.SetRotation((Delta*End.GetRotation()).GetNormalized());
                Set(Base+Offset+1,End);
            }
        }
    }
    Set(20,Body.Start[20].GetRelativeTransform(Body.PropFrame)*Body.Weapon());
    if (Duty==BoroughDuel::Role::Archer) AimBow(Rig[20]->GetComponentLocation(),FVector::ZeroVector,0);
    if (Duty==BoroughDuel::Role::Mage) AimFire(Rig[20]->GetComponentLocation(),0);
}
