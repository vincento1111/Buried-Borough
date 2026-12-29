#include "TollStreet.h"
#include "BoroughPlay.h"
#include "BoroughArt.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "ProceduralMeshComponent.h"
#include "Engine/World.h"

namespace
{
struct FSweepMesh
{
    TArray<FVector> P,N;
    TArray<FVector2D> UV;
    TArray<FLinearColor> Color;
    TArray<int32> Faces;
    void Point(FVector Pos,FLinearColor Hue,double U=0,double V=0,FVector Normal=FVector::UpVector)
    {
        P.Add(Pos);N.Add(Normal);UV.Emplace(U,V);Color.Add(Hue);
    }
    void Quad(int A,int B,int C,int D)
    {
        Faces.Append({A,C,B,A,D,C});
    }
    void Grid(int Row)
    {
        const int J=P.Num()-1;
        Quad(J-Row-1,J-Row,J,J-1);
    }
    void Draw(UProceduralMeshComponent* Mesh,bool Update=false)
    {
        if(Update && Mesh->GetNumSections()>0)
            Mesh->UpdateMeshSection_LinearColor(0,P,N,UV,Color,{},false);
        else Mesh->CreateMeshSection_LinearColor(0,P,Faces,N,UV,Color,{},false,false);
    }
};
}

ATollStreet::ATollStreet()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Undercroft")));
    GetRootComponent()->SetMobility(EComponentMobility::Static);
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.TickGroup=TG_PostUpdateWork;
}

void ATollStreet::Follow(ABoroughPawn* Human,ABoroughPawn* Beast)
{
    Man=Human;
    Dog=Beast;
    // Sample the finished poses in PostUpdateWork. The collision floor is also
    // a movement base, so it must never depend on the pawns standing on it.
}

bool ATollStreet::Ready() const
{
    return GreatBell && Man && Dog && Dog->Hound && Man->Clips.Num()>30 &&
        Cloth->GetMaterial(0) && Flood->GetMaterial(0) && Dust->GetMaterial(0);
}

