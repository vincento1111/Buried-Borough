#pragma once
#include "CoreMinimal.h"
class ABoroughMode;
class UWorld;

namespace BoroughSound
{
    enum class Cue : uint8
    {
#define BOROUGH_SOUND(Name, Variations) Name,
#include "CombatSounds.inl"
#undef BOROUGH_SOUND
        Count
    };
    bool Load(ABoroughMode& Mode);
    void Play(UWorld* World, Cue Sound, float Gain);
    void At(UWorld* World, Cue Sound, float Gain, const FVector& Origin);
#if !UE_BUILD_SHIPPING
    void RenderFrame(UWorld* World, int32 Frame);
    void SavePreview(UWorld* World);
#endif
}
