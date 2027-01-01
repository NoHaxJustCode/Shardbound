using UnrealBuildTool;

public class Shardbound : ModuleRules
{
	public Shardbound(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "ApplicationCore", "ProceduralMeshComponent" });
		PrivateDependencyModuleNames.AddRange(new string[] { "MediaAssets", "Media" });
	}
}
