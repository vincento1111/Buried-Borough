#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Duel.h"
#include "BoroughPortrait.h"
#include "BoroughPlay.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;
class USpringArmComponent;
class UCameraComponent;
class UAnimSequence;
class UProceduralMeshComponent;
class UPoseableMeshComponent;
class SWidget;
class USoundWave;
class USoundAttenuation;
class UMaterialInstanceDynamic;
struct FBoroughRagdoll;

struct FBladeSample
{
    FVector Shoulder, Grip, Tip;
    float Age;
    FBladeSample Between(const FBladeSample& Next, float Alpha, bool Thrust) const;
};

USTRUCT()
struct FBoroughSpark
{
    GENERATED_BODY()
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Orb;
    UPROPERTY() TObjectPtr<UPointLightComponent> Glow;
    FVector Velocity = FVector::ZeroVector;
    float Life = 0;
    float Burst = 0;
    float Power = 0;
    FVector Normal = FVector::UpVector;
};

struct FBoroughArrow
{
    FVector Tip=FVector::ZeroVector, Velocity=FVector::ZeroVector;
    float Life=0;
    BoroughDuel::Kind Type=BoroughDuel::Kind::Arrow;
    float Power=0;
};

enum class EWardrobe : uint8 { Face, Skin, Hair, Dye, Build, Outfit, Headgear, Count };

struct FBoroughAppearance
{
    int32 Face=0, Skin=0, Hair=0, Dye=0, Build=0;
    bool Headgear=false;
    bool operator==(const FBoroughAppearance&) const = default;
};

struct FBoroughSettings
{
    static constexpr float MaxSensitivity = 8.f;
    float Sensitivity = 4, Fov = 83, Distance = 405, RenderScale = 100;
    float FollowMs = 35;
    float EffectsVolume = .85f;
    bool bInvert = false, bSpaceDodges = false;
    int32 Look = 0;
    FBoroughAppearance Appearance;
    void Load();
    void Save() const;
    void ApplyResolution() const;
};

UCLASS()
class ABoroughController : public APlayerController
{
    GENERATED_BODY()
public:
    virtual void BeginPlay() override;
    virtual bool InputKey(const FInputKeyEventArgs& Params) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    void ToggleMenu();
    void OpenWardrobe();
    void CloseWardrobe(bool Save);
    bool WardrobeKey(FKey Key);
    EWardrobe Row=EWardrobe::Face;
    FBoroughAppearance OriginalAppearance;
    int32 OriginalOutfit=0;
    FBoroughSettings Settings;
    TSharedPtr<SWidget> Menu;
    bool bSkipLook = false;
    bool bHints = true;
};

UCLASS()
class ABoroughMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ABoroughMode();
    virtual void BeginPlay() override;
    static FVector MarketCenter() { return FVector(-14000,0,0); }
    bool bInMarket = true;
    bool bFirstToll = false;
    void StartToll();
    void ResetToll();
#if !UE_BUILD_SHIPPING
    void TestToll(bool Photos);
    void TestGaits(bool Photos);
#endif
    bool bPlate=false;
    bool bSolo=false;
    UPROPERTY() TArray<TObjectPtr<USoundWave>> Sounds;
    UPROPERTY() TObjectPtr<USoundAttenuation> CombatAttenuation;
    TArray<int32> SoundRotation;
    TArray<double> LastCue;
    void SetFoes(bool Enabled);
    int32 LivingFoes() const;
    void ApplyPreset();
    void EnterMarket();
    bool TryPortal();
    void RestartDuel(bool bNewPortal);
#if !UE_BUILD_SHIPPING
    void RunInputTest(bool bInitial);
    bool bLineup = false;
    int32 ReelFrame = INDEX_NONE;
    double ReelEpoch = 0;
    FString SoundEvents;
    void CaptureMotion();
    void CaptureImpact();
    void CaptureBelfry();
    void RunGroupTest(bool Prior);
#endif
    UPROPERTY() TObjectPtr<class ABoroughPawn> Hero;
    UPROPERTY() TObjectPtr<class ABoroughPawn> Scavenger;
    int32 Arrival = -1;
    int32 Preset = 0;
};

UCLASS()
class ABoroughMarket : public AActor
{
    GENERATED_BODY()
public:
    ABoroughMarket();
    virtual void BeginPlay() override;
};

