#include "BoroughPlay.h"
#if !UE_BUILD_SHIPPING
#include "BoroughSound.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "InputCoreTypes.h"
#include "InputKeyEventArgs.h"
#include "TimerManager.h"
#include "UnrealClient.h"

using BoroughDuel::Move;
using BoroughDuel::Weapon;

void ABoroughMode::RunGroupTest(bool Prior)
{
    auto* PC=GetWorld()->GetFirstPlayerController();
    auto OK=MakeShared<bool>(Prior);
    auto Expect=[=](const TCHAR* Name,bool Passed)
    {
        UE_LOG(LogTemp,Display,TEXT("Borough group %s %d"),Name,Passed);
        *OK &= Passed;
    };
    auto At=[this](float Time,TFunction<void()> Task)
    {
        FTimerHandle Handle;
        GetWorldTimerManager().SetTimer(Handle,FTimerDelegate::CreateWeakLambda(this,[Task](){Task();}),Time,false);
    };
    auto Tap=[=](float Time,FKey Key,float Duration=.08f)
    {
        auto Input=[=](bool Down)
        {
            PC->InputKey(FInputKeyEventArgs(nullptr,FInputDeviceId::CreateFromInternalId(0),Key,
                Down?IE_Pressed:IE_Released,Down?1.f:0.f,false,FPlatformTime::Cycles64()));
        };
        At(Time,[=](){Input(true);});
        At(Time+Duration,[=](){Input(false);});
    };
    bPlate=false;
    Preset=0;
    Arrival=0;
    RestartDuel(false);
    Expect(TEXT("earlier tests"),Prior);
    Expect(TEXT("solo"),LivingFoes()==1);
    Tap(.12f,EKeys::G);
    auto* Raider=Hero->Foes[1].Get();
    auto* Bow=Hero->Foes[2].Get();
    auto* Mage=Hero->Foes[3].Get();
    auto Stage=[=,this](Weapon W)
    {
        Hero->Equip(W);
        Hero->ResetAt(FVector(-770,0,0),0,false);
        for (int I=0;I<Hero->Foes.Num();++I)
        {
            auto* P=Hero->Foes[I].Get();
            P->ResetAt(FVector(580,190*I,0),180,false);
            P->SetActorTickEnabled(false);
        }
    };
    At(.30f,[=,this]()
    {
        Expect(TEXT("G"),!bSolo && LivingFoes()==4);
        Expect(TEXT("hardened defenders"),Scavenger->MaxLife==170 && Raider->MaxLife==126 &&
            Bow->MaxLife==88 && Mage->MaxLife==96);
        for (const auto& Foe:Hero->Foes)
            Expect(Foe->EnemyName(),Foe->bScavengerKit && Foe->IsActorTickEnabled() && !Foe->bAwake && Foe->GetActorEnableCollision());
        Stage(Weapon::Sword);
        Scavenger->ResetAt(FVector(-646,-49,0),180,false);
        Raider->ResetAt(FVector(-646,49,0),180,false);
    });
    Tap(.42f,EKeys::LeftMouseButton);
    At(1.f,[=,this]()
    {
        UE_LOG(LogTemp,Display,TEXT("Borough arc %.1f %.1f"),Scavenger->Duel.Life,Raider->Duel.Life);
        Expect(TEXT("one per arc"),Scavenger->Duel.Life==Scavenger->MaxLife-16 && Raider->Duel.Life==Raider->MaxLife-16);
        Expect(TEXT("rally"),Mage->bAwake && Bow->bAwake);
        Stage(Weapon::Sword);
        for (int I=0;I<4;++I)
            Hero->Foes[I]->ResetAt(FVector(-770,0,0)+FRotator(0,90*I,0).Vector()*185,180,false);
    });
    Tap(1.11f,EKeys::F,.57f);
    At(1.46f,[=,this](){ Expect(TEXT("windup"),Hero->Duel.Load()>.23f && Hero->Duel.Mana>38 && Scavenger->Duel.Life==Scavenger->MaxLife); });
    At(1.97f,[=,this]()
    {
        for (const auto& Foe:Hero->Foes) Expect(TEXT("charged pulse"),Foe->MaxLife-Foe->Duel.Life>=34);
        Expect(TEXT("mana cost"),Hero->Duel.Mana<34);
        Stage(Weapon::Sword);
        Raider->ResetAt(FVector(-638,0,0),180,false);
    });
    Tap(2.12f,EKeys::LeftMouseButton,.69f);
    At(2.52f,[=,this](){Expect(TEXT("pre-hit"),Hero->Duel.Load()>.33f && Raider->Duel.Life==Raider->MaxLife);});
    At(3.13f,[=,this]()
    {
        Expect(TEXT("full swing"),Raider->Duel.Life<Raider->MaxLife-28 && Raider->Duel.BleedStacks==1);
        Stage(Weapon::Bow);
        Mage->ResetAt(FVector(-212,0,0),180,false);
        PC->SetControlRotation(FRotator(-6,-5.35,0));
    });
    Tap(3.30f,EKeys::LeftMouseButton,.66f);
    At(4.36f,[=,this]()
    {
        Expect(TEXT("strong arrow"),Mage->Duel.Life<Mage->MaxLife-37 && Scavenger->Duel.Life==Scavenger->MaxLife);
        Stage(Weapon::Sword);
        Bow->ResetAt(FVector(-210,0,0),180,false);
        PC->SetControlRotation(FRotator(-6,-5.35,0));
    });
    Tap(4.49f,EKeys::E,.75f);
    At(5.59f,[=,this]()
    {
        Expect(TEXT("strong spark"),Bow->Duel.Life<Bow->MaxLife-48 && Hero->Duel.Mana<42);
        Stage(Weapon::Axe);
        Raider->ResetAt(FVector(-653,43,0),180,false);
        Scavenger->ResetAt(FVector(-653,-43,0),180,false);
        Mage->ResetAt(FVector(-770,-205,0),180,false);
    });
    Tap(5.72f,EKeys::Q);
    At(6.32f,[=,this]()
    {
        Expect(TEXT("slam radius"),Raider->Duel.Life==Raider->MaxLife-37 && Scavenger->Duel.Life==Scavenger->MaxLife-37 && Mage->Duel.Life==Mage->MaxLife);
        Stage(Weapon::Sword);
        Mage->ResetAt(FVector(-80,-310,0),150,false);
        Bow->ResetAt(FVector(-80,310,0),210,false);
        Mage->SetActorTickEnabled(true);
        Bow->SetActorTickEnabled(true);
    });
    At(7.22f,[=](){Expect(TEXT("archer winds up"),Bow->Duel.Action==Move::BowDraw && Bow->bLocked);});
    At(8.18f,[=,this](){Expect(TEXT("hostile arrow"),Hero->Duel.Life==87 && Mage->Duel.Action==Move::Kindle && Mage->bLocked);});
    At(9.23f,[=,this]()
    {
        Expect(TEXT("hostile magic"),Hero->Duel.Life==69);
        Expect(TEXT("no friendly fire"),Mage->Duel.Life==Mage->MaxLife && Bow->Duel.Life==Bow->MaxLife);
        for (const auto& P:Hero->Foes) { P->Duel.Life=0; P->Duel.Enter(Move::Dead); }
        Expect(TEXT("cleared"),LivingFoes()==0);
    });
    Tap(10.03f,EKeys::R);
    At(10.21f,[=,this]()
    {
        Expect(TEXT("full reset"),Hero->Duel.Life==100 && LivingFoes()==4 && Mage->Sparks[0].Life==0 && Bow->Arrows[0].Life==0);
        Hero->ResetAt(FVector(-235,0,0),0,false);
    });
    At(11.64f,[=,this]()
    {
        const double D=FVector::Dist2D(Scavenger->GetActorLocation(),Raider->GetActorLocation());
        Expect(TEXT("approach"),D>73 && Raider->bAwake && Scavenger->GetActorLocation().X<120 && Mage->bAwake && Bow->bAwake);
        Expect(TEXT("raider closes"),FVector::Dist2D(Hero->GetActorLocation(),Raider->GetActorLocation())<195);
    });
    Tap(11.7f,EKeys::P);
    At(12.f,[=,this]()
    {
        Expect(TEXT("market"),bInMarket && LivingFoes()==0);
        for (const auto& Foe:Hero->Foes)
            Expect(TEXT("no stray shots"),!Foe->IsActorTickEnabled() && !Foe->GetActorEnableCollision() && Foe->Arrows[0].Life==0);
        bSolo=true;
        RestartDuel(false);
        Hero->Equip(Weapon::Sword);
        Hero->Wear(4);
        Scavenger->SetActorTickEnabled(false);
    });
    // Measure real blade contact from a standstill with both step lengths,
    // using the same pose, collision capsule and animation timing for each.
    struct FReach { int Hit=140, Miss=340; int Mid() const { return (Hit+Miss)/2; } };
    auto Reach=MakeShared<TArray<FReach>>();
    Reach->SetNum(2);
    const auto LineUp=[this](int Gap)
    {
        Hero->ResetAt(FVector(-830,0,0),0,false);
        Scavenger->ResetAt(FVector(-830+Gap,0,0),180,false);
    };
    for (int I=0; I<14; ++I)
    {
        const int Pass=I/7;
        const float Time=12.2f+.5f*I;
        At(Time,[=,this]()
        {
            LineUp((*Reach)[Pass].Mid());
            const auto& Step=BoroughDuel::Steps[0];
            Hero->StepScale=Pass ? 1.f : 82.f/Step.Distance;
            Hero->Duel.Begin(Move::Slash);
        });
        At(Time+.41f,[=,this]()
        {
            auto& Trial=(*Reach)[Pass];
            if (Scavenger->Duel.Life<Scavenger->MaxLife) Trial.Hit=Trial.Mid();
            else Trial.Miss=Trial.Mid();
        });
    }
    At(19.3f,[=]()
    {
        const int Old=(*Reach)[0].Hit, Current=(*Reach)[1].Hit;
        UE_LOG(LogTemp,Display,TEXT("Borough opening cut reach %d -> %d cm"),Old,Current);
        Expect(TEXT("longer blade contact"),Old>140 && Current>=Old+8 && Current<338);
        LineUp(200);
    });
    Tap(19.38f,EKeys::Q);
    At(19.97f,[=,this]()
    {
        Expect(TEXT("bash at two metres"),Scavenger->Duel.Life==Scavenger->MaxLife-9);
        LineUp(260);
    });
    Tap(20.05f,EKeys::S,.55f);
    Tap(20.13f,EKeys::LeftMouseButton);
    At(20.71f,[=,this]()
    {
        Expect(TEXT("retreat cancels lunge"),Hero->StepTaken==0 && Hero->GetActorLocation().X<-830 &&
            Scavenger->Duel.Life==Scavenger->MaxLife);
        bSolo=false;
        RestartDuel(false);
        Stage(Weapon::Sword);
        Scavenger->ResetAt(FVector(-420,0,0),180,false);
        Raider->ResetAt(FVector(-460,290,0),180,false);
        Bow->ResetAt(FVector(-460,-290,0),180,false);
        Mage->SetActorHiddenInGame(true);
    });
    Tap(20.86f,EKeys::MiddleMouseButton);
    At(21.02f,[=,this]()
    {
        Expect(TEXT("pick centre"),Hero->HasFocus() && Hero->FocusTarget==Scavenger);
        Expect(TEXT("focus aim"),Hero->AimPoint(Hero->GetActorLocation()).Equals(Scavenger->GetActorLocation()+FVector(0,0,26),.1));
    });
    Tap(21.07f,EKeys::MouseScrollUp);
    At(21.23f,[=,this](){Expect(TEXT("right neighbour"),Hero->FocusTarget==Raider);});
    Tap(21.28f,EKeys::MouseScrollUp);
    At(21.45f,[=,this](){Expect(TEXT("wrap past hidden"),Hero->FocusTarget==Bow);});
    Tap(21.5f,EKeys::MouseScrollDown);
    At(21.66f,[=,this](){Expect(TEXT("reverse wheel"),Hero->FocusTarget==Raider);});
    Tap(21.72f,EKeys::MouseScrollDown);
    Tap(21.96f,EKeys::D,.88f);
    At(22.78f,[=,this]()
    {
        const FVector Delta=Scavenger->GetActorLocation()-Hero->GetActorLocation();
        const double Face=FVector::DotProduct(Delta.GetSafeNormal2D(),Hero->GetActorForwardVector());
        UE_LOG(LogTemp,Display,TEXT("Borough orbit radius %.2f facing %.3f"),Delta.Size2D(),Face);
        Expect(TEXT("strafe facing opponent"),Hero->FocusTarget==Scavenger && Face>.985 && Delta.Y<-195 &&
            FMath::Abs(Delta.Size2D()-350.)<9.);
    });
    Tap(22.93f,EKeys::MiddleMouseButton);
    At(23.13f,[=,this]()
    {
        Expect(TEXT("unlock"),!Hero->FocusTarget);
        Stage(Weapon::Bow);
        Scavenger->ResetAt(FVector(-260,0,0),180,false);
        Raider->ResetAt(FVector(-270,-160,0),180,false);
    });
    Tap(23.25f,EKeys::MiddleMouseButton);
    At(23.43f,[=,this]()
    {
        Expect(TEXT("bow focus"),Hero->FocusTarget==Scavenger);
        Scavenger->Duel.Life=0;
        Scavenger->Duel.Enter(Move::Dead);
        Bow->SetActorHiddenInGame(true);
    });
    At(23.59f,[=,this](){Expect(TEXT("transfer on kill"),Hero->FocusTarget==Raider);});
    Tap(23.65f,EKeys::C,.36f);
    Tap(23.76f,EKeys::MouseScrollUp);
    At(23.91f,[=,this]()
    {
        Expect(TEXT("inspection zoom"),Hero->bInspecting && !Hero->HasFocus() && Hero->OrbitDistance==320);
    });
    At(24.14f,[=,this](){Expect(TEXT("resume focus"),Hero->HasFocus() && Hero->FocusTarget==Raider);});
    Tap(24.19f,EKeys::P);
    Tap(24.36f,EKeys::MiddleMouseButton);
    At(24.54f,[=,this]()
    {
        Expect(TEXT("safe area drops focus"),bInMarket && !Hero->FocusTarget);
        Hero->Wear(5);
        Hero->Equip(Weapon::Sword);
    });
    for (int Hop=0;Hop<2;++Hop)
    {
        const float Start=24.75f+Hop*1.01f;
        Tap(Start,EKeys::SpaceBar);
        At(Start+.29f,[=,this]()
        {
            Expect(TEXT("alternate launch leg"),Hero->bJumpStride && Hero->bPushLeft==(Hop==1));
            const auto* Mesh=Hero->GetMesh();
            const FVector Lead=Mesh->GetSocketTransform(Hop?TEXT("foot_r"):TEXT("foot_l"),RTS_Component).GetLocation();
            const FVector Trail=Mesh->GetSocketTransform(Hop?TEXT("foot_l"):TEXT("foot_r"),RTS_Component).GetLocation();
            Expect(TEXT("air stride"),Lead.Y-Trail.Y>18 && Lead.Z>21 && Trail.Z>21);
        });
        At(Start+.672f,[=,this]()
        {
            Expect(TEXT("opposite landing leg"),!Hero->bJumpStride && Hero->LandingTime>0 &&
                Hero->bNextPushLeft==(Hop==0) && FMath::Abs(Hero->Gait-(Hop?.5f:0.f))<.01f);
        });
    }
    At(26.77f,[=,this]()
    {
        bSolo=false;
        RestartDuel(false);
        Stage(Weapon::Hammer);
        for (int I=0;I<Hero->Foes.Num();++I)
        {
            auto* P=Hero->Foes[I].Get();
            const double Side=I%2?1.:-1.;
            P->ResetAt(FVector(I<2?-445.:20.,Side*300,0),180,false);
            P->Duel.Life=1;
            P->SetActorTickEnabled(true);
            const FVector Contact=P->Rig[0]->GetComponentLocation();
            P->ReceiveStrike(Hero,BoroughDuel::Attack(BoroughDuel::Kind::Hammer,.76f),
                Hero->GetActorLocation(),FVector(.15,Side,.09),Contact);
            Expect(TEXT("fatal impulse"),P->Duel.Life==0 && !P->Duel.Split);
        }
    });
    At(27.15f,[=,this]()
    {
        for (int I=0;I<Hero->Foes.Num();++I)
        {
            auto* P=Hero->Foes[I].Get();
            const auto Shift=P->Rig[0]->GetComponentLocation()-P->GetActorLocation();
            Expect(TEXT("directional collapse"),P->Ragdoll.IsValid() && Shift.Y*(I%2?1.:-1.)>16);
        }
    });
    At(30.19f,[=,this]()
    {
        for (const auto& P:Hero->Foes)
        {
            const auto Chest=P->Rig[0]->GetComponentLocation();
            const auto Head=P->Rig[2]->GetComponentLocation();
            const auto Prop=P->Rig[20]->GetComponentLocation();
            UE_LOG(LogTemp,Display,TEXT("Borough ragdoll %s chest %.1f head %.1f prop %.1f"),P->EnemyName(),Chest.Z,Head.Z,Prop.Z);
            Expect(TEXT("settled on floor"),Chest.Z>0 && Chest.Z<46 && Head.Z>=12 && Head.Z<58 && Prop.Z>-2 && Prop.Z<32);
            for (int Index : {6,13})
            {
                const double Reach=FVector::Distance(P->Rig[Index+3]->GetComponentLocation(),P->Rig[Index+6]->GetComponentLocation());
                Expect(TEXT("joint limits"),Reach<88 && Reach>15);
            }
        }
        RestartDuel(false);
        for (const auto& P:Hero->Foes)
            Expect(TEXT("ragdoll reset"),!P->Ragdoll.IsValid() && P->ActiveTarget() && P->Rig[0]->GetComponentLocation().Z>100);
        if (*OK) { UE_LOG(LogTemp,Display,TEXT("Borough smoke PASS")); }
        else { UE_LOG(LogTemp,Error,TEXT("Borough smoke FAIL")); }
        FPlatformMisc::RequestExitWithStatus(false,*OK?0:1);
    });
}

