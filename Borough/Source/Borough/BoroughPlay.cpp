#include "BoroughPlay.h"
#include "BoroughSound.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "Misc/CommandLine.h"
#include "UnrealClient.h"
#include "TimerManager.h"

using BoroughDuel::Move;
using BoroughDuel::Weapon;
using BoroughDuel::Kind;
using BoroughDuel::Role;

ABoroughMode::ABoroughMode()
{
    DefaultPawnClass = nullptr;
    HUDClass = ABoroughHUD::StaticClass();
    PlayerControllerClass = ABoroughController::StaticClass();
}

void ABoroughMode::BeginPlay()
{
    Super::BeginPlay();
    BoroughSound::Load(*this);
    if (FParse::Param(FCommandLine::Get(),TEXT("FirstToll")))
    {
        StartToll();
        return;
    }
    UWorld* World = GetWorld();
    World->SpawnActor<ABoroughMarket>();
    FActorSpawnParameters Options;
    Options.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    Hero = World->SpawnActor<ABoroughPawn>(FVector(-900,0,100),FRotator::ZeroRotator,Options);
    Hero->Prepare(Role::Player);
    for (auto Type : {Role::Scavenger,Role::Raider,Role::Archer,Role::Mage})
    {
        auto* Enemy=World->SpawnActor<ABoroughPawn>(FVector(400,0,100),FRotator::ZeroRotator,Options);
        Hero->Foes.Add(Enemy);
        Enemy->Prepare(Type,Hero);
    }
    Scavenger=Hero->Foes[0];
    if (APlayerController* PC = World->GetFirstPlayerController())
    {
        PC->Possess(Hero);
        const FBoroughSettings& Preferences=CastChecked<ABoroughController>(PC)->Settings;
        Hero->Customize(Preferences.Appearance,Preferences.Look);
        if (!FApp::IsUnattended())
        {
            PC->SetInputMode(FInputModeGameOnly());
            PC->bShowMouseCursor = false;
        }
    }
    EnterMarket();
#if !UE_BUILD_SHIPPING
    if (FParse::Param(FCommandLine::Get(),TEXT("GaitTest")))
    {
        TestGaits(FParse::Param(FCommandLine::Get(),TEXT("GaitPreview")));
        return;
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("TradesPreview")))
    {
        ReelFrame=0;
        auto* PC=World->GetFirstPlayerController();
        auto* View=World->SpawnActor<ACameraActor>();
        auto CameraAt=[=,this](FVector Eye,FVector Point,float Angle,bool Below=false)
        {
            ReelFrame=0;
            const FVector Offset=Below?FVector::ZeroVector:MarketCenter();
            View->GetCameraComponent()->SetFieldOfView(Angle);
            View->SetActorLocationAndRotation(Eye+Offset,(Point-Eye).Rotation());
            PC->SetViewTarget(View);
        };
        auto Shot=[&](int At,const TCHAR* Name,TFunction<void()> Setup)
        {
            FTimerHandle Prep,Snap;
            GetWorldTimerManager().SetTimer(Prep,FTimerDelegate::CreateWeakLambda(this,[Setup](){Setup();}),At/40.f,false);
            GetWorldTimerManager().SetTimer(Snap,FTimerDelegate::CreateWeakLambda(this,[Name]()
            {
                FScreenshotRequest::RequestScreenshot(FString(Name)+TEXT(".png"),true,false);
            }),(At+5)/40.f,false);
        };
        Shot(5,TEXT("Square"),[this](){ReelFrame=INDEX_NONE;});
        Shot(12,TEXT("Stall"),[=,this](){ Hero->SetActorHiddenInGame(true); CameraAt({-627,161,203},{-915,639,145},65); });
        Shot(19,TEXT("Fruit"),[=](){CameraAt({-912,463,163},{-1028,650,123},49);});
        Shot(26,TEXT("Barrel"),[=](){CameraAt({-462,343,171},{-666,609,78},44);});
        Shot(33,TEXT("Street"),[=](){CameraAt({-1083,39,103},{-662,126,0},67);});
        Shot(40,TEXT("Homes"),[=](){CameraAt({-131,-520,432},{486,-1520,453},71);});
        Shot(47,TEXT("Terraces"),[=](){CameraAt({-1200,-826,675},{550,1020,314},75);});
        Shot(54,TEXT("Floor"),[=](){CameraAt({-904,-166,102},{-747,-176,0},76);});
        Shot(61,TEXT("BellHall"),[=,this](){
            Hero->SetActorHiddenInGame(false);
            Arrival=0;
            RestartDuel(false);
            Hero->ResetAt(FVector(-245,0,0),0,false);
            CameraAt({-501,124,165},{530,0,127},70,true);
        });
        Shot(75,TEXT("Group"),[=,this](){ PC->SetViewTarget(Hero); ReelFrame=INDEX_NONE; });
        Shot(94,TEXT("Incoming"),[=,this](){ PC->SetViewTarget(Hero); ReelFrame=INDEX_NONE; });
        FTimerHandle Done;
        GetWorldTimerManager().SetTimer(Done,FTimerDelegate::CreateWeakLambda(this,[](){FPlatformMisc::RequestExit(false);}),2.57f,false);
        return;
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("BoroughReel")))
    {
        ReelFrame=0;
        if (FParse::Param(FCommandLine::Get(),TEXT("BelfryReel"))) CaptureBelfry();
        else
        {
            bSolo=true;
            if (FParse::Param(FCommandLine::Get(),TEXT("ImpactReel"))) CaptureImpact();
            else CaptureMotion();
        }
    }
    // Capture the same camera and HUD as a player sees, without operating the desktop.
    if (FParse::Param(FCommandLine::Get(),TEXT("WardrobePreview")))
    {
        auto* Player=CastChecked<ABoroughController>(World->GetFirstPlayerController());
        auto At=[this](float Time,TFunction<void()> Task)
        {
            FTimerHandle Handle;
            GetWorldTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(this,[Task](){Task();}),Time,false);
        };
        auto Press=[Player](FKey Key)
        {
            Player->InputKey(FInputKeyEventArgs(nullptr,FInputDeviceId::CreateFromInternalId(0),Key,
                IE_Pressed,1.f,false,FPlatformTime::Cycles64()));
        };
        auto Shot=[&At](float Time,const TCHAR* File)
        {
            At(Time,[File](){FScreenshotRequest::RequestScreenshot(File,true,false);});
        };
        At(.4f,[this,Press](){Hero->Customize({},5);Press(EKeys::V);});
        Shot(.91f,TEXT("Wardrobe.png"));
        At(1.f,[Press](){Press(EKeys::Right);Press(EKeys::Down);Press(EKeys::Right);
            Press(EKeys::Down);Press(EKeys::Right);Press(EKeys::Down);Press(EKeys::Right);});
        Shot(1.59f,TEXT("Portrait.png"));
        At(1.72f,[Press](){Press(EKeys::Seven); Press(EKeys::Up); Press(EKeys::Right);});
        Shot(2.28f,TEXT("Lean.png"));
        At(2.41f,[this,Player](){
            Hero->Customize({2,3,2,0,2,false},6);
            Player->Row=EWardrobe::Build;
            Hero->WardrobeAngle=196;
        });
        Shot(2.87f,TEXT("Powerful.png"));
        At(3.f,[this,Player](){
            Hero->Customize({3,2,2,2,3,false},2);
            Player->Row=EWardrobe::Outfit;
            Hero->WardrobeAngle=154;
        });
        Shot(3.43f,TEXT("HunterFit.png"));
        At(3.53f,[Press](){ Press(EKeys::Down); Press(EKeys::Right); });
        Shot(4.f,TEXT("Antlers.png"));
        At(4.09f,[Press](){ Press(EKeys::Enter); });
        Shot(4.52f,TEXT("Dressed.png"));
        At(4.79f,[](){ FPlatformMisc::RequestExit(false); });
        return;
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("BoroughPreview")))
    {
        CastChecked<ABoroughController>(World->GetFirstPlayerController())->Settings.bSpaceDodges = false;
        FTimerHandle MarketView;
        GetWorldTimerManager().SetTimer(MarketView,FTimerDelegate::CreateWeakLambda(this,[]()
        {
            FScreenshotRequest::RequestScreenshot(TEXT("Market.png"),true,false);
        }),.75f,false);
        Arrival = 0;
        for (int32 Index = 0; Index < 3; ++Index)
        {
            FTimerHandle Setup, Capture;
            GetWorldTimerManager().SetTimer(Setup,FTimerDelegate::CreateWeakLambda(this,[this,Index]()
            {
                Arrival = Index;
                RestartDuel(false);
            }),1.f+Index*3.f,false);
            GetWorldTimerManager().SetTimer(Capture,FTimerDelegate::CreateWeakLambda(this,[Index]()
            {
                FScreenshotRequest::RequestScreenshot(
                    FString::Printf(TEXT("Arrival%d.png"),Index),true,false);
            }),3.6f+Index*3.f,false);
        }
        auto At = [this](float Time, TFunction<void()> Task)
        {
            FTimerHandle Handle;
            GetWorldTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(this,
                [Task]() { Task(); }),Time,false);
        };
        auto Key = [this](FKey Button, bool Down)
        {
            GetWorld()->GetFirstPlayerController()->InputKey(FInputKeyEventArgs(
                nullptr,FInputDeviceId::CreateFromInternalId(0),Button,Down ? IE_Pressed : IE_Released,
                Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
        };
        if (FParse::Param(FCommandLine::Get(),TEXT("StudyPreview")))
        {
            At(.08f,[Key](){ Key(EKeys::Seven,true); Key(EKeys::C,true); });
            At(.22f,[Key](){ Key(EKeys::Seven,false); });
            At(.54f,[](){ FScreenshotRequest::RequestScreenshot(TEXT("BaseForm.png"),true,false); });
            At(.65f,[Key](){ Key(EKeys::C,false); });
        }
        At(10.f,[this,Key]()
        {
            Arrival = 0;
            RestartDuel(false);
            Hero->ArrivalTime = .01f;
            Key(EKeys::LeftControl,true);
            Key(EKeys::W,true);
        });
        At(10.36f,[](){ FScreenshotRequest::RequestScreenshot(TEXT("Walk.png"),true,false); });
        At(10.7f,[Key](){ Key(EKeys::LeftControl,false); Key(EKeys::LeftShift,true); });
        At(11.16f,[](){ FScreenshotRequest::RequestScreenshot(TEXT("Sprint.png"),true,false); });
        At(11.4f,[Key](){ Key(EKeys::W,false); Key(EKeys::D,true); Key(EKeys::LeftAlt,true); });
        At(11.62f,[](){ FScreenshotRequest::RequestScreenshot(TEXT("Dodge.png"),true,false); });
        At(11.82f,[Key](){ Key(EKeys::D,false); Key(EKeys::LeftAlt,false); Key(EKeys::LeftShift,false); });
        At(12.2f,[Key](){ Key(EKeys::SpaceBar,true); });
        At(12.54f,[Key](){ Key(EKeys::SpaceBar,false); FScreenshotRequest::RequestScreenshot(TEXT("Jump.png"),true,false); });
        At(13.3f,[this,Key]()
        {
            Arrival = 0;
            RestartDuel(false);
            Hero->Wear(0);
            Hero->ArrivalTime = .01f;
            Key(EKeys::C,true);
        });
        for (int32 I=0; I<ABoroughPawn::LookCount; ++I)
        {
            if (I>0)
            {
                At(13.3f+.55f*I,[Key](){ Key(EKeys::Tab,true); });
                At(13.46f+.55f*I,[Key](){ Key(EKeys::Tab,false); });
            }
            At(13.73f+.55f*I,[I](){ FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Look%d.png"),I),true,false); });
        }
        At(17.3f,[Key](){ Key(EKeys::C,false); Key(EKeys::LeftShift,true); Key(EKeys::W,true); });
        At(17.8f,[Key](){ Key(EKeys::SpaceBar,true); });
        At(18.f,[Key](){ FScreenshotRequest::RequestScreenshot(TEXT("Bound.png"),true,false); Key(EKeys::LeftMouseButton,true); });
        At(18.17f,[](){ FScreenshotRequest::RequestScreenshot(TEXT("AirSlash.png"),true,false); });
        At(18.48f,[Key](){
            Key(EKeys::LeftShift,false); Key(EKeys::W,false);
            Key(EKeys::SpaceBar,false); Key(EKeys::LeftMouseButton,false);
        });
        At(18.52f,[this,Key]()
        {
            bSolo=false;
            RestartDuel(false);
            Hero->ResetAt(FVector(-690,0,0),0,false);
            Scavenger->ResetAt(FVector(-381,0,0),180,false);
            Hero->Foes[1]->ResetAt(FVector(-269,265,0),180,false);
            Key(EKeys::MiddleMouseButton,true);
        });
        At(18.66f,[Key](){Key(EKeys::MiddleMouseButton,false);});
        At(18.93f,[](){ FScreenshotRequest::RequestScreenshot(TEXT("Focus.png"),true,false); });
        // A comparison frame from the same world, lighting and imported models as gameplay.
        At(19.f,[this]()
        {
            RestartDuel(false);
            Hero->ArrivalTime = .01f;
            Hero->SetFigureVisible(false);
            bLineup = true;
            const FVector Lens(-350,-120,79);
            auto* View = GetWorld()->SpawnActor<ACameraActor>(Lens,FRotator(0,180,0));
            View->GetCameraComponent()->SetFieldOfView(43);
            GetWorld()->GetFirstPlayerController()->SetViewTarget(View);
            for (int I=0;I<Hero->Outfits.Num();++I)
            {
                const double Offset = (.5-(I+.5)/ABoroughPawn::LookCount)*1720*FMath::Tan(FMath::DegreesToRadians(21.5))-18;
                const double Heading = 16-FMath::RadiansToDegrees(FMath::Atan2(Offset,900.));
                auto* Figure = NewObject<USkeletalMeshComponent>(View);
                Figure->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Figure->SetSkeletalMesh(Hero->Outfits[I]);
                Figure->SetWorldLocationAndRotation(FVector(-1250,Lens.Y+Offset,1),FRotator(0,Heading-90,0));
                Figure->RegisterComponent();
                Figure->PlayAnimation(Hero->Clips[0],true);
                Figure->SetPosition(.28f*I);
                Hero->CopyHeadpiece(Figure,I);
                if (I==ABoroughPawn::StudyLook)
                    for (const TCHAR* Prop : {TEXT("sword"),TEXT("axe"),TEXT("hammer"),TEXT("bow"),TEXT("shield")})
                        Figure->HideBoneByName(Prop,EPhysBodyOp::PBO_None);
            }
        });
        At(19.65f,[](){ FScreenshotRequest::RequestScreenshot(TEXT("Company.png"),true,false); });
        At(20.1f,[this,Key]()
        {
            auto* PC = CastChecked<ABoroughController>(GetWorld()->GetFirstPlayerController());
            if (auto* View = Cast<ACameraActor>(PC->GetViewTarget())) View->Destroy();
            PC->SetViewTarget(Hero);
            Hero->SetFigureVisible(true);
            bLineup = false;
            Key(EKeys::Escape,true);
            FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(PC,[PC](float)
            {
                FScreenshotRequest::RequestScreenshot(TEXT("Settings.png"),true,false);
                FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateWeakLambda(PC,[PC](float)
                {
                    if (PC->Menu.IsValid() && PC->IsPaused())
                    {
                        PC->ToggleMenu();
                        if (!PC->IsPaused()) UE_LOG(LogTemp,Display,TEXT("Borough pause PASS"));
                    }
                    FPlatformMisc::RequestExit(false);
                    return false;
                }),.35f);
                return false;
            }),.25f);
        });
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("BoroughSmoke")))
    {
        FTimerHandle Timer;
        GetWorldTimerManager().SetTimer(Timer,FTimerDelegate::CreateWeakLambda(this,[this]()
        {
            bool bOK = bInMarket && BoroughSound::Load(*this) && Scavenger->IsHidden() && !Scavenger->GetActorEnableCollision()
                && Hero->IsPlayerControlled() && Hero->Foes.Num()==4 && LivingFoes()==0
                && Hero->Clips.Num()==42 && Hero->Outfits.Num()==ABoroughPawn::LookCount && Hero->GetMesh()->GetAnimInstance()
                && Scavenger->bScavengerKit
                && Hero->GetMesh()->GetBoneIndex(TEXT("blade_end"))!=INDEX_NONE
                && Hero->GetCharacterMovement()->IsMovingOnGround();
            auto* Player=CastChecked<ABoroughController>(GetWorld()->GetFirstPlayerController());
            const auto Old=Hero->Appearance;
            const auto OriginalLook=Hero->Look;
            bOK &= Hero->WardrobeReady();
            bool bFaces=true;
            for (const auto& Outfit : Hero->Outfits)
            {
                for (const TCHAR* Slot : {TEXT("Skin"),TEXT("Features")})
                {
                    bFaces &= Outfit->GetMaterials().ContainsByPredicate([Slot](const FSkeletalMaterial& Material)
                    {
                        return Material.MaterialSlotName==FName(Slot) && Material.MaterialInterface!=nullptr;
                    });
                }
            }
            UE_LOG(LogTemp,Display,TEXT("Borough face surfaces %d"),bFaces);
            bOK &= bFaces;
            if (bOK)
            {
                Player->OpenWardrobe();
                bOK &= Hero->bWardrobe && Hero->HideEquipment() && Player->Menu.IsValid();
                Player->WardrobeKey(EKeys::Right);
                Player->WardrobeKey(EKeys::Down);
                Player->WardrobeKey(EKeys::Right);
                Player->WardrobeKey(EKeys::Seven);
                bOK &= Hero->Appearance.Face==(Old.Face+1)%4 && Hero->Appearance.Skin==(Old.Skin+1)%4
                    && Hero->Look==ABoroughPawn::StudyLook;
                Player->WardrobeKey(EKeys::Escape);
                bOK &= !Hero->bWardrobe && !Player->Menu.IsValid() && Hero->Appearance==Old && Hero->Look==OriginalLook;
                Player->OpenWardrobe();
                // Select all dyed hairstyles starting with a helmet on. The
                // three meshes must share the fitted, masked strand material.
                bool HairOK=Hero->HairColour->GetBlendMode()==BLEND_Masked;
                for (int I=0;I<3;++I)
                {
                    Hero->Customize({I,0,(I+3)%4,I,0,true},4);
                    Hero->Cycle(EWardrobe::Hair,1);
                    HairOK &= Hero->Headdress->IsVisible() && !Hero->ShowingCap()
                        && Hero->Headdress->GetSkeletalMeshAsset()==Hero->Headpieces[I]
                        && Hero->Headdress->GetMaterial(0)==Hero->HairColour.Get()
                        && Hero->Headdress->LeaderPoseComponent.Get()==Hero->GetMesh()
                        && Hero->WardrobeZoom>1.f;
                    Hero->Cycle(EWardrobe::Dye,1);
                    HairOK &= Hero->Appearance.Dye==I+1;
                }
                UE_LOG(LogTemp,Display,TEXT("Borough strand hair, dyes and cap swap %d"),HairOK);
                bOK &= HairOK;
                for (int I=0;I<ABoroughPawn::LookCount;++I)
                {
                    Hero->Customize({2,1,1,2,3,true},I);
                    bOK &= Hero->GetMesh()->GetMorphTarget(TEXT("Granite"))>.99f
                        && Hero->GetMesh()->GetMorphTarget(TEXT("Stout"))>.99f
                        && Hero->Headdress->GetSkeletalMeshAsset()==Hero->HeadpieceFor(I)
                        && Hero->GetMesh()->GetMaterial(Hero->GetMesh()->GetMaterialIndex(TEXT("Skin")))==Hero->Complexion.Get();
                }
                Hero->Cycle(EWardrobe::Hair,1);
                Hero->Cycle(EWardrobe::Build,1);
                bOK &= Hero->GetMesh()->GetMorphTarget(TEXT("Stout"))<.01f
                    && Hero->Appearance.Hair==2 && Hero->Headdress->IsVisible();
                Hero->Cycle(EWardrobe::Hair,1);
                bOK &= !Hero->Headdress->IsVisible();
                Player->WardrobeKey(EKeys::Enter);
                bOK &= Player->Settings.Appearance==Hero->Appearance && Player->Settings.Look==Hero->Look && !Hero->bWardrobe;
                Player->Settings.Appearance=Old;
                Player->Settings.Look=OriginalLook;
                Hero->Customize(Old,OriginalLook);
            }
            UE_LOG(LogTemp,Display,TEXT("Borough wardrobe fit, apply and cancel %d"),bOK);
            for (int I=0;I<8;++I)
            {
                const int32 Previous = Arrival;
                RestartDuel(true);
                FHitResult Floor;
                const FVector Start = Hero->GetActorLocation();
                FCollisionQueryParams Query;
                Query.AddIgnoredActor(Hero);
                bOK &= Previous!=Arrival && GetWorld()->LineTraceSingleByChannel(
                    Floor,Start,Start-FVector(0,0,110),ECC_Visibility,Query);
            }
            bOK &= LivingFoes()==4;
            bSolo=true;
            RunInputTest(bOK);
        }),2.f,false);
    }
