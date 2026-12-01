using UnrealBuildTool;

public class ChildReachTarget : TargetRules
{
    public ChildReachTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        ExtraModuleNames.Add("ChildReach");
    }
}
