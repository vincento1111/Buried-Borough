#include "BoroughPlay.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SLeafWidget.h"

namespace
{
class SBoroughOverlay final : public SLeafWidget
{
public:
    SLATE_BEGIN_ARGS(SBoroughOverlay) {}
    SLATE_END_ARGS()
    void Construct(const FArguments&, ABoroughController* Controller)
    {
        Owner = Controller;
        SetVisibility(EVisibility::HitTestInvisible);
        ForceVolatile(true);
    }
    virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D::ZeroVector; }
    virtual int32 OnPaint(const FPaintArgs&, const FGeometry& Geometry, const FSlateRect&,
        FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override;
private:
    TWeakObjectPtr<ABoroughController> Owner;
};

int32 SBoroughOverlay::OnPaint(const FPaintArgs&, const FGeometry& Geometry, const FSlateRect&,
    FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const
{
    const auto* Player = Owner.Get();
    if (!Player || !Player->GetWorld() || Player->Menu.IsValid()) return Layer;
    const ABoroughMode* Mode = Player->GetWorld()->GetAuthGameMode<ABoroughMode>();
    if (!Mode || !Mode->Hero || !Mode->Scavenger) return Layer;
    const auto* Pawn = Mode->Hero.Get();
    const auto& Hero = Pawn->Duel;
    const float W = Geometry.GetLocalSize().X, H = Geometry.GetLocalSize().Y;
    const float S = FMath::Max(.5f,FMath::Min(W/1600.f,H/900.f));
    const FLinearColor Ink(.006f,.009f,.014f,.79f), Gold(.94f,.68f,.32f), Ivory(.97f,.92f,.81f);
    const FLinearColor Edge(.52f,.34f,.15f,.7f), Red(.65f,.067f,.044f), Jade(.16f,.56f,.31f), Ice(.09f,.40f,.82f);
    const auto* White = FCoreStyle::Get().GetBrush("WhiteBrush");
    const auto Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
    auto Rect = [&](float X, float Y, float Width, float Height)
    {
        return Geometry.ToPaintGeometry(FVector2f(Width,Height),FSlateLayoutTransform(FVector2f(X,Y)));
    };
    auto DrawRect = [&](FLinearColor Color, float X,float Y, float Width,float Height)
    {
        if (Width>0 && Height>0)
            FSlateDrawElement::MakeBox(Out,++Layer,Rect(X,Y,Width,Height),White,ESlateDrawEffect::None,Color);
    };
    // Let Slate rasterize at the viewport DPI, independently of the 3D render scale.
    auto Text = [&](const FString& Message, float X,float Y, float Points, FLinearColor Color, bool Center=false, bool Bold=true)
    {
        const auto Font = FCoreStyle::GetDefaultFontStyle(Bold ? "Bold" : "Regular",FMath::RoundToInt(Points*S));
        if (Center) X -= Measure->Measure(Message,Font).X*.5f;
        FSlateDrawElement::MakeText(Out,Layer+1,Rect(X+S,Y+S,W,H),Message,Font,ESlateDrawEffect::None,FLinearColor::Black);
        FSlateDrawElement::MakeText(Out,Layer+2,Rect(X,Y,W,H),Message,Font,ESlateDrawEffect::None,Color);
    };
    auto Bar = [&](float X,float Y,float Width,float Height,float Amount,FLinearColor Hue)
    {
        DrawRect(Ink,X-2*S,Y-2*S,Width+4*S,Height+4*S);
        const float Filled = Width*FMath::Clamp(Amount,0.f,1.f);
        DrawRect(Hue,X,Y,Filled,Height);
        DrawRect(FLinearColor(1,1,1,.28f),X,Y,Filled,S);
    };
    int32 PX=0,PY=0;
    Player->GetViewportSize(PX,PY);
    const float Pixel=PX>0 && W>0 ? W/PX : 1.f;
    const auto Snap=[Pixel](float Unit){return FMath::RoundToFloat(Unit/Pixel)*Pixel;};
    auto Binding = [&](float X,float Y,const TCHAR* Key,const TCHAR* Action)
    {
        // Snap the outer and inner boxes together. Subpixel rounding can
        // otherwise erase a whole edge at 720p or a fractional UI scale.
        X=Snap(X);
        Y=Snap(Y);
        const float Border=FMath::Max(Pixel,Snap(S*1.1f));
        const float CellW=Snap(135*S),CellH=Snap(24*S);
        DrawRect(FLinearColor(.61f,.41f,.19f,.79f),X,Y,CellW,CellH);
        DrawRect(FLinearColor(.006f,.012f,.02f,.976f),X+Border,Y+Border,CellW-2*Border,CellH-2*Border);
        const auto KeyFont=FCoreStyle::GetDefaultFontStyle("Bold",FMath::RoundToInt(11*S));
        const auto ActionFont=FCoreStyle::GetDefaultFontStyle("Regular",FMath::RoundToInt(11*S));
        const float KeyWidth=Measure->Measure(Key,KeyFont).X;
        const auto LabelSize=Measure->Measure(Action,ActionFont);
        const float LabelX=FMath::Max(44*S,KeyWidth+14*S);
        const float FontSize=LabelSize.X>CellW-LabelX-5*S ? 10.f : 11.f;
        const float Top=Y+(CellH-LabelSize.Y)*.5f;
        Text(Key,X+7*S,Top,11,Gold);
        Text(Action,X+LabelX,Top,FontSize,Ivory,false,false);
    };
    if (Mode->bFirstToll)
    {
        if (!Player->bHints || Pawn->bInspecting) return Layer;
        auto* Beast=Mode->Scavenger.Get();
        if (Hero.Life<=0 || Beast->Duel.Life<=0)
        {
            Text(Hero.Life<=0?TEXT("FALLEN"):TEXT("BELL HOUND SLAIN"),W/2,36*S,19,Gold,true);
            Binding(W*.5f-67.5f*S,73*S,TEXT("R"),TEXT("Fight again"));
        }
        else if (Beast->bAwake || Pawn->HasFocus())
        {
            Text(TEXT("BELL HOUND"),W/2,26*S,12,Ivory,true);
            Bar(W/2-153*S,52*S,306*S,6*S,Beast->Duel.Life/Beast->MaxLife,Red);
            if (Pawn->HasFocus()) Text(TEXT("LOCKED"),W/2,64*S,9,Gold,true);
        }
        if (Beast->bAwake || Hero.Energy<99 || Hero.Mana<59)
        {
            Bar(42*S,H-70*S,210*S,9*S,Hero.Life/100.f,Red);
            Bar(42*S,H-54*S,210*S,6*S,Hero.Energy/Hero.Capacity,Jade);
            Bar(42*S,H-41*S,126*S,5*S,Hero.Mana/60.f,Ice);
        }
        return Layer+2;
    }
    if (Pawn->Flash>0) DrawRect(Hero.Guard ? FLinearColor(.06f,.46f,1,Pawn->Flash) :
        FLinearColor(1,.01f,0,Pawn->Flash),0,0,W,H);
#if !UE_BUILD_SHIPPING
    static const bool GaitPreview=FParse::Param(FCommandLine::Get(),TEXT("GaitPreview"));
    if (GaitPreview && !Player->bHints) return Layer;
    if (Mode->ReelFrame!=INDEX_NONE && !FParse::Param(FCommandLine::Get(),TEXT("BelfryHUD")) && !(Mode->ReelFrame>=335 &&
        FParse::Param(FCommandLine::Get(),TEXT("ReviewSpells")))) return Layer;
    if (Mode->bLineup)
    {
        DrawRect(Ink,0,H-111*S,W,111*S);
        DrawRect(Edge,0,H-111*S,W,S);
        for (int I=0;I<ABoroughPawn::LookCount;++I)
        {
            const float X = W*(I+.5f)/ABoroughPawn::LookCount;
            Text(FString::Printf(TEXT("0%d"),I+1),X,H-92*S,13,Gold,true);
            Text(ABoroughPawn::LookName(I),X,H-65*S,21,Ivory,true);
        }
        return Layer+2;
    }
#endif
    const FString Name = FString::Printf(TEXT("0%d    /    %s"),Pawn->Look+1,Pawn->LookName(Pawn->Look));
    if (Pawn->bInspecting && Hero.Life>0)
    {
        DrawRect(Ink,32*S,H-140*S,429*S,110*S);
        DrawRect(Edge,32*S,H-140*S,429*S,S);
        Text(Name,42*S,H-128*S,18,Gold);
        Binding(40*S,H-90*S,TEXT("Mouse"),TEXT("Orbit"));
        Binding(179*S,H-90*S,TEXT("RMB"),TEXT("Pan"));
        Binding(318*S,H-90*S,TEXT("Wheel"),TEXT("Zoom"));
        Binding(40*S,H-63*S,TEXT("Tab"),TEXT("Outfit"));
        Binding(179*S,H-63*S,TEXT("7"),TEXT("Base form"));
        Binding(318*S,H-63*S,TEXT("Release C"),TEXT("Back"));
        return Layer+2;
    }
    DrawRect(Edge,32*S,32*S,2*S,44*S);
    const bool Safe=Mode->bInMarket;
    Text(Safe ? TEXT("CITY    /    SAFE AREA") : TEXT("DUNGEON    /    FLOOR I"),46*S,28*S,11,Gold);
    Text(Safe ? TEXT("The Bell Market") : TEXT("The Buried Borough"),46*S,49*S,15,Ivory);
    const TCHAR* Presets[]={TEXT("Warrior"),TEXT("Strength +5"),TEXT("Endurance +5"),TEXT("Agility +5")};
    using BoroughDuel::Weapon;
    const bool Bow=Hero.Equipped==Weapon::Bow;
    const bool Heavy=Weighty(Hero.Equipped);
    auto Hint = [&](int Col,int Row,const TCHAR* Key,const TCHAR* Action)
    {
        const float Origin=Safe ? W*.5f-415*S : W-734*S;
        Binding(Origin+139*Col*S,H-((Safe ? 76 : 141)-27*Row)*S,Key,Action);
    };
    Text(Pawn->WeaponName(),33*S,H-134*S,15,Ivory);
    Text(FString::Printf(TEXT("%s    /    %s"),Pawn->LookName(Pawn->Look),Presets[Mode->Preset]),33*S,H-107*S,11,Gold);
    Bar(34*S,H-78*S,264*S,10*S,Hero.Life/100,Red);
    Bar(34*S,H-60*S,Hero.Capacity*2.15f*S,7*S,Hero.Energy/Hero.Capacity,Jade);
    Bar(34*S,H-45*S,180*S,7*S,Hero.Mana/60,Ice);
    if (Safe)
    {
        const double Distance=FVector::Dist2D(Pawn->GetActorLocation(),Mode->MarketCenter());
        Text(TEXT("Walk through the portal to enter the Buried Borough"),W*.5f,H-101*S,15,Ivory,true);
        Text(FString::Printf(TEXT("FLOOR I     /     %.0f m"),FMath::Max(1.,Distance/100.)),W*.5f,H-132*S,11,Gold,true);
        if (Player->bHints)
        {
            Hint(0,0,TEXT("WASD"),TEXT("Walk")); Hint(1,0,TEXT("Ctrl"),TEXT("Jog"));
            Hint(2,0,TEXT("Shift"),TEXT("Sprint")); Hint(3,0,TEXT("C"),TEXT("Camera"));
            Hint(4,0,TEXT("Tab"),TEXT("Outfit")); Hint(5,0,TEXT("V"),TEXT("Wardrobe"));
            Hint(0,1,TEXT("1"),TEXT("Duelist")); Hint(1,1,TEXT("2"),TEXT("Breaker"));
            Hint(2,1,TEXT("3"),TEXT("Ranger"));
            if (Heavy) Hint(3,1,TEXT("X"),Hero.Equipped==Weapon::Axe ? TEXT("Hammer"):TEXT("Axe"));
            else Hint(3,1,TEXT("I"),TEXT("Ink"));
            Hint(4,1,TEXT("H"),TEXT("Hints")); Hint(5,1,TEXT("Esc"),TEXT("Settings"));
        }
        return Layer+2;
    }
    if (Player->bHints)
    {
        const bool Swap = Player->Settings.bSpaceDodges;
        DrawRect(Ink,W-742*S,H-148*S,710*S,119*S);
        Hint(0,0,TEXT("LMB"),Bow?TEXT("Shoot"):Heavy?TEXT("Swing"):TEXT("Slash"));
        Hint(1,0,TEXT("RMB"),Bow?TEXT("Aim"):TEXT("Guard"));
        const FString Q=Hero.SpecialCD>0 && (Bow||Heavy) ? FString::Printf(TEXT("%.1f s"),Hero.SpecialCD) :
            FString(Bow?TEXT("Fan shot"):Heavy?TEXT("Slam"):TEXT("Bash"));
        const FString F=Hero.MagicCD>0 ? FString::Printf(TEXT("%.1f s"),Hero.MagicCD) :
            FString(Bow?TEXT("Frost"):Heavy?TEXT("Pull"):TEXT("Pulse"));
        Hint(2,0,TEXT("Q"),*Q); Hint(3,0,TEXT("E"),TEXT("Spark")); Hint(4,0,TEXT("F"),*F);
        Hint(0,1,TEXT("Shift"),TEXT("Sprint"));   Hint(1,1,TEXT("Ctrl"),TEXT("Walk"));
        Hint(2,1,TEXT("Space"),Swap ? TEXT("Dodge") : TEXT("Jump"));
        Hint(3,1,TEXT("Alt"),Swap ? TEXT("Jump") : TEXT("Dodge")); Hint(4,1,TEXT("C"),TEXT("Camera"));
        Hint(0,2,TEXT("1"),TEXT("Duelist")); Hint(1,2,TEXT("2"),TEXT("Breaker")); Hint(2,2,TEXT("3"),TEXT("Ranger"));
        if (Heavy) Hint(3,2,TEXT("X"),Hero.Equipped==Weapon::Axe ? TEXT("Hammer"):TEXT("Axe"));
        else Hint(3,2,TEXT("Tab"),TEXT("Outfit"));
        Hint(4,2,TEXT("Y"),TEXT("Armor"));
        Hint(0,3,TEXT("T"),TEXT("Stats")); Hint(1,3,TEXT("R"),TEXT("Reset")); Hint(2,3,TEXT("P"),TEXT("Market"));
        Hint(3,3,TEXT("H"),TEXT("Hints")); Hint(4,3,TEXT("Esc"),TEXT("Settings"));
    }
    using BoroughDuel::Move;
    const int32 Count=Mode->LivingFoes();
    Text(Mode->bSolo ? TEXT("DUEL") : FString::Printf(TEXT("ENEMIES     %d / 4"),Count),W-159*S,29*S,12,Gold);
    if (Player->bHints)
    {
        Binding(W-306*S,55*S,TEXT("I"),TEXT("Ink"));
        Binding(W-167*S,55*S,TEXT("G"),Mode->bSolo?TEXT("Fight group"):TEXT("Fight solo"));
        Binding(W-167*S,82*S,TEXT("MMB"),Pawn->HasFocus()?TEXT("Unlock"):TEXT("Lock on"));
        if (Pawn->HasFocus()) Binding(W-306*S,82*S,TEXT("Wheel"),TEXT("Switch"));
        Text(TEXT("Hold LMB, E or F to charge"),W-220*S,113*S,11,Ivory,false,false);
    }
    // Project in viewport pixels and lay out in Slate units, including at 4K.
    TArray<FVector2D,TInlineAllocator<4>> Places;
    float LastDeath=100.f;
    int32 HiddenWarnings=0;
    for (const auto& Foe:Pawn->Foes)
    {
        if (Foe->IsHidden()) continue;
        const auto& Enemy=Foe->Duel;
        if (Enemy.Life<=0) { LastDeath=FMath::Min(LastDeath,Enemy.Age); continue; }
        const bool Selected=Pawn->HasFocus() && Pawn->FocusTarget==Foe && Pawn->ObscuredTime<=0;
        if (!Foe->bAwake && !Bow && !Mode->bPlate && !Selected) continue;
        const float Windup=Enemy.CurrentTiming().Windup;
        const bool Threat=Winding(Enemy.Action) && Enemy.Age<Windup;
        const bool Cold=Enemy.Chill>0;
        const FLinearColor Hue=Threat||Selected?Gold:Cold?FLinearColor(.43f,.85f,1):Ivory;
        FString Label=Foe->EnemyName();
        if (Threat) Label=Enemy.Action==Move::Heavy ? TEXT("OVERHEAD") : Enemy.Action==Move::Quick ? TEXT("SWING") :
            Enemy.Action==Move::BowDraw ? TEXT("ARROW") : TEXT("FIREBOLT");
        if (Enemy.Action==Move::Stunned) Label=TEXT("STAGGERED");
        if (!Threat && Enemy.Armor>2) Label+=TEXT("   +");
        if (Enemy.BleedStacks) Label+=FString::Printf(TEXT("  x%d"),Enemy.BleedStacks);
        FVector2D Screen;
        const bool Front=Player->ProjectWorldLocationToScreen(Foe->GetActorLocation()+FVector(0,0,124),Screen);
        float X=Front ? float(Screen.X*W/FMath::Max(PX,1)) : 0;
        float Y=Front ? float(Screen.Y*H/FMath::Max(PY,1))-32*S : 0;
        if (Mode->bSolo) { X=W*.5f; Y=37*S; }
        else if (!Front || X<68*S || X>W-68*S || Y>H-164*S)
        {
            if (Threat)
            {
                const auto Local=Player->GetControlRotation().UnrotateVector(Foe->GetActorLocation()-Pawn->GetActorLocation());
                Label+= FMath::Abs(Local.Y)<70 ? TEXT("   /   BEHIND") : Local.Y<0 ? TEXT("   /   LEFT"):TEXT("   /   RIGHT");
                Text(Label,W*.5f,(39+HiddenWarnings++*24)*S,11,Gold,true);
            }
            continue;
        }
        Y=FMath::Max(Y,98*S);
        if (Mode->bSolo) Y=37*S;
        for (int I=0;I<Places.Num();++I)
            if (Places.ContainsByPredicate([&](FVector2D P){return FMath::Abs(P.X-X)<157*S && FMath::Abs(P.Y-Y)<41*S;}))
                Y+=Y<57*S?84*S:-43*S;
        Places.Add(FVector2D(X,Y));
        const float Wide=(Mode->bSolo?282.f:144.f)*S;
        if (Selected) DrawRect(Gold,X-Wide*.5f-2*S,Y+18*S,Wide+4*S,10*S);
        Text(Label,X,Y,Mode->bSolo?12:10,Hue,true);
        Bar(X-Wide*.5f,Y+20*S,Wide,6*S,Enemy.Life/Foe->MaxLife,Enemy.BleedStacks?FLinearColor(1,.12f,.065f):Red);
        Bar(X-Wide*.5f,Y+30*S,Wide,3*S,Threat?Enemy.Age/Windup:Enemy.PoiseDamage/50,Threat?Gold:Cold?Ice:Gold);
        if (Mode->bSolo)
        {
            FString Status=Mode->bPlate ? TEXT("PLATE") : TEXT("LEATHER");
            if (Enemy.BleedStacks) Status+=TEXT("   /   BLEEDING");
            if (Cold) Status+=TEXT("   /   CHILLED");
            Text(Status,X,Y+40*S,10,Hue,true);
        }
    }
    if (Hero.Life<=0 || (Count==0 && LastDeath>.92f))
    {
        DrawRect(Ink,W*.5f-246*S,43*S,492*S,92*S);
        Text(Hero.Life<=0 ? TEXT("FALLEN") : !Mode->bSolo ? TEXT("SQUARE CLEARED") :
            Mode->Scavenger->Duel.Split ? TEXT("CLEAVED") : TEXT("SCAVENGER DEFEATED"),W/2,54*S,22,Gold,true);
        Binding(W*.5f-137*S,100*S,TEXT("R"),TEXT("Retry here"));
        Binding(W*.5f+2*S,100*S,TEXT("P"),TEXT("Market"));
    }
    else
    {
        FVector2D Focus;
        if (Pawn->HasFocus() && Pawn->ObscuredTime<=0 && Player->ProjectWorldLocationToScreen(Pawn->FocusPoint(),Focus))
        {
            const float X=Focus.X*W/FMath::Max(PX,1), Y=Focus.Y*H/FMath::Max(PY,1);
            const float R=11*S;
            TArray<FVector2f> Points={{X,Y-R},{X+R,Y},{X,Y+R},{X-R,Y},{X,Y-R}};
            FSlateDrawElement::MakeLines(Out,++Layer,Geometry.ToPaintGeometry(),Points,ESlateDrawEffect::None,Ink,true,5*S);
            FSlateDrawElement::MakeLines(Out,++Layer,Geometry.ToPaintGeometry(),Points,ESlateDrawEffect::None,Gold,true,2*S);
            DrawRect(Ivory,X-2*S,Y-2*S,4*S,4*S);
        }
        else
        {
            DrawRect(Ink,W/2-3*S,H/2-3*S,6*S,6*S);
            DrawRect(Ivory,W/2-1.6f*S,H/2-1.6f*S,3.2f*S,3.2f*S);
        }
        if (Pawn->bZoom && !Pawn->HasFocus())
            for (float Side : {-1.f,1.f})
            {
                DrawRect(Ivory,W/2+Side*12*S-4*S,H/2-S,8*S,2*S);
                DrawRect(Ivory,W/2-S,H/2+Side*12*S-4*S,2*S,8*S);
            }
        if (Hero.Chargeable() && Hero.Load()>0)
        {
            const bool Mana=Hero.UsesMana();
            const float Usable=Hero.Released ? Hero.Power :
                FMath::Min(Hero.Load(),(Mana?Hero.Mana:Hero.Energy)/Hero.Surcharge());
            Bar(W*.5f-56*S,H*.5f+41*S,112*S,6*S,Usable,Mana?Ice:Gold);
        }
        const TCHAR* Gates[]={TEXT("West Gate"),TEXT("Weaver's Row"),TEXT("The South Steps")};
        if (Pawn->ArrivalTime>0) Text(Gates[Mode->Arrival],W/2,H*.3f,20,Ivory,true);
    }
    return Layer+2;
}
}

void ABoroughHUD::BeginPlay()
{
    Super::BeginPlay();
    if (auto* Viewport = GetWorld()->GetGameViewport())
    {
        Overlay = SNew(SBoroughOverlay,Cast<ABoroughController>(GetOwningPlayerController()));
        Viewport->AddViewportWidgetContent(Overlay.ToSharedRef(),10);
    }
}

void ABoroughHUD::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Overlay.IsValid())
    {
        if (auto* Viewport = GetWorld()->GetGameViewport())
            Viewport->RemoveViewportWidgetContent(Overlay.ToSharedRef());
        Overlay.Reset();
    }
    Super::EndPlay(Reason);
}