#endif
}

#if !UE_BUILD_SHIPPING
// Compare the footwork from the sword side with the same chain in gameplay.
void ABoroughMode::CaptureMotion()
{
    auto* PC=GetWorld()->GetFirstPlayerController();
    auto Key = [PC](FKey Button, bool Down)
    {
        PC->InputKey(FInputKeyEventArgs(nullptr,FInputDeviceId::CreateFromInternalId(0),
            Button, Down ? IE_Pressed : IE_Released, Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
    };
    const int32 Frame=ReelFrame++-24;
    BoroughSound::RenderFrame(GetWorld(),Frame);
    if (Frame==-16) Hero->Wear(4);
    if (Frame==8) {Key(EKeys::W,true);Key(EKeys::LeftControl,true);}
    if (Frame==40) {Key(EKeys::LeftControl,false);Key(EKeys::LeftShift,true);}
    if (Frame==96) {Key(EKeys::W,false);Key(EKeys::LeftShift,false);}
    const int32 F=Frame-136;
    if (F==0)
    {
        if (bInMarket) { FPlatformMisc::RequestExitWithStatus(false,1); return; }
        Hero->ResetAt(FVector(-1200,-130,0),0,false);
        Scavenger->SetActorTickEnabled(false);
        auto* View=GetWorld()->SpawnActor<ACameraActor>();
        View->GetCameraComponent()->SetFieldOfView(50);
        PC->SetViewTarget(View);
    }
    if (F==14 || F==151) Key(EKeys::LeftMouseButton,true);
    if (F==89 || F==226) Key(EKeys::LeftMouseButton,false);
    if (F==124)
    {
        PC->SetViewTarget(Hero);
        Scavenger->ResetAt(FVector(-88,-130,0),180);
    }
    if (F==130) {Key(EKeys::W,true);Key(EKeys::LeftShift,true);}
    if (F==232) {Key(EKeys::W,false);Key(EKeys::LeftShift,false);}
    if (F==249) Key(EKeys::P,true);
    if (F==252) Key(EKeys::P,false);
    if (F>=0 && F<124)
    {
        const float Orbit=FMath::SmoothStep(0.f,123.f,float(F));
        const double Angle=FMath::DegreesToRadians(52.+61.*Orbit);
        const FVector Center=FVector(-1143.+258.*Orbit,-130,126);
        const FVector Eye=Center+FVector(FMath::Cos(Angle)*574,FMath::Sin(Angle)*574,30+48*Orbit);
        PC->GetViewTarget()->SetActorLocationAndRotation(Eye,(Center-Eye).Rotation());
    }
    if (Frame>=0 && F<304)
        FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Motion%04d.png"),Frame),true,false);
    if (F>=306) {BoroughSound::SavePreview(GetWorld()); FPlatformMisc::RequestExit(false); return;}
    GetWorldTimerManager().SetTimerForNextTick(this,&ABoroughMode::CaptureMotion);
}

void ABoroughMode::RunInputTest(bool bInitial)
{
    auto* Player = CastChecked<ABoroughController>(GetWorld()->GetFirstPlayerController());
    Player->Settings.bSpaceDodges = false;
    Player->Settings.FollowMs = 35;
    auto* Boom=Hero->FindComponentByClass<USpringArmComponent>();
    // Send synthetic input to the local game controller, never to Windows.
    auto Check = MakeShared<bool>(bInitial);
    auto At = [this](float Time, TFunction<void()> Task)
    {
        FTimerHandle Handle;
        GetWorldTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(this,
            [Task]() { Task(); }),Time,false);
    };
    auto Key = [this](FKey Button, bool Down)
    {
        GetWorld()->GetFirstPlayerController()->InputKey(FInputKeyEventArgs(
            nullptr,FInputDeviceId::CreateFromInternalId(0),Button,Down ? IE_Pressed : IE_Released,
            Down ? 1.f : 0.f,false,FPlatformTime::Cycles64()));
    };
    Arrival = 0;
    RestartDuel(false);
    const FVector Origin = Hero->GetActorLocation();
    UE_LOG(LogTemp,Display,TEXT("Borough initial %d, start %s"),bInitial,*Origin.ToString());
    for (float Time : {.18f,.31f,.45f,.81f,1.4f,2.47f,3.12f,3.8f,3.97f})
    {
        At(Time,[this,Check]()
        {
            UE_LOG(LogTemp,Display,TEXT("Borough test ok:%d position:%s speed:%.1f max:%.1f move:%d guard:%d arrival:%d preset:%d"),
                *Check,*Hero->GetActorLocation().ToString(),Hero->GetVelocity().Size2D(),
                Hero->GetCharacterMovement()->MaxWalkSpeed,int(Hero->Duel.Action),Hero->Duel.Guard,Arrival,Preset);
        });
    }
    At(.10f,[Key](){Key(EKeys::W,true);Key(EKeys::LeftShift,true);});
    At(.49f,[=,this]()
    {
        const float Travelled = FVector::Dist2D(Hero->GetActorLocation(),Origin);
        UE_LOG(LogTemp,Display,TEXT("Borough sprint %.0f cm, stamina %.1f"),Travelled,Hero->Duel.Energy);
        *Check &= Travelled>100 && Hero->Duel.Energy<100;
        const double Lag = -FVector::DotProduct(Boom->TargetOffset,Hero->GetActorForwardVector());
        UE_LOG(LogTemp,Display,TEXT("Borough camera at sprint %.1f cm"),Lag);
        *Check &= Lag>15 && Lag<=23.1 && !Boom->bEnableCameraRotationLag;
        Key(EKeys::W,false);
        Key(EKeys::LeftShift,false);
    });
    At(.66f,[Key](){Key(EKeys::LeftAlt,true);});
    At(.81f,[=,this](){ *Check &= Hero->Duel.Action==Move::Roll; Key(EKeys::LeftAlt,false); });
    At(1.23f,[Key](){Key(EKeys::RightMouseButton,true);});
    At(1.40f,[=,this](){ *Check &= Hero->Duel.Guard; Key(EKeys::RightMouseButton,false); });
    At(1.5f,[=,this]()
    {
        Hero->ResetAt(FVector(340,0,0),0);
        Scavenger->ResetAt(FVector(480,0,0),180);
        *Check &= Boom->TargetOffset.SizeSquared2D()==0;
    });
    At(1.65f,[Key](){Key(EKeys::LeftMouseButton,true);});
    At(1.77f,[Key](){Key(EKeys::LeftMouseButton,false);});
    At(2.22f,[Key](){Key(EKeys::Q,true);});
    At(2.47f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough melee health %.1f"),Scavenger->Duel.Life);
        *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-25 && Scavenger->Duel.BleedStacks==1 && Scavenger->Duel.Action==Move::Stunned;
        Key(EKeys::Q,false);
    });
    At(2.84f,[this]()
    {
        const FVector Delta = Scavenger->GetActorLocation()-Hero->GetActorLocation();
        const double Yaw = -FMath::RadiansToDegrees(FMath::Asin(52./Delta.Size2D()));
        GetWorld()->GetFirstPlayerController()->SetControlRotation(FRotator(-9,Yaw,0));
    });
    At(2.91f,[Key](){Key(EKeys::E,true);});
    At(2.99f,[Key](){Key(EKeys::E,false);});
    At(3.12f,[=,this](){ *Check &= Hero->Duel.Action==Move::Cast; Key(EKeys::E,false); });
    At(3.60f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough post-spark health %.1f"),Scavenger->Duel.Life);
        *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-57;
        Key(EKeys::T,true);
    });
    At(3.80f,[=,this]()
    {
        *Check &= Preset==1 && Hero->Duel.Strong && Scavenger->Duel.Life==Scavenger->MaxLife;
        Key(EKeys::T,false);
        Key(EKeys::P,true);
    });
    At(4.f,[=,this]()
    {
        *Check &= bInMarket && !Scavenger->IsActorTickEnabled();
        Key(EKeys::P,false);
        Arrival = 0;
        RestartDuel(false);
        Preset = 2;
        Key(EKeys::T,true);
    });
    At(4.10f,[Key](){ Key(EKeys::T,false); Key(EKeys::W,true); });
    At(4.34f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Agility %d jog %.1f"),Hero->Duel.Agility,Hero->GetVelocity().Size2D());
        *Check &= Preset==3 && Hero->Duel.Agility==15 && Hero->GetVelocity().Size2D()>420;
        Key(EKeys::SpaceBar,true);
    });
    At(4.43f,[Key](){ Key(EKeys::SpaceBar,false); });
    At(4.67f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Jump z %.1f energy %.1f"),Hero->GetActorLocation().Z,Hero->Duel.Energy);
        *Check &= Hero->GetCharacterMovement()->IsFalling() && Hero->GetActorLocation().Z>150 &&
            Hero->Duel.Energy>97 && Hero->Duel.Energy<98;
        Key(EKeys::W,false);
        Key(EKeys::SpaceBar,true);
    });
    At(5.2f,[=,this]()
    {
        *Check &= Hero->GetCharacterMovement()->IsMovingOnGround() && Hero->Duel.Energy==100;
        Key(EKeys::SpaceBar,false);
        Player->Settings.bSpaceDodges = true;
        Key(EKeys::LeftAlt,true);
    });
    At(5.46f,[=,this]()
    {
        *Check &= Hero->GetCharacterMovement()->IsFalling() && Hero->Duel.Energy>97 && Hero->Duel.Energy<99;
        Key(EKeys::LeftAlt,false);
        Key(EKeys::RightMouseButton,true);
    });
    At(5.54f,[=,this]()
    {
        *Check &= Hero->GetCharacterMovement()->IsFalling() && Hero->Duel.Guard;
        Key(EKeys::RightMouseButton,false);
        Key(EKeys::LeftMouseButton,true);
    });
    At(5.65f,[=,this]()
    {
        *Check &= Hero->GetCharacterMovement()->IsFalling() && Hero->Duel.Action==Move::Slash;
        Key(EKeys::LeftMouseButton,false);
        Player->Settings.bSpaceDodges = false;
        UE_LOG(LogTemp,Display,TEXT("Borough air guard and slash %d"),*Check);
    });
    At(6.15f,[this,Key]()
    {
        Preset = 0;
        RestartDuel(false);
        Hero->Wear(0);
        Hero->Duel.Life = 76;
        Key(EKeys::C,true);
    });
    for (int I=1; I<=ABoroughPawn::LookCount; ++I)
    {
        At(6.15f+I*.12f,[Key](){ Key(EKeys::Tab,true); });
        At(6.23f+I*.12f,[=,this]()
        {
            Key(EKeys::Tab,false);
            const int32 Index=I%ABoroughPawn::LookCount;
            *Check &= Hero->bInspecting && Hero->Look==Index && Hero->Duel.Life==76 && Preset==0
                && Hero->Outfits.IsValidIndex(Index) && Hero->GetMesh()->GetSkeletalMeshAsset()==Hero->Outfits[Index]
                && Hero->GetMesh()->GetAnimInstance();
            if (Index==ABoroughPawn::StudyLook)
                *Check &= Hero->HideEquipment() && Hero->GetMesh()->GetSocketTransform(TEXT("shield")).GetScale3D().IsNearlyZero();
        });
    }
    At(7.15f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough outfits and orbit %d"),*Check);
        Key(EKeys::C,false);
        Key(EKeys::LeftShift,true);
        Key(EKeys::W,true);
    });
    At(7.49f,[Key](){ Key(EKeys::SpaceBar,true); });
    At(7.64f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough sprint leap %.1f cm/s"),Hero->GetVelocity().Size2D());
        *Check &= !Hero->bInspecting && Hero->GetCharacterMovement()->IsFalling() && Hero->bBound
            && Hero->GetVelocity().Size2D()>800;
        Key(EKeys::SpaceBar,false);
        Key(EKeys::E,true);
    });
    At(7.84f,[=,this]()
    {
        *Check &= Hero->GetCharacterMovement()->IsFalling() && Hero->Duel.Action==Move::Cast && Hero->Duel.Mana<47;
        Key(EKeys::E,false);
        Key(EKeys::W,false);
        Key(EKeys::LeftShift,false);
    });
    At(8.42f,[this,Key](){ RestartDuel(false); Key(EKeys::Q,true); Key(EKeys::SpaceBar,true); });
    At(8.58f,[=,this]()
    {
        *Check &= Hero->GetCharacterMovement()->IsFalling() && Hero->Duel.Action==Move::Bash;
        *Check &= FVector::Dist2D(Hero->GetActorLocation(),Origin)<1;
        Key(EKeys::SpaceBar,false);
        Key(EKeys::Q,false);
    });
    At(9.15f,[Key](){ Key(EKeys::SpaceBar,true); });
    At(9.24f,[Key](){ Key(EKeys::SpaceBar,false); Key(EKeys::LeftAlt,true); });
    At(9.34f,[=,this]()
    {
        *Check &= Hero->GetCharacterMovement()->IsFalling() && Hero->Duel.Action==Move::Roll
            && Hero->bUsedAirDodge && Hero->GetVelocity().Z>0;
        Key(EKeys::LeftAlt,false);
    });
    At(9.94f,[=,this]()
    {
        *Check &= Hero->GetCharacterMovement()->IsMovingOnGround() && !Hero->bUsedAirDodge;
        RestartDuel(false);
        Hero->Wear(4);
        Key(EKeys::W,true);
    });
    auto GaitAtStart=MakeShared<float>(0);
    auto Ankle=MakeShared<FVector>(FVector::ZeroVector);
    At(10.21f,[Key](){Key(EKeys::E,true);});
    At(10.29f,[=,this]()
    {
        Key(EKeys::E,false);
        *GaitAtStart=Hero->Gait;
        *Ankle=Hero->GetMesh()->GetSocketTransform(TEXT("foot_l"),RTS_Component).GetLocation();
    });
    At(10.44f,[=,this]()
    {
        const float Speed=Hero->GetVelocity().Size2D();
        const auto Foot=Hero->GetMesh()->GetSocketTransform(TEXT("foot_l"),RTS_Component).GetLocation();
        UE_LOG(LogTemp,Display,TEXT("Borough casting speed %.1f leg travel %.1f"),Speed,FVector::Dist(*Ankle,Foot));
        *Check &= Hero->Duel.Action==Move::Cast && Speed>210 && Speed<300 && Hero->Gait!=*GaitAtStart
            && FVector::Dist(*Ankle,Foot)>4;
        Key(EKeys::W,false);
    });
    // Test every swing against a fixed target in front, then offset to the weapon side.
    for (int I=0;I<10;++I)
    {
        const float T=10.9f+I*.7f;
        At(T,[=,this]()
        {
            Scavenger->SetActorTickEnabled(false);
            Hero->ResetAt(FVector(-830,0,0),0);
            Scavenger->ResetAt(FVector(-830,0,0)+(I<5 ? FVector(140,0,0) : FVector(80,115,0)),180);
            Hero->Duel.NextBlade=BoroughDuel::Stroke(I%5);
            Key(EKeys::LeftMouseButton,true);
        });
        At(T+.1f,[Key](){Key(EKeys::LeftMouseButton,false);});
        At(T+.59f,[=,this]()
        {
            UE_LOG(LogTemp,Display,TEXT("Borough blade %d health %.0f"),I,Scavenger->Duel.Life);
            *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-(I<7 ? 16.f : 0.f);
            const double Wanted = I<5 ? 32. : BoroughDuel::Steps[I%5].Distance;
            *Check &= FMath::Abs(Hero->GetActorLocation().X+830-Wanted)<.5;
        });
    }
    At(18.f,[this,Key](){ Arrival=0; RestartDuel(false); Key(EKeys::LeftMouseButton,true); });
    At(18.08f,[Key](){Key(EKeys::LeftMouseButton,false);});
    for (float T:{18.32f,18.68f,19.02f,19.49f})
    {
        At(T,[Key](){ Key(EKeys::LeftMouseButton,true); });
        At(T+.08f,[Key](){ Key(EKeys::LeftMouseButton,false); });
    }
    // The lead ankle holds still in world space while the forehand passes
    // through contact. The capsule continues to travel underneath it.
    auto Plant=MakeShared<FVector>(FVector::ZeroVector);
    At(18.19f,[=,this](){ *Plant=Hero->GetMesh()->GetSocketLocation(TEXT("foot_l")); });
    At(18.26f,[=,this]()
    {
        const auto Foot=Hero->GetMesh()->GetSocketLocation(TEXT("foot_l"));
        UE_LOG(LogTemp,Display,TEXT("Borough planted foot drift %.2f cm"),FVector::Dist(*Plant,Foot));
        *Check &= FVector::Dist(*Plant,Foot)<3.f && Foot.Z>7 && Foot.Z<13;
    });
    At(19.87f,[=,this]()
    {
        *Check &= Hero->Duel.Action==Move::Slash && Hero->Duel.Blade==BoroughDuel::Stroke::Rise
            && Hero->Duel.Energy>87 && Hero->Duel.Energy<91;
        Key(EKeys::LeftMouseButton,false);
    });
    At(20.65f,[=,this]()
    {
        const double Travelled=FVector::Dist2D(Hero->GetActorLocation(),Origin);
        UE_LOG(LogTemp,Display,TEXT("Borough combo travel %.1f cm, lag %.2f"),Travelled,Boom->TargetOffset.Size2D());
        float Expected=0;
        for (int I=0;I<int(BoroughDuel::Stroke::Count);++I) Expected+=BoroughDuel::Steps[I].Distance;
        *Check &= Hero->Duel.Action==Move::Idle && FMath::Abs(Travelled-Expected)<.5 && Boom->TargetOffset.Size2D()<.5;
        // Point a full thrust at the west wall, with about 42 cm of clearance.
        Hero->ResetAt(FVector(-1627,0,0),180);
        Hero->Duel.NextBlade=BoroughDuel::Stroke::Thrust;
        Key(EKeys::LeftMouseButton,true);
    });
    At(20.75f,[Key](){Key(EKeys::LeftMouseButton,false);});
    At(21.20f,[=,this]()
    {
        const double End=Hero->GetActorLocation().X;
        UE_LOG(LogTemp,Display,TEXT("Borough wall stop at %.1f cm"),End);
        *Check &= End<-1654 && End>-1679;
        RestartDuel(false);
        Player->Settings.FollowMs=0;
        Key(EKeys::D,true);
    });
    // Measure the evaluated skeleton during a strafe, including movement
    // of the sword shoulder relative to the chest, not just the raw clips.
    auto Angles=[this]()
    {
        auto* Mesh=Hero->GetMesh();
        return TArray<FQuat>{
            Mesh->GetSocketTransform(TEXT("hips"),RTS_Component).GetRotation(),
            Mesh->GetSocketTransform(TEXT("chest"),RTS_Component).GetRotation(),
            Mesh->GetSocketTransform(TEXT("collar_r"),RTS_ParentBoneSpace).GetRotation()};
    };
    auto Load=MakeShared<TArray<FQuat>>();
    At(21.46f,[Key](){Key(EKeys::LeftMouseButton,true);});
    At(21.55f,[=](){*Load=Angles(); Key(EKeys::LeftMouseButton,false);});
    At(21.70f,[=,this]()
    {
        const auto Strike=Angles();
        auto Arc=[&](int32 I){return FMath::RadiansToDegrees((*Load)[I].AngularDistance(Strike[I]));};
        UE_LOG(LogTemp,Display,TEXT("Borough strafe hips %.1f chest %.1f shoulder %.1f"),Arc(0),Arc(1),Arc(2));
        *Check &= Arc(0)>25 && Arc(1)>55 && Arc(2)>10 && Hero->GetVelocity().Size2D()>130
            && Boom->TargetOffset.SizeSquared2D()==0;
        Key(EKeys::D,false);
        EnterMarket();
        Key(EKeys::LeftMouseButton,true);
        Key(EKeys::RightMouseButton,true);
    });
    At(21.9f,[=,this]()
    {
        *Check &= Hero->Duel.Action==Move::Idle && !Hero->Duel.Guard && Hero->Duel.Energy==100;
        Key(EKeys::LeftMouseButton,false);
        Key(EKeys::RightMouseButton,false);
        Key(EKeys::Q,true);
    });
    At(22.04f,[=,this]()
    {
        *Check &= Hero->Duel.Action==Move::Idle && Hero->Duel.Energy==100;
        Key(EKeys::Q,false);
        Key(EKeys::E,true);
    });
    At(22.23f,[=,this]()
    {
        *Check &= Hero->Duel.Action==Move::Idle && Hero->Duel.Mana==60 && bInMarket;
        Key(EKeys::E,false);
        Key(EKeys::LeftControl,true);
        Key(EKeys::W,true);
    });
    At(22.93f,[=,this]()
    {
        const auto* Mesh=Hero->GetMesh();
        const auto Chest=Mesh->GetSocketTransform(TEXT("chest"));
        const auto Hilt=Chest.InverseTransformPosition(Mesh->GetSocketLocation(TEXT("blade")));
        const auto Buckler=Chest.InverseTransformPosition(Mesh->GetSocketLocation(TEXT("shield")));
        UE_LOG(LogTemp,Display,TEXT("Borough carried weapon %s shield %s"),*Hilt.ToString(),*Buckler.ToString());
        *Check &= Hero->bInTown && Hero->EquipLeft==0 && Hero->GetVelocity().Size2D()>300
            && Hilt.Equals(FVector(-27,-21,23),.3) && Buckler.Equals(FVector(9,-29,-10),.3);
    });
    At(24.85f,[=,this]()
    {
        Key(EKeys::LeftControl,false);
        Key(EKeys::W,false);
        *Check &= !bInMarket && !Hero->bInTown && Hero->EquipLeft>0 && Arrival!=0 && Hero->GetActorLocation().X>-1400
            && Scavenger->GetActorEnableCollision() && Scavenger->IsActorTickEnabled() && !Scavenger->IsHidden()
            && Hero->GetCharacterMovement()->IsMovingOnGround() && Hero->Duel.Life==100;
        UE_LOG(LogTemp,Display,TEXT("Borough portal market to dungeon %d at gate %d"),!bInMarket,Arrival);
    });
    At(25.55f,[=,this]()
    {
        const auto* Mesh=Hero->GetMesh();
        const float Sword=FVector::Dist(Mesh->GetSocketLocation(TEXT("hand_r")),Mesh->GetSocketLocation(TEXT("blade")));
        const float Shield=FVector::Dist(Mesh->GetSocketLocation(TEXT("hand_l")),Mesh->GetSocketLocation(TEXT("shield")));
        UE_LOG(LogTemp,Display,TEXT("Borough drawn weapon %.1f shield %.1f"),Sword,Shield);
        *Check &= Hero->EquipLeft==0 && Sword<6 && Shield<6;
        UE_LOG(LogTemp,Display,TEXT("Borough movement tests %d"),*Check);
    });
    // Exercise the real key routes, grip markers, damage and collisions.
    auto Face=[this](float Distance)
    {
        Hero->ResetAt(FVector(-1200,0,0),0,false);
        Scavenger->ResetAt(FVector(-1200+Distance,0,0),180,false);
        Scavenger->Pause=20;
        const double Angle=-FMath::RadiansToDegrees(FMath::Asin(52./Distance));
        Hero->GetController()->SetControlRotation(FRotator(-6,Angle,0));
    };
    auto Tap=[=](float T,FKey K)
    {
        At(T,[=](){Key(K,true);});
        At(T+.08f,[=](){Key(K,false);});
    };
    At(25.8f,[=](){Face(132);});
    Tap(25.9f,EKeys::Two);
    Tap(26.04f,EKeys::LeftMouseButton);
    At(26.39f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough axe %.0f side %.2f"),Scavenger->Duel.Life,Scavenger->HitVector.Y);
        *Check &= Hero->Duel.Equipped==Weapon::Axe && Hero->Look==2 && Scavenger->Duel.Life==Scavenger->MaxLife-29 && Scavenger->HitVector.Y>.2f;
    });
    Tap(26.81f,EKeys::X);
    At(26.95f,[=](){Face(130);});
    Tap(27.08f,EKeys::LeftMouseButton);
    At(27.56f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough hammer %.0f stun %d"),Scavenger->Duel.Life,Scavenger->Duel.Action==Move::Stunned);
        *Check &= Hero->Duel.Equipped==Weapon::Hammer && Scavenger->Duel.Life==Scavenger->MaxLife-34 && Scavenger->Duel.Action==Move::Stunned;
    });
    At(27.94f,[=](){Face(660);});
    Tap(28.07f,EKeys::F);
    At(28.69f,[=,this]()
    {
        const float Gap=FVector::Dist2D(Hero->GetActorLocation(),Scavenger->GetActorLocation());
        UE_LOG(LogTemp,Display,TEXT("Borough pull %.0f gap %.1f"),Scavenger->Duel.Life,Gap);
        *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-13 && Gap<165;
    });
    Tap(28.82f,EKeys::Q);
    At(29.42f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough slam %.0f"),Scavenger->Duel.Life);
        *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-50 && Scavenger->Duel.Action==Move::Stunned;
    });
    At(29.85f,[=](){Face(805);});
    Tap(29.97f,EKeys::Three);
    Tap(30.12f,EKeys::LeftMouseButton);
    At(30.98f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough arrow %.0f"),Scavenger->Duel.Life);
        *Check &= Hero->Duel.Equipped==Weapon::Bow && Hero->Look==1 && Scavenger->Duel.Life==Scavenger->MaxLife-22;
    });
    Tap(31.f,EKeys::F);
    At(31.87f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough frost %.0f chill %.1f"),Scavenger->Duel.Life,Scavenger->Duel.Chill);
        *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-46 && Scavenger->Duel.Chill>2;
        Face(170);
    });
    Tap(32.04f,EKeys::Q);
    At(32.85f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough volley %.0f"),Scavenger->Duel.Life);
        *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-36;
        Face(540);
    });
    for (int I=0;I<3;++I)
    {
        const float T=33.f+I*1.1f;
        Tap(T,I==0?EKeys::One:I==1?EKeys::Two:EKeys::Three);
        Tap(T+.14f,EKeys::E);
        At(T+.37f,[=,this]()
        {
            const auto Gap=Hero->LaunchDistance;
            UE_LOG(LogTemp,Display,TEXT("Borough spark %d casting hand distance %.1f"),I,Gap);
            *Check &= I==0 ? Gap>78 : FMath::Abs(Gap-7)<.05;
        });
        At(T+.89f,[=,this]()
        {
            UE_LOG(LogTemp,Display,TEXT("Borough spark %d health %.0f"),I,Scavenger->Duel.Life);
            *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-28;
            Face(I<2?540:130);
        });
    }
    Tap(36.3f,EKeys::One);
    Tap(36.42f,EKeys::F);
    At(36.88f,[=,this]()
    {
        *Check &= Scavenger->Duel.Life==Scavenger->MaxLife-22 && Scavenger->Duel.Action==Move::Stunned;
        Face(130);
        Hero->Duel.Strong=true;
        Scavenger->Duel.Life=15;
    });
    Tap(37.04f,EKeys::LeftMouseButton);
    At(37.58f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough finishing cut %d"),Scavenger->Duel.Split);
        *Check &= Scavenger->Duel.Split && Scavenger->Duel.Action==Move::Dead && Scavenger->Duel.Age>.20f;
        *Check &= Scavenger->Rig[0]->GetRelativeLocation().Y>26.f &&
            Scavenger->Rig[0]->GetRelativeLocation().Z<26.f;
        Face(130);
        Hero->Duel.Strong=true;
        Scavenger->Duel.Life=10;
    });
    Tap(37.66f,EKeys::Y);
    Tap(37.8f,EKeys::LeftMouseButton);
    At(38.26f,[=,this]()
    {
        *Check &= !Scavenger->Duel.Split && Scavenger->Duel.Action==Move::Dead && Scavenger->Duel.Armor==8;
        EnterMarket();
        Hero->GetController()->SetControlRotation(FRotator(14,101,0));
    });
    At(38.38f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough pivot %.2f head %.1f"),Hero->PivotWeight,Hero->HeadYaw);
        *Check &= Hero->PivotWeight>.45f && Hero->HeadYaw>10;
        Key(EKeys::C,true); Key(EKeys::LeftControl,true); Key(EKeys::W,true);
    });
    At(38.78f,[=,this]()
    {
        *Check &= Hero->bInspecting && Hero->GetVelocity().Size2D()>250;
        Key(EKeys::C,false); Key(EKeys::LeftControl,false); Key(EKeys::W,false);
        RunGroupTest(*Check);
    });
}
#endif

