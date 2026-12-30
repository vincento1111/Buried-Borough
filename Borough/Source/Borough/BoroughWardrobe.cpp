#include "BoroughPlay.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"

namespace
{
const FName Faces[]={NAME_None,TEXT("Hawk"),TEXT("Granite"),TEXT("Willow")};
const FName Builds[]={NAME_None,TEXT("Lithe"),TEXT("Brawny"),TEXT("Stout")};
const FLinearColor Tones[]={{1,1,1},{1.25f,1.31f,1.41f},{.67f,.54f,.45f},{.32f,.226f,.196f}};
const FLinearColor Dyes[]={{1,1,1},{.205f,.31f,.42f},{2.1f,1.06f,.61f},{3.6f,6.6f,8.35f}};

USkeletalMeshComponent* AddPiece(USkeletalMeshComponent* Parent)
{
    auto* Piece=NewObject<USkeletalMeshComponent>(Parent->GetOwner());
    Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Piece->SetGenerateOverlapEvents(false);
    Piece->SetupAttachment(Parent);
    Piece->bUseAttachParentBound=true;
    Piece->RegisterComponent();
    return Piece;
}
}

bool ABoroughPawn::LoadWardrobe()
{
    for (const TCHAR* Name : {TEXT("Locks_Sweep"),TEXT("Locks_Knot"),TEXT("Locks_Curls"),
        TEXT("Cap_Warden"),TEXT("Cap_Veil"),TEXT("Cap_Hunter"),TEXT("Cap_Oracle"),TEXT("Cap_Duelist")})
    {
        auto* Piece=LoadObject<USkeletalMesh>(nullptr,*FString::Printf(TEXT("/Game/Kestrel/Wardrobe/%s.%s"),Name,Name));
        if (!Piece || Piece->GetSkeleton()!=Outfits[0]->GetSkeleton()) return false;
        Headpieces.Add(Piece);
    }
    const int32 Slot=GetMesh()->GetMaterialIndex(TEXT("Skin"));
    if (Slot==INDEX_NONE) return false;
    Complexion=UMaterialInstanceDynamic::Create(GetMesh()->GetMaterial(Slot),this);
    HairColour=UMaterialInstanceDynamic::Create(Headpieces[0]->GetMaterials()[0].MaterialInterface,this);
    Headdress=AddPiece(GetMesh());
    // Broad reflected light on the face and both arms. Reserve the second
    // channel so it never paints a moving pool of light onto the scenery.
    GetMesh()->SetLightingChannels(true,true,false);
    Headdress->SetLightingChannels(true,true,false);
    auto* Bounce=NewObject<UPointLightComponent>(this);
    Bounce->SetupAttachment(GetRootComponent());
    Bounce->SetLightingChannels(false,true,false);
    Bounce->SetCastShadows(false);
    Bounce->SetRelativeLocation(FVector(117,74,92));
    Bounce->SetAttenuationRadius(292);
    Bounce->SetSourceRadius(42);
    Bounce->SetLightColor(FLinearColor(1.f,.84f,.72f));
    Bounce->SetIntensity(2600);
    Bounce->RegisterComponent();
    Customize({},0);
    return WardrobeReady();
}

bool ABoroughPawn::WardrobeReady() const
{
    if (!Complexion || !HairColour || !Headdress || Outfits.Num()!=LookCount || Headpieces.Num()!=8) return false;
    for (const auto& Model : Outfits)
    {
        for (FName Name : {FName(TEXT("Blink")),FName(TEXT("LookLeft")),FName(TEXT("LookRight")),
            FName(TEXT("LookUp")),FName(TEXT("LookDown"))})
            if (!Model->FindMorphTarget(Name)) return false;
        for (int32 I=1;I<4;++I)
            if (!Model->FindMorphTarget(Faces[I]) || !Model->FindMorphTarget(Builds[I])) return false;
    }
    return true;
}

USkeletalMesh* ABoroughPawn::HeadpieceFor(int32 Outfit) const
{
    if (Appearance.Headgear && Outfit<5) return Headpieces[3+Outfit];
    return Appearance.Hair<3 ? Headpieces[Appearance.Hair].Get() : nullptr;
}