UCLASS()
class ABoroughPawn : public ACharacter
{
    GENERATED_BODY()
public:
    ABoroughPawn();
    virtual void Tick(float Dt) override;
    virtual void Landed(const FHitResult& Hit) override;
    void Prepare(BoroughDuel::Role Role, ABoroughPawn* Player=nullptr);
    void ResetAt(FVector Foot, float Yaw, bool ThroughPortal = true);
    BoroughDuel::Fighter Duel;
    float Flash = 0, ArrivalTime = 0;
    bool bFoe = false, bAwake = false;
    bool bToll = false;
    UPROPERTY() TObjectPtr<UPoseableMeshComponent> Hound;
    void BuildHound();
    void PoseHound(float Dt);
    void Hunt(float Dt);
    BoroughDuel::Role Duty=BoroughDuel::Role::Player;
    float MaxLife=100;
    const TCHAR* EnemyName() const;
    bool ActiveTarget() const { return !IsHidden() && Duel.Life>0; }
    UPROPERTY() TArray<TObjectPtr<ABoroughPawn>> Foes;
    UPROPERTY() TObjectPtr<ABoroughPawn> FocusTarget;
    float ObscuredTime=0;
    bool HasFocus() const { return FocusTarget && FocusTarget->ActiveTarget() && Duel.Life>0 && !bInspecting; }
    FVector FocusPoint() const { return FocusTarget->GetActorLocation()+FVector(0,0,26); }
    UPROPERTY() TObjectPtr<ABoroughPawn> Quarry;
    UPROPERTY() TObjectPtr<UCameraComponent> Camera;
    UPROPERTY() TArray<TObjectPtr<UAnimSequence>> Clips;
    UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Outfits;
    static constexpr int32 StudyLook = 6;
    static constexpr int32 LookCount = StudyLook+1;
    bool HideEquipment() const { return bWardrobe || (Look==StudyLook && (bInTown || (bInspecting && Duel.Action==BoroughDuel::Move::Idle))); }
    int32 Look = 0;
    FBoroughAppearance Appearance;
    bool bWardrobe=false;
    float WardrobeAngle=169.f, WardrobeZoom=0, WardrobeFrame=0;
    bool HasCap() const { return Look<5; }
    bool ShowingCap() const { return Appearance.Headgear && HasCap(); }
    void Customize(const FBoroughAppearance& Choice,int32 Outfit);
    void Cycle(EWardrobe Field,int32 Direction);
    const TCHAR* ChoiceName(EWardrobe Field) const;
    void SetWardrobeView(ABoroughController* Player,bool Enable);
    void UpdateWardrobeView(ABoroughController* Player,float Dt);
    bool WardrobeReady() const;
    void CopyHeadpiece(USkeletalMeshComponent* Model,int32 Outfit) const;
    void SetFigureVisible(bool Visible);
    bool bInspecting = false;
    bool bZoom = false;
    float HeadYaw=0, HeadPitch=0, Pivot=0, PivotPhase=0, PivotWeight=0;
    float HitAge=2, HitPower=0;
    FVector HitVector=FVector::ZeroVector;
    float CombatDt=0;
    void Equip(BoroughDuel::Weapon Weapon);
    const TCHAR* WeaponName() const;
    void Wear(int32 Index);
    static const TCHAR* LookName(int32 Index);
    bool bBound = false, bUsedAirDodge = false;
    bool bPushLeft=false, bJumpStride=false, bNextPushLeft=false;
    bool bChainRequested = false;
    bool bInTown = false;
    static constexpr float EquipDuration = .78f;
    float EquipLeft = 0;
    float DrawPhase() const
    {
        const float Time=EquipLeft/EquipDuration;
        return bInTown ? Time : 1-Time;
    }
    float StepTaken = 0;
    static constexpr float LeapSpeed = 478.f, BoundSpeed = 413.f;
    FVector DodgeDirection = FVector::ZeroVector;
    float Gait = 0, Breathing = 0, FallTime = 0, LandingTime = 0;
    float NockGrip = 0;
    static constexpr float LandingDuration = .225f;
    int32 ResetCount = 0;
private:
    friend class ABoroughMode;
    TArray<FTransform> AnimalBind;
    float HoundPhase=0, HoundClock=0, HoundPace=0;
    UPROPERTY() TArray<TObjectPtr<USkeletalMesh>> Headpieces;
    UPROPERTY() TObjectPtr<USkeletalMeshComponent> Headdress;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Complexion;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HairColour;
    FBoroughHair Hair;
    FBoroughEyes Eyes;
    void StepPortrait(float Dt);
    UPROPERTY() TObjectPtr<UPointLightComponent> WardrobeLight;
    bool LoadWardrobe();
    USkeletalMesh* HeadpieceFor(int32 Outfit) const;
    void FitBody(USkeletalMeshComponent* Model) const;
    float LastYaw=0, OrbitDistance=352;
    void TurnBody(float Dt,float AimYaw,float AimPitch,bool Moving,bool CanTurn);
    float PullTime=0;
    FVector Mark=FVector::ZeroVector;
    bool bLocked=false;
    void AdvancingStep(FVector Direction,float Speed);
    void FireAtPlayer();
    void AimBow(const FVector& Hand,const FVector& Fingers,float Draw);
    void AimFire(const FVector& Gem,float Build);
    void WakeGroup();
    bool CanSee(const ABoroughPawn* Target,bool bIgnoreFoes=false) const;
    ABoroughPawn* PickFocus(float ViewYaw,int Direction) const;
    void UpdateFocus(float Dt,float ViewYaw,bool Toggle,int Direction);
    ABoroughPawn* Victim(const FHitResult& Hit) const;
    ABoroughPawn* BestTarget(float Range,float Dot) const;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Lightning;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> BowParts;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Plates;
    bool bScavengerKit=false;
    bool DressScavenger();
    FBoroughArrow Arrows[8];
    bool bLoose=false;
    UPROPERTY() TObjectPtr<ABoroughPawn> Tethered;
    float RadiusFX=0;
    float SpellFX=0;
    FVector SpellStart=FVector::ZeroVector,SpellEnd=FVector::ZeroVector;
    BoroughDuel::Move SpellFXType=BoroughDuel::Move::Idle;
    void MakeEffects();
    void ClearEffects();
    void ShowPlate(bool Enabled);
    void BowPose();
    void StepArrows(float Dt);
    void StepEffects(float Dt);
    void ArcSpell(BoroughDuel::Move Action);
    void ShowArrow(int32 Index,const FVector& Tip,const FVector& Direction,bool Frost);
    FVector TipPosition() const;
    FVector SparkOrigin() const;
    FVector AimPoint(const FVector& Origin) const;
    float LaunchDistance=0;
    FRotator StoredAim = FRotator::ZeroRotator;
    double TakeoffZ = 0;
    FVector LastCameraAnchor = FVector::ZeroVector;
    float StepScale = 0;
    UPROPERTY() TObjectPtr<USpringArmComponent> Arm;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Rig;
    TSharedPtr<FBoroughRagdoll> Ragdoll;
    FVector DeathImpulse=FVector::ZeroVector, DeathPoint=FVector::ZeroVector;
    void StepRagdoll(float Dt);
    UPROPERTY() TArray<FBoroughSpark> Sparks;
    int32 Charge = INDEX_NONE;
    bool bReleaseSpark = false;
    UPROPERTY() TArray<TObjectPtr<ABoroughPawn>> CutTargets;
    float BladePhase = -1;
    FBladeSample PreviousBlade{};
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> BladeTrail;
    TArray<FBladeSample> TrailSamples;
    void MakeTrail();
    void UpdateTrail(const FBladeSample& Blade);
    void ClearTrail();
    UPROPERTY() TObjectPtr<UPointLightComponent> Impact;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> PortalShards;
    UPROPERTY() TObjectPtr<UPointLightComponent> PortalLight;
    FVector PortalBase = FVector::ZeroVector;
    FVector Travel = FVector::ZeroVector;
    BoroughDuel::Move Pending = BoroughDuel::Move::Idle;
    float Buffer = 0, JumpBuffer = 0, Stride = 0, Turn = 0, Pause = 0;
    int32 Pattern = 0;
    void MakeRig();
    bool MakeKnight();
    void StepKnight(float Dt);
    void Pose(float Dt);
    void AnimateArrival();
    void ReadKeys(APlayerController* PC, float Dt);
    void StepIntoStrike(float Distance);
    void FollowPlayer(float Dt, float FollowMs);
    void Think(float Dt);
    void Connect(BoroughDuel::Move Move);
    void WeaponPose();
    void SweepBlade(const FBladeSample& Blade);
    void UpdateSpark(const FVector& Hand);
    void Fly(float Dt);
    bool ReceiveStrike(ABoroughPawn* Source,BoroughDuel::Strike Blow, FVector From, FVector Direction,FVector Point);
};

UCLASS()
class ABoroughHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    TSharedPtr<SWidget> Overlay;
};
