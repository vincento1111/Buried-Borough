#include "BoroughPlay.h"
#include "BoroughSound.h"
#include "TollStreet.h"
#include "Camera/CameraComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputKeyEventArgs.h"
#include "TimerManager.h"
#include "UnrealClient.h"

void ABoroughMode::StartToll()
{
    bFirstToll=true;
    bInMarket=false;
    bSolo=true;
    auto* World=GetWorld();
    auto* Street=World->SpawnActor<ATollStreet>();
    FActorSpawnParameters Opts;
    Opts.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    Hero=World->SpawnActor<ABoroughPawn>(FVector(0,-86,93),FRotator::ZeroRotator,Opts);
    Scavenger=World->SpawnActor<ABoroughPawn>(FVector(326,213,93),FRotator::ZeroRotator,Opts);
    Hero->bToll=Scavenger->bToll=true;
    Hero->Prepare(BoroughDuel::Role::Player);
    Scavenger->Prepare(BoroughDuel::Role::Scavenger,Hero);
    Hero->Foes.Add(Scavenger);
    auto* Player=CastChecked<ABoroughController>(World->GetFirstPlayerController());
    Player->Settings.Load();
    Player->Possess(Hero);
    if (!FApp::IsUnattended())
    {
        Player->SetInputMode(FInputModeGameOnly());
        Player->bShowMouseCursor=false;
    }
    Street->Follow(Hero,Scavenger);
    ResetToll();
    checkf(Street->Ready(),TEXT("Incomplete First Toll assets"));
#if !UE_BUILD_SHIPPING
    const bool Photos=FParse::Param(FCommandLine::Get(),TEXT("TollPreview"));
    if (Photos || FParse::Param(FCommandLine::Get(),TEXT("TollTest"))) TestToll(Photos);
#endif
}

void ABoroughMode::ResetToll()
{
    auto* PC=CastChecked<ABoroughController>(GetWorld()->GetFirstPlayerController());
    Hero->ResetAt(FVector(0,-86,0),0,false);
    Hero->bInTown=false;
    Hero->Arm->TargetArmLength=PC->Settings.Distance;
    Hero->Arm->SocketOffset=FVector(0,83,0);
    Hero->Arm->TargetOffset=FVector(0,0,4);
    Hero->Camera->SetFieldOfView(PC->Settings.Fov);
    PC->SetControlRotation(FRotator(.25,0,0));
    PC->bSkipLook=true;
    Scavenger->ResetAt(FVector(326,213,0),-108,false);
    Scavenger->Duel.Armor=2;
    BoroughSound::Play(GetWorld(),BoroughSound::Cue::Bell,.21f);
}

