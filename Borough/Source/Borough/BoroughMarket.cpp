#include "BoroughPlay.h"
#include "BoroughArt.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/World.h"

ABoroughMarket::ABoroughMarket()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Market")));
}

void ABoroughMarket::BeginPlay()
{
    Super::BeginPlay();
    using namespace BoroughArt;
    FRandomStream Dice(173);
    FVector Origin=ABoroughMode::MarketCenter();
    // Components are shared across the street and the buried hall. Decorative
    // mesh detail is independent of the simple, predictable walking surfaces.
    TMap<FName,UInstancedStaticMeshComponent*> Pieces;
    auto Piece=[&](FName Name,FVector P,FRotator R=FRotator::ZeroRotator,FVector Scale=FVector::OneVector)
    {
        auto*& Batch=Pieces.FindOrAdd(Name);
        if (!Batch)
        {
            const FString ID=TEXT("SM_")+Name.ToString();
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/BellMarket/")+ID+TEXT(".")+ID));
            if (!ensure(Mesh)) return;
            Batch=NewObject<UInstancedStaticMeshComponent>(this);
            Batch->SetupAttachment(GetRootComponent());
            Batch->SetStaticMesh(Mesh);
            Batch->SetCanEverAffectNavigation(false);
            Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            if (Name.ToString().StartsWith(TEXT("Setts"))) Batch->SetCastShadow(false);
            Batch->RegisterComponent();
        }
        Batch->AddInstance(FTransform(R,Origin+P,Scale));
    };
    auto SolidBox=[&](FVector P,FVector Size,FRotator R=FRotator::ZeroRotator)
    {
        auto* Collider=NewObject<UBoxComponent>(this);
        Collider->SetupAttachment(GetRootComponent());
        Collider->SetRelativeLocationAndRotation(P+Origin,R);
        Collider->InitBoxExtent(Size*.5);
        Collider->SetCollisionProfileName(TEXT("BlockAll"));
        Collider->SetCanEverAffectNavigation(false);
        Collider->SetHiddenInGame(true);
        Collider->RegisterComponent();
    };
    auto PavementTiles=[&](bool Below)
    {
        for (int Y=-4;Y<4;++Y)
            for (int X=-4;X<4;++X)
            {
                const int Pick=(X*X+5*Y*Y+X*Y+29*X+11*Y+257+(Below?27:0))%19;
                const int Tile=Pick<12 ? Pick%3 : 3+(Pick%3);
                Piece(FName(*FString::Printf(TEXT("Setts%d"),Tile)),{480.*X+240,432.*Y+216,0});
            }
    };
    const uint32 Pavement[]={0x434956,0x535A67,0x414653,0x616673,0x505664};
    constexpr uint32 Basalt=0x30374A, Brick=0x4C5260, Chalk=0x828995, Copper=0x926443;
    constexpr uint32 Stone=0x5D6064, Trim=0x8B887D, Dark=0x302E30, Timber=0x573B2C, Iron=0x2C3339;
    const uint32 Slate[] = {0x585960,0x64666B,0x73706B,0x676567,0x57595B};
    TMap<uint64,UInstancedStaticMeshComponent*> Batches;
    auto Block = [&](FVector P,FVector Size,uint32 Hex,FRotator R=FRotator::ZeroRotator,int Type=0,bool Solid=true)
    {
        if (Type==0 && Size.Z<1100 && Size.X<2200 && Size.Y<2200 &&
            (Hex==Brick || Hex==Chalk || Hex==Stone || Hex==Trim || Hex==Basalt ||
             std::find(std::begin(Slate),std::end(Slate),Hex)!=std::end(Slate) ||
             std::find(std::begin(Pavement),std::end(Pavement),Hex)!=std::end(Pavement)))
        {
            Piece(TEXT("Brick"),P,R,Size*.01);
            if (!Solid) return;
            // Preserve the original collision profile, even along bevels.
            Type=4;
        }
        const uint64 Key = Hex | (uint64(Type)<<32) | (uint64(Solid)<<36);
        auto*& Batch = Batches.FindOrAdd(Key);
        if (!Batch)
        {
            Batch = NewObject<UInstancedStaticMeshComponent>(this);
            Batch->SetupAttachment(GetRootComponent());
            Batch->SetStaticMesh(Shape(Type==4 ? 0 : Type));
            Batch->SetCollisionEnabled(Solid ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
            Batch->SetCanEverAffectNavigation(false);
            Batch->RegisterComponent();
            if (Type==4) Batch->SetVisibility(false);
            else Tint(Batch,Hex);
        }
        Batch->AddInstance(FTransform(R,P+Origin,Size/100.));
    };
    auto Lamp = [&](FVector P, float Power=4900.f)
    {
        Piece(TEXT("Lamp"),P);
        auto* L=NewObject<UPointLightComponent>(this);
        L->SetupAttachment(GetRootComponent());
        L->SetRelativeLocation(P+Origin+FVector(0,0,1));
        L->SetIntensity(Power);
        L->SetLightColor(Paint(0xFFAD61));
        L->SetAttenuationRadius(650);
        L->SetCastShadows(false);
        L->RegisterComponent();
    };
    auto Sun = [&](FRotator R,uint32 Hex,float Power,bool Shadows)
    {
        auto* L=NewObject<UDirectionalLightComponent>(this);
        L->SetupAttachment(GetRootComponent());
        L->SetRelativeRotation(R);
        L->ForwardShadingPriority = Shadows ? 1 : 0;
        L->SetIntensity(Power);
        L->SetLightColor(Paint(Hex));
        L->SetCastShadows(Shadows);
        L->RegisterComponent();
    };
    Sun({-54,-138,0},0xACD6FF,4.4f,true);
    Sun({-28,32,0},0xC2D8EA,1.85f,false);
    auto* Fog = NewObject<UExponentialHeightFogComponent>(this);
    Fog->SetupAttachment(GetRootComponent());
    Fog->SetFogDensity(.079f);
    Fog->SetFogHeightFalloff(.12f);
    Fog->SetFogInscatteringColor(FLinearColor(.07f,.115f,.16f));
    Fog->SetStartDistance(370);
    Fog->RegisterComponent();

    // A solid underfloor keeps the many decorative cobbles out of the movement sweep.
    Block({0,0,-36},{4100,3500,72},Dark);
    PavementTiles(false);
    // Keep an alley of crooked gables behind the main shops. The front
    // module faces -X. Doors sit on the ground, windows on the upper floors.
    for (int Side=0;Side<4;++Side)
    {
        const FRotator Facing(0,Side*90.,0);
        const double Radius=Side%2?1700:1940;
        const double Width=Side%2?560:480;
        for (int I=-3; I<=3; ++I)
        {
            const double WidthScale=Width/480.;
            const FVector Size(1,WidthScale,1);
            const double Face=Radius-165+Dice.FRandRange(-12,10);
            const double Height=Dice.FRandRange(.94,1.08);
            const int Floors=Dice.RandRange(2,3);
            auto Place=[&](double X,double Y,double Z){return Facing.RotateVector({Face+X,I*Width+Y,Z});};
            SolidBox(Place(138,0,410),{348,Width+1,820},Facing);
            for (int J=0;J<Floors;++J)
            {
                const double Z=J*263*Height;
                const double In=-J*13;
                Piece(TEXT("Frame"),Place(In,0,Z),Facing,{1,WidthScale,Height});
                if (J==0)
                {
                    Piece(TEXT("Door"),Place(-4,0,2),Facing,Size);
                    for (int S:{-1,1})
                        Piece(TEXT("Pier"),Place(0,Width*.47*S,0),Facing,{.46,.46,.64*Height});
                    if ((I+Side)%2==0)
                    {
                        Lamp(Place(-57,134,176),7500);
                        Piece(TEXT("Bracket"),Place(-57,134,176),Facing);
                    }
                }
                else for (int S:{-1,1})
                {
                    const bool Warm=Dice.FRand()>.43;
                    Piece(Warm?TEXT("Shopsun"):TEXT("Shopnight"),Place(In-7,S*Width*.247,Z+50*Height),Facing,
                         {1.,WidthScale*.96,Height});
                }
            }
            Piece((I+Side)%3==0 ? TEXT("Terracotta"):TEXT("Shingle"),
                Place(-13*(Floors-1),0,263*Height*Floors),Facing,{1,WidthScale,Height});
            const double FarHeight=Dice.FRandRange(840,1320);
            Piece(TEXT("Brick"),Place(822,0,FarHeight*.5),Facing,{5.2,Width*.0102,FarHeight*.01});
            for (int K=1;K<=3;++K)
                Piece(TEXT("Highstreet"),Place(534,0,FarHeight-264*K),Facing,{1,WidthScale,1});
            Piece(I%2 ? TEXT("Terracotta"):TEXT("Shingle"),Place(531,0,FarHeight),Facing,{1.7,WidthScale,1.45});
        }
    }
    // Eastern chapel and open belfry.
    for (int I=0;I<6;++I) Block({1040+I*43.,0,I*8.},{88,620,16.+I*16.},Trim);
    Block({1500,0,50},{450,670,100},Stone);
    for (int S : {-1,1})
    {
        Block({1510,S*268.,480},{480,248,960},Stone);
        for (int J=0;J<10;++J)
            Block({1255,S*262.,J*91.+51},{58,253,86},Slate[J%5]);
        Block({1240,S*355.,520},{76,85,1040},Trim);
        Lamp({1170,S*229.,251},7600);
    }
    for (int I=0;I<13;++I)
    {
        const double A=PI*I/12.;
        Block({1495,186*FMath::Cos(A),320+186*FMath::Sin(A)},{535,91,47},Trim,
              {0,0,-A*180/PI});
    }
    Block({1515,0,720},{492,789,426},Stone);
    Piece(TEXT("Roundel"),{1249,0,730},{0,0,0},{1,1.32,1.05});
    for (int S:{-1,1})
        Piece(TEXT("Pier"),{1233,349.*S,0},{0,0,0},{.91,.91,2.27});
    for (int Z : {550,940,1380})
        Block({1510,0,double(Z)},{625,873,47},Trim);
    for (int I : {-1,1}) for (int J : {-1,1})
        Block({1510+I*205.,J*319.,1155},{108,117,423},Stone);
    Block({1500,0,1302},{55,708,75},Timber);
    Piece(TEXT("Bell"),{1500,0,1017},FRotator(0,90,0),{1.8,1.8,1.57});
    Lamp({1290,0,1100},18000);
    for (int I=-3;I<=3;++I)
    {
        const double H=Dice.RandRange(60,330);
        Block({1260,I*114.,1403+H*.5},{130,106,H},Stone,{0,0,I*2.});
    }
    // Merchants share the same stall and hamper sockets. The red and
    // blue awnings face the central aisle. Keep the path to the portal open.
    const FName Stock[]={TEXT("PippinHamp"),TEXT("PearHamp"),TEXT("LoafHamp"),TEXT("GourdHamp")};
    for (int S : {-1,1})
    {
        for (int I=0;I<2;++I)
        {
            const double X=I==0 ? -940 : 622;
            const double Y=S*(I==0 ? 655 : 835);
            const FRotator Heading(0,(S>0?0:180)+(I==0?2.5:-4.)*S,0);
            auto At=[&](FVector W){return FVector(X,Y,1.1)+Heading.RotateVector(W);};
            Piece(TEXT("Stall"),At(FVector::ZeroVector),Heading);
            Piece(S>0?TEXT("CanvasWine"):TEXT("CanvasBlue"),At(FVector::ZeroVector),Heading);
            SolidBox(At({0,0,47}),{448,144,94},Heading);
            for (int A:{-1,1}) for (int B:{-1,1})
                SolidBox(At({211.*A,99.*B,128}),{18,18,256},Heading);
            for (int K=0;K<5;++K)
            {
                const int Index=(K+I+(S<0?2:0))%4;
                const double Jitter=Dice.FRandRange(-7,7);
                const FVector Base=At({(K-2)*77.,K%2?-21.:9.,90});
                Piece(Stock[Index],Base,Heading+FRotator(0,Jitter,0));
            }
            for (int K=0;K<7;++K)
                Piece(K%3==0?TEXT("Pear"):TEXT("Pippin"),At({Dice.FRandRange(-176,173),-51+Dice.FRandRange(-4,6),91}),
                    Heading+FRotator(0,K*71.,K*1.3));
            Lamp(At({-182,-93,185}),5600);
            for (int K=0;K<3;++K)
            {
                const FVector Base=At({K<2?286.:369.,K==0?-86.:K==1?11.:-46.,.8});
                const float Size=K==0?1.f:K==1?.91f:.78f;
                Piece(TEXT("Cooper"),Base,{0,56.*K+13*I,0},FVector(Size));
                SolidBox(Base+FVector(0,0,54*Size),FVector(74,74,108)*Size);
                if (K==0) Piece(TEXT("Gourd"),Base+FVector(-4,2,110),Heading,FVector(1.37));
            }
            for (int K=0;K<3;++K)
            {
                const FVector Base=At({-273.,K==0?-42.:37.,K==2?58.:1.});
                const FRotator Turn(0,Heading.Yaw+K*6.,0);
                Piece(TEXT("Crate"),Base,Turn);
                SolidBox(Base+FVector(0,0,28),{80,70,56},Turn);
                if (K==0) Piece(Stock[I+1],Base+FVector(0,0,57),Turn,{.85,.85,.85});
            }
        }
    }
    for (int I=0;I<20;++I)
    {
        const FVector Base(Dice.FRandRange(-1420,1040),(I%2?-1:1)*Dice.FRandRange(1200,1370),1.);
        const FRotator Turn(0,I*43.,0);
        Piece(I%3?TEXT("Crate"):TEXT("Cooper"),Base,Turn);
        SolidBox(Base+FVector(0,0,I%3?27.:54.),{79,70,I%3?55.:108.},Turn);
    }
    auto Wash=[&](FVector P,FLinearColor Hue,float Power,float Radius)
    {
        auto* L=NewObject<UPointLightComponent>(this);
        L->SetupAttachment(GetRootComponent());
        L->SetRelativeLocation(Origin+P);
        L->SetIntensity(Power);
        L->SetLightColor(Hue);
        L->SetAttenuationRadius(Radius);
        L->SetCastShadows(false);
        L->RegisterComponent();
    };
    // A circular brass gate above an inlaid compass. Only the two buttresses
    // block motion, leaving a continuous floor for walking, rolling and jumps.
    constexpr uint32 Brass=0xBE8849,BlueStone=0x283544,Inlay=0x7ABFD4;
    const FVector Hub(0,0,165);
    auto* Door=NewObject<UStaticMeshComponent>(this);
    Door->SetupAttachment(GetRootComponent());
    Door->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane")));
    Door->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Art/M_BellGate.M_BellGate")));
    Door->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Door->SetCastShadow(false);
    Door->SetRelativeTransform(FTransform(FRotator(90,0,0),Origin+Hub,FVector(3.84,3.84,1)));
    Door->RegisterComponent();
    for (int I=0;I<64;++I)
    {
        const double A=I*2.*PI/64;
        const FVector Radial(0,FMath::Cos(A),FMath::Sin(A));
        const FRotator R(0,0,-I*360./64);
        auto Band=[&](double Radius,FVector Size,uint32 Color)
        {
            Block(Hub+Radial*Radius,Size,Color,R,0,false);
        };
        Band(205,{45,32,21},I%2 ? BlueStone : Iron);
        Band(190,{51,5,20},Inlay);
        Band(222,{50,5,22},Brass);
        if (I%4==0)
        {
            Band(211,{57,42,16},Brass);
            Band(211,{60,26,6},0xF5E1AC);
        }
        else Band(205,{48,I%2 ? 10. : 17.,3},Inlay);
        const FRotator Spin(0,I*360./64,0);
        for (double Radius : {248.,302.})
        {
            Block(Spin.Vector()*Radius+FVector(0,0,4),{6,Radius*.101,2},Brass,Spin,0,false);
        }
        if (I%2==0) Block(Spin.Vector()*274+FVector(0,0,4),{I%8 ? 18. : 49.,5,2},Inlay,Spin,0,false);
    }
    for (int S : {-1,1})
    {
        const double Y=S*214.;
        Piece(TEXT("Gatefoot"),{0,Y,0});
        SolidBox({0,Y,83},{112,99,166});
        Block({0,Y,194},{18,18,54},0x9FEDFF,FRotator::ZeroRotator,1,false);
        Wash({S*84.,0,115},FLinearColor(.025f,.61f,1.f),32500,580);
    }

    Batches.Reset();
    Origin=FVector::ZeroVector;
    // Floor one. An old street under the city, ringed with sunken houses.
    // Keep an open nave between the three fixed entrances and the bell.
    Block({0,0,-36},{4100,3500,72},Basalt);
    Block({0,0,1230},{4400,3900,260},0x181B25);
    PavementTiles(true);
    for (int Side=0; Side<4; ++Side)
    {
        const FRotator Facing(0,Side*90.,0);
        const double Wall=Side%2 ? 1570 : 1775;
        const double Bay=Side%2 ? 510 : 455;
        auto Point=[&](double In,double Along,double Z){return Facing.RotateVector({Wall-In,Along,Z});};
        auto Stonework=[&](double In,double Along,double Z,FVector Size,uint32 Color,double Roll=0.)
        {
            Block(Point(In,Along,Z),Size,Color,FRotator(0,Facing.Yaw,Roll));
        };
        Stonework(-96,0,544,{192,3900,1150},Basalt);
        for (int I=-3; I<=3; ++I)
        {
            const double Y=I*Bay;
            Stonework(3,Y,157,{10,259,314},0x131824);
            for (int J=-3;J<=3;++J) Stonework(12,Y+J*30.,149,{11,7,298},Iron);
            for (int S : {-1,1})
            {
                for (int J=0;J<5;++J)
                    Stonework(25,Y+S*129,31+J*63.,{58,49,60},Pavement[(J+2)%5]);
                Stonework(16,Y+S*192,251,{32,70,502},Brick);
                Stonework(33,Y+S*183,365,{48,52,16},Copper);
            }
            for (int J=0;J<=12;++J)
            {
                const double A=J*PI/12.;
                Stonework(26,Y+129*FMath::Cos(A),314+129*FMath::Sin(A),
                    {63,54,34},J==6 ? Chalk : Pavement[J%5],-J*15.);
            }
            Stonework(54,Y,22,{28,Bay,35},Brick);
            Stonework(42,Y,496,{114,Bay,43},Chalk);
            Stonework(15,Y,676,{44,Bay-9,300},Brick);
            for (int J=-1;J<=1;++J)
            {
                Stonework(39,Y+J*88.,661,{18,41,134},(I+J+Side)%5==0 ? 0x7ABFD4 : 0x151925);
                Stonework(55,Y+J*88.,588,{41,60,14},Chalk);
            }
            if ((I+Side)%2==0) Lamp(Point(119,Y+180,225),12300);
        }
    }
    // Heavy ribs set the scale overhead. Light comes through cracks and
    // pools under the hanging brass bell at the east end.
    for (int I=-2;I<=2;++I)
    {
        const double X=I*632.;
        Block({X,0,1040},{127,3320,155},Brick);
        for (int S : {-1,1})
        {
            Block({X,S*1430.,548},{141,179,1096},Basalt);
            for (double Z : {52.,406.,567.,786.})
                Block({X,S*1430.,Z},{184,214,65},Brick);
            Block({X,S*1110.,824},{115,813,147},Brick,{0,0,-S*29.});
            Block({X+119,S*417.,1092},{17,761,18},Inlay,{0,16.*S,0},0,false);
        }
    }
    for (int S : {-1,1})
    {
        const double Y=S*463.;
        Block({1325,Y,418},{238,214,836},Basalt);
        for (int I=0;I<9;++I)
            Block({1320,Y,45+I*89.},{256,232,85},Pavement[(I+1)%5]);
        Block({1320,Y,814},{340,304,112},Chalk);
        Lamp({1115,Y,263},24900);
        for (int I=0;I<19;++I)
            Block({Dice.FRandRange(991,1500),S*Dice.FRandRange(503,864),17},
                {Dice.FRandRange(35,128),91,Dice.FRandRange(28,110)},Pavement[I%5],
                {Dice.FRandRange(-24,22),I*57.,Dice.FRandRange(-21,20)},0,false);
    }
    Block({1320,0,840},{281,1200,131},Brick);
    Block({1320,0,712},{39,39,191},Iron);
    Piece(TEXT("Bell"),{1320,0,281},{0,90,0},{2.25,2.25,2.15});
    SolidBox({1320,0,473},{320,320,380});
    for (int S : {-1,1})
    {
        Piece(TEXT("Pier"),{1193,S*465.,0},{0,0,0},{1.17,1.35,2.0});
        for (int I=-2;I<=2;++I)
            Piece(TEXT("Pier"),{I*632.,S*1350.,0},{0,0,0},{1.16,1.1,1.48});
        Piece(TEXT("Cooper"),{1040,S*1068.,1},{0,23.*S,0});
        SolidBox({1040,S*1068.,56},{76,76,108});
        Piece(TEXT("Crate"),{970,S*1161.,1},{0,-14,0});
        SolidBox({970,S*1161.,29},{79,68,55},{0,-14,0});
    }
    UE_LOG(LogTemp,Display,TEXT("Borough market kit %d distinct meshes"),Pieces.Num());
    Wash({1195,0,238},FLinearColor(1,.41f,.12f),84500,874);
    for (int I : {-1,1})
        Wash({I*1065.,70,579},FLinearColor(.23f,.58f,1.f),119000,1630);
    // One shadow-casting light keeps the boots grounded during the lunge.
    auto* Shaft=NewObject<USpotLightComponent>(this);
    Shaft->SetupAttachment(GetRootComponent());
    Shaft->SetRelativeLocationAndRotation(FVector(-425,-280,946),FRotator(-76,38,0));
    Shaft->SetOuterConeAngle(68);
    Shaft->SetInnerConeAngle(49);
    Shaft->SetAttenuationRadius(2510);
    Shaft->SetIntensity(365000);
    Shaft->SetLightColor(FLinearColor(.47f,.71f,1.f));
    Shaft->SetCastShadows(true);
    Shaft->RegisterComponent();
}