void ABoroughMode::ApplyPreset()
{
    Hero->Duel.Strong = Preset==1;
    Hero->Duel.Agility = Preset==3 ? 15 : 10;
    Hero->Duel.Capacity = Hero->Duel.Energy = Preset==2 ? 125.f : 100.f;
}

void ABoroughMode::EnterMarket()
{
    const bool Returning=!bInMarket;
    bInMarket=true;
    SetFoes(false);
    Hero->ResetAt(MarketCenter()+FVector(-920,0,0),0,false);
    Hero->bInTown=true;
    if (Returning) Hero->EquipLeft=Hero->EquipDuration;
    ApplyPreset();
}

bool ABoroughMode::TryPortal()
{
    const FVector Offset = Hero->GetActorLocation()-MarketCenter();
    if (!bInMarket || FMath::Abs(Offset.X)>52 || FMath::Abs(Offset.Y)>128 || Offset.Z>300) return false;
    RestartDuel(true);
    return true;
}

void ABoroughMode::RestartDuel(bool bNewPortal)
{
    const bool Drawing=bInMarket;
    bInMarket=false;
    if (bNewPortal) BoroughSound::Play(GetWorld(),BoroughSound::Cue::Bell,.32f);
    static const FVector Gates[] = {{-1250,-120,0},{-680,1080,0},{-320,-1140,0}};
    if (Arrival < 0) Arrival = FMath::RandRange(0,2);
    else if (bNewPortal) Arrival = (Arrival + FMath::RandRange(1,2)) % 3;
    const FVector Origin = Gates[Arrival], Watch(480,0,0);
    Hero->ResetAt(Origin,(Watch-Origin).Rotation().Yaw);
    Hero->bInTown=false;
    if (Drawing) Hero->EquipLeft=Hero->EquipDuration;
    ApplyPreset();
    SetFoes(true);
}

