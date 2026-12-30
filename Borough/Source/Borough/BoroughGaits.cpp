#include "BoroughPlay.h"
#include "BoroughStills.h"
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
        if (Photos) BoroughStill(GetWorld(),Later,T,File);
    };
    const bool Film=FParse::Param(FCommandLine::Get(),TEXT("PortraitFilm"));
    if (Photos && (Film || FParse::Param(FCommandLine::Get(),TEXT("HeadPreview"))))
    {
        // Inspect the cooked skin, eye and strand shaders under the market
        // lighting. Keep the wardrobe light and the regular camera post pass.
        PC->bHints=false;
        Hero->Customize({},4);
        Hero->SetWardrobeView(PC,true);
        Hero->WardrobeZoom=Hero->WardrobeFrame=1.064f;
        auto* View=GetWorld()->SpawnActor<ACameraActor>();
        if (Film)
        {
            // A close portrait, then the actual player taking a few running
            // steps. Only the camera and input are scripted.
            PC->SetViewTarget(View);
            View->GetCameraComponent()->PostProcessSettings=Hero->Camera->PostProcessSettings;
            Later(2.94f,[this,PC](){Hero->SetWardrobeView(PC,false);});
            Later(3.92f,[Key](){Key(EKeys::W,true);Key(EKeys::LeftShift,true);});
            Later(5.18f,[Key](){Key(EKeys::W,false);Key(EKeys::LeftShift,false);});
            for (int32 Frame=0;Frame<225;Frame++)
            {
                const float T=(Frame+5.5f)/30.f;
                Later(T,[this,PC,View,Frame,T]()
                {
                    const bool Close=T<2.94f;
                    const float Heading=-45.f*FMath::SmoothStep(3.14f,3.54f,T)
                        +76.f*FMath::SmoothStep(4.41f,4.94f,T)-90.f*FMath::SmoothStep(5.91f,6.32f,T);
                    if (!Close) PC->SetControlRotation(FRotator(0,Heading,0));
                    const float Angle=Close ? 24.f-15.f*FMath::SmoothStep(.1f,2.9f,T)
                        : 152.f+29.f*FMath::SmoothStep(3.7f,5.84f,T);
                    if (Close) Hero->WardrobeAngle=180.f+Angle;
                    const FVector Center=Hero->GetActorLocation()+FVector(0,0,Close?74.:68.);
                    const FVector Offset=FRotator(Close?2.f:8.f,Angle,0.f).Vector()*(Close?96.:130.);
                    View->SetActorLocationAndRotation(Center+Offset,(-Offset).Rotation());
                    View->GetCameraComponent()->SetFieldOfView(Close?37.f:42.f);
                    if (Frame%3==0 || Hero->Eyes.Blink>.01f)
                        UE_LOG(LogTemp,Display,TEXT("Portrait %d lid %.3f gaze %.3f speed %.0f tips %.2f spin %.2f"),
                            Frame,Hero->Eyes.Blink,Hero->Eyes.Aim.X,Hero->GetVelocity().Size2D(),
                            Hero->Hair.Tips.Size(),Hero->Hair.Spin.Z);
                    FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Portrait%04d.png"),Frame),true,false);
                });
            }
            Later(7.85f,[](){FPlatformMisc::RequestExit(false);});
            return;
        }
        auto Turn=[this,PC,View](float Angle)
        {
            Hero->WardrobeAngle=180.f+Angle;
            auto* Lens=View->GetCameraComponent();
            Lens->PostProcessSettings=Hero->Camera->PostProcessSettings;
            Lens->SetFieldOfView(37.f);
            const FVector Pivot=Hero->GetActorLocation()+FVector(0,0,74);
            const FVector Offset=FRotator(3.f,Hero->GetActorRotation().Yaw+Angle,0.f).Vector()*107;
            View->SetActorLocationAndRotation(Pivot+Offset,(-Offset).Rotation());
            PC->SetViewTarget(View);
        };
        Later(.14f,[Turn](){Turn(29);});
        Shot(.70f,TEXT("HeadMarket.png"));
        Later(.94f,[Turn](){Turn(-56);});
        Shot(1.38f,TEXT("HeadProfile.png"));
        Later(1.61f,[Turn](){Turn(146);});
        Shot(2.12f,TEXT("HeadBack.png"));
        Later(2.40f,[](){FPlatformMisc::RequestExit(false);});
        return;
    }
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
    // Sample the live mesh, including after costume changes. A closed
    // eyelid should meet the bottom edge before it opens again.
    struct FReadings { float Lid=0,Look=0,Travel=0; };
    auto Face=MakeShared<FReadings>();
    for (int32 I=0;I<122;++I)
    {
        Later(.15f+I/30.f,[this,Face]()
        {
            const auto* Mesh=Hero->GetMesh();
            Face->Lid=FMath::Max(Face->Lid,Mesh->GetMorphTarget(TEXT("Blink")));
            Face->Look=FMath::Max(Face->Look,Mesh->GetMorphTarget(TEXT("LookLeft"))+Mesh->GetMorphTarget(TEXT("LookRight")));
            Face->Travel=FMath::Max(Face->Travel,float(Hero->Hair.Tips.Size()));
        });
    }
    Later(1.76f,[this,Face,Pass]()
    {
        *Pass &= Face->Lid>.95f && Face->Look>.15f && Hero->GetMesh()->GetMorphTarget(TEXT("Blink"))<.01f;
        UE_LOG(LogTemp,Display,TEXT("Gait eyelids %.3f gaze %.3f"),Face->Lid,Face->Look);
    });
    Later(4.32f,[Face,Pass]()
    {
        *Pass &= Face->Travel>1.75f && Face->Travel<4.66f;
        UE_LOG(LogTemp,Display,TEXT("Gait hair motion %.2f cm"),Face->Travel);
    });
    // Cross the +/-180 seam at a constant yaw rate. Hair should lag the
    // turn and settle back on the skull when the wearer stands still.
    Later(4.39f,[this,Pass]()
    {
        const double Dt=GetWorld()->GetDeltaSeconds();
        FBoroughHair Turn;
        const int32 Count=FMath::Max(1,FMath::RoundToInt(.4/Dt));
        for (int32 I=0;I<=Count;++I)
            Turn.Step(Dt,FVector::ZeroVector,FRotator::NormalizeAxis(142.+90.*I/Count),0);
        const double Lag=Turn.Spin.Z;
        for (int32 I=0;I<Count*2;++I) Turn.Step(Dt,FVector::ZeroVector,-128,0);
        *Pass &= Lag < -1.48 && Lag > -2.05 && FMath::Abs(Turn.Spin.Z)<.005;
        UE_LOG(LogTemp,Display,TEXT("Gait hair turn %.3f settled %.4f"),Lag,Turn.Spin.Z);
    });
    Later(.10f,[Key](){Key(EKeys::Three,true);Key(EKeys::W,true);});
    Later(.22f,[Key](){Key(EKeys::Three,false);});
    Take(TEXT("Promenade"),.53f,1.21f,132,false);
    Shot(1.16f,TEXT("MarketWalk.png"));
    Later(1.76f,[this,Pass]()
    {
        *Pass &= Hero->GetMesh()->GetMorphTarget(TEXT("Relax"))>.99f;
        *Pass &= Hero->GetMesh()->GetMorphTarget(TEXT("CurlR"))>.12f;
        for (int32 I=0;I<Hero->Outfits.Num();I++)
            for (FName Name : {FName(TEXT("BowGrip")),FName(TEXT("Relax")),FName(TEXT("StringHand")),
                FName(TEXT("HaftGrip")),FName(TEXT("ShieldGrip")),FName(TEXT("CurlR")),FName(TEXT("CurlL")),
                FName(TEXT("OpenL")),FName(TEXT("OpenR"))})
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
    Later(4.55f,[this,Key,Photos]()
    {
        Key(EKeys::LeftShift,false);
        Arrival=0;
        RestartDuel(false);
        if (Photos)
        {
            for (auto& Enemy:Hero->Foes) Enemy->SetActorTickEnabled(false);
        }
        else SetFoes(false);
        Hero->ResetAt(FVector(-1200,0,0),0,false);
    });
    Take(TEXT("Jog"),5.03f,.91f,385,true);
    Shot(5.58f,TEXT("InkHints.png"));
    Later(6.07f,[Key](){Key(EKeys::LeftControl,true);});
    Take(TEXT("March"),6.52f,1.04f,175,false);
    Later(7.68f,[Key](){Key(EKeys::LeftControl,false);Key(EKeys::W,false);});
    Later(7.94f,[this,Pass]()
    {
        SetFoes(false); // Leave the path clear for both carry tests.
        *Pass &= Hero->GetMesh()->GetMorphTarget(TEXT("BowGrip"))>.99f &&
            Hero->GetMesh()->GetMorphTarget(TEXT("OpenR"))>.99f &&
            Hero->GetMesh()->GetMorphTarget(TEXT("Relax"))<.01f;
    });
    // Measure the actual imported grips after animation and IK, in character
    // space so the capsule's travel does not count as weapon swing.
    auto CheckHand=[this,Pass](bool Bow,bool Heavy)
    {
        const auto* Mesh=Hero->GetMesh();
        const auto Left=Mesh->GetSocketTransform(Bow?TEXT("bow"):TEXT("shield"));
        const auto Hand=Mesh->GetSocketTransform(TEXT("hand_l"));
        const auto Hilt=Mesh->GetSocketTransform(TEXT("blade"));
        const auto Wrist=Mesh->GetSocketTransform(TEXT("hand_r"));
        const double A=FVector::DotProduct(Hand.GetRotation().GetAxisY(),Left.GetRotation().GetAxisZ());
        const double B=FVector::DotProduct(Wrist.GetRotation().GetAxisY(),Hilt.GetRotation().GetAxisY());
        *Pass &= A>.999 && (Bow || B>.999);
        *Pass &= Hand.TransformPosition(FVector(0,1,-5)).Equals(Left.GetLocation(),.14);
        if (!Bow) *Pass &= Wrist.TransformPosition(FVector(0,1,-5)).Equals(Hilt.GetLocation(),.14);
        *Pass &= Mesh->GetMorphTarget(TEXT("HaftGrip"))==(Heavy?1.f:0.f);
        UE_LOG(LogTemp,Display,TEXT("Gait grip look %d left %.4f right %.4f heavy %d ok %d"),Hero->Look,A,B,Heavy,*Pass);
    };
    Later(8.15f,[CheckHand](){CheckHand(true,false);});
    Later(8.95f,[Key](){Key(EKeys::RightMouseButton,true);Key(EKeys::LeftMouseButton,true);});
    Later(9.49f,[this,Pass,CheckHand](){
        *Pass &= Hero->GetMesh()->GetMorphTarget(TEXT("StringHand"))>.98f;
        CheckHand(true,false);
    });
    Later(9.98f,[Key](){Key(EKeys::LeftMouseButton,false);Key(EKeys::RightMouseButton,false);});
    Later(10.72f,[Key](){Key(EKeys::One,true);});
    Later(10.81f,[Key](){Key(EKeys::One,false);});
    auto CheckCarry=[this,Later,Pass,CheckHand](float Start,bool Heavy)
    {
        auto Bounds=MakeShared<FBox>(ForceInit);
        auto Bend=MakeShared<double>(0.);
        for(int I=0;I<50;I++)
            Later(Start+I/60.f,[this,Bounds,Bend](){
                const auto* Mesh=Hero->GetMesh();
                *Bounds+=Mesh->GetComponentTransform().InverseTransformPosition(Mesh->GetSocketLocation(TEXT("blade")));
                const auto Wrist=Mesh->GetSocketTransform(TEXT("hand_r"));
                const auto Back=(Mesh->GetSocketLocation(TEXT("fore_r"))-Wrist.GetLocation()).GetSafeNormal();
                const double Alignment=FVector::DotProduct(Back,Wrist.GetRotation().GetAxisZ());
                *Bend=FMath::Max(*Bend,FMath::RadiansToDegrees(FMath::Acos(Alignment)));
            });
        Later(Start+.88f,[this,Bounds,Bend,Heavy,Pass,CheckHand](){
            const FVector Travel=Bounds->GetSize();
            *Pass &= Travel.Y<8 && Travel.Z<8 && Travel.X<6 && Travel.Y>1 && *Bend<50 &&
                Hero->GetVelocity().Size2D()>120;
            UE_LOG(LogTemp,Display,TEXT("Gait carry heavy %d excursion %s peak wrist bend %.1f"),Heavy,*Travel.ToString(),*Bend);
            CheckHand(false,Heavy);
        });
    };
    Later(11.13f,[Key](){Key(EKeys::W,true);});
    CheckCarry(11.61f,false);
    Later(12.56f,[Key](){Key(EKeys::W,false);});
    Later(12.83f,[this](){Hero->Wear(5);});
    Later(13.16f,[CheckHand](){CheckHand(false,false);});
    Later(13.34f,[Key](){Key(EKeys::Two,true);Key(EKeys::W,true);Key(EKeys::LeftControl,true);});
    Later(13.42f,[Key](){Key(EKeys::Two,false);});
    CheckCarry(13.86f,true);
    Later(14.86f,[this,Key](){Key(EKeys::W,false);Key(EKeys::LeftControl,false);Key(EKeys::X,true);});
    Later(14.97f,[this,Key](){Key(EKeys::X,false);Hero->Wear(6);});
    Later(15.28f,[this,CheckHand,Pass](){
        *Pass &= Hero->Duel.Equipped==BoroughDuel::Weapon::Hammer;
        CheckHand(false,true);
    });
    Later(15.49f,[this,Key](){EnterMarket();Hero->Wear(5);Key(EKeys::W,true);});
    auto Flex=MakeShared<FBox2D>(ForceInit);
    for (int I=0;I<32;I++)
        Later(16.27f+I/40.f,[this,Pass,Flex](){
            const auto* Mesh=Hero->GetMesh();
            *Pass &= Mesh->GetMorphTarget(TEXT("Relax"))>.99f;
            *Flex+=FVector2D(Mesh->GetMorphTarget(TEXT("CurlL")),Mesh->GetMorphTarget(TEXT("CurlR")));
        });
    Later(17.16f,[Pass,Flex](){
        const auto Range=Flex->GetSize();
        *Pass &= Range.X>.25 && Range.Y>.25 && Flex->Min.GetMin()>.1 && Flex->Max.GetMax()<1.;
        UE_LOG(LogTemp,Display,TEXT("Gait free fingers swing %.3f %.3f"),Range.X,Range.Y);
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
        Later(8.f,[Close](){Close({107,197,6},30,59);});
        Shot(8.43f,TEXT("Veil.png"));
        Later(8.51f,[Close](){Close({128,-137,3},12,53);});
        Shot(8.86f,TEXT("Riser.png"));
        Later(8.96f,[Close](){Close({131,-189,5},49,64);});
        Shot(9.31f,TEXT("Archer.png"));
        Later(9.36f,[Close](){Close({96,179,8},50,61);});
        Shot(9.54f,TEXT("BowDraw.png"));
        Later(10.84f,[Close](){Close({166,126,6},25,61);});
        Shot(11.02f,TEXT("SwordHand.png"));
        Later(11.93f,[Close](){Close({110,271,3},-5,68);});
        Shot(11.98f,TEXT("SwordRun.png"));
        Later(12.66f,[Close](){Close({-134,121,11},24,62);});
        Shot(12.74f,TEXT("DuelistBack.png"));
        Later(13.01f,[Close](){Close({52,105,4},-4,56);});
        Shot(13.19f,TEXT("BareGrip.png"));
        Later(14.19f,[Close](){Close({85,251,5},-4,67);});
        Shot(14.27f,TEXT("AxeCarry.png"));
        Later(15.09f,[Close](){Close({41,127,-7},4,57);});
        Shot(15.32f,TEXT("HammerGrip.png"));
        Later(16.76f,[Close](){Close({55,256,-4},-4,66);});
        Shot(16.83f,TEXT("Stroll.png"));
        Later(17.02f,[Close](){Close({-78,99,-4},-15,54);});
        Shot(17.12f,TEXT("LooseHand.png"));
    }
    Later(17.42f,[](){FPlatformMisc::RequestExit(false);});
}
#endif
