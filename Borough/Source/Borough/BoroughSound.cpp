#include "BoroughSound.h"
#include "BoroughPlay.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundAttenuation.h"
#include "AudioMixerDevice.h"
#if !UE_BUILD_SHIPPING
#include "Audio.h"
#include "AudioDevice.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#endif

namespace BoroughSound
{
    struct FCueInfo { const TCHAR* Name; int32 Variations; };
    static constexpr FCueInfo Bank[]={
#define BOROUGH_SOUND(Name, Variations) {TEXT(#Name), Variations},
#include "CombatSounds.inl"
#undef BOROUGH_SOUND
    };
    static_assert(UE_ARRAY_COUNT(Bank)==int32(Cue::Count));

    static constexpr int32 FirstClip(int32 Group)
    {
        int32 Index=0;
        for (int32 I=0;I<Group;++I) Index+=Bank[I].Variations;
        return Index;
    }

    bool Load(ABoroughMode& Mode)
    {
        if (!Mode.CombatAttenuation)
        {
            Mode.CombatAttenuation=NewObject<USoundAttenuation>(&Mode);
            auto& A=Mode.CombatAttenuation->Attenuation;
            // Unreal's offline renderer advertises eight speakers on a stereo
            // output. Keep distance and filtering when the speaker map is invalid.
            const auto* Device=static_cast<Audio::FMixerDevice*>(Mode.GetWorld()->GetAudioDeviceRaw());
            A.bSpatialize=Device && Device->GetNumDeviceChannels()>=2 &&
                Device->GetChannelArray().Num()==Device->GetNumDeviceChannels();
            UE_LOG(LogTemp,Display,TEXT("Borough audio channels=%d speakers=%d spatial=%d"),
                Device?Device->GetNumDeviceChannels():0,Device?Device->GetChannelArray().Num():0,int(A.bSpatialize));
            A.bAttenuate=true;
            A.AttenuationShapeExtents=FVector(280,0,0);
            A.FalloffDistance=1740;
            A.NonSpatializedRadiusStart=120;
            A.NonSpatializedRadiusEnd=25;
            A.bAttenuateWithLPF=true;
            A.LPFRadiusMin=520;
            A.LPFRadiusMax=1740;
            A.LPFFrequencyAtMin=18500;
            A.LPFFrequencyAtMax=4700;
            Mode.SoundRotation.Init(0,int32(Cue::Count));
            Mode.LastCue.Init(-10.,int32(Cue::Count));
            for (const auto& Entry:Bank)
                for (int32 I=1;I<=Entry.Variations;++I)
                {
                    const FString Name=FString::Printf(TEXT("S_%s_%d"),Entry.Name,I);
                    auto* Wave=LoadObject<USoundWave>(nullptr,*(TEXT("/Game/Iron/")+Name+TEXT(".")+Name));
                    Mode.Sounds.Add(Wave);
                    if (!Wave) UE_LOG(LogTemp,Error,TEXT("Missing combat audio %s"),*Name);
                }
            UE_LOG(LogTemp,Display,TEXT("Borough audio loaded %d clips / %d actions"),Mode.Sounds.Num(),int32(Cue::Count));
        }
        for (const auto& Sound:Mode.Sounds)
            if (!Sound || Sound->GetDuration()<.06f || Sound->NumChannels!=1) return false;
        return Mode.Sounds.Num()==FirstClip(int32(Cue::Count));
    }