ABoroughPawn::ABoroughPawn()
{
    PrimaryActorTick.bCanEverTick = true;
    GetCapsuleComponent()->InitCapsuleSize(37,90);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    bUseControllerRotationYaw = false;
    UCharacterMovementComponent* Walk = GetCharacterMovement();
    Walk->bRunPhysicsWithNoController = true;
    Walk->MaxAcceleration = 3400;
    Walk->BrakingDecelerationWalking = 2600;
    Walk->GroundFriction = 7;
    Walk->MaxStepHeight = 32;
    Walk->JumpZVelocity = LeapSpeed;
    Walk->GravityScale = 1.65f;
    Walk->AirControl = .48f;
    Arm = CreateDefaultSubobject<USpringArmComponent>(TEXT("Shoulder"));
    Arm->SetupAttachment(GetRootComponent());
    Arm->AddTickPrerequisiteActor(this);
    Arm->bUsePawnControlRotation = true;
    Arm->TargetArmLength = 405;
    Arm->TargetOffset = FVector(0,0,43);
    Arm->SocketOffset = FVector(0,52,15);
    Arm->ProbeSize = 14;
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Eyes"));
    Camera->SetupAttachment(Arm);
    Camera->FieldOfView = 83;
    Camera->PostProcessSettings.bOverride_AutoExposureBias = true;
    Camera->PostProcessSettings.AutoExposureBias = 0;
    Camera->PostProcessSettings.bOverride_VignetteIntensity = true;
    Camera->PostProcessSettings.VignetteIntensity = .37f;
}

