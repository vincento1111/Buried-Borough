#include "BoroughPlay.h"
#if !UE_BUILD_SHIPPING
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "InputKeyEventArgs.h"
#include "TimerManager.h"
#include "UnrealClient.h"

// Measure the evaluated, blended skeleton on the moving player, after FBX
// import and animation compression. All heights and widths are centimetres.
void ABoroughMode::TestGaits(bool Photos)
{
    auto* PC=CastChecked<ABoroughController>(Hero->Controller);
    PC->Settings.Distance=254;
    PC->Settings.Fov=73;
    PC->bHints=true;
    auto Pass=MakeShared<bool>(Hero->Camera->PostProcessSettings.WeightedBlendables.Array.Num()==1);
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
        if (Photos) Later(T,[File](){FScreenshotRequest::RequestScreenshot(File,true,false);});
    };
    struct FStride
    {
        double Speed=0,Width=0,Peak=-100,Low=100;
        int32 Frames=0,Flight=0,Support=0;
    };
    auto Take=[&](const TCHAR* Name,float Start,float Length,double Speed,bool Run)
    {
        auto Values=MakeShared<FStride>();
        for (int32 I=0;I<Length*60;I++)
        {
            Later(Start+I/60.f,[this,Values]()
            {
                auto* Mesh=Hero->GetMesh();
                auto L=Mesh->GetSocketTransform(TEXT("foot_l"),RTS_Component);
                auto R=Mesh->GetSocketTransform(TEXT("foot_r"),RTS_Component);
                auto Sole=[](const FTransform& Boot)
                {
                    return FMath::Min(Boot.TransformPosition(FVector(0,20,-9)).Z,
                                      Boot.TransformPosition(FVector(0,-8,-9)).Z);
                };
                const double Clearance=FMath::Min(Sole(L),Sole(R));
                Values->Low=FMath::Min(Values->Low,Clearance);
                Values->Peak=FMath::Max(Values->Peak,Clearance);
                Values->Width+=FMath::Abs(L.GetLocation().X-R.GetLocation().X);
                Values->Speed+=Hero->GetVelocity().Size2D();
                Values->Flight+=Clearance>3;
                Values->Support+=Clearance<1.6;
                ++Values->Frames;
            });
        }
        Later(Start+Length+.048f,[Values,Pass,Name,Speed,Run]()
        {
            const double Count=FMath::Max(1,Values->Frames);
            const double Pace=Values->Speed/Count,Width=Values->Width/Count;
            UE_LOG(LogTemp,Display,TEXT("Gait %s speed %.1f width %.2f sole %.2f to %.2f cm airborne %.0f%% support %.0f%%"),
                Name,Pace,Width,Values->Low,Values->Peak,100*Values->Flight/Count,100*Values->Support/Count);
            *Pass &= FMath::Abs(Pace-Speed)<4 && Width>7 && Width<16 && Values->Support>Count*.24
                && (Run ? Values->Flight>Count*.12 && Values->Peak>6 : Values->Peak<3.);
        });
    };
    Later(.10f,[Key](){Key(EKeys::Three,true);Key(EKeys::W,true);});
    Later(.22f,[Key](){Key(EKeys::Three,false);});
    Take(TEXT("Promenade"),.53f,1.21f,132,false);
    Shot(1.16f,TEXT("MarketWalk.png"));
    Later(1.76f,[this,Pass]()
    {
        *Pass &= Hero->GetMesh()->GetMorphTarget(TEXT("Relax"))>.99f;
        for (int32 I=0;I<5;I++)
            for (FName Name : {FName(TEXT("BowGrip")),FName(TEXT("Relax")),FName(TEXT("StringHand"))})
                *Pass &= Hero->Outfits[I]->FindMorphTarget(Name)!=nullptr;
    });
    Later(1.86f,[Key](){Key(EKeys::LeftControl,true);});
    Take(TEXT("TownJog"),2.28f,.8f,385,true);
    Later(3.2f,[this,Key]()
    {
        EnterMarket();
        Key(EKeys::LeftControl,false);
        Key(EKeys::LeftShift,true);
    });
    Take(TEXT("TownSprint"),3.64f,.79f,640,true);
    Later(4.55f,[this,Key]()
    {
        Key(EKeys::LeftShift,false);
        Arrival=0;
        RestartDuel(false);
        SetFoes(false);
        Hero->ResetAt(FVector(-1200,0,0),0,false);
    });
    Take(TEXT("Jog"),5.03f,.91f,385,true);
    Shot(5.58f,TEXT("InkHints.png"));
    Later(6.07f,[Key](){Key(EKeys::LeftControl,true);});
    Take(TEXT("March"),6.52f,1.04f,175,false);
    Later(7.68f,[Key](){Key(EKeys::LeftControl,false);Key(EKeys::W,false);});
    Later(7.94f,[this,Pass]()
    {
        *Pass &= Hero->GetMesh()->GetMorphTarget(TEXT("BowGrip"))>.99f &&
            Hero->GetMesh()->GetMorphTarget(TEXT("StringHand"))>.99f &&
            Hero->GetMesh()->GetMorphTarget(TEXT("Relax"))<.01f;
        UE_LOG(LogTemp,Display,TEXT("Gait test %s"),*Pass ? TEXT("PASS"):TEXT("FAIL"));
    });
    if (Photos)
    {
        auto* View=GetWorld()->SpawnActor<ACameraActor>();
        auto Close=[this,PC,View](FVector Offset,float Z,float Fov)
        {
            PC->bHints=false;
            auto* Lens=View->GetCameraComponent();
            Lens->PostProcessSettings=Hero->Camera->PostProcessSettings;
            Lens->SetFieldOfView(Fov);
            const FVector Pivot=Hero->GetActorLocation()+FVector(0,0,Z);
            View->SetActorLocationAndRotation(Pivot+Offset,(-Offset).Rotation());
            PC->SetViewTarget(View);
        };
        Later(8.f,[Close](){Close({99,174,2},14,58);});
        Shot(8.43f,TEXT("Veil.png"));
        Later(8.51f,[Close](){Close({124,-114,2},19,43);});
        Shot(8.86f,TEXT("Riser.png"));
        Later(8.95f,[Key](){Key(EKeys::RightMouseButton,true);Key(EKeys::LeftMouseButton,true);});
        Shot(9.58f,TEXT("Archer.png"));
        Later(9.69f,[Key](){Key(EKeys::LeftMouseButton,false);Key(EKeys::RightMouseButton,false);});
        Later(10.49f,[Key,Close](){Key(EKeys::One,true);Close({160,142,8},15,51);});
        Later(10.58f,[Key](){Key(EKeys::One,false);});
        Shot(11.02f,TEXT("SwordHand.png"));
        Later(11.19f,[this,Key](){EnterMarket();Key(EKeys::Three,true);});
        Later(11.32f,[Key,Close](){Key(EKeys::Three,false);Close({68,199,0},-6,58);Key(EKeys::W,true);});
        Later(12.f,[Close](){Close({66,211,0},-6,58);});
        Shot(12.04f,TEXT("Stroll.png"));
    }
    Later(Photos ? 12.35f:8.1f,[](){FPlatformMisc::RequestExit(false);});
}
#endif
