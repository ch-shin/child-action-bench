using UnrealBuildTool;

public class ChildReachEditorTarget : TargetRules
{
    public ChildReachEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        ExtraModuleNames.Add("ChildReach");
    }
}