void ABoroughPawn::Prepare(BoroughDuel::Role Type, ABoroughPawn* Player)
{
    Duty=Type;
    bFoe = Duty!=Role::Player;
    Quarry=Player;
    if (bFoe)
    {
        Camera->Deactivate();
        Arm->SetComponentTickEnabled(false);
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera,ECR_Ignore);
        MaxLife=BoroughDuel::Stats(Duty).Life;
    }
    else if (auto* Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Kestrel/Toll/M_BoroughInk.M_BoroughInk")))
    {
        Camera->PostProcessSettings.WeightedBlendables.Array.Emplace(1.f,Ink);
    }
    MakeRig();
    MakeEffects();
}

void ABoroughPawn::ResetAt(FVector Foot, float Yaw, bool ThroughPortal)
{
    const Weapon Saved=Duel.Equipped;
    Duel = {};
    Duel.Duty=Duty;
    Duel.Life=MaxLife;
    Ragdoll.Reset();
    DeathImpulse=DeathPoint=FVector::ZeroVector;
    FocusTarget=nullptr;
    ObscuredTime=0;
    bLocked=false;
    Duel.Equipped=Saved;
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
    GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility,ECR_Block);
    LastYaw=Yaw;
    Pivot=HeadYaw=HeadPitch=PivotWeight=PivotPhase=0;
    Hair=FBoroughHair{};
    HitAge=2;
    HitPower=PullTime=CombatDt=0;
    bZoom=false;
    ClearEffects();
    ++ResetCount;
    StopJumping();
    bBound = bUsedAirDodge = bInspecting = bChainRequested = false;
    bPushLeft=bJumpStride=bNextPushLeft=false;
    Arm->SocketOffset = FVector(0,52,15);
    Arm->TargetOffset = FVector(0,0,43);
    Gait = Breathing = FallTime = JumpBuffer = LandingTime = 0;
    HoundPhase=HoundClock=HoundPace=0;
    Flash = Turn = Buffer = Stride = 0;
    Charge=INDEX_NONE;
    bReleaseSpark=false;
    CutTargets.Reset();
    BladePhase=-1;
    StepScale=StepTaken=0;
    EquipLeft=0;
    ClearTrail();
    Pause = BoroughDuel::Stats(Duty).FirstDelay;
    Pattern = 0;
    bAwake = false;
    Pending = Move::Idle;
    ArrivalTime = bFoe || !ThroughPortal ? 0.f : 2.4f;
    PortalBase = Foot;
    SetActorLocationAndRotation(Foot + FVector(0,0,93),FRotator(0,Yaw,0),false,nullptr,ETeleportType::TeleportPhysics);
    LastCameraAnchor = GetActorLocation();
    TakeoffZ = GetActorLocation().Z;
    GetCharacterMovement()->StopMovementImmediately();
    GetCharacterMovement()->SetMovementMode(MOVE_Walking);
    ConsumeMovementInputVector();
    if (Controller) Controller->SetControlRotation(FRotator(-7,Yaw,0));
    for (auto& Shot : Sparks)
    {
        Shot.Life=0;
        Shot.Orb->SetVisibility(false);
        Shot.Glow->SetIntensity(0);
    }
    Impact->SetIntensity(0);
    AnimateArrival();
    Pose(0);
}

void ABoroughPawn::Landed(const FHitResult& Hit)
{
    Super::Landed(Hit);
    bUsedAirDodge = false;
    if (!bFoe && (bJumpStride || GetVelocity().Z < -160.f))
    {
        // The locomotion loops touch down left at phase zero, right at .5.
        // Continue from the landing leg, including on an immediate second jump.
        if (bJumpStride)
        {
            Gait=bPushLeft ? .5f : 0.f;
            bNextPushLeft=!bPushLeft;
        }
        bJumpStride=false;
        LandingTime = LandingDuration;
        BoroughSound::Play(GetWorld(),BoroughSound::Cue::Land,.53f);
    }
}

