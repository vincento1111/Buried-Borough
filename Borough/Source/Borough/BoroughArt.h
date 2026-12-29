#pragma once
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace BoroughArt
{
inline UStaticMesh* Shape(int Type)
{
    static const TCHAR* Paths[] = { TEXT("/Engine/BasicShapes/Cube.Cube"),
        TEXT("/Engine/BasicShapes/Sphere.Sphere"),TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),
        TEXT("/Engine/BasicShapes/Cone.Cone") };
    return LoadObject<UStaticMesh>(nullptr, Paths[Type]);
}
inline FLinearColor Paint(uint32 Hex)
{
    return FLinearColor::FromSRGBColor(FColor((Hex>>16)&255,(Hex>>8)&255,Hex&255));
}
inline void Tint(UStaticMeshComponent* Part, uint32 Hex)
{
    auto* Surface = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Art/M_Borough.M_Borough"));
    if (UMaterialInstanceDynamic* Mat = Part->CreateDynamicMaterialInstance(0,Surface))
    {
        Mat->SetVectorParameterValue(TEXT("Color"),Paint(Hex));
        float Glow = .105f;
        if (Hex == 0xFFD58D || Hex == 0x9FEDFF) Glow = 7.f;
        else if (Hex == 0xE39B5A) Glow = 1.65f;
        else if (Hex == 0x7ABFD4 || Hex == 0xF5E1AC) Glow = 2.8f;
        Mat->SetScalarParameterValue(TEXT("Glow"),Glow);
        if (Hex == 0x314453 || Hex == 0x788897 || Hex == 0xD1D8D6)
            Mat->SetScalarParameterValue(TEXT("Roughness"),.21f);
    }
}
}
