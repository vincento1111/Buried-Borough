using UnrealBuildTool;

public class Borough : ModuleRules
{
    public Borough(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore" });
        PrivateDependencyModuleNames.AddRange(new[] { "Slate", "SlateCore", "AnimationCore", "ProceduralMeshComponent", "AudioMixer" });
    }
}