void ABoroughPawn::ReadKeys(APlayerController* PC, float Dt)
{
    if (bWardrobe) { UpdateWardrobeView(CastChecked<ABoroughController>(PC),Dt); return; }
    auto Press = [PC](FKey Key){ return PC->WasInputKeyJustPressed(Key); };
    auto Held = [PC](FKey Key){ return PC->IsInputKeyDown(Key); };
    ABoroughMode* Mode = GetWorld()->GetAuthGameMode<ABoroughMode>();
    const bool Safe = Mode && Mode->bInMarket;
    if (bToll && Press(EKeys::R)) { Mode->ResetToll(); return; }
    if (Safe && Mode->TryPortal()) return;
    if (!bToll && Mode && (Press(EKeys::R) || Press(EKeys::P) || Press(EKeys::T) || (!Safe && Press(EKeys::G))))
    {
        if (Press(EKeys::G)) Mode->bSolo=!Mode->bSolo;
        if (Press(EKeys::T)) Mode->Preset = (Mode->Preset + 1) % 4;
        if (Safe || Press(EKeys::P)) Mode->EnterMarket();
        else Mode->RestartDuel(false);
        return;
    }
    float DX, DY;
    PC->GetInputMouseDelta(DX,DY);
    ABoroughController* Player = CastChecked<ABoroughController>(PC);
    const auto& Options = Player->Settings;
    if (Press(EKeys::H)) Player->bHints = !Player->bHints;
    auto& Effects=Camera->PostProcessSettings.WeightedBlendables.Array;
    if (Press(EKeys::I) && !Effects.IsEmpty()) Effects[0].Weight=1.f-Effects[0].Weight;
    if (!bToll && Duel.Action==Move::Idle && Duel.Stop<=0 && Duel.Flinch<=0)
    {
        if (Press(EKeys::One))   { Wear(4); Equip(Weapon::Sword); }
        if (Press(EKeys::Two))   { Wear(2); Equip(Weapon::Axe); }
        if (Press(EKeys::Three)) { Wear(1); Equip(Weapon::Bow); }
        if (Press(EKeys::X) && Weighty(Duel.Equipped))
            Equip(Duel.Equipped==Weapon::Hammer ? Weapon::Axe : Weapon::Hammer);
    }
    if (!bToll && !Safe && Press(EKeys::Y))
    {
        Mode->bPlate=!Mode->bPlate;
        for (auto* Enemy : {Foes[0].Get(),Foes[1].Get()}) Enemy->ShowPlate(Mode->bPlate);
    }
    const bool DirectStudy = Press(EKeys::Seven);
    if (!bToll && (DirectStudy || Press(EKeys::Tab)) && !Held(EKeys::LeftAlt) && !Held(EKeys::RightAlt))
    {
        Wear(DirectStudy ? StudyLook : (Look+1)%LookCount);
        Player->Settings.Look = Look;
        if (!FApp::IsUnattended()) Options.Save();
    }
    // Keep the low camera for the opening silhouette. Give a locked fight more clearance.
    const float RoomForCombat=bToll && (HasFocus() || (!Foes.IsEmpty() && Foes[0]->bAwake && Foes[0]->ActiveTarget())) ? 1.f:0.f;
    const float CameraBase=bToll ? 4.f+34.f*RoomForCombat:43.f;
    FVector Shoulder(0,83+9*RoomForCombat,9*RoomForCombat);
    float TightSpace=0.f;
    if (!bToll) Arm->TargetArmLength = Options.Distance;
    if (Player->bSkipLook)
    {
        DX = DY = 0;
        Player->bSkipLook = false;
        Buffer = JumpBuffer = 0;
    }
    FRotator Aim = PC->GetControlRotation().GetNormalized();
    const bool Inspect = Held(EKeys::C) && Duel.Action!=Move::Dead && !Held(EKeys::LeftMouseButton)
        && !Held(EKeys::E) && !Held(EKeys::Q) && !Held(EKeys::F);
    if (Inspect != bInspecting)
    {
        if (Inspect)
        {
            StoredAim = Aim;
            OrbitDistance=352;
            Aim = FRotator(-3,GetActorRotation().Yaw+162,0);
        }
        else Aim = StoredAim;
        DX = DY = 0;
        bInspecting = Inspect;
        Arm->SocketOffset = Inspect ? FVector::ZeroVector : FVector(0,52,15);
        Arm->TargetOffset = FVector(0,0,Inspect ? 12 : 43);
        Camera->SetFieldOfView(Inspect ? 68.f : Options.Fov);
    }
    const int Wheel=int(Press(EKeys::MouseScrollUp))-int(Press(EKeys::MouseScrollDown));
    UpdateFocus(Dt,Inspect ? StoredAim.Yaw : Aim.Yaw,!Inspect && Press(EKeys::MiddleMouseButton),Inspect ? 0 : Wheel);
    double FacingYaw=Aim.Yaw;
    double Radius=0;
    if (HasFocus())
    {
        const FVector Delta=FocusTarget->GetActorLocation()-GetActorLocation();
        FacingYaw=Delta.Rotation().Yaw;
        Radius=Delta.Size2D();
        // Frame both fighters. Ease the camera independently of the movement
        // basis so a quick target switch does not bend the player's inputs.
        const double Close=1.-FMath::SmoothStep(110.,780.,Radius);
        const double Angle=bToll ? 22.+42.*(1.-FMath::SmoothStep(118.,475.,Radius)) :
            FMath::RadiansToDegrees(FMath::Atan2(52.,Radius+Options.Distance));
        const double AimYaw=FacingYaw-Angle;
        double Pitch=FMath::Clamp(-6.-12.*Close+FMath::RadiansToDegrees(
            FMath::Atan2(Delta.Z,Radius+Options.Distance)),-31.,12.);
        if (bToll)
        {
            // Probe the regular chase view even while the boom is raised.
            // Testing the adjusted view would let it fall back into the wall.
            const FVector PivotPoint=GetActorLocation()+FVector(0,0,CameraBase);
            const double Reach=FMath::Min(390.,Options.Distance+83.);
            const FVector Probe=FRotator(Pitch,AimYaw,0).RotateVector({-Reach,92,9});
            FCollisionQueryParams Trace(SCENE_QUERY_STAT(TollCamera),false,this);
            Trace.AddIgnoredActor(FocusTarget.Get());
            FHitResult Hit;
            if (GetWorld()->SweepSingleByChannel(Hit,PivotPoint,PivotPoint+Probe,FQuat::Identity,
                ECC_Camera,FCollisionShape::MakeSphere(31.f),Trace))
            {
                TightSpace=1.f-FMath::SmoothStep(80.f,float(Reach),float(Hit.Distance));
                const double Lift=FMath::Clamp(26.+.31*Radius*FMath::Cos(FMath::DegreesToRadians(Angle)),68.,110.);
                Shoulder=FMath::Lerp(Shoulder,FVector(0,FMath::Clamp(Radius*.28,42.,92.),Lift),TightSpace);
                Pitch=FMath::Lerp(Pitch,-68.,TightSpace);
            }
        }
        const double Blend=1.-FMath::Exp(-16.*Dt);
        Aim.Yaw+=FMath::Clamp(FMath::FindDeltaAngleDegrees(Aim.Yaw,AimYaw)*Blend,-620.*Dt,620.*Dt);
        Aim.Pitch=FMath::Lerp(Aim.Pitch,Pitch,Blend);
    }
    else if (Inspect && Held(EKeys::RightMouseButton))
    {
        Arm->SocketOffset.Y=FMath::Clamp(Arm->SocketOffset.Y+DX*Options.Sensitivity*.18,-95.,95.);
        Arm->SocketOffset.Z=FMath::Clamp(Arm->SocketOffset.Z+DY*Options.Sensitivity*.18,-72.,78.);
    }
    else
    {
        Aim.Yaw += DX * .105f * Options.Sensitivity;
        Aim.Pitch = FMath::Clamp(Aim.Pitch + DY * .105 * Options.Sensitivity * (Options.bInvert ? -1 : 1), -60., 48.);
    }
    if (bToll && !Inspect)
    {
        Arm->TargetArmLength=FMath::FInterpTo(Arm->TargetArmLength,Options.Distance+RoomForCombat*48+22*TightSpace,Dt,6.f);
        Arm->SocketOffset=FMath::VInterpTo(Arm->SocketOffset,Shoulder,Dt,RoomForCombat?15.:6.);
    }
    PC->SetControlRotation(Aim);
    if (bInspecting)
    {
        OrbitDistance=FMath::Clamp(OrbitDistance-32*Wheel,65.f,590.f);
        Arm->TargetArmLength = OrbitDistance;
        Aim=StoredAim;
    }
    if (Duel.Action == Move::Dead) return;

    if (HasFocus()) Aim.Yaw=FacingYaw;
    const FVector Forward = FRotator(0,Aim.Yaw,0).Vector();
    const FVector Right = FVector::CrossProduct(FVector::UpVector,Forward);
    const FVector Wish = (Forward*(int(Held(EKeys::W))-int(Held(EKeys::S))) +
                          Right*(int(Held(EKeys::D))-int(Held(EKeys::A)))).GetSafeNormal();
    Buffer -= Dt;
    JumpBuffer -= Dt;
    UCharacterMovementComponent* Walk = GetCharacterMovement();
    const bool Grounded = Walk->IsMovingOnGround();
    // Let the character rise in the frame independently of horizontal follow.
    if (Grounded && !Inspect)
    {
        TakeoffZ = GetActorLocation().Z;
        if (LandingTime<=0) bBound = false;
        Arm->TargetOffset.Z = FMath::FInterpTo(Arm->TargetOffset.Z,double(CameraBase),Dt,bToll?6.f:24.f);
    }
    else if (!Inspect)
    {
        const double Rise = FMath::Max(0.,GetActorLocation().Z-TakeoffZ);
        const double Room = FMath::Clamp(Options.Distance*FMath::Tan(FMath::DegreesToRadians(Options.Fov*.5))*.3-54.,0.,42.);
        Arm->TargetOffset.Z = CameraBase - FMath::Min(Room,Rise*(bBound ? .72 : .48));
    }
    const FKey JumpKey = Options.bSpaceDodges ? EKeys::LeftAlt : EKeys::SpaceBar;
    const FKey DodgeKey = Options.bSpaceDodges ? EKeys::SpaceBar : EKeys::LeftAlt;
    if (Press(JumpKey)) JumpBuffer = .12f;
    BoroughDuel::Move Request = Move::Idle;
    const bool Bow=Duel.Equipped==Weapon::Bow;
    if (!Safe && Press(EKeys::LeftMouseButton)) Request = Basic(Duel.Equipped);
    if (!Safe && Press(EKeys::Q)) Request = Skill(Duel.Equipped);
    if (!Safe && Press(EKeys::F)) Request = Magic(Duel.Equipped);
    if (!Safe && Press(EKeys::E)) Request = Move::Cast;
    if (Press(DodgeKey)) Request = Move::Roll;
    if (Request != Move::Idle) { Pending = Request; Buffer = Request==Move::Slash ? .23f : .16f; }
    // Holding attack continues the chain. An explicit queued input takes priority.
    else if (!Safe && Buffer<=0 && Held(EKeys::LeftMouseButton) && Duel.Action==Move::Idle && (Bow || !Held(EKeys::RightMouseButton)))
    {
        Pending=Basic(Duel.Equipped);
        Buffer=Dt;
    }
    const bool TakingOff = Grounded && JumpBuffer>0 && Duel.Action!=Move::Stunned && Duel.Action!=Move::Roll
        && CanJump() && Duel.Spend(Duel.JumpCost);
    if (TakingOff)
    {
        // Compare both the toe and heel of the last evaluated pose. During
        // double support choose the loaded leg or alternate after a standing hop.
        const auto LowSole=[this](FName Name)
        {
            const FTransform Boot=GetMesh()->GetSocketTransform(Name,RTS_Component);
            return FMath::Min(Boot.TransformPosition(FVector(0,20,-9)).Z,
                              Boot.TransformPosition(FVector(0,-8,-9)).Z);
        };
        const double Left=LowSole(TEXT("foot_l")), RightFoot=LowSole(TEXT("foot_r"));
        if (LandingTime>0) bPushLeft=bNextPushLeft;
        else if (Walk->Velocity.Size2D()>45)
            bPushLeft=FMath::Abs(Left-RightFoot)>1.3 ? Left<RightFoot : Gait<.5f;
        else bPushLeft=bNextPushLeft;
        bJumpStride=true;
        StepScale = 0;
        JumpBuffer = LandingTime = 0;
        bBound = Held(EKeys::LeftShift) && !Held(EKeys::LeftControl) && !Duel.Winded && !Wish.IsNearlyZero();
        Walk->JumpZVelocity = bBound ? BoundSpeed : LeapSpeed;
        if (bBound)
        {
            Walk->MaxWalkSpeed = Duel.TravelSpeed(false,true)*1.32f;
            Walk->Velocity = Wish*Walk->MaxWalkSpeed;
            BoroughSound::Play(GetWorld(),BoroughSound::Cue::Wind,.29f);
        }
        Jump();
    }
    // The jump is movement, so it never consumes or cancels an action request.
    if (Buffer > 0 && !(Pending==Move::Roll && bUsedAirDodge) && Duel.Begin(Pending))
    {
        Buffer = 0;
        // A step needs a supporting foot. A strike started in the air never
        // spends leftover travel on landing. Backpedalling can give up reach.
        StepTaken = 0;
        StepScale = Grounded && !TakingOff ? FMath::Clamp(1.+FVector::DotProduct(Wish,Forward),0.,1.) : 0.;
        if (Pending == Move::Slash || Pending == Move::Slam)
        {
            ClearTrail();
            BladePhase=-1;
            CutTargets.Reset();
        }
        if (Archer(Pending)) BoroughSound::Play(GetWorld(),BoroughSound::Cue::Tension,.33f);
        if (Spell(Pending)) BoroughSound::Play(GetWorld(),BoroughSound::Cue::Charge,.27f);
        if (Pending == Move::Cast)
        {
            Charge=Sparks.IndexOfByPredicate([](const FBoroughSpark& Shot){return Shot.Life<=0 && Shot.Burst<=0;});
        }
        if (Pending == Move::Roll)
        {
            BoroughSound::Play(GetWorld(),BoroughSound::Cue::Dodge,.48f);
            Travel = Wish.IsNearlyZero() ? -Forward : Wish;
            SetActorRotation(FRotator(0,Aim.Yaw,0));
            DodgeDirection = GetActorTransform().InverseTransformVectorNoScale(Travel);
            bUsedAirDodge = !Grounded || TakingOff;
        }
    }
    bChainRequested = Duel.Action==Move::Slash && Duel.Energy>=Duel.CostOf(Move::Slash,Duel.NextBlade).Cost
        && (Buffer>0 ? Pending==Move::Slash : Held(EKeys::LeftMouseButton) && !Held(EKeys::RightMouseButton));
    bZoom=Bow && !Inspect && !Safe && Held(EKeys::RightMouseButton);
    Duel.Guard = !Bow && !Inspect && !Safe && Held(EKeys::RightMouseButton) && Duel.Action == Move::Idle && Duel.Energy > 0;
    if (Duel.Action!=Move::Idle || Duel.Guard)
    {
        // An early combat input takes priority over showing the full draw.
        if (!Safe && DrawPhase()<.25f) BoroughSound::Play(GetWorld(),BoroughSound::Cue::Draw,.22f);
        EquipLeft=0;
    }
    if (Duel.Action == Move::Stunned) return;
    const bool bCanTurn = Duel.Action == Move::Idle || Spell(Duel.Action) || Archer(Duel.Action) ||
        Duel.Age < Duel.CurrentTiming().Windup;
    TurnBody(Dt,Aim.Yaw,Aim.Pitch,!Grounded || !Wish.IsNearlyZero(),bCanTurn);
    if (Duel.Action == Move::Roll)
    {
        // Fast push-off, a short flight, then absorb the landing on the lead leg.
        const float T=Duel.Phase()+.5f*Dt/Duel.CurrentTiming().Total;
        const float Speed=FMath::Lerp(515.f,1030.f,FMath::SmoothStep(0.f,.21f,T))
            -840.f*FMath::SmoothStep(.52f,1.f,T);
        Walk->MaxWalkSpeed = Speed;
        Walk->Velocity=Travel*Speed+FVector(0,0,Walk->Velocity.Z);
        AddMovementInput(Travel,1,true);
        return;
    }
    const bool WantsSprint=Held(EKeys::LeftShift);
    const bool bSlow=Safe ? !WantsSprint && !Held(EKeys::LeftControl) : Held(EKeys::LeftControl);
    const bool bRun = !bZoom && !bSlow && !Duel.Guard && Duel.Action == Move::Idle && WantsSprint &&
                      !Wish.IsNearlyZero() && (Grounded ? Duel.Sprint(Dt) : GetVelocity().Size2D() > Duel.TravelSpeed(false,false));
    if (Grounded && !(TakingOff && bBound))
    {
        float Pace = Duel.ActionPace();
        if (Duel.Action==Move::Slash || Duel.Action==Move::Bash || Duel.Action==Move::Slam)
        {
            // Transfer forward travel from the run cycle to the authored step
            // through contact. Keep strafing and retreat under player control.
            const float T = Duel.Phase();
            const float Plant = FMath::SmoothStep(.02f,.24f,T)*(1-FMath::SmoothStep(.55f,.81f,T));
            const float Advance = FMath::Max(0.,FVector::DotProduct(Wish,GetActorForwardVector()));
            Pace *= 1.f-.93f*Advance*Plant;
        }
        Walk->MaxWalkSpeed = (Safe && bSlow ? 132.f*Duel.SpeedScale() : Duel.TravelSpeed(Duel.Guard || bSlow || bZoom,bRun))*Pace;
    }
    FVector Input=Wish;
    if (HasFocus() && Grounded && !TakingOff && Radius>1. && FMath::Abs(FVector::DotProduct(Right,Wish))>.999)
    {
        // Follow a chord of the target circle. A pure tangent drifts outwards
        // each frame, especially at sprint speed or at a low frame rate.
        const double Speed=Walk->Velocity.Size2D();
        const double SpeedNext=FMath::Min(double(Walk->MaxWalkSpeed),Speed+Walk->GetMaxAcceleration()*Dt);
        const double Inward=FMath::Min(.65,Dt*SpeedNext/(2.*Radius));
        Input=Wish*FMath::Sqrt(1.-Inward*Inward)+Forward*Inward;
        if (FVector::DotProduct(Walk->Velocity,Wish)>Speed*.8)
            Walk->Velocity=Input*Speed+FVector(0,0,Walk->Velocity.Z);
    }
    AddMovementInput(Input,1);
    if (!Inspect) Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView,Options.Fov*(bZoom?.73f:1.f) +
        (bRun ? 6.f : 0.f)+14.f*TightSpace,Dt,11.f));
}

