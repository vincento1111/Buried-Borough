#include "BoroughPlay.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "InputKeyEventArgs.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/CommandLine.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
constexpr auto Section = TEXT("Borough.Camera");
constexpr auto Tailor = TEXT("Borough.Wardrobe");
const FLinearColor Gold(.92f,.65f,.30f), Cream(.94f,.89f,.78f), Ink(.016f,.022f,.032f);

class SBoroughMenu : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SBoroughMenu) {}
    SLATE_END_ARGS()
    TWeakObjectPtr<ABoroughController> Owner;
    virtual bool SupportsKeyboardFocus() const override { return true; }
    virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override
    {
        return FReply::Handled().SetUserFocus(SharedThis(this));
    }
    virtual FReply OnPreviewKeyDown(const FGeometry& Geometry, const FKeyEvent& Key) override
    {
        if (Key.GetKey()!=EKeys::Escape) return FReply::Unhandled();
        if (!Key.IsRepeat() && Owner.IsValid()) Owner->ToggleMenu();
        return FReply::Handled();
    }

    void Construct(const FArguments&, ABoroughController* Player)
    {
        Owner = Player;
        const auto* Brush = FCoreStyle::Get().GetBrush("WhiteBrush");
        auto Label = [](const TCHAR* Caption, int Size, FLinearColor Color)
        {
            return SNew(STextBlock).Text(FText::FromString(Caption)).ColorAndOpacity(Color)
                .Font(FCoreStyle::GetDefaultFontStyle("Bold",Size));
        };
        auto Row = [&](const TCHAR* Caption, float FBoroughSettings::* Field, float Min, float Max, float Mult, FString Unit)
        {
            return SNew(SVerticalBox)
                +SVerticalBox::Slot().AutoHeight()
                [
                    SNew(SHorizontalBox)
                    +SHorizontalBox::Slot().FillWidth(1)[Label(Caption,13,Cream)]
                    +SHorizontalBox::Slot().AutoWidth()
                    [
                        SNew(STextBlock).ColorAndOpacity(Gold).Font(FCoreStyle::GetDefaultFontStyle("Bold",13))
                        .Text_Lambda([this,Field,Mult,Unit]()
                        {
                            if (!Owner.IsValid()) return FText::GetEmpty();
                            return FText::FromString(FString::FromInt(FMath::RoundToInt(Owner->Settings.*Field * Mult))+Unit);
                        })
                    ]
                ]
                +SVerticalBox::Slot().AutoHeight().Padding(0,8,0,20)
                [
                    SNew(SSlider).MinValue(Min).MaxValue(Max).StepSize(1.f/Mult)
                    .SliderBarColor(FLinearColor(.29f,.33f,.36f)).SliderHandleColor(Gold)
                    .Value_Lambda([this,Field](){return Owner.IsValid() ? Owner->Settings.*Field : 0.f;})
                    .OnValueChanged_Lambda([this,Field,Mult](float V)
                    {
                        if (Owner.IsValid()) Owner->Settings.*Field = FMath::RoundToFloat(V*Mult)/Mult;
                    })
                ];
        };
        ChildSlot
        [
            SNew(SBorder).BorderImage(Brush).BorderBackgroundColor(FLinearColor(.002f,.004f,.008f,.65f))
            .HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(12)
            [
                SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
                [
                    SNew(SBox).WidthOverride(486)
                    [
                        SNew(SBorder).BorderImage(Brush).BorderBackgroundColor(Gold).Padding(1)
                        [
                            SNew(SBorder).BorderImage(Brush).BorderBackgroundColor(Ink).Padding(32)
                            [
                                SNew(SVerticalBox)
                                +SVerticalBox::Slot().AutoHeight()[Label(TEXT("BURIED BOROUGH     /     PAUSED"),10,Gold)]
                                +SVerticalBox::Slot().AutoHeight().Padding(0,6,0,20)[Label(TEXT("Settings"),23,Cream)]
                                +SVerticalBox::Slot().AutoHeight()[Row(TEXT("Sound effects"),&FBoroughSettings::EffectsVolume,0,1,100,TEXT("%"))]
                                +SVerticalBox::Slot().AutoHeight()[Row(TEXT("Mouse sensitivity"),&FBoroughSettings::Sensitivity,.1f,FBoroughSettings::MaxSensitivity,100,TEXT("%"))]
                                +SVerticalBox::Slot().AutoHeight()[Row(TEXT("Field of view"),&FBoroughSettings::Fov,65,110,1,TEXT("°"))]
                                +SVerticalBox::Slot().AutoHeight()[Row(TEXT("Camera distance"),&FBoroughSettings::Distance,240,600,1,TEXT(" cm"))]
                                +SVerticalBox::Slot().AutoHeight()[Row(TEXT("Camera follow lag"),&FBoroughSettings::FollowMs,0,75,1,TEXT(" ms"))]
                                +SVerticalBox::Slot().AutoHeight()[Row(TEXT("3D render scale"),&FBoroughSettings::RenderScale,50,100,1,TEXT("%"))]
                                +SVerticalBox::Slot().AutoHeight().Padding(0,0,0,16)
                                [
                                    SNew(STextBlock).ColorAndOpacity(Cream).Font(FCoreStyle::GetDefaultFontStyle("Regular",11))
                                    .Text_Lambda([this]()
                                    {
                                        if (!Owner.IsValid()) return FText::GetEmpty();
                                        int32 W = 0, H = 0;
                                        Owner->GetViewportSize(W,H);
                                        const float Scale = Owner->Settings.RenderScale / 100.f;
                                        return FText::FromString(FString::Printf(TEXT("Output  %d × %d     /     3D target  %d × %d"),
                                            W,H,FMath::RoundToInt(W*Scale),FMath::RoundToInt(H*Scale)));
                                    })
                                ]
                                +SVerticalBox::Slot().AutoHeight()
                                [
                                    SNew(SButton).ButtonColorAndOpacity(FLinearColor(.09f,.12f,.15f)).ContentPadding(10)
                                    .OnClicked_Lambda([this]()
                                    {
                                        if (Owner.IsValid()) Owner->Settings.bInvert = !Owner->Settings.bInvert;
                                        return FReply::Handled();
                                    })
                                    [
                                        SNew(SHorizontalBox)
                                        +SHorizontalBox::Slot().FillWidth(1)[Label(TEXT("Invert vertical look"),12,Cream)]
                                        +SHorizontalBox::Slot().AutoWidth()
                                        [SNew(STextBlock).ColorAndOpacity(Gold).Font(FCoreStyle::GetDefaultFontStyle("Bold",12))
                                         .Text_Lambda([this](){ return FText::FromString(Owner.IsValid() && Owner->Settings.bInvert ? TEXT("ON") : TEXT("OFF")); })]
                                    ]
                                ]
                                +SVerticalBox::Slot().AutoHeight().Padding(0,8,0,0)
                                [
                                    SNew(SButton).ButtonColorAndOpacity(FLinearColor(.09f,.12f,.15f)).ContentPadding(10)
                                    .OnClicked_Lambda([this]()
                                    {
                                        if (Owner.IsValid()) Owner->Settings.bSpaceDodges = !Owner->Settings.bSpaceDodges;
                                        return FReply::Handled();
                                    })
                                    [
                                        SNew(SHorizontalBox)
                                        +SHorizontalBox::Slot().FillWidth(1)[Label(TEXT("Swap keys"),12,Cream)]
                                        +SHorizontalBox::Slot().AutoWidth()
                                        [SNew(STextBlock).ColorAndOpacity(Gold).Font(FCoreStyle::GetDefaultFontStyle("Bold",12))
                                         .Text_Lambda([this](){ return FText::FromString(Owner.IsValid() && Owner->Settings.bSpaceDodges ?
                                             TEXT("Space  Dodge     Alt  Jump") : TEXT("Space  Jump     Alt  Dodge")); })]
                                    ]
                                ]
                                +SVerticalBox::Slot().AutoHeight().Padding(0,20,0,0)
                                [
                                    SNew(SHorizontalBox)
                                    +SHorizontalBox::Slot().FillWidth(1).Padding(0,0,9,0)
                                    [
                                        SNew(SButton).HAlign(HAlign_Center).ContentPadding(12).ButtonColorAndOpacity(FLinearColor(.09f,.12f,.15f))
                                        .OnClicked_Lambda([this](){
                                            if (Owner.IsValid())
                                            {
                                                const int32 Look = Owner->Settings.Look;
                                                const FBoroughAppearance Appearance = Owner->Settings.Appearance;
                                                Owner->Settings = {};
                                                Owner->Settings.Look = Look;
                                                Owner->Settings.Appearance = Appearance;
                                            }
                                            return FReply::Handled();
                                        })
                                        [Label(TEXT("Defaults"),12,Cream)]
                                    ]
                                    +SHorizontalBox::Slot().FillWidth(2)
                                    [
                                        SNew(SButton).HAlign(HAlign_Center).ContentPadding(12).ButtonColorAndOpacity(Gold)
                                        .OnClicked_Lambda([this](){ if (Owner.IsValid()) Owner->ToggleMenu(); return FReply::Handled(); })
                                        [Label(TEXT("Save & resume    Esc"),12,Cream)]
                                    ]
                                ]
                            ]
                        ]
                    ]
                ]
            ]
        ];
    }
};
}