void ABoroughMode::CaptureBelfry()
{
    const int Frame=ReelFrame++-24;
    BoroughSound::RenderFrame(GetWorld(),Frame);
    auto* PC=GetWorld()->GetFirstPlayerController();
    auto Tap=[=](int Start,FKey Key,int Length=3)
    {
        if (Frame!=Start && Frame!=Start+Length) return;
        PC->InputKey(FInputKeyEventArgs(nullptr,FInputDeviceId::CreateFromInternalId(0),Key,
            Frame==Start?IE_Pressed:IE_Released,Frame==Start?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    if (Frame==-18)
    {
        Hero->Wear(4);
        Arrival=0;
        bSolo=true;
        RestartDuel(false);
        Hero->ResetAt(FVector(-1220,-93,0),0,false);
        Scavenger->SetActorTickEnabled(false);
        auto* View=GetWorld()->SpawnActor<ACameraActor>();
        View->GetCameraComponent()->SetFieldOfView(52);
        PC->SetViewTarget(View);
    }
    auto Track=[&](FVector Point,FVector Offset)
    {
        PC->GetViewTarget()->SetActorLocationAndRotation(Point+Offset,(-Offset).Rotation());
    };
    Tap(3,EKeys::W,76);
    Tap(9,EKeys::LeftShift,54);
    Tap(63,EKeys::LeftAlt);
    Tap(93,EKeys::LeftAlt);
    if (Frame>=-17 && Frame<119)
    {
        const FVector Center=Hero->GetActorLocation()+FVector(24,0,12);
        Track(Center,FVector(-62+1.57*Frame,496,21));
    }
    if (Frame==119)
    {
        bSolo=false;
        RestartDuel(false);
        Hero->ResetAt(FVector(-292,0,0),0,false);
        PC->SetViewTarget(Hero);
    }
    Tap(158,EKeys::LeftMouseButton,26);
    Tap(195,EKeys::F,16);
    Tap(232,EKeys::RightMouseButton,19);
    if (Frame==252 || Frame==324)
    {
        auto* View=GetWorld()->SpawnActor<ACameraActor>();
        View->GetCameraComponent()->SetFieldOfView(51);
        PC->SetViewTarget(View);
        RestartDuel(false);
        Hero->ResetAt(FVector(-556,15,0),0,false);
        const bool Bow=Frame==252;
        auto& Shooter=Hero->Foes[Bow?2:3];
        for (auto& Foe:Hero->Foes)
            if (Foe!=Shooter) { Foe->SetActorHiddenInGame(true); Foe->SetActorTickEnabled(false); Foe->SetActorEnableCollision(false); }
        Shooter->ResetAt(FVector(-80,15,0),180,false);
        Shooter->Pause=.03f;
    }
    if (Frame>=252 && Frame<398)
    {
        const float Focus=Frame<324?FMath::SmoothStep(269.f,301.f,float(Frame)):FMath::SmoothStep(364.f,387.f,float(Frame));
        Track(FVector(-119-193*Focus,15,119),FVector(-280+232*Focus,-353-363*Focus,44));
    }
    if (Frame==398)
    {
        RestartDuel(false);
        Hero->Equip(Weapon::Axe);
        Hero->Wear(2);
        Hero->ResetAt(FVector(-648,0,0),0,false);
        Scavenger->ResetAt(FVector(-504,-56,0),180,false);
        Hero->Foes[1]->ResetAt(FVector(-504,60,0),180,false);
        Track(FVector(-570,0,93),FVector(204,507,179));
    }
    Tap(403,EKeys::Q);
    if (Frame>=0 && Frame<440 && !FParse::Param(FCommandLine::Get(),TEXT("SoundCheck")))
        FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("Motion%04d.png"),Frame),true,false);
    if (Frame>=442)
    {
        BoroughSound::SavePreview(GetWorld());
        UE_LOG(LogTemp,Display,TEXT("Borough belfry capture complete"));
        FPlatformMisc::RequestExit(false);
        return;
    }
    GetWorldTimerManager().SetTimerForNextTick(this,&ABoroughMode::CaptureBelfry);
}
#endif