void ABoroughPawn::TurnBody(float Dt,float AimYaw,float AimPitch,bool Moving,bool CanTurn)
{
    const float Yaw=GetActorRotation().Yaw;
    const float Delta=FMath::FindDeltaAngleDegrees(Yaw,AimYaw);
    const bool Free=Duel.Action==Move::Idle && !Duel.Guard && !bZoom;
    const float TurnRate=Dt>0 ? FMath::FindDeltaAngleDegrees(LastYaw,AimYaw)/Dt : 0;
    LastYaw=AimYaw;
    float TravelYaw=0;
    if (CanTurn && Duel.Stop<=0)
    {
        const float Limit=Dt*(Moving?900.f:430.f);
        TravelYaw=Free ? FMath::Clamp(Delta*(1-FMath::Exp(-16.f*Dt)),-Limit,Limit) : Delta;
        SetActorRotation(FRotator(0,Yaw+TravelYaw,0));
    }
    const float Alpha=1-FMath::Exp(-17.f*Dt);
    HeadYaw=FMath::Lerp(HeadYaw,Free ? FMath::Clamp(Delta-TravelYaw+TurnRate*.022f,-37.f,37.f):0.f,Alpha);
    HeadPitch=FMath::Lerp(HeadPitch,Free ? FMath::Clamp(AimPitch*.46f,-18.f,17.f):0.f,Alpha);
    const float Speed=FMath::Abs(TravelYaw)/FMath::Max(Dt,.001f);
    const float Lean=Free ? FMath::Clamp(TurnRate/330.f,-1.f,1.f):0.f;
    Pivot=FMath::Lerp(Pivot,Lean,Alpha);
    const float Weight=!Moving && Free ? FMath::SmoothStep(13.f,90.f,Speed):0.f;
    PivotWeight=FMath::Lerp(PivotWeight,Weight,Alpha);
    if (!Free) PivotWeight=0;
    if (PivotWeight>.015f)
    {
        const float Next=PivotPhase+Dt*FMath::Clamp(Speed/92.f,1.35f,3.8f);
        if (int(PivotPhase*2)!=int(Next*2) && PivotWeight>.48f)
            BoroughSound::Play(GetWorld(),BoroughSound::Cue::Scuff,.16f);
        PivotPhase=FMath::Frac(Next);
    }
}

void ABoroughPawn::StepIntoStrike(float Distance)
{
    auto* Walk = GetCharacterMovement();
    if (!Walk->IsMovingOnGround()) StepScale = 0;
    if (StepScale<=0 || Distance<=0) return;
    const FVector Forward = GetActorForwardVector();
    float TravelCm = Distance*StepScale;
    for (const auto& Enemy:Foes)
    {
        if (!Enemy->ActiveTarget()) continue;
        // Leave enough room to swing when the opponent is in our lane.
        // An enemy beside or behind us should never arrest a lunge.
        const FVector Delta = Enemy->GetActorLocation()-GetActorLocation();
        const double Along = FVector::DotProduct(Delta,Forward);
        const double SideSq = FMath::Max(0.,Delta.SizeSquared2D()-Along*Along);
        const double Spacing = Enemy->Hound ? 146.:108.;
        if (Along>0 && SideSq<Spacing*Spacing)
            TravelCm = FMath::Min(TravelCm,float(Along-FMath::Sqrt(Spacing*Spacing-SideSq)));
    }
    if (TravelCm<=0) return;
    // Sweep the real capsule. Blocked movement expires this frame, so there's
    // no stored impulse to fling the player forward when a path opens up.
    FHitResult Hit;
    const FVector Before = GetActorLocation();
    Walk->SafeMoveUpdatedComponent(Forward*TravelCm,GetActorQuat(),true,Hit);
    StepTaken += FMath::Clamp(float(FVector::DotProduct(GetActorLocation()-Before,Forward)),0.f,TravelCm);
}

void ABoroughPawn::FollowPlayer(float Dt, float FollowMs)
{
    const FVector Here = GetActorLocation();
    FVector Delta = Here-LastCameraAnchor;
    Delta.Z = 0;
    LastCameraAnchor = Here;
    FVector Lag = FVector::ZeroVector;
    if (FollowMs>0 && Dt>0 && !bInspecting && Delta.SizeSquared()<150.*150.)
    {
        // Exact first-order follow for a target travelling linearly this frame.
        // Keep the pivot inside the capsule and leave control rotation instant.
        const float Time = 1000.f*Dt/FollowMs;
        const float Decay = FMath::Exp(-Time);
        Lag = Arm->TargetOffset*Decay-Delta*((1-Decay)/Time);
        Lag.Z = 0;
        Lag = Lag.GetClampedToMaxSize(GetCapsuleComponent()->GetScaledCapsuleRadius()-Arm->ProbeSize);
    }
    Arm->TargetOffset.X = Lag.X;
    Arm->TargetOffset.Y = Lag.Y;
}