void FBoroughSettings::Load()
{
    if (FParse::Param(FCommandLine::Get(),TEXT("FirstToll"))) { Distance=260; Fov=75; }
    GConfig->GetFloat(TEXT("Borough.Audio"),TEXT("EffectsVolume"),EffectsVolume,GGameUserSettingsIni);
    EffectsVolume=FMath::Clamp(EffectsVolume,0.f,1.f);
    GConfig->GetFloat(Section,TEXT("Sensitivity"),Sensitivity,GGameUserSettingsIni);
    GConfig->GetFloat(Section,TEXT("Fov"),Fov,GGameUserSettingsIni);
    GConfig->GetFloat(Section,TEXT("Distance"),Distance,GGameUserSettingsIni);
    GConfig->GetFloat(Section,TEXT("RenderScale"),RenderScale,GGameUserSettingsIni);
    GConfig->GetFloat(Section,TEXT("FollowMs"),FollowMs,GGameUserSettingsIni);
    GConfig->GetBool(Section,TEXT("InvertY"),bInvert,GGameUserSettingsIni);
    GConfig->GetBool(Section,TEXT("SpaceDodges"),bSpaceDodges,GGameUserSettingsIni);
    GConfig->GetInt(Section,TEXT("Look"),Look,GGameUserSettingsIni);
    Look = FMath::Clamp(Look,0,ABoroughPawn::LookCount-1);
    auto Choice=[&](const TCHAR* Key, int32& Value)
    {
        GConfig->GetInt(Tailor,Key,Value,GGameUserSettingsIni);
        Value=FMath::Clamp(Value,0,3);
    };
    Choice(TEXT("Face"),Appearance.Face);
    Choice(TEXT("Skin"),Appearance.Skin);
    Choice(TEXT("Hair"),Appearance.Hair);
    Choice(TEXT("Dye"),Appearance.Dye);
    Choice(TEXT("Build"),Appearance.Build);
    GConfig->GetBool(Tailor,TEXT("Headgear"),Appearance.Headgear,GGameUserSettingsIni);
    Sensitivity = FMath::Clamp(Sensitivity,.1f,MaxSensitivity);
    RenderScale = FMath::Clamp(RenderScale,50.f,100.f);
    FollowMs = FMath::Clamp(FollowMs,0.f,75.f);
    Fov = FMath::Clamp(Fov,65.f,110.f);
    Distance = FMath::Clamp(Distance,240.f,600.f);
}