#if !UE_BUILD_SHIPPING
void ABoroughMode::TestToll(bool Photos)
{
    auto* PC=CastChecked<ABoroughController>(Hero->Controller);
    PC->Settings.Distance=260;
    PC->Settings.Fov=75;
    PC->Settings.bSpaceDodges=false;
    PC->bHints=false;
    ResetToll();
    auto Pass=MakeShared<bool>(Scavenger->Hound && Hero->Clips.Num()>30);
    auto Later=[this](float T,TFunction<void()> Task)
    {
        FTimerHandle Handle;
        GetWorldTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(this,[Task](){Task();}),T,false);
    };
    auto Key=[PC](FKey K,bool Down)
    {
        PC->InputKey(FInputKeyEventArgs(nullptr,FInputDeviceId::CreateFromInternalId(0),K,Down?IE_Pressed:IE_Released,
            Down?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    auto Shot=[&](float T,const TCHAR* File)
    {
        if(Photos) Later(T,[File](){FScreenshotRequest::RequestScreenshot(File,true,false);});
    };
    Later(.5,[this,Pass](){
        UE_LOG(LogTemp,Display,TEXT("Toll opening eye %s blade %s awake %d"),
            *Hero->Camera->GetComponentLocation().ToString(),*Hero->TipPosition().ToString(),Scavenger->bAwake);
        *Pass &= !Scavenger->bAwake && Hero->GetActorLocation().Z>87;
    });
    const bool TestOnly=!Photos;
    const bool Film=Photos && FParse::Param(FCommandLine::Get(),TEXT("TollFilm"));
    if (Film)
    {
        Photos=false;
        // A 30 Hz fixed-step take from the actual chase camera. The inputs,
        // damage and simulation remain the same as the headless playtest.
        for (int Frame=0;Frame<270;++Frame)
            // Schedule midway between fixed ticks so rounding cannot map two
            // requests to the same viewport update.
            Later((Frame+5.5f)/30.f,[Frame](){
                FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Toll%04d.png"),Frame),true,false);
            });
    }
    else
    {
        Shot(.63,TEXT("FirstToll.png"));
        Later(.72,[=](){Key(EKeys::C,true);});
        Later(.82,[this,PC](){Hero->OrbitDistance=127;Hero->Arm->SocketOffset.Z=37;
            PC->SetControlRotation(FRotator(2,157,0));});
        Shot(1.13,TEXT("Duelist.png"));
        Later(1.17,[=](){Key(EKeys::C,false);});
    }
    Later(1.32,[=](){Key(EKeys::MiddleMouseButton,true);});
    Later(1.41,[=](){Key(EKeys::MiddleMouseButton,false);Key(EKeys::W,true);Key(EKeys::LeftShift,true);});
    Shot(1.79,TEXT("Rush.png"));
    Later(1.82,[=,this](){
        Key(EKeys::W,false);Key(EKeys::LeftShift,false);
        UE_LOG(LogTemp,Display,TEXT("Toll approach locked %d aggro %d range %.2f"),Hero->HasFocus(),Scavenger->bAwake,
            FVector::Dist2D(Hero->GetActorLocation(),Scavenger->GetActorLocation()));
        *Pass &= Hero->HasFocus() && Scavenger->bAwake;
    });
    Shot(2.28,TEXT("Crouch.png"));
    Shot(2.54,TEXT("Pounce.png"));
    Later(3.41,[=,this](){
        UE_LOG(LogTemp,Display,TEXT("Toll bite %.1f"),Hero->Duel.Life);
        *Pass &= Hero->Duel.Life<100;
        Key(EKeys::LeftMouseButton,true);
    });
    Later(3.55,[=](){Key(EKeys::LeftMouseButton,false);});
    Shot(3.62,TEXT("Riposte.png"));
    Later(4.13,[=,this](){
        UE_LOG(LogTemp,Display,TEXT("Toll slash %.1f"),Scavenger->Duel.Life);
        *Pass &= Scavenger->Duel.Life<Scavenger->MaxLife;
        Key(EKeys::E,true);
    });
    Later(4.33,[=](){Key(EKeys::E,false);});
    Shot(4.51,TEXT("Sparks.png"));
    if (Film || TestOnly)
    {
        Later(4.8,[=](){Key(EKeys::D,true);});
        Later(4.93,[=](){Key(EKeys::LeftAlt,true);});
        Later(5.04,[=](){Key(EKeys::LeftAlt,false);});
        Later(5.57,[=](){Key(EKeys::D,false);Key(EKeys::RightMouseButton,true);});
        Later(6.14,[=](){Key(EKeys::RightMouseButton,false);Key(EKeys::LeftMouseButton,true);});
        Later(6.24,[=](){Key(EKeys::LeftMouseButton,false);});
        Later(6.54,[=](){Key(EKeys::LeftMouseButton,true);});
        Later(6.66,[=](){Key(EKeys::LeftMouseButton,false);});
        Later(7.21,[=](){Key(EKeys::S,true);Key(EKeys::LeftAlt,true);});
        Later(7.32,[=](){Key(EKeys::LeftAlt,false);});
        Later(7.76,[=](){Key(EKeys::S,false);Key(EKeys::E,true);});
        Later(8.13,[=](){Key(EKeys::E,false);});
        Later(8.67,[=](){Key(EKeys::RightMouseButton,true);});
        Later(9.18,[=](){Key(EKeys::RightMouseButton,false);});
    }
    if (TestOnly)
    {
        // Check the death pose and collision restoration independently of the
        // attack timings above. The capture uses normal combat damage only.
        Later(9.34,[this](){
            ResetToll();
            Scavenger->Duel.Life=1.f;
            Scavenger->ReceiveStrike(Hero,BoroughDuel::Attack(BoroughDuel::Kind::Sword),Hero->GetActorLocation(),
                Hero->GetActorForwardVector(),Scavenger->GetActorLocation());
        });
        Later(10.17,[this,Pass](){
            *Pass &= !Scavenger->ActiveTarget() && Scavenger->Duel.Action==BoroughDuel::Move::Dead &&
                Scavenger->Hound->GetSocketLocation(TEXT("ribs")).Z<80;
        });
    }
    const float Restart=TestOnly?10.24f:Film?9.34f:4.96f;
    Later(Restart,[=](){Key(EKeys::R,true);});
    Later(Restart+.09f,[=](){Key(EKeys::R,false);});
    Later(Restart+.36f,[=,this](){
        *Pass &= !Scavenger->bAwake && Hero->Duel.Life==100 && Scavenger->Duel.Life==Scavenger->MaxLife && !Hero->HasFocus();
        *Pass &= Scavenger->ActiveTarget() && Scavenger->Hound->GetSocketLocation(TEXT("ribs")).Z>82;
        UE_LOG(LogTemp,Display,TEXT("Toll encounter %s"),*Pass?TEXT("PASS"):TEXT("FAIL"));
        FPlatformMisc::RequestExit(false);
    });
}
#endif
