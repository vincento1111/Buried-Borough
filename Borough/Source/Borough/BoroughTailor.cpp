#include "BoroughPlay.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SLeafWidget.h"

namespace
{
constexpr int32 Rows=int32(EWardrobe::Count);
constexpr float First=126, Pitch=75, PanelWidth=418, PanelHeight=786;
constexpr int32 SaveButton=Rows, BackButton=Rows+1, FullButton=Rows+2, FaceButton=Rows+3;
struct FLayout
{
    float Scale, Left, Top, Center, Bottom;
    explicit FLayout(const FGeometry& G)
    {
        const auto Size=G.GetLocalSize();
        Scale=FMath::Max(.1f,FMath::Min(float(Size.X)/1600,float(Size.Y)/900));
        Left=52*Scale;
        Top=(Size.Y-PanelHeight*Scale)/2;
        Center=Size.X*.6325f;
        Bottom=Size.Y-75*Scale;
    }
    int32 Hit(FVector2D Local,int32& Step) const
    {
        float X=(Local.X-Left)/Scale,Y=(Local.Y-Top)/Scale;
        Step=1;
        if (X>=24 && X<=394 && Y>=First && Y<First+Rows*Pitch)
        {
            if (X>=273 && X<331) Step=-1;
            return int32((Y-First)/Pitch);
        }
        if (X>=26 && X<=392 && Y>=704 && Y<=759)
            return X<167 ? BackButton : SaveButton;
        if (FMath::Abs(Local.X-Center)<=155*Scale && Local.Y>=Bottom && Local.Y<Bottom+46*Scale)
            return Local.X<Center ? FullButton : FaceButton;
        return INDEX_NONE;
    }
};

class SBoroughTailor final : public SLeafWidget
{
    TWeakObjectPtr<ABoroughController> Owner;
    int32 Hover=INDEX_NONE, HoverStep=1;
    FVector2D DragPoint=FVector2D::ZeroVector;
public:
    SLATE_BEGIN_ARGS(SBoroughTailor) {}
    SLATE_END_ARGS()
    void Construct(const FArguments&, ABoroughController* Player)
    {
        Owner=Player;
        ForceVolatile(true);
    }
    virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D::ZeroVector; }
    virtual bool SupportsKeyboardFocus() const override { return true; }
    ABoroughPawn* Pawn() const { return Owner.IsValid() ? Cast<ABoroughPawn>(Owner->GetPawn()) : nullptr; }
    virtual FReply OnPreviewKeyDown(const FGeometry&,const FKeyEvent& Key) override
    {
        if (Owner.IsValid() && (!Key.IsRepeat() || Key.GetKey().IsGamepadKey() ||
            Key.GetKey()==EKeys::Up || Key.GetKey()==EKeys::Down ||
            Key.GetKey()==EKeys::Left || Key.GetKey()==EKeys::Right))
            Owner->WardrobeKey(Key.GetKey());
        return FReply::Handled();
    }
    virtual FReply OnMouseButtonDown(const FGeometry& G,const FPointerEvent& E) override
    {
        auto* Hero=Pawn();
        if (!Hero || E.GetEffectingButton()!=EKeys::LeftMouseButton) return FReply::Handled();
        const auto P=G.AbsoluteToLocal(E.GetScreenSpacePosition());
        const FLayout Bounds(G);
        int32 Dir;
        const int32 Hit=Bounds.Hit(P,Dir);
        if (Hit==SaveButton || Hit==BackButton)
        {
            Owner->CloseWardrobe(Hit==SaveButton);
            return FReply::Handled();
        }
        if (Hit==FullButton || Hit==FaceButton) Hero->WardrobeZoom=Hit==FaceButton ? 1.f : 0.f;
        else if (Hit>=0 && Hit<Rows)
        {
            Owner->Row=EWardrobe(Hit);
            Hero->Cycle(Owner->Row,Dir);
        }
        else if (P.X>Bounds.Left+PanelWidth*Bounds.Scale)
        {
            DragPoint=P;
            return FReply::Handled().CaptureMouse(SharedThis(this));
        }
        return FReply::Handled().SetUserFocus(SharedThis(this));
    }
    virtual FReply OnMouseMove(const FGeometry& G,const FPointerEvent& E) override
    {
        auto* Hero=Pawn();
        if (!Hero) return FReply::Unhandled();
        const auto P=G.AbsoluteToLocal(E.GetScreenSpacePosition());
        const FLayout Bounds(G);
        Hover=Bounds.Hit(P,HoverStep);
        if (HasMouseCapture() && E.IsMouseButtonDown(EKeys::LeftMouseButton))
        {
            Hero->WardrobeAngle=FRotator::NormalizeAxis(Hero->WardrobeAngle-(P.X-DragPoint.X)*.38/Bounds.Scale);
            DragPoint=P;
        }
        return FReply::Handled();
    }
    virtual FReply OnMouseButtonUp(const FGeometry&,const FPointerEvent& E) override
    {
        return E.GetEffectingButton()==EKeys::LeftMouseButton ? FReply::Handled().ReleaseMouseCapture() : FReply::Handled();
    }
    virtual FReply OnMouseWheel(const FGeometry&,const FPointerEvent& E) override
    {
        if (auto* Hero=Pawn()) Hero->WardrobeZoom=FMath::Clamp(Hero->WardrobeZoom+.135f*E.GetWheelDelta(),0.f,1.08f);
        return FReply::Handled();
    }
    virtual FCursorReply OnCursorQuery(const FGeometry&,const FPointerEvent&) const override
    {
        return FCursorReply::Cursor(Hover==INDEX_NONE ? EMouseCursor::Default : EMouseCursor::Hand);
    }
    virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G,const FSlateRect&,
        FSlateWindowElementList& Out,int32 Layer,const FWidgetStyle&,bool) const override
    {
        const auto* Hero=Pawn();
        if (!Hero || !Hero->bWardrobe) return Layer;
        const FLayout B(G);
        const float S=B.Scale;
        const auto* White=FCoreStyle::Get().GetBrush("WhiteBrush");
        const auto Measure=FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
        const FLinearColor Ink(.008f,.013f,.02f,.966f), Dim(.024f,.035f,.044f,.98f);
        const FLinearColor Gold(.92f,.62f,.26f), Parchment(.97f,.92f,.81f), Muted(.57f,.57f,.53f);
        const FLinearColor Line(.22f,.17f,.102f,.84f), Tint(.076f,.065f,.052f,.94f);
        auto Rect=[&](float X,float Y,float W,float H)
        {
            return G.ToPaintGeometry(FVector2f(W*S,H*S),FSlateLayoutTransform(FVector2f(B.Left+X*S,B.Top+Y*S)));
        };
        auto Box=[&](float X,float Y,float W,float H,FLinearColor Col)
        {
            FSlateDrawElement::MakeBox(Out,++Layer,Rect(X,Y,W,H),White,ESlateDrawEffect::None,Col);
        };
        auto Text=[&](const FString& Str,float X,float Y,float Point,FLinearColor Col,bool Align=false,bool Bold=true)
        {
            const auto Font=FCoreStyle::GetDefaultFontStyle(Bold?TEXT("Bold"):TEXT("Regular"),FMath::Max(6,FMath::RoundToInt(Point*S)));
            const auto D=Measure->Measure(Str,Font);
            if (Align) X-=D.X/(2*S);
            Y-=D.Y/(2*S);
            FSlateDrawElement::MakeText(Out,++Layer,Rect(X,Y,620,50),Str,Font,ESlateDrawEffect::None,Col);
        };
        auto Stroke=[&](TArray<FVector2f> Points,FLinearColor Col,float Weight)
        {
            for (auto& V:Points) V*=S;
            FSlateDrawElement::MakeLines(Out,++Layer,Rect(0,0,PanelWidth,PanelHeight),Points,ESlateDrawEffect::None,Col,true,S*Weight);
        };
        Box(5,7,PanelWidth,PanelHeight,FLinearColor(0,0,0,.24f));
        Box(0,0,PanelWidth,PanelHeight,Line);
        Box(1,1,PanelWidth-2,PanelHeight-2,Ink);
        Box(0,0,PanelWidth,2,Gold);
        Text(TEXT("THE BELL MARKET"),32,36,11,Gold);
        Text(TEXT("Wardrobe"),30,77,27,Parchment);
        // A four-sided clasp in the same gold as the belt hardware.
        Stroke({{336,64},{359,38},{382,64},{359,90},{336,64}},Line,1.6f);
        Stroke({{350,64},{359,46},{368,64},{359,82},{350,64}},Gold,1.8f);
        Stroke({{339,64},{379,64}},Gold,1.3f);
        Box(26,113,366,1,Line);
        static const TCHAR* Captions[]={TEXT("FACE"),TEXT("SKIN TONE"),TEXT("HAIRSTYLE"),TEXT("HAIR COLOR"),
            TEXT("BUILD"),TEXT("OUTFIT"),TEXT("HEADGEAR")};
        static_assert(UE_ARRAY_COUNT(Captions)==Rows);
        for (int32 I=0;I<Rows;++I)
        {
            const auto Field=EWardrobe(I);
            const float Y=First+Pitch*I;
            const bool Disabled=(Field==EWardrobe::Headgear && !Hero->HasCap()) ||
                (Field==EWardrobe::Dye && Hero->Appearance.Hair==3);
            const bool Chosen=Field==Owner->Row;
            const bool Lit=Chosen || Hover==I;
            if (Lit && !Disabled)
            {
                Box(24,Y+2,370,Pitch-5,Chosen ? Tint : Dim);
                if (Chosen) Box(24,Y+2,3,Pitch-5,Gold);
            }
            Text(Captions[I],40,Y+21,10,Disabled?Muted:Gold);
            Text(Hero->ChoiceName(Field),40,Y+47,Disabled?13:16,Disabled?Muted:Parchment,false,!Disabled);
            if (!Disabled)
            {
                for (int32 D : {-1,1})
                {
                    const float X=D<0?300:360;
                    const bool Hot=Hover==I && HoverStep==D;
                    Box(X-23,Y+15,46,44,Hot?Gold:Dim);
                    Stroke({{X-3*D,Y+29},{X+4*D,Y+37},{X-3*D,Y+45}},Hot?Ink:Parchment,2.1f);
                }
            }
        }
        Box(26,657,366,1,Line);
        Text(TEXT("Tab   Next outfit       7   Base Form       F   View"),209,680,11,Muted,true,false);
        Box(26,704,135,55,Hover==BackButton?Tint:Dim);
        Text(TEXT("Cancel   Esc"),93,731,12,Parchment,true);
        Box(172,704,220,55,Hover==SaveButton?Parchment:Gold);
        Text(TEXT("Save   Enter"),282,731,14,Ink,true);
        const float X=(B.Center-B.Left)/S, Y=(B.Bottom-B.Top)/S;
        for (int32 I=0;I<2;++I)
        {
            const bool Current=I==int32(Hero->WardrobeZoom>.5f);
            const float CX=X+(I?77:-77);
            Box(CX-77,Y,154,46,Hover==FullButton+I?Tint:Ink);
            if (Current) Box(CX-77,Y,154,2,Gold);
            Text(I?TEXT("Portrait"):TEXT("Full body"),CX,Y+23,12,Current?Gold:Parchment,true);
        }
        Box(X-160,33-B.Top/S,320,36,FLinearColor(.006f,.009f,.014f,.82f));
        Text(TEXT("Drag to rotate     /     Scroll to zoom"),X,51-B.Top/S,11,Parchment,true,false);
        return Layer;
    }
};
}

