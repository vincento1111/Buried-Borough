#include "BoroughPlay.h"
#if !UE_BUILD_SHIPPING
#include "BoroughSound.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "TimerManager.h"
#include "UnrealClient.h"

// Optional QA capture. The packaged game receives local controller inputs only.
// Use -BoroughReel -ImpactReel -UseFixedTimeStep -fps=40.
void ABoroughMode::CaptureImpact()
{
    auto* PC=GetWorld()->GetFirstPlayerController();
    // Review just the two spell shots on slower software renderers. Preserve
    // the whole take's audio and only replace the affected camera angles.
    const bool Ranger=FParse::Param(FCommandLine::Get(),TEXT("ReviewRanger"));
    const bool Review=FParse::Param(FCommandLine::Get(),TEXT("ReviewSpells"));
    if (Ranger && ReelFrame==24) { Hero->Equip(BoroughDuel::Weapon::Hammer); ReelFrame=24+260; }
    if (Review && ReelFrame==24) ReelFrame=24+113;
    if (Review && ReelFrame==24+151)
    {
        Hero->Equip(BoroughDuel::Weapon::Hammer);
        ReelFrame=24+260;
    }
    const int Frame=ReelFrame++-24;
    BoroughSound::RenderFrame(GetWorld(),Frame);
    auto Tap=[&](int At,FKey Key,int Length=3)
    {
        if (Frame==At || Frame==At+Length)
            PC->InputKey(FInputKeyEventArgs(nullptr,FInputDeviceId::CreateFromInternalId(0),Key,
                Frame==At?IE_Pressed:IE_Released,Frame==At?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    auto Stage=[&](int At,int Separation,int Angle,float Radius,float Height,bool Live=false)
    {
        if (Frame!=At) return;
        if (bInMarket) { Arrival=0; RestartDuel(false); }
        Hero->ResetAt(FVector(-1110,-120,0),0,false);
        Scavenger->ResetAt(FVector(-1110+Separation,-120,0),180,false);
        Scavenger->Pause=8;
        PC->SetControlRotation(FRotator(-6,-FMath::RadiansToDegrees(FMath::Asin(52./Separation)),0));
        if (Live) { PC->SetViewTarget(Hero); return; }
        auto* View=GetWorld()->SpawnActor<ACameraActor>();
        View->GetCameraComponent()->SetFieldOfView(51);
        const FVector Center(-1110+.47*Separation,-120,105);
        const FVector Offset=FRotator(0,Angle,0).Vector()*Radius+FVector(0,0,Height);
        View->SetActorLocationAndRotation(Center+Offset,(-Offset).Rotation());
        PC->SetViewTarget(View);
    };
    if (FParse::Param(FCommandLine::Get(),TEXT("ScavengerViews")))
    {
        Stage(-19,425,135,800,48);
        if (Frame>=-17)
        {
            const FVector Pivot=Scavenger->GetActorLocation()+FVector(0,0,Frame>=9 ? 55:6);
            const FVector Offset=FRotator(0,Frame>=9 ? 161 : 144,0).Vector()*(Frame>=9 ? 184:404)+FVector(0,0,19);
            PC->GetViewTarget()->SetActorLocationAndRotation(Pivot+Offset,(-Offset).Rotation());
        }
        if (Frame==2 || Frame==8 || Frame==15)
            FScreenshotRequest::RequestScreenshot(Frame==2 ? TEXT("Leather.png") : Frame==8 ? TEXT("Plate.png") : TEXT("Mask.png"),true,false);
        if (Frame==3) Scavenger->ShowPlate(true);
        if (Frame==17) { FPlatformMisc::RequestExit(false); return; }
        GetWorldTimerManager().SetTimerForNextTick(this,&ABoroughMode::CaptureImpact);
        return;
    }
    Stage(-19,147,106,586,54);
    Tap(-15,EKeys::One);
    Tap(6,EKeys::LeftMouseButton);
    Tap(20,EKeys::LeftMouseButton);
    Tap(49,EKeys::F);
    Stage(80,473,120,666,46);
    Tap(85,EKeys::E);
    Stage(113,504,125,695,84);
    Tap(114,EKeys::Two);
    Tap(121,EKeys::F);
    Tap(149,EKeys::Q);
    Stage(181,153,95,576,66);
    Tap(183,EKeys::X);
    Tap(189,EKeys::LeftMouseButton);
    Stage(226,463,130,670,77);
    Tap(231,EKeys::E);
    Stage(260,515,118,702,47);
    Tap(262,EKeys::Three);
    Tap(269,EKeys::F);
    Stage(310,717,0,0,0,true);
    if (Review && Frame>=310 && !Ranger)
    {
        if (Frame==315) FScreenshotRequest::RequestScreenshot(TEXT("RangerHUD.png"),true,false);
        if (Frame==316) EnterMarket();
        if (Frame==321) PC->SetControlRotation(FRotator(3,105,0));
        if (Frame==326) FScreenshotRequest::RequestScreenshot(TEXT("Pivot.png"),true,false);
        if (Frame==348) FScreenshotRequest::RequestScreenshot(TEXT("BowMarket.png"),true,false);
        if (Frame>=350) { FPlatformMisc::RequestExit(false); return; }
        GetWorldTimerManager().SetTimerForNextTick(this,&ABoroughMode::CaptureImpact);
        return;
    }
    Tap(317,EKeys::Q);
    Stage(362,143,99,703,156);
    Tap(364,EKeys::Two);
    if (Frame==367) { Preset=1; ApplyPreset(); }
    Tap(371,EKeys::LeftMouseButton);
    Tap(391,EKeys::LeftMouseButton);
    if (Frame>=0 && Frame<440 && !FParse::Param(FCommandLine::Get(),TEXT("SoundCheck")))
        FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Motion%04d.png"),Frame),true,false);
    if (Frame>=442)
    {
        UE_LOG(LogTemp,Display,TEXT("Borough live finish %d health %.0f"),
            Scavenger->Duel.Split,Scavenger->Duel.Life);
        if (!Ranger) BoroughSound::SavePreview(GetWorld());
        FPlatformMisc::RequestExit(false);
        return;
    }
    GetWorldTimerManager().SetTimerForNextTick(this,&ABoroughMode::CaptureImpact);
}
#endif
