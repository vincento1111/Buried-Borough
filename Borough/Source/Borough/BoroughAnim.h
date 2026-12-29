#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "BoroughAnim.generated.h"

UCLASS()
class UBoroughAnim : public UAnimInstance
{
    GENERATED_BODY()
protected:
    virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
    virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override;
};