void ABoroughController::OpenWardrobe()
{
    auto* Hero=Cast<ABoroughPawn>(GetPawn());
    auto* Viewport=GetWorld()->GetGameViewport();
    if (!Hero || !Hero->bInTown || !Hero->WardrobeReady() || Hero->Duel.Action!=BoroughDuel::Move::Idle ||
        !Hero->GetCharacterMovement()->IsMovingOnGround() || Menu.IsValid() || !Viewport) return;
    OriginalAppearance=Hero->Appearance;
    OriginalOutfit=Hero->Look;
    Row=EWardrobe::Face;
    FlushPressedKeys();
    Hero->SetWardrobeView(this,true);
    Menu=SNew(SBoroughTailor,this);
    Viewport->AddViewportWidgetContent(Menu.ToSharedRef(),100);
    if (!FApp::IsUnattended())
    {
        bShowMouseCursor=true;
        SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Menu).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    }
}

void ABoroughController::CloseWardrobe(bool Save)
{
    auto* Hero=Cast<ABoroughPawn>(GetPawn());
    if (!Hero || !Hero->bWardrobe || !Menu.IsValid()) return;
    if (Save)
    {
        Settings.Look=Hero->Look;
        Settings.Appearance=Hero->Appearance;
        if (!FApp::IsUnattended()) Settings.Save();
    }
    else Hero->Customize(OriginalAppearance,OriginalOutfit);
    Hero->SetWardrobeView(this,false);
    if (auto* Viewport=GetWorld()->GetGameViewport()) Viewport->RemoveViewportWidgetContent(Menu.ToSharedRef());
    Menu.Reset();
    FlushPressedKeys();
    bShowMouseCursor=false;
    bSkipLook=true;
    if (!FApp::IsUnattended()) SetInputMode(FInputModeGameOnly());
}

bool ABoroughController::WardrobeKey(FKey Key)
{
    auto* Hero=Cast<ABoroughPawn>(GetPawn());
    if (!Hero || !Hero->bWardrobe) return false;
    if (Key==EKeys::Escape) CloseWardrobe(false);
    else if (Key==EKeys::V || Key==EKeys::Enter) CloseWardrobe(true);
    else if (Key==EKeys::F) Hero->WardrobeZoom=Hero->WardrobeZoom>.5f ? 0.f : 1.f;
    else if (Key==EKeys::Tab) { Row=EWardrobe::Outfit; Hero->Cycle(Row,1); }
    else if (Key==EKeys::Seven) { Row=EWardrobe::Outfit; Hero->Wear(ABoroughPawn::StudyLook); Hero->WardrobeZoom=0; }
    else if (Key==EKeys::Up || Key==EKeys::Down) Row=EWardrobe((int32(Row)+(Key==EKeys::Up ? Rows-1 : 1))%Rows);
    else if (Key==EKeys::Left || Key==EKeys::Right) Hero->Cycle(Row,Key==EKeys::Left?-1:1);
    else return false;
    return true;
}
