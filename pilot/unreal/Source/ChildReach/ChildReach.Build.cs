using UnrealBuildTool;

public class ChildReach : ModuleRules
{
    public ChildReach(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "ProceduralMeshComponent", "RenderCore", "RHI", "PhysicsCore", "Json", "ControlRig", "RigVM", "AnimGraphRuntime" });
    }
}