void ATollStreet::BeginPlay()
{
    Super::BeginPlay();
    using namespace BoroughArt;
    auto Surface=[this](const FString& Name,bool Shadow=false){
        auto* M=NewObject<UProceduralMeshComponent>(this);
        M->SetupAttachment(GetRootComponent());
        M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        M->SetCastShadow(Shadow);
        auto* Mat=LoadObject<UMaterialInterface>(nullptr,*(TEXT("/Game/Kestrel/Toll/")+Name+TEXT(".")+Name));
        M->SetMaterial(0,Mat);
        M->RegisterComponent();
        return M;
    };
    Cloth=Surface(TEXT("M_Ribbon"),true);
    Dust=Surface(TEXT("M_Shaft"));
    Shafts=Surface(TEXT("M_Shaft"));
    Flood=Surface(TEXT("M_Flood"));
    TMap<FString,UInstancedStaticMeshComponent*> Batch;
    auto Add=[&](FString Id,FVector P,FRotator R=FRotator::ZeroRotator,FVector Scale=FVector::OneVector,bool Shadows=true)
    {
        const FString Key=Shadows?Id:Id+TEXT("_flat");
        auto*& Group=Batch.FindOrAdd(Key);
        if (!Group)
        {
            const FString MeshID=TEXT("SM_")+Id;
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/BellMarket/")+MeshID+TEXT(".")+MeshID));
            check(Mesh);
            Group=NewObject<UInstancedStaticMeshComponent>(this);
            Group->SetupAttachment(GetRootComponent());
            Group->SetStaticMesh(Mesh);
            if (Id.StartsWith(TEXT("Setts")))
                Group->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Kestrel/Toll/M_WetSetts.M_WetSetts")));
            Group->SetCanEverAffectNavigation(false);
            Group->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Group->SetCastShadow(Shadows);
            Group->RegisterComponent();
        }
        Group->AddInstance(FTransform(R,P,Scale));
    };
    auto Solid=[&](FVector Pos,FVector Size,FRotator R=FRotator::ZeroRotator)
    {
        auto* Block=NewObject<UBoxComponent>(this);
        Block->SetMobility(EComponentMobility::Static);
        Block->SetupAttachment(GetRootComponent());
        Block->SetRelativeLocationAndRotation(Pos,R);
        Block->InitBoxExtent(Size*.5);
        Block->SetCanEverAffectNavigation(false);
        Block->SetCollisionProfileName(TEXT("BlockAll"));
        Block->SetHiddenInGame(true);
        Block->RegisterComponent();
    };
    auto Lamp=[&](FVector Pos,float Power=6600.f)
    {
        Add(TEXT("Lamp"),Pos,FRotator::ZeroRotator,FVector(1.48));
        auto* Light=NewObject<UPointLightComponent>(this);
        Light->SetupAttachment(GetRootComponent());
        Light->SetRelativeLocation(Pos);
        Light->SetIntensity(Power*.69f);
        Light->SetAttenuationRadius(461);
        Light->SetLightColor(Paint(0xffa442));
        Light->SetCastShadows(false);
        Light->RegisterComponent();
    };
    auto Sun=[&](FRotator Rot,uint32 Hue,float Watts,bool Shadow)
    {
        auto* Light=NewObject<UDirectionalLightComponent>(this);
        Light->SetupAttachment(GetRootComponent());
        Light->SetRelativeRotation(Rot);
        Light->SetLightColor(Paint(Hue));
        Light->SetIntensity(Watts);
        Light->SetCastShadows(Shadow);
        Light->ForwardShadingPriority=Shadow?1:0;
        Light->RegisterComponent();
    };
    Sun({-48,-123,0},0xffd29c,7.85,true);
    Sun({-29,23,0},0x9dcafb,1.28,false);
    auto* Fog=NewObject<UExponentialHeightFogComponent>(this);
    Fog->SetupAttachment(GetRootComponent());
    Fog->SetFogDensity(.306f);
    Fog->SetFogHeightFalloff(.06f);
    Fog->SetFogInscatteringColor(FLinearColor(.128,.232,.297));
    Fog->SetStartDistance(373);
    Fog->RegisterComponent();
    FRandomStream Dice(905);
    Solid({600,0,-56},{4800,3340,112});
    // A continuous water table intersects individually tilted stones. Slight
    // subsidence in the centre and higher shoulders break up the shore line.
    for(int X=-3;X<7;++X)
    for(int Y=-4;Y<4;++Y)
    {
        const double Height=.42*FMath::Abs(Y+.5)-.17+Dice.FRandRange(-.16,.19);
        Add(FString::Printf(TEXT("Setts%d"),Dice.RandRange(0,2)),
            {480.*X+237,432.*Y+211,Height},{Dice.FRandRange(-.12,.12),0,Dice.FRandRange(-.09,.09)},FVector::OneVector,false);
    }
    FSweepMesh Water;
    Water.Point({-1460,-1660,1.43},FLinearColor::White);
    Water.Point({-1460,1660,1.43},FLinearColor::White,0,1);
    Water.Point({3300,1660,1.43},FLinearColor::White,1,1);
    Water.Point({3300,-1660,1.43},FLinearColor::White,1,0);
    Water.Quad(0,3,2,1);
    Water.Draw(Flood);
    // Stagger the building line. Each floor has its own overhang and timber framing.
    auto House=[&](FVector Base,double Yaw,int Stories,double Width,double Height,bool Canopy)
    {
        FRotator R(0,Yaw,0);
        auto At=[&](double A,double B,double C){return Base+R.RotateVector({A,B,C});};
        Solid(At(151,0,400),{357,Width+14,820},R);
        const double W=Width/480.;
        for(int I=0;I<Stories;++I)
        {
            const double In=-I*15.,Z=I*263*Height;
            Add(TEXT("Frame"),At(In,0,Z),R,{1.27,W,Height},false);
            if(!I)
            {
                Add(TEXT("Door"),At(-6,0,0),R,{1,W,1.});
                Lamp(At(-72,Width*.31,207),7600);
                Add(TEXT("Bracket"),At(-72,Width*.31,207),R,{1.28,1,1});
                for(int D:{-1,1}) Add(TEXT("Pier"),At(-5,D*(Width*.5-18.),0),R,{.49,.49,.63*Height});
            }
            else for(int S:{-1,1})
                Add(Dice.FRand()<.24?TEXT("Shopsun"):TEXT("Shopnight"),
                    At(In-7,S*Width*.247,Z+50*Height),R,{1,W,Height},false);
        }
        Add(TEXT("Shingle"),At(-15.*(Stories-1),0,263.*Height*Stories),R,{1.34,W,Dice.FRandRange(1.01,1.53)},false);
        if (Canopy)
        {
            const FRotator Turn(0,Yaw-90,0);
            const FVector Awning=At(-118,0,0);
            Add(TEXT("Stall"),Awning,Turn,{W*.95,.94,1});
            Add(Dice.FRand()<.72?TEXT("CanvasWine"):TEXT("CanvasBlue"),Awning,Turn,{W*.95,.94,1});
            Solid(Awning,{430*W,166,110},Turn);
            for (double X:{-195.,195.})Solid(At(-198,X*W,128),{15,15,256});
        }
    };
    for(int I=0;I<7;++I)
    {
        const double X=-1130+I*484.;
        House({X,-752.+I*35.,0},-86+Dice.FRandRange(-3,4),I%3==1?3:2,493,Dice.FRandRange(.82,.99),I==4||I==6);
        // A broad landing beside the east arcade leaves room for a sidestep
        // followed by a full retreat with the chase camera still behind you.
        if(I<5)House({X,1398.-I*15,0},91+Dice.FRandRange(-3,4),I%2?3:2,493,.91,I==1);
    }
    for(int I=-1;I<=1;++I) House({-1280.,492.*I,0},180,2,498,.95,I==0);
    // Recessed masonry and raised archivolts. The tunnel remains walkable through its mouth.
    auto Arch=[&](FVector Base,double Yaw,double R,double Spring,double Depth,double Band,double Span,double Top,bool Fill)
    {
        const FRotator Turn(0,Yaw,0);
        auto At=[&](double X,double Y,double Z){return Base+Turn.RotateVector({X,Y,Z});};
        auto Stone=[&](double X,double Y,double Z,double D,double W,double H){
            Add(TEXT("Brick"),At(X,Y,Z),Turn,{D*.01,W*.01,H*.01},false);
        };
        if(Fill)
        {
            // Lay masonry in short horizontal courses so the spandrels follow the inner curve.
            for(double Bottom=0;Bottom<Top;Bottom+=49)
            {
                const double Z=Bottom+24.5;
                const double Start=Bottom<Spring?R:FMath::Sqrt(FMath::Max(0.,R*R-FMath::Square(Bottom-Spring)));
                for(int Side:{-1,1})
                {
                    for(double Y=Start;Y<Span-1;)
                    {
                        const double W=FMath::Min(Span-Y,Dice.FRandRange(84,166)*1.);
                        Stone(Depth*.5+Dice.FRandRange(-3,3),Side*(Y+W*.5),Z,Depth,W,49);
                        Y+=W;
                    }
                }
            }
        }
        for(int S:{-1,1})
        {
            Add(TEXT("Pier"),At(0,S*(R+.42*Band),0),Turn,{Band*.013,Band*.011,Spring/403.},false);
            if (Fill) Solid(At(Depth*.5,S*(Span+R)*.5,Spring*.5),{Depth+37,Span-R,Spring+300},Turn);
        }
        const int Count=R>460?43:25;
        for(int J=0;J<Count;++J)
        {
            const double A=(J+.5)*PI/Count, Si=FMath::Sin(A),Co=FMath::Cos(A);
            for(int K=0;K<3;++K)
            {
                const double Rise=K==0? .49*Band:K==1? .03*Band:1.04*Band;
                const double Dist=R+Rise;
                const double W=Dist*2*FMath::Tan(.5*PI/Count);
                Add(TEXT("Brick"),At(K==0?Depth*.34:-Band*.34,Dist*Co,Spring+Dist*Si),
                    {0,Yaw,-FMath::RadiansToDegrees(A)},
                    {(K?Band*.46:Depth+Band*.69)*.01,(K?Band*.19:Band*(J==Count/2?1.24:1.02))*.01,W*.0103},false);
            }
        }
    };
    Arch({1205,846,0},26,272,264,390,82,427,1400,true);
    Arch({1570,1024,0},26,272,264,261,64,398,1120,true);
    Arch({1870,1168,0},26,271,264,180,59,510,795,true);
    Add(TEXT("Brick"),{1970,1220,310},{0,26,0},{.91,7,6.35},false);
    Solid({1900,1186,320},{140,703,640},{0,26,0});
    for(int I=0;I<3;++I)
    {
        for(int S:{-1,1})
        {
            const FVector Hook=FVector(1205,846,0)+FRotator(0,26,0).RotateVector({I==0?-133.:I*311.,S*(I==0?303.:204.),183.});
            Lamp(Hook,I?2800:5250);
            Add(TEXT("Bracket"),Hook,{0,I==0?26.:26.+S*90.,0},{1.19,1,1});
        }
    }
    // A monumental bell and a succession of galleries recede into the cold skylight.
    Arch({2310,350,0},0,408,835,209,84,757,1570,false);
    for(int S:{-1,1})
    {
        for(int J=0;J<4;++J)
            Add(TEXT("Pier"),{2260.+J*208,350.+S*460,0},{0,0,0},{1.6,1.55,2.4},false);
        for (int Row=0;Row<21;++Row)
        {
            Add(TEXT("Brick"),{2502.,350.+S*578,Row*51.+25},{0,0,0},{4.25,2.44, .515},false);
            if (Row%4==0)
                Add(TEXT("Brick"),{2473.,350.+S*574,Row*51.+51},{0,0,0},{4.96,2.71, .14},false);
        }
        Add(TEXT("Pier"),{2260.,350.+S*628,0},{0,0,0},{1.18,1.12,2.57},false);
    }
    for(int I=-1;I<=1;++I)
        Arch({2230.,350.+I*298,0},0,119,236,255,42,149,483,true);
    Add(TEXT("Brick"),{2270,350,454},{0,0,0},{3.72,10.3,.51},false);
    Add(TEXT("Brick"),{2350,350,1058},{0,0,0},{1,9.25,.62},false);
    Add(TEXT("Brick"),{2310,350,1021},{0,0,0},{.4,.51,.73},false);
    for (int I=-4;I<=4;++I)
        Add(TEXT("Brick"),{2192.,350.+I*102,492.},{0,0,0},{.46,.98,.46},false);
    GreatBell=NewObject<UStaticMeshComponent>(this);
    GreatBell->SetupAttachment(GetRootComponent());
    GreatBell->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Game/BellMarket/SM_Bell.SM_Bell")));
    GreatBell->SetRelativeLocation(FVector(2310,350,652));
    GreatBell->SetRelativeScale3D(FVector(1.86));
    GreatBell->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    GreatBell->RegisterComponent();
    for (double X:{-860.,470.,1650.,2940.})
        Arch({X,0,0},0,1030,488,172,111,1350,2150,false);
    // Roof of the undercroft. An open strip above the eastern aisle lets in daylight.
    for (int K=0;K<36;++K)
    {
        const double A=(K+.5)*PI/36.;
        const FRotator R(0,0,-FMath::RadiansToDegrees(A));
        for (int Bay=0;Bay<8;++Bay)
        {
            if (K>4 && K<12 && (Bay==3 || Bay==4)) continue;
            Add(TEXT("Brick"),{-1170.+Bay*620,1156.*FMath::Cos(A),488.+1156.*FMath::Sin(A)},R,{6.21,.95,1.04},false);
        }
    }
    Arch({3082,350,0},0,419,733,427,95,705,1450,false);
    for(int S:{-1,1})
        Add(TEXT("Pier"),{3138.,350.+S*464,0},{0,0,0},{1.19,1.18,1.86},false);
    for (int I=-3;I<=3;++I)
    {
        for (int J=0;J<3;++J)
            Add(TEXT("Highstreet"),{3910.,350.+I*480.,J*376.},{0,0,0},{1.55,1,1.44},false);
        Add(TEXT("Shingle"),{3910.,350.+I*480.,1126.},{0,0,0},{1.5,1,1.27},false);
        for (int J=0;J<3;++J)
            Add(TEXT("Highstreet"),{-1610.,I*480.,J*475.},{0,180,0},{1.15,1,1.82},false);
    }
    House({1972.,-290.,0},-12,3,471,.86,true);
    for(int S:{-1,1})
        for(int K=0;K<9;++K)
        {
            Add(TEXT("Highstreet"),{1910.+K*246,350.+S*774,0},{0,S*90.,0},{1.4,.99,1.45},false);
            Add(TEXT("Pier"),{2860.+K*211,340.+S*293,0},{0,0,0},{.92,.88,2.82},false);
        }
    // Walkable limits are recessed behind the facades and the last arcade.
    Solid({-1430,0,576},{80,3400,1180});
    Solid({2574,0,576},{80,3400,1180});
    Solid({611,-679,510},{4070,109,1020});
    Solid({-351,1392,510},{2670,110,1020});
    Solid({1330,1380,510},{2480,87,1020});
    Solid({1870,607,500},{946,152,1000},{0,26,0});
    Solid({1968,-355,516},{242,668,1032});
    for(int I=0;I<32;++I)
    {
        const double X=Dice.FRandRange(-850,1707);
        const double Y=I%3==0?1172-X*.078:-516+X*.063;
        if(X>920 && Y>0) continue;
        FVector P(X,Y,0);
        const double A=Dice.FRandRange(-45,45);
        const bool Barrel=I%3==1;
        Add(Barrel?TEXT("Cooper"):TEXT("Crate"),P,{0,A,0});
        Solid(P+FVector(0,0,Barrel?52:26),{77,76,Barrel?105.:56.},{0,A,0});
    }
    for(int I=0;I<147;++I)
    {
        const double X=Dice.FRandRange(-1018,1878);
        const double Y=I%2 ? Dice.FRandRange(-545,-350):Dice.FRandRange(920,1248);
        const float Size=Dice.FRandRange(.035,.22);
        Add(TEXT("Brick"),{X,Y,.36},{Dice.FRandRange(0,45),Dice.FRandRange(0,360),Dice.FRandRange(0,22)},
            {Size,Size*.79,Size*.51});
    }
    // Feathered shafts hang between the vaulted openings and the puddles.
    FSweepMesh Beam;
    for(int I=0;I<17;++I)
    {
        const double Center=Dice.FRandRange(285,938);
        const double Bias=Dice.FRandRange(-168,205);
        const double Width=I<5 ? 216:Dice.FRandRange(7,61);
        for(int J=0;J<=18;++J)
        for(int K=0;K<=12;++K)
        {
            const double Z=J*59.,U=K/6.-1;
            const double Fade=FMath::Square(1.-U*U)*FMath::Min(1.,J*.39)*FMath::Min(1.,(18.-J)*.21);
            Beam.Point({Center+.41*Z,135+Bias+Z*.91+U*Width,Z},FLinearColor(.99,.84,.64,.053*Fade));
            if(J&&K) Beam.Grid(13);
        }
    }
    Beam.Draw(Shafts);

    // Break up the silhouette of the deep stonework where daylight seeps in.
    // Vines share a single section and only the centre crease turns each leaf.
    FSweepMesh Ivy;
    const FVector East=FRotator(0,26,0).Vector();
    const FVector Across=FVector::CrossProduct(FVector::UpVector,East);
    auto Wall=[&](double Side,double Height,double Out){
        return FVector(1205,846,0)+Across*Side+FVector::UpVector*Height-East*Out;
    };
    for (double Start:{-415.,-364.,-228.,-153.,26.,244.,341.})
    for (int I=0;I<16;++I)
    {
        const double Y=Start+Dice.FRandRange(-49,52);
        const double Phase=Dice.FRandRange(0,6.28);
        const double Top=649+38*FMath::Sin(Y*.023)+Dice.FRandRange(-11,46);
        const int Segments=Dice.RandRange(4,23)+int(FMath::Abs(Y)/38.);
        for(int J=0;J<Segments;++J)
        {
            const double T=double(J)/Segments;
            const double Out=57+10*FMath::Sin(Phase+T*2);
            const FVector P=Wall(Y+12*FMath::Sin(Phase+T*4.4),Top-8*J,Out);
            const FVector N=(-East+FVector::UpVector*Dice.FRandRange(.05,1.3)+Across*Dice.FRandRange(-.7,.7)).GetSafeNormal();
            const double R=Dice.FRandRange(8,19)*(1.-T*.56);
            const FVector Axis=(Across*((J%2)?1.:-1.)-FVector::UpVector*Dice.FRandRange(.06,1.6)).GetSafeNormal()*R;
            const FVector W=FVector::CrossProduct(N,Axis)*.47;
            const FLinearColor Hue=FLinearColor::LerpUsingHSV(FLinearColor(.028,.052,.044),FLinearColor(.52,.46,.075),
                Dice.FRandRange(.08,.98)*(1.-.52*T));
            const int M=Ivy.P.Num();
            Ivy.Point(P,Hue,0,0,N);
            Ivy.Point(P+Axis*.41+W,Hue,.8,.41,N);
            Ivy.Point(P+Axis*.47+N*2,Hue*1.38,0,.47,N);
            Ivy.Point(P+Axis,Hue,0,1,N);
            Ivy.Point(P+Axis*.29-W,Hue*.74,-.8,.29,N);
            Ivy.Faces.Append({M,M+1,M+2,M+2,M+1,M+3,M,M+2,M+4,M+4,M+2,M+3});
            if (J>0) Ivy.Quad(M-5,M-3,M+2,M);
        }
    }
    Ivy.Draw(Surface(TEXT("M_Ribbon")));
    House({-1280.,984,0},180,2,498,.98,false);
}
void ATollStreet::Scarf(float Dt)
{
    const FVector Origin=Man->GetMesh()->GetSocketLocation(TEXT("drape"))+Man->GetActorRightVector()*-5;
    const FVector Back=-Man->GetActorForwardVector();
    const FVector Speed=Man->GetVelocity();
    const double Run=FMath::Clamp(Speed.Size2D()/500.,0.,1.);
    const int Steps=FMath::Clamp(FMath::CeilToInt(Dt*120),1,9);
    const double Step=FMath::Min(double(Dt)/Steps,.012);
    const bool Init=SeenReset!=Man->ResetCount || FVector::DistSquared(Tail[0][0],Origin)>210*210;
    FSweepMesh Fabric;
    for(int K=0;K<2;++K)
    {
        const double Length=K?5.36:6.42;
        const double Life=Man->Duel.Life>0?1.:0.;
        auto* Points=Tail[K];auto* Old=Prior[K];
        const FVector Wind=FVector(-.23,-.88,.18)+Back*1.25-Speed.GetSafeNormal2D()*Run*2.;
        if(Init)
        {
            for(int I=0;I<22;++I) Old[I]=Points[I]=Origin+Wind.GetSafeNormal()*(I*Length);
        }
        // Inertial motion with fixed-length links. Bias only the root tangent
        // towards the back, leaving both split ends free to whip through a turn.
        for(int Iter=0;Iter<Steps;++Iter)
        {
            Points[0]=Origin;
            for(int I=1;I<22;++I)
            {
                const double T=I/21.;
                const double Wave=Age*6.4-I*.32+K*1.6;
                const FVector Lift(0,125*FMath::Sin(Wave),389*FMath::Sin(Wave)+189*FMath::Cos(1.7*Wave)-364-K*547+Run*256);
                const FVector Accel=Wind*(939*Life)+Lift+FVector(0,0,-1220*(1-Life));
                const FVector Hold=Points[I];
                Points[I]+=(Points[I]-Old[I])*FMath::Exp(-5.1*Step)+Accel*(Step*Step);
                Old[I]=Hold;
                if(I<5) Points[I]=FMath::Lerp(Points[I],Origin+(Back*1.8+Wind+FVector(0,0,.22-K*.52)).GetSafeNormal()*Length*I,.25*(1.-T));
            }
            for(int Pass=0;Pass<6;++Pass)
                for(int I=1;I<22;++I)
                {
                    FVector D=Points[I]-Points[I-1];
                    const FVector Correction=D-D.GetSafeNormal()*Length;
                    if(I>1) Points[I-1]+=Correction*.4;
                    Points[I]-=Correction*(I>1?.6:1.);
                    const FVector To=Points[I]-Man->GetActorLocation();
                    if(To.SizeSquared2D()<490. && To.Z<83 && To.Z>-52) Points[I]+=To.GetSafeNormal2D()*(22-To.Size2D());
                    Points[I].Z=FMath::Max(Points[I].Z,3.);
                }
        }
        for(int I=0;I<22;++I)
        {
            const FVector T=(Points[FMath::Min(I+1,21)]-Points[FMath::Max(I-1,0)]).GetSafeNormal();
            const double F=I/21.,Wave=Age*4.8-F*6.6+K;
            FVector N=FVector::CrossProduct(T,FVector::UpVector).GetSafeNormal();
            N=N.RotateAngleAxis(33*FMath::Sin(Wave)+K*25,T);
            const FVector Axis=FVector::CrossProduct(N,T).GetSafeNormal();
            for(int J=0;J<17;++J)
            {
                const double U=J/8.-1.;
                const double Wear=(.62+.38*FMath::Sin(17.7*I+K+U))*FMath::Pow(FMath::Abs(U),7.)*F;
                const double R=(K?5.7:9.1)*(1+.25*FMath::Sin(F*4.2))*(1-F*.34-.17*Wear);
                const double Fray=FMath::Pow(F,8.)*(.74*FMath::Sin(J*4.82)+.52*U-1.82*(1.-FMath::Abs(U)));
                const double Pleat=FMath::Sin(U*4.7+Wave*.6);
                FVector P=Points[I]+Axis*R*U+N*Pleat*1.56+T*Fray*7.;
                FLinearColor Dye=FLinearColor::LerpUsingHSV(FLinearColor(.24,.006,.008),FLinearColor(1,.052,.022),.5+.47*Pleat);
                Fabric.Point(P,Dye,U,F,(N+Axis*Pleat*.45).GetSafeNormal());
                if (I&&J) Fabric.Grid(17);
            }
        }
    }
    Fabric.Draw(Cloth,true);
}
void ATollStreet::Details(float Dt)
{
    FSweepMesh Mesh;
    FRandomStream D(272);
    auto Fleck=[&](FVector Pos,float R,float Size,FLinearColor Hue){
        const int J=Mesh.P.Num();
        Mesh.Point(Pos+FVector(R,0,-.55*Size),Hue);
        Mesh.Point(Pos+FVector(0,R,-.11*Size),Hue);
        Mesh.Point(Pos+FVector(-R,-R,-.24*Size),Hue);
        Mesh.Point(Pos+FVector(0,0,Size),Hue);
        Mesh.Faces.Append({J,J+1,J+3,J+1,J+2,J+3,J+2,J,J+3});
    };
    for(int I=0;I<480;++I)
    {
        const double Z=FMath::Fmod(D.FRandRange(0,950)+Age*D.FRandRange(4,31),950.);
        const double X=D.FRandRange(-191,1363)+Z*.41+20*FMath::Sin(I+Age);
        const double Y=D.FRandRange(-213,457)+Z*.89+37*FMath::Sin(I+Age*.76);
        const float Size=D.FRandRange(.25,.97);
        Fleck({X,Y,Z},Size,Size*1.83,FLinearColor(1,.79,.41,.42+.39*FMath::Sin(I+Age*2)));
    }
    const double Wobble=Age*1.6;
    GreatBell->SetRelativeRotation(FRotator(0,0,2.1*FMath::Sin(Wobble)));
    GreatBell->SetRelativeLocation(FVector(2310,350+13*FMath::Sin(Wobble),652));
    if(SeenReset!=Man->ResetCount) Waves.Reset();
    for(int I=0;I<2;++I)
    {
        auto* Unit=I==0?Man.Get():Dog.Get();
        const FVector Here=Unit->GetActorLocation();
        const double Gap=FVector::Dist2D(Feet[I],Here);
        if(SeenReset!=Man->ResetCount) Travelled[I]=0;
        else if(Gap<130) Travelled[I]+=Gap;
        const bool HitFloor=Feet[I].Z>94 && Here.Z<=94;
        Feet[I]=Here;
        if(Here.Z>94 || !Unit->ActiveTarget()) continue;
        if(Travelled[I]>(I?70:79) || HitFloor)
        {
            Travelled[I]=0;
            const bool Left=(I ? FMath::Sin(9.2*Age)>0:Man->Gait>.5f);
            FVector Foot=I?Dog->Hound->GetSocketLocation(Left?TEXT("forePL"):TEXT("forePR")):
                Man->GetMesh()->GetSocketLocation(Left?TEXT("foot_l"):TEXT("foot_r"));
            Foot.Z=2.14;
            Waves.Add({Foot,0.f,HitFloor?1.57f:1.f});
        }
    }
    Waves.RemoveAll([Dt](FWake& W){W.Age+=Dt;return W.Age>.83;});
    for(const auto& Wave:Waves)
    {
        for(int Band=0;Band<2;++Band)
        {
            const float Radius=(Wave.Age*74+5-Band*9)*Wave.Size;
            if(Radius<=1) continue;
            for(int J=0;J<=36;++J)
            for(int K=0;K<2;++K)
            {
                const double A=J*PI/18.;
                const float Fade=(1.-Wave.Age/.83)*(.52+.3*FMath::Sin(7*A)+.15*FMath::Cos(A*11));
                const FVector P=Wave.Pos+FVector(FMath::Cos(A),FMath::Sin(A),0)*(Radius+K*(1.9-Band*.7)+1.4*FMath::Sin(4*A));
                Mesh.Point(P,FLinearColor(.64,.81,1,Fade));
                if(J&&K) Mesh.Grid(2);
            }
        }
        for(int J=0;J<22;++J)
        {
            const double A=J*2.39;
            const FVector Move=FVector(FMath::Cos(A)*85,FMath::Sin(A)*85,94+J*6)*Wave.Size;
            const FVector P=Wave.Pos+Move*Wave.Age-FVector(0,0,488*Wave.Age*Wave.Age);
            if(P.Z>2.) Fleck(P,.79,3.8,FLinearColor(.88,.9,1,.76));
        }
    }
    Mesh.Draw(Dust);
}
void ATollStreet::Tick(float Dt)
{
    Super::Tick(Dt);
    if (!Man || !Dog) return;
    Age+=Dt;
    Scarf(Dt);
    Details(Dt);
    SeenReset=Man->ResetCount;
}