void FBoroughSettings::Save() const
{
    GConfig->SetFloat(TEXT("Borough.Audio"),TEXT("EffectsVolume"),EffectsVolume,GGameUserSettingsIni);
    GConfig->SetFloat(Section,TEXT("Sensitivity"),Sensitivity,GGameUserSettingsIni);
    GConfig->SetFloat(Section,TEXT("Fov"),Fov,GGameUserSettingsIni);
    GConfig->SetFloat(Section,TEXT("Distance"),Distance,GGameUserSettingsIni);
    GConfig->SetFloat(Section,TEXT("RenderScale"),RenderScale,GGameUserSettingsIni);
    GConfig->SetFloat(Section,TEXT("FollowMs"),FollowMs,GGameUserSettingsIni);
    GConfig->SetBool(Section,TEXT("InvertY"),bInvert,GGameUserSettingsIni);
    GConfig->SetBool(Section,TEXT("SpaceDodges"),bSpaceDodges,GGameUserSettingsIni);
    GConfig->SetInt(Section,TEXT("Look"),Look,GGameUserSettingsIni);
    GConfig->SetInt(Tailor,TEXT("Face"),Appearance.Face,GGameUserSettingsIni);
    GConfig->SetInt(Tailor,TEXT("Skin"),Appearance.Skin,GGameUserSettingsIni);
    GConfig->SetInt(Tailor,TEXT("Hair"),Appearance.Hair,GGameUserSettingsIni);
    GConfig->SetInt(Tailor,TEXT("Dye"),Appearance.Dye,GGameUserSettingsIni);
    GConfig->SetInt(Tailor,TEXT("Build"),Appearance.Build,GGameUserSettingsIni);
    GConfig->SetBool(Tailor,TEXT("Headgear"),Appearance.Headgear,GGameUserSettingsIni);
    GConfig->Flush(false,GGameUserSettingsIni);
}