    static void Emit(UWorld* World,Cue Sound,float Gain,const FVector* Origin)
    {
        auto* Mode=World ? World->GetAuthGameMode<ABoroughMode>() : nullptr;
        if (!Mode || !Mode->CombatAttenuation) return;
        auto* Player=Cast<ABoroughController>(World->GetFirstPlayerController());
        if (Player) Gain*=Player->Settings.EffectsVolume;
        if (Gain<=0) return;
        const int32 Group=int32(Sound);
        const double Now=World->GetTimeSeconds();
        // One broad cut, volley or landing can contact several bodies in the same frame.
        // Leave separate attacks and their early warnings independent.
        const bool Foot=Sound==Cue::Step || Sound==Cue::Run;
        const float Window=Foot?.040f:Sound==Cue::Fall?.12f:.034f;
        if (Origin && Now-Mode->LastCue[Group]<Window) return;
        Mode->LastCue[Group]=Now;
        int32& Variant=Mode->SoundRotation[Group];
        const int32 Index=FirstClip(Group)+Variant;
        Variant=(Variant+1)%Bank[Group].Variations;
        auto* Wave=Mode->Sounds[Index].Get();
        if (!Wave) return;
        const float Spread=Sound==Cue::Bell?0.f:Foot?.063f:.037f;
        const float Pitch=1.f+FMath::FRandRange(-Spread,Spread);
#if !UE_BUILD_SHIPPING
        // Event sidecar lets the silent offscreen reel use the exact same edited takes.
        if (Mode->ReelFrame>=24)
        {
            float Pan=0, Level=Gain;
            if (Origin && Mode->Hero && Player)
            {
                const auto D=*Origin-Mode->Hero->GetActorLocation();
                Pan=FVector::DotProduct(D.GetSafeNormal2D(),FRotationMatrix(Player->GetControlRotation()).GetUnitAxis(EAxis::Y));
                Level*=FMath::Clamp((2020.-D.Size())/1740.,0.,1.);
            }
            Mode->SoundEvents+=FString::Printf(TEXT("%d %s %.5f %.5f %.5f\n"),
                Mode->ReelFrame-24,*Wave->GetName(),Level,Pitch,Pan);
        }
#endif
        if (!World->AllowAudioPlayback()) return;
        // A little headroom for several nearby strikes at the same time.
        Gain*=1.5f;
        if (Origin)
            UGameplayStatics::PlaySoundAtLocation(World,Wave,*Origin,Gain,Pitch,0,Mode->CombatAttenuation);
        else UGameplayStatics::PlaySound2D(World,Wave,Gain,Pitch,0.f,nullptr,nullptr,false);
    }

    void Play(UWorld* World,Cue Sound,float Gain) { Emit(World,Sound,Gain,nullptr); }
    void At(UWorld* World,Cue Sound,float Gain,const FVector& Origin) { Emit(World,Sound,Gain,&Origin); }

#if !UE_BUILD_SHIPPING
    // Capture only this game's submix. SilentMix checks the native speaker
    // layout with the game's output faded out after the submix, before playback.
    void RenderFrame(UWorld* World,int32 Frame)
    {
        auto* Device=World->GetAudioDeviceRaw();
        auto* Mode=World->GetAuthGameMode<ABoroughMode>();
        if (!Device || !Mode) return;
        if (!Device->IsNonRealtime())
        {
            if (Frame==-24 && FApp::IsUnattended() && FParse::Param(FCommandLine::Get(),TEXT("SilentMix")))
            {
                Device->FadeOut();
                Mode->ReelEpoch=FPlatformTime::Seconds()+.60;
            }
            if (Mode->ReelEpoch==0) return;
            const double Wait=Mode->ReelEpoch+Frame/40.-FPlatformTime::Seconds();
            if (Wait>0) FPlatformProcess::SleepNoStats(float(Wait));
            if (Frame==0) Mode->ReelEpoch=FPlatformTime::Seconds();
        }
        if (Frame==0) Device->StartRecording(nullptr,12.f);
    }
    void SavePreview(UWorld* World)
    {
        auto* Mode=World->GetAuthGameMode<ABoroughMode>();
        if (!Mode || Mode->ReelFrame<0) return;
        const auto Folder=FPaths::ScreenShotDir();
        IFileManager::Get().MakeDirectory(*Folder,true);
        FFileHelper::SaveStringToFile(Mode->SoundEvents,*(Folder/TEXT("MotionEvents.txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        auto* Device=World->GetAudioDeviceRaw();
        if (!Device || (!Device->IsNonRealtime() && Mode->ReelEpoch==0)) return;
        float Channels=0,Rate=0;
        const auto& Data=Device->StopRecording(nullptr,Channels,Rate);
        TArray<int16> Samples;
        Samples.Reserve(Data.Num());
        float Peak=0;
        for (float X:Data)
        {
            Peak=FMath::Max(Peak,FMath::Abs(X));
            Samples.Add(int16(FMath::Clamp(X,-1.f,1.f)*32767.f));
        }
        UE_LOG(LogTemp,Display,TEXT("Borough rendered audio samples=%d channels=%.0f rate=%.0f peak=%.4f"),Data.Num(),Channels,Rate,Peak);
        if (!Data.Num() || Channels<1 || Rate<=0 || Peak<.001f) return;
        TArray<uint8> Wave;
        SerializeWaveFile(Wave,reinterpret_cast<const uint8*>(Samples.GetData()),Samples.Num()*2,int32(Channels),int32(Rate));
        FFileHelper::SaveArrayToFile(Wave,*(Folder/TEXT("MotionMix.wav")));
    }
#endif
}