void ABoroughPawn::FitBody(USkeletalMeshComponent* Model) const
{
    // Match materials by slot name. Covered outfits and Base Form can have
    // different slot order after FBX import.
    Model->SetMaterialByName(TEXT("Skin"),Complexion);
    // Display unarmed, relaxed hands even when the preview mesh is paused.
    Model->SetMorphTarget(TEXT("Relax"),1.f);
    Model->SetMorphTarget(TEXT("CurlL"),.42f);
    Model->SetMorphTarget(TEXT("CurlR"),.36f);
    for (FName Grip : {FName(TEXT("BowGrip")),FName(TEXT("ShieldGrip")),FName(TEXT("HaftGrip")),
        FName(TEXT("StringHand")),FName(TEXT("OpenL")),FName(TEXT("OpenR"))})
        Model->SetMorphTarget(Grip,0.f);
    for (int32 I=1;I<4;++I)
    {
        Model->SetMorphTarget(Faces[I],Appearance.Face==I ? 1.f : 0.f);
        Model->SetMorphTarget(Builds[I],Appearance.Build==I ? 1.f : 0.f);
    }
}

void ABoroughPawn::Customize(const FBoroughAppearance& Choice,int32 Outfit)
{
    if (!Headdress || !Outfits.IsValidIndex(Outfit)) return;
    Appearance=Choice;
    if (GetMesh()->GetSkeletalMeshAsset()!=Outfits[Outfit])
    {
        GetMesh()->EmptyOverrideMaterials();
        GetMesh()->SetSkeletalMesh(Outfits[Outfit],false);
        if (FApp::CanEverRender()) GetMesh()->PrestreamTextures(2.f,true);
    }
    Look=Outfit;
    Complexion->SetVectorParameterValue(TEXT("Dye"),Tones[Appearance.Skin]);
    HairColour->SetVectorParameterValue(TEXT("Dye"),Dyes[Appearance.Dye]);
    FitBody(GetMesh());
    USkeletalMesh* Piece=HeadpieceFor(Look);
    if (Headdress->GetSkeletalMeshAsset()!=Piece)
    {
        Headdress->EmptyOverrideMaterials();
        Headdress->SetSkeletalMesh(Piece);
        Headdress->SetLeaderPoseComponent(GetMesh(),true);
    }
    if (Piece && !ShowingCap())
    {
        Headdress->SetMaterial(0,HairColour);
        if (bWardrobe && FApp::CanEverRender()) Headdress->PrestreamTextures(2.f,true);
    }
    Headdress->SetVisibility(Piece!=nullptr && GetMesh()->IsVisible());
}

void ABoroughPawn::SetFigureVisible(bool Visible)
{
    GetMesh()->SetVisibility(Visible);
    if (Headdress) Headdress->SetVisibility(Visible && Headdress->GetSkeletalMeshAsset()!=nullptr);
}

void ABoroughPawn::CopyHeadpiece(USkeletalMeshComponent* Model,int32 Outfit) const
{
    if (!Headdress) return;
    FitBody(Model);
    if (auto* Asset=HeadpieceFor(Outfit))
    {
        auto* Piece=AddPiece(Model);
        Piece->SetSkeletalMesh(Asset);
        Piece->SetLeaderPoseComponent(Model);
        if (!Appearance.Headgear || Outfit>=5) Piece->SetMaterial(0,HairColour);
    }
}

const TCHAR* ABoroughPawn::ChoiceName(EWardrobe Field) const
{
    static const TCHAR* FaceNames[]={TEXT("Original"),TEXT("Hawk"),TEXT("Granite"),TEXT("Willow")};
    static const TCHAR* SkinNames[]={TEXT("Warm"),TEXT("Fair"),TEXT("Bronze"),TEXT("Deep")};
    static const TCHAR* HairNames[]={TEXT("Side sweep"),TEXT("Topknot"),TEXT("Short curls"),TEXT("Shaved")};
    static const TCHAR* DyeNames[]={TEXT("Chestnut"),TEXT("Raven"),TEXT("Copper"),TEXT("Ash blond")};
    static const TCHAR* BuildNames[]={TEXT("Athletic"),TEXT("Lean"),TEXT("Powerful"),TEXT("Stout")};
    switch (Field)
    {
    case EWardrobe::Face:return FaceNames[Appearance.Face];
    case EWardrobe::Skin:return SkinNames[Appearance.Skin];
    case EWardrobe::Hair:return HairNames[Appearance.Hair];
    case EWardrobe::Dye:return Appearance.Hair==3 ? TEXT("Shaved") : DyeNames[Appearance.Dye];
    case EWardrobe::Build:return BuildNames[Appearance.Build];
    case EWardrobe::Outfit:return LookName(Look);
    case EWardrobe::Headgear:return !HasCap() ? TEXT("None with this outfit") : ShowingCap() ? TEXT("Shown") : TEXT("Hidden");
    default:return TEXT("");
    }
}