void FBoroughSettings::ApplyResolution() const
{
    if (IConsoleVariable* Percentage = IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))
        Percentage->Set(RenderScale,ECVF_SetByGameSetting);
}

void ABoroughController::BeginPlay()
{
    Super::BeginPlay();
    Settings.Load();
    Settings.ApplyResolution();
    if (auto* Hero = Cast<ABoroughPawn>(GetPawn()))
        if (!Hero->bToll) Hero->Customize(Settings.Appearance,Settings.Look);
}

bool ABoroughController::InputKey(const FInputKeyEventArgs& Params)
{
    auto* Hero=Cast<ABoroughPawn>(GetPawn());
    if (Hero && Hero->bWardrobe)
    {
        if (Params.Event==IE_Pressed) WardrobeKey(Params.Key);
        return true;
    }
    if (Params.Key==EKeys::V && Params.Event==IE_Pressed && !Menu.IsValid())
    {
        OpenWardrobe();
        return true;
    }
    if (Params.Key==EKeys::Escape)
    {
        if (Params.Event==IE_Pressed) ToggleMenu();
        return true;
    }
    if (Menu.IsValid()) return true;
    return Super::InputKey(Params);
}

void ABoroughController::ToggleMenu()
{
    if (const auto* Hero=Cast<ABoroughPawn>(GetPawn()); Hero && Hero->bWardrobe) { CloseWardrobe(false); return; }
    auto* Viewport = GetWorld()->GetGameViewport();
    if (!Viewport) return;
    FlushPressedKeys();
    if (!Menu.IsValid())
    {
        Menu = SNew(SBoroughMenu,this);
        Viewport->AddViewportWidgetContent(Menu.ToSharedRef(),100);
        SetPause(true);
        bShowMouseCursor = true;
        SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Menu).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    }
    else
    {
        Viewport->RemoveViewportWidgetContent(Menu.ToSharedRef());
        Menu.Reset();
        Settings.ApplyResolution();
        if (!FApp::IsUnattended()) Settings.Save();
        bShowMouseCursor = false;
        bSkipLook = true;
        SetInputMode(FInputModeGameOnly());
        SetPause(false);
    }
}

void ABoroughController::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Menu.IsValid())
    {
        if (auto* Viewport = GetWorld()->GetGameViewport()) Viewport->RemoveViewportWidgetContent(Menu.ToSharedRef());
        Menu.Reset();
    }
    Super::EndPlay(Reason);
}