bool ABoroughPawn::ReceiveStrike(ABoroughPawn* Source,BoroughDuel::Strike Blow, FVector From, FVector Direction,FVector Point)
{
    const FVector ToSource = (From-GetActorLocation()).GetSafeNormal2D();
    const float PreviousLife = Duel.Life;
    if (bFoe==Source->bFoe || !Duel.Receive(Blow,Source->Duel.Strength(),Source->Duel.Blade,
        FVector::DotProduct(GetActorForwardVector(),ToSource)>.1)) return false;
    const bool Blocked=Duel.Life==PreviousLife;
    const bool Melee=Blow.Type==Kind::Sword || Blow.Type==Kind::Hammer || Blow.Type==Kind::Axe
        || Blow.Type==Kind::Bash || Blow.Type==Kind::Slam || Blow.Type==Kind::Club;
    if (Melee) Source->Duel.Stop=FMath::Max(Source->Duel.Stop,Blow.Stop);
    using BoroughSound::Cue;
    if (Blocked) BoroughSound::Play(GetWorld(),Cue::Guard,.79f);
    if (bFoe) WakeGroup();
    Flash = .138f;
    Impact->SetWorldLocation(Point);
    Impact->SetLightColor(Blocked || !Melee ? FLinearColor(.32f,.68f,1) : FLinearColor(1,.34f,.09f));
    if (Blocked) return true;
    HitVector=GetActorTransform().InverseTransformVectorNoScale(Direction.GetSafeNormal());
    HitAge=0;
    HitPower=FMath::Clamp(.49f+Blow.Stagger*.014f,.6f,1.4f);
    if (bFoe)
    {
        GetCharacterMovement()->StopMovementImmediately();
        if (Blow.Type==Kind::Pull) PullTime=.27f;
    }
    if (Duel.Action==Move::Dead && bFoe)
    {
        const FVector Away=(GetActorLocation()-Source->GetActorLocation()).GetSafeNormal2D();
        const FVector Push=(Direction.GetSafeNormal()*.78+Away*.39).GetSafeNormal();
        const double Strength=FMath::Clamp(150.+Blow.Stagger*3.1+Blow.Power*1.6+Blow.Charge*125.,175.,485.);
        DeathImpulse=Push*Strength+FVector(0,0,FMath::Min(98.,Strength*.21));
        DeathImpulse.Z=FMath::Clamp(DeathImpulse.Z,-185.,194.);
        DeathPoint=Point;
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
        GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility,ECR_Ignore);
    }
    // Area spells own their single impact at the origin, regardless of victim count.
    if (Blow.Type==Kind::Slam || Blow.Type==Kind::Pulse || Blow.Type==Kind::Pull) return true;
    Cue ImpactCue=Cue::Hit;
    switch (Blow.Type)
    {
        case Kind::Sword: ImpactCue=Source->Duel.Blade==BoroughDuel::Stroke::Thrust ? Cue::Stab:Cue::Slice; break;
        case Kind::Axe: ImpactCue=Cue::Chop; break;
        case Kind::Hammer: case Kind::Bash: ImpactCue=Cue::Crush; break;
        case Kind::Arrow: case Kind::Volley: case Kind::Shaft: ImpactCue=Cue::Thunk; break;
        case Kind::Frost: ImpactCue=Cue::Shatter; break;
        case Kind::Ember: ImpactCue=Cue::Burn; break;
        case Kind::Spark: ImpactCue=Cue::Crack; break;
        case Kind::Club: if (Blow.Power>=30) ImpactCue=Cue::Crush; break;
        default: break;
    }
    if (Duel.Armor>2 && (Melee || ImpactCue==Cue::Thunk)) ImpactCue=Cue::Armor;
    if (Duel.Split) ImpactCue=Cue::Chop;
    if (bFoe) BoroughSound::At(GetWorld(),ImpactCue,.76f+.16f*Blow.Charge,Point);
    else BoroughSound::Play(GetWorld(),ImpactCue,.82f);
    return true;
}

void ABoroughPawn::Connect(BoroughDuel::Move Action)
{
    if (Action == Move::Idle) return;
    if (Action==Move::BowDraw || Action==Move::Kindle) { FireAtPlayer(); return; }
    if (Archer(Action)) { bLoose=true; return; }
    if (Action==Move::Pulse || Action==Move::Pull) { ArcSpell(Action); return; }
    if (Action == Move::Cast)
    {
        bReleaseSpark=true;
        if (Clips.IsEmpty()) UpdateSpark(GetActorLocation()+GetActorForwardVector()*44+FVector(0,0,47));
        return;
    }
    if (Action==Move::Slam) { ArcSpell(Action); return; }
    if (Action==Move::Bash) BoroughSound::Play(GetWorld(),BoroughSound::Cue::Wind,.27f);
    if (Action==Move::Slash && !Clips.IsEmpty()) return;
    const bool bBash = Action == Move::Bash;
    const float Reach = bBash ? 170.f : Hound ? 171.f : Action == Move::Heavy ? 225.f : 202.f;
    auto* Target=bFoe ? Quarry.Get() : BestTarget(Reach,.42f);
    if (!Target || !Target->ActiveTarget()) return;
    const FVector Delta=Target->GetActorLocation()-GetActorLocation();
    if (Delta.Size2D()>Reach || FMath::Abs(Delta.Z)>140 ||
        FVector::DotProduct(GetActorForwardVector(),Delta.GetSafeNormal2D())<.42 || !CanSee(Target)) return;
    auto Blow=BoroughDuel::Attack(bBash?Kind::Bash:Kind::Club);
    if (bBash) Blow.Stagger=Duel.BashPower();
    else if (Action==Move::Heavy) { Blow.Power=Hound ? 27:38; Blow.Stagger=50; }
    else if (Duty==Role::Raider) { Blow.Power=15; Blow.Stagger=13; }
    Target->ReceiveStrike(this,Blow,GetActorLocation(),Delta.GetSafeNormal()+FVector(0,0,.14),
        Target->GetActorLocation()-Delta.GetSafeNormal()*43+FVector(0,0,19));
}

void ABoroughPawn::Tick(float Dt)
{
    Super::Tick(Dt);
    if (bFoe && !Quarry) return;
    LandingTime = FMath::Max(0.f,LandingTime-Dt);
    Flash = FMath::Max(0.f,Flash-Dt);
    if (ArrivalTime > 0)
    {
        ArrivalTime = FMath::Max(0.f,ArrivalTime-Dt);
        AnimateArrival();
    }
    if (bFoe && Duel.Chill>0 && Flash<=0 && Duel.Life>0)
    {
        Impact->SetWorldLocation(GetActorLocation()+GetActorForwardVector()*31+FVector(0,0,13));
        Impact->SetLightColor(FLinearColor(.07f,.57f,1));
        Impact->SetIntensity(360*FMath::Min(1.f,Duel.Chill*3));
    }
    else Impact->SetIntensity(20000*Flash);
    if (EquipLeft>0)
    {
        const float Prev=DrawPhase();
        EquipLeft=FMath::Max(0.f,EquipLeft-Dt);
        if (!bInTown && Prev<.25f && DrawPhase()>=.25f)
            BoroughSound::Play(GetWorld(),BoroughSound::Cue::Draw,.48f);
        if (bInTown && Prev>.60f && DrawPhase()<=.60f)
            BoroughSound::Play(GetWorld(),BoroughSound::Cue::Stow,.30f);
    }
    const float PreviousLife=Duel.Life;
    Duel.Effects(Dt);
    CombatDt=Duel.ActiveTime(Dt);
    if (Duel.Chill>0 && bFoe && Duel.Action!=Move::Dead) CombatDt*=.69f;
    if (Duel.Stop<=0)
    {
        const float OldAge=HitAge;
        HitAge+=Dt;
        if (bFoe && Duel.Action!=Move::Dead)
        {
            FVector Shift=FVector::ZeroVector;
            if (PullTime>0)
            {
                const FVector Delta=Quarry->GetActorLocation()-GetActorLocation();
                Shift=Delta.GetSafeNormal2D()*FMath::Clamp(Delta.Size2D()-120.,0.,double(FMath::Min(PullTime,Dt)*2400));
                PullTime-=Dt;
            }
            else if (HitAge<.21f)
            {
                const float Step=FMath::Exp(-16*OldAge)-FMath::Exp(-16*HitAge);
                const FVector D=GetActorTransform().TransformVectorNoScale(HitVector);
                Shift=(D.GetSafeNormal2D()*.43-GetActorForwardVector()*.57)*Step*(Duel.Action==Move::Stunned?38:9)*HitPower;
            }
            if (!Shift.IsNearlyZero())
            {
                FHitResult Hit;
                GetCharacterMovement()->SafeMoveUpdatedComponent(Shift,GetActorQuat(),true,Hit);
            }
        }
    }
    if (bFoe && Duel.Life!=PreviousLife)
    {
        Impact->SetLightColor(FLinearColor(1,.015f,.005f));
        Flash=.082f;
        Impact->SetWorldLocation(GetActorLocation()+GetActorForwardVector()*31+FVector(0,0,26));
        if (Duel.Life==0)
        {
            GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
            GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Visibility,ECR_Ignore);
        }
    }
    const float Before=Duel.Age;
    const float PreviousStep = Duel.StepAt(Duel.Phase());
    const float EndStep = Duel.StepAt(1.f);
    auto* Player = Cast<ABoroughController>(Controller);
    const FKey HeldKey=Duel.Action==Move::Cast ? EKeys::E :
        Duel.UsesMana() ? EKeys::F : EKeys::LeftMouseButton;
    const bool Holding=Player && Duel.Chargeable() && Player->IsInputKeyDown(HeldKey);
    const bool WasReleased=Duel.Released;
    const BoroughDuel::Move Contact = Duel.Advance(CombatDt,Holding);
    if (bFoe && Duel.Action==Move::Dead && (Duel.Split || !bScavengerKit) && Before<.40f && Duel.Age>=.40f)
        BoroughSound::At(GetWorld(),BoroughSound::Cue::Fall,.5f,GetActorLocation());
    if (bFoe && (Duel.Action==Move::Quick || Duel.Action==Move::Heavy))
    {
        const float Windup=Duel.CurrentTiming().Windup;
        const bool Heavy=Duel.Action==Move::Heavy;
        const float Start=Windup-(Heavy?.145f:.11f);
        if (Before<Start && Duel.Age>=Start)
            BoroughSound::At(GetWorld(),BoroughSound::Cue::Club,Heavy?.62f:.44f,GetActorLocation());
        // A committed step in the facing direction. Sidestepping still works.
        const auto Step=[Windup](float Age){return FMath::SmoothStep(.44f,.98f,Age/Windup);};
        const float TravelCm=(Hound ? (Heavy?174.f:82.f) : (Heavy?63.f:49.f))*(Step(Duel.Age)-Step(Before));
        if (TravelCm>0 && Quarry->ActiveTarget())
        {
            const float Gap=FVector::Dist2D(Quarry->GetActorLocation(),GetActorLocation());
            FHitResult Hit;
            GetCharacterMovement()->SafeMoveUpdatedComponent(GetActorForwardVector()*
                FMath::Clamp(Gap-(Hound ? 148.f:103.f),0.f,TravelCm),GetActorQuat(),true,Hit);
        }
    }
    if (Duel.StartsSwing(Before,WasReleased))
    {
        using BoroughSound::Cue;
        constexpr Cue Swipes[]={Cue::Cut,Cue::Reverse,Cue::Point,Cue::Heavy,Cue::Rise};
        static_assert(UE_ARRAY_COUNT(Swipes)==int(BoroughDuel::Stroke::Count));
        BoroughSound::Play(GetWorld(),Weighty(Duel.Equipped) || Duel.Load()>.7f ? Cue::Heavy : Swipes[int(Duel.Blade)],.39f+.17f*Duel.Load());
    }
    if (!bFoe && EndStep>PreviousStep)
        StepIntoStrike((Duel.Action==Move::Idle ? EndStep : Duel.StepAt(Duel.Phase()))-PreviousStep);
    Connect(Contact);
    if (bFoe && Hound) { if (CombatDt>0 && PullTime<=0) Hunt(CombatDt); }
    else if (bFoe) { if (CombatDt>0 && PullTime<=0) Think(CombatDt); }
    else if (bToll || !FApp::IsUnattended() || FParse::Param(FCommandLine::Get(),TEXT("BoroughSmoke"))
        || FParse::Param(FCommandLine::Get(),TEXT("BoroughReel"))
        || FParse::Param(FCommandLine::Get(),TEXT("GaitTest"))
          || FParse::Param(FCommandLine::Get(),TEXT("WardrobePreview"))
          || FParse::Param(FCommandLine::Get(),TEXT("BoroughPreview")))
    {
        if (auto* PC = Cast<ABoroughController>(Controller))
        {
            ReadKeys(PC,Dt);
            FollowPlayer(Dt,PC->Settings.FollowMs);
            // Listen at the fighter's head. The camera can be several metres behind.
            PC->SetAudioListenerOverride(nullptr,GetActorLocation()+FVector(0,0,45),
                FRotator(0,PC->GetControlRotation().Yaw,0));
        }
    }
    Duel.Recover(Dt,GetVelocity().SizeSquared2D()>200.f*200.f);
    Fly(Dt);
    StepArrows(Dt);
    if (Clips.IsEmpty()) StepEffects(Dt);
    Pose(CombatDt);
}
