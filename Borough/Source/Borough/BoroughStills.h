#pragma once
#if !UE_BUILD_SHIPPING
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "UnrealClient.h"

// For offscreen software proofs, keep the full simulation but spend raster
// time on the requested frame and its neighbours only. Hardware previews and
// the film retain temporal history across the entire run.
template<class Schedule>
void BoroughStill(UWorld* World, Schedule& Later, float Time, const TCHAR* Name)
{
    if (FParse::Param(FCommandLine::Get(),TEXT("SparseStills")) &&
        FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen")))
    {
        if (auto* View=World->GetGameViewport())
        {
            View->bDisableWorldRendering=true;
            // Give fine hair a few samples of temporal AA after a camera cut.
            const float Warmup=FParse::Param(FCommandLine::Get(),TEXT("HeadPreview")) ? .133f : .054f;
            Later(Time-Warmup,[View](){View->bDisableWorldRendering=false;});
            Later(Time+.036f,[View](){View->bDisableWorldRendering=true;});
        }
    }
    Later(Time,[Name](){FScreenshotRequest::RequestScreenshot(Name,true,false);});
}
#endif
