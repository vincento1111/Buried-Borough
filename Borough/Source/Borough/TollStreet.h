#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TollStreet.generated.h"

class UProceduralMeshComponent;
class ABoroughPawn;

UCLASS()
class ATollStreet : public AActor
{
    GENERATED_BODY()
public:
    ATollStreet();
    virtual void BeginPlay() override;
    virtual void Tick(float Dt) override;
    void Follow(ABoroughPawn* Human,ABoroughPawn* Beast);
    bool Ready() const;
private:
    UPROPERTY() TObjectPtr<ABoroughPawn> Man;
    UPROPERTY() TObjectPtr<ABoroughPawn> Dog;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Cloth;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Dust;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Flood;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Shafts;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> GreatBell;
    struct FWake { FVector Pos; float Age,Size; };
    TArray<FWake> Waves;
    FVector Tail[2][22]{},Prior[2][22]{};
    FVector Feet[2]{};
    float Age=0,Travelled[2]{};
    int32 SeenReset=-1;
    void Details(float Dt);
    void Scarf(float Dt);
};
