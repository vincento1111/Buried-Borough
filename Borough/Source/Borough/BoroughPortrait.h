#pragma once
#include "CoreMinimal.h"

// All distances are centimetres. The hair state lives on the wearer so
// swapping outfits doesn't restart a blink or lose the current momentum.
struct FBoroughHair
{
    FVector Flow=FVector::ZeroVector, Tips=FVector::ZeroVector, Spin=FVector::ZeroVector;
    FVector FlowSpeed=FVector::ZeroVector, TipSpeed=FVector::ZeroVector;
    FVector LastTravel=FVector::ZeroVector;
    double LastFacing=0, SpinSpeed=0;
    bool bReady=false;
    void Step(float Dt,const FVector& Velocity,double Facing,float Gait);
};

struct FBoroughEyes
{
    FRandomStream Random{75229};
    FVector2D Glance=FVector2D::ZeroVector, Aim=FVector2D::ZeroVector;
    float Blink=0, BlinkIn=1.38f, GlanceIn=.83f, Duration=.22f;
    bool bReturn=false, bDouble=false;
    void Step(float Dt,bool Alert,bool Dead,float Speed,float Yaw,float Pitch);
};