void ABoroughPawn::Cycle(EWardrobe Field,int32 Direction)
{
    auto Choice=Appearance;
    auto Next=[Direction](int32 Current,int32 Count=4){ return (Current+Count+Direction)%Count; };
    int32 Outfit=Look;
    switch (Field)
    {
    case EWardrobe::Face:Choice.Face=Next(Choice.Face);break;
    case EWardrobe::Skin:Choice.Skin=Next(Choice.Skin);break;
    case EWardrobe::Hair:Choice.Hair=Next(Choice.Hair);break;
    case EWardrobe::Dye:if (Choice.Hair==3) return; Choice.Dye=Next(Choice.Dye);break;
    case EWardrobe::Build:Choice.Build=Next(Choice.Build);break;
    case EWardrobe::Outfit:Outfit=Next(Outfit,LookCount);break;
    case EWardrobe::Headgear:if (!HasCap()) return; Choice.Headgear=!Choice.Headgear;break;
    default:return;
    }
    // Always show the feature being edited. Trying another outfit retains the
    // preferred headgear setting, even across a costume with no hat.
    if (Field<=EWardrobe::Dye)
    {
        if (ShowingCap()) Choice.Headgear=false;
        // The extra travel at the end of the zoom frames the part and the
        // nape when rotating a hairstyle. Leave the normal face view intact.
        WardrobeZoom=(Field==EWardrobe::Hair || Field==EWardrobe::Dye) ? 1.064f : 1.f;
    }
    else WardrobeZoom=0;
    Customize(Choice,Outfit);
}

void ABoroughPawn::SetWardrobeView(ABoroughController* Player,bool Enable)
{
    bWardrobe=Enable;
    Buffer=JumpBuffer=0;
    if (Enable)
    {
        if (!bInspecting) StoredAim=Player->GetControlRotation();
        bInspecting=true;
        WardrobeAngle=169;
        WardrobeFrame=WardrobeZoom=0;
        GetCharacterMovement()->StopMovementImmediately();
        ConsumeMovementInputVector();
        HeadYaw=HeadPitch=PivotWeight=Pivot=0;
        if (!WardrobeLight)
        {
            WardrobeLight=NewObject<UPointLightComponent>(this);
            WardrobeLight->SetCastShadows(false);
            WardrobeLight->SetLightColor(FLinearColor(1.f,.83f,.68f));
            WardrobeLight->SetAttenuationRadius(295);
            WardrobeLight->SetSourceRadius(23.f);
            WardrobeLight->RegisterComponent();
        }
        WardrobeLight->SetVisibility(true);
        UpdateWardrobeView(Player,0);
    }
    else
    {
        bInspecting=false;
        if (WardrobeLight) WardrobeLight->SetVisibility(false);
        Player->SetControlRotation(StoredAim);
        Arm->SocketOffset=FVector(0,52,15);
        Arm->TargetOffset=FVector(0,0,43);
        Arm->TargetArmLength=Player->Settings.Distance;
        Camera->SetFieldOfView(Player->Settings.Fov);
    }
}

void ABoroughPawn::UpdateWardrobeView(ABoroughController* Player,float Dt)
{
    int32 Width=0,Height=0;
    Player->GetViewportSize(Width,Height);
    const double Ratio=Height>0 ? double(Width)/Height : 16./9.;
    WardrobeFrame=FMath::FInterpTo(WardrobeFrame,WardrobeZoom,Dt,13.f);
    const float T=WardrobeFrame;
    const bool Tall=ShowingCap() && Look<4;
    const float Crown=ShowingCap() ? 0.f : FMath::SmoothStep(1.f,1.08f,T);
    const float ViewHeight=FMath::Lerp(Tall?276.f:246.f,Tall?91.f:57.f,T);
    const float Centre=FMath::Lerp(Tall?108.f:94.f,Tall?169.f:163.f,T)+1.2f*Crown;
    const double Reach=ViewHeight*.5*Ratio;
    const float Fov=49.f;
    const FRotator Rotation(-3.+2.*T-8.*Crown,GetActorRotation().Yaw+WardrobeAngle,0.);
    Player->SetControlRotation(Rotation);
    Arm->TargetArmLength=Reach/FMath::Tan(FMath::DegreesToRadians(Fov*.5f));
    Arm->SocketOffset=FVector(0,-Reach*.265,0);
    Arm->TargetOffset=FVector(0,0,Centre-91.);
    Camera->SetFieldOfView(Fov);
    // At portrait range the key light is much closer to the forehead.
    // Keep detail in the bright cheek and hairline as the camera moves in.
    WardrobeLight->SetIntensity(FMath::Lerp(4600.f,1840.f,FMath::SmoothStep(.38f,1.f,T)));
    WardrobeLight->SetWorldLocation(GetActorLocation()-Rotation.Vector()*116.f
        +FRotationMatrix(Rotation).GetUnitAxis(EAxis::Y)*63.f+FVector(0,0,112));
}
