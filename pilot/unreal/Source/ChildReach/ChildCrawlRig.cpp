#include "ChildPlayMode.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SphereComponent.h"
#include "ControlRig.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/Material.h"
#include "ProceduralMeshComponent.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkinWeightVertexBuffer.h"
#include "Rigs/RigHierarchy.h"

namespace
{
FRigElementKey Bone(FName Name) { return FRigElementKey(Name, ERigElementType::Bone); }
FRigElementKey EffectorControl(FName Name) { return FRigElementKey(Name, ERigElementType::Control); }

const FName Limbs[] = {TEXT("wrist_L"), TEXT("wrist_R"), TEXT("lowerleg01_L"), TEXT("lowerleg01_R"),
                       TEXT("foot_L"), TEXT("foot_R"), TEXT("head"), TEXT("spine01")};
const FName Controls[] = {TEXT("goal_wrist_L"), TEXT("goal_wrist_R"), TEXT("goal_lowerleg01_L"),
                          TEXT("goal_lowerleg01_R"), TEXT("goal_foot_L"), TEXT("goal_foot_R"),
                          TEXT("goal_head"), TEXT("goal_spine01")};

double SmoothFraction(double Value)
{
    const double T = FMath::Clamp(Value, 0., 1.);
    return T*T*(3. - 2.*T);
}

// Zero velocity and acceleration at liftoff and landing.
double SwingTravel(double U)
{
    return U*U*U * (10. + U*(-15. + 6.*U));
}

// Rotation about the wrist brings the heel of the palm onto the support.
// Both rotations are in the level, heading-aligned frame.
FQuat PalmAdjustment(bool Right)
{
    return FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Right ? -12. : 12.))
         * FQuat(FVector::RightVector, FMath::DegreesToRadians(-12.));
}
FString VecJSON(const FVector& V)
{
    return FString::Printf(TEXT("[%.6f,%.6f,%.6f]"), V.X, V.Y, V.Z);
}
}

bool AChildPlayMode::ResetCrawlRig()
{
    Skin->SetVisibility(!UseCrawlRig);
    if (CrawlBody)
        CrawlBody->SetVisibility(UseCrawlRig);
    if (!UseCrawlRig)
        return true;
    if (!CrawlRig)
    {
        auto* Mesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/PlayV2/Crawl/CrawlAvatar.CrawlAvatar"));
        auto* Class = LoadClass<UControlRig>(nullptr, TEXT("/Game/PlayV2/Crawl/CR_Crawl.CR_Crawl_C"));
        if (!Mesh || !Class)
        {
            UE_LOG(LogTemp, Error, TEXT("Crawl skeletal mesh or compiled Control Rig missing"));
            return false;
        }
        CrawlBody = NewObject<UPoseableMeshComponent>(Fixture, TEXT("CrawlSkeletalBody"));
        Fixture->AddInstanceComponent(CrawlBody);
        CrawlBody->SetSkinnedAssetAndUpdate(Mesh);
        CrawlBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        CrawlBody->SetComponentTickEnabled(false);
        CrawlBody->RegisterComponent();
#if WITH_EDITOR
        // Scene captures can request the skeletal shader for the first time
        // after warmup. Complete all three material slots before frame zero.
        if (!GeometryControl)
            for (const auto& Slot : Mesh->GetMaterials())
            {
                if (!Slot.MaterialInterface)
                    return false;
                Slot.MaterialInterface->GetMaterial()->EnsureIsComplete();
                Slot.MaterialInterface->EnsureIsComplete();
            }
#endif
        CrawlRig = NewObject<UControlRig>(CrawlBody, Class);
        CrawlRig->Initialize();
        CrawlRig->Evaluate_AnyThread();
        auto* H = CrawlRig->GetHierarchy();
        for (const auto& Info : Mesh->GetRefSkeleton().GetRefBoneInfo())
        {
            int Id = H->GetIndex(Bone(Info.Name));
            if (Id == INDEX_NONE)
                return false;
            CrawlBoneIndices.Add(Id);
        }
        for (FName Name : Controls)
            if (!H->Contains(EffectorControl(Name)))
                return false;
        // Catch axis or unit changes at import, before they reach an episode.
        if (!H->GetInitialGlobalTransform(Bone("wrist_R")).GetLocation().Equals(Wrist, .02))
            return false;
        // Keep all vertices dominated by the distal index phalanx for the
        // visible-surface audit. Bone indices in the weight buffer are section-local.
        auto* RenderData = Mesh->GetResourceForRendering();
        auto* Weights = CrawlBody->GetSkinWeightBuffer(0);
        if (!RenderData || RenderData->LODRenderData.IsEmpty() || !Weights)
            return false;
        const auto& LOD = RenderData->LODRenderData[0];
        const int32 Distal = Mesh->GetRefSkeleton().FindBoneIndex(TEXT("finger2_3_R"));
        const bool MotionAudit = FParse::Param(FCommandLine::Get(), TEXT("PlayMotionAudit"));
        for (const auto& Section : LOD.RenderSections)
        {
            if (Mesh->GetMaterials()[Section.MaterialIndex].MaterialSlotName != FName("Skin"))
                continue;
            for (uint32 V = Section.BaseVertexIndex; V < Section.BaseVertexIndex + Section.NumVertices; ++V)
            {
                const int32 Strongest = Weights->GetBoneIndex(V, 0);
                if (Section.BoneMap[Strongest] == Distal)
                    DistalIndexVertices.Add(V);
                if (MotionAudit)
                {
                    const FString Name = Mesh->GetRefSkeleton().GetBoneName(Section.BoneMap[Strongest]).ToString();
                    if (Name.StartsWith(TEXT("toe")) || Name.StartsWith(TEXT("foot_")))
                        CrawlFootVertices[Name.EndsWith(TEXT("_R")) ? 1 : 0].Add(V);
                }
            }
        }
        if (DistalIndexVertices.IsEmpty())
            return false;
    }
    for (auto& C : CrawlContacts)
        C = FCrawlContact();
    HandRequested = false;
    ReachBlend = WeightShift = 0.;
    CrawlPhase = 0.;
    AdvanceCrawlSupport();
    return true;
}

void AChildPlayMode::AdvanceCrawlSupport()
{
    // Align the weight shift first. A deliberate hand action can release the
    // right palm anywhere along the route, including when the base is stopped.
    const double ShiftGoal = HandRequested ? 1. : SmoothFraction((BodyOffset.X + 36.) / 14.);
    WeightShift = FMath::FInterpConstantTo(WeightShift, ShiftGoal, 1./30., 4.);
    const FQuat Facing = FRotator(0, Heading, 0).Quaternion();
    const FQuat Level = Base.GetRotation().Inverse() * Facing;
    SupportFrame = Level * PalmAdjustment(true) * FRotator(-2., 2., 0.).Quaternion();
    const double Turning = FMath::DegreesToRadians(TurnSpeed);
    const double Speed = FMath::Abs(BaseSpeed) + 12. * FMath::Abs(Turning);
    const double Pace = FMath::Clamp(Speed / 18., 0., 1.);
    const double CycleLength = FMath::Lerp(11., 15.5, Pace) * (1. - .12 * WeightShift);
    const double Cadence = Speed / CycleLength;
    const bool Moving = Speed > .2;
    CrawlPhase += Cadence / 30.;
    auto* H = CrawlRig->GetHierarchy();
    for (int I = 0; I < 4; ++I)
    {
        const bool WristGoal = I < 2;
        const bool Right = I % 2 == 1;
        const double Stance = (WristGoal ? .64 : .60) + .10 * (1. - Pace);
        const double PairOffset = (I == 1 || I == 2) ? .5 : 0.;
        const double P = CrawlPhase + PairOffset - (WristGoal ? 0. : .105);
        const double Phase = P - FMath::FloorToDouble(P);
        FVector Neutral = Base.TransformPosition(H->GetInitialGlobalTransform(Bone(Limbs[WristGoal ? 0 : I])).GetLocation());
        if (WristGoal && Right)
            Neutral += Facing.RotateVector(FVector(0., 26.2, 0.));
        auto& C = CrawlContacts[I];
        const auto Floor = [](double X) { return X < -43. ? -.18 : 0.; };
        if (WristGoal)
            Neutral.Z = Floor(Neutral.X) + 1.52;
        if (!C.Initialized)
        {
            C.Anchor = C.Target = Neutral;
            C.Planted = C.Initialized = true;
        }
        const bool HoldLeft = I == 0 && ReachBlend > 0. && C.Planted &&
                              FVector::DistSquared2D(Neutral, C.Anchor) < FMath::Square(14.);
        const bool InSwing = Phase >= Stance;
        if (Moving && C.Planted && InSwing && !C.WasSwing && !HoldLeft)
        {
            C.Planted = false;
            C.SwingProgress = 0.;
            const FVector Radius = Neutral - BodyOffset;
            const FVector Velocity = Facing.GetForwardVector() * BaseSpeed +
                                     FVector::CrossProduct(FVector::UpVector, Radius) * Turning;
            C.Landing = Neutral + Velocity * ((1. - Phase + .5 * Stance) / Cadence);
            if (WristGoal)
                C.Landing.Z = Floor(C.Landing.X) + 1.52;
        }
        double Lift = 0.;
        if (!C.Planted)
        {
            // On a stop, settle each airborne contact from its existing
            // world-space arc. A stopped base never initiates another swing.
            const double SwingRate = Moving ? Cadence / (1. - Stance) : 1./.24;
            C.SwingProgress = FMath::Min(1., C.SwingProgress + SwingRate / 30.);
            const double T = C.SwingProgress;
            const double Bell = 4.*T*(1. - T);
            Lift = Bell * Bell;
            C.Target = FMath::Lerp(C.Anchor, C.Landing, SwingTravel(T));
            C.Target.Z += (WristGoal ? 3.6 : 1.7) * Lift;
            if (T >= 1.)
            {
                C.Target = C.Anchor = C.Landing;
                C.Planted = true;
            }
        }
        C.WasSwing = InSwing;
        if (!WristGoal)
        {
            const FVector Ankle = Base.TransformPosition(H->GetInitialGlobalTransform(Bone(Limbs[I+2])).GetLocation());
            CrawlFeet[I-2] = Ankle + C.Target - Neutral + Facing.RotateVector(FVector(-.7, 0., 1.2)*Lift);
        }
    }
    const bool ReadyToReach = HandRequested || BodyOffset.X > -19.;
    const bool Supported = CrawlContacts[0].Planted && WeightShift > .65;
    const double ReleaseGoal = ReadyToReach && (Supported || ReachBlend > 0.) ? 1. : 0.;
    ReachBlend = FMath::FInterpConstantTo(ReachBlend, ReleaseGoal, 1./30., 4.);
}

FVector AChildPlayMode::CrawlPad(int32 Digit) const
{
    return Base.InverseTransformPosition(CrawlContacts[1].Target) + SupportFrame.RotateVector(RestTips[Digit] - Wrist);
}

void AChildPlayMode::PoseCrawlLeg(int32 Side)
{
    // The long bones are split into twist subdivisions on this skeleton.
    // Fit both halves to the same segment, then let the knee hinge between
    // the loaded thigh and the trailing foot.
    static const FName Legs[2][5] = {
        {"upperleg01_L","upperleg02_L","lowerleg01_L","lowerleg02_L","foot_L"},
        {"upperleg01_R","upperleg02_R","lowerleg01_R","lowerleg02_R","foot_R"}
    };
    auto* H = CrawlRig->GetHierarchy();
    FTransform Bind[5];
    for (int I = 0; I < 5; ++I)
        Bind[I] = H->GetInitialGlobalTransform(Bone(Legs[Side][I]));
    const FVector Upper = Bind[2].GetLocation() - Bind[0].GetLocation();
    const FVector Lower = Bind[4].GetLocation() - Bind[2].GetLocation();
    const FVector Hip = H->GetGlobalTransform(Bone(Legs[Side][0])).GetLocation();
    const FVector Knee = Hip + Upper.Size() * (Base.InverseTransformPosition(CrawlContacts[2+Side].Target) - Hip).GetSafeNormal();
    const FVector KneeWorld = Base.TransformPosition(Knee);
    const FVector Trailing = CrawlFeet[Side] - KneeWorld;
    const double Height = FMath::Clamp(Trailing.Z, -.90*Lower.Size(), .90*Lower.Size());
    const FVector AnkleWorld = KneeWorld + Trailing.GetSafeNormal2D() *
        FMath::Sqrt(Lower.SizeSquared() - Height*Height) + FVector::UpVector * Height;
    const FVector Shin = Base.InverseTransformPosition(AnkleWorld) - Knee;
    const FVector Thigh = Knee - Hip;
    const FVector RestNormal = Upper.Cross(Lower).GetSafeNormal();
    const FVector Normal = Thigh.Cross(Shin).GetSafeNormal();
    const auto Swing = [&](const FVector& From, const FVector& To) {
        return FRotationMatrix::MakeFromXZ(To, Normal).ToQuat() *
               FRotationMatrix::MakeFromXZ(From, RestNormal).ToQuat().Inverse();
    };
    const FQuat A = Swing(Upper, Thigh), B = Swing(Lower, Shin);
    for (int I = 0; I < 5; ++I)
    {
        const bool IsThigh = I < 2;
        const FVector Source = Bind[IsThigh ? 0 : 2].GetLocation();
        const FQuat Rot = IsThigh ? A : B;
        FTransform T = Bind[I];
        T.SetLocation((IsThigh ? Hip : Knee) + Rot.RotateVector(T.GetLocation() - Source));
        // Keep the trailing foot at its authored pitch above the mat. The
        // ankle absorbs the small change in shin angle during a knee step.
        if (I < 4)
            T.SetRotation(Rot * T.GetRotation());
        H->SetGlobalTransform(Bone(Legs[Side][I]), T);
    }
}

void AChildPlayMode::PoseCrawlRig()
{
    auto* H = CrawlRig->GetHierarchy();
    H->ResetPoseToInitial(ERigElementType::Bone);
    const FQuat Level = Base.GetRotation().Inverse() * FRotator(0,Heading,0).Quaternion();
    const double Phase = 2.*UE_PI*CrawlPhase;
    const double Sway = FMath::Sin(Phase + .3) * StrideBlend;
    const double Twist = FMath::Cos(Phase + .3) * StrideBlend;
    const auto Tilt = [&](double Pitch, double Yaw, double Roll) {
        return Level * FRotator(Pitch, Yaw, Roll).Quaternion() * Level.Inverse();
    };
    const FVector Shift = Level.RotateVector(FVector(-2.1*WeightShift - .65*Twist,
        -3.1*WeightShift + 1.7*Sway, -1.4*WeightShift - .55*Twist*Twist));
    auto Root = H->GetInitialGlobalTransform(Bone("root"));
    Root.AddToTranslation(Shift);
    Root.SetRotation(Tilt(1.8*Twist, 3.8*Twist, -2.5*Sway) * Root.GetRotation());
    H->SetGlobalTransform(Bone("root"), Root);
    FVector Pads[5];
    for (int I = 0; I < 5; ++I)
        Pads[I] = Base.InverseTransformPosition(Fingers[I]->GetComponentLocation());
    const FVector Centre = (Pads[0] + Pads[1])*.5;
    const double Tuck = FMath::Clamp((25. - Centre.X)/7., 0., 1.) * FMath::Clamp((Centre.Z-10.)/9., 0., 1.);
    const FQuat Task = WristRotation * FRotator(36.*Tuck, -14.*Tuck, -18.).Quaternion();
    FQuat PalmRot = FQuat::Slerp(SupportFrame, Task, ReachBlend).GetNormalized();
    // Let the palm turn into the opening between the opposing pads before
    // asking the short thumb to span it. Retain the commanded axial rotation.
    const FQuat Spread = FQuat::FindBetweenVectors(PalmRot.RotateVector(RestTips[1]-RestTips[0]), Pads[1]-Pads[0]);
    PalmRot = (FQuat::Slerp(FQuat::Identity, Spread, .72*ReachBlend) * PalmRot).GetNormalized();
    FVector DesiredWrist = Centre - PalmRot.RotateVector((RestTips[0] + RestTips[1])*.5 - Wrist);
    // Project the wrist into the intersection of both digits' reachable
    // volumes. The action controls the pad locations, so these stay fixed.
    for (int Iter = 0; Iter < 6; ++Iter)
        for (int D = 0; D < 2; ++D)
        {
            const FVector Chord = Pads[D] - DesiredWrist - PalmRot.RotateVector(Knuckles[D][0] - Wrist);
            const double Max = FVector::Dist(Knuckles[D][0], Knuckles[D][1]) +
                               FVector::Dist(Knuckles[D][1], Knuckles[D][2]) +
                               FVector::Dist(Knuckles[D][2], RestTips[D]) - .03;
            DesiredWrist += Chord - Chord.GetClampedToMaxSize(Max);
        }
    for (int I = 0; I < 8; ++I)
    {
        FTransform T = H->GetInitialGlobalTransform(Bone(Limbs[I]));
        if (I == 1)
        {
            T.SetLocation(DesiredWrist);
            T.SetRotation(PalmRot * T.GetRotation());
        }
        else if (I < 6)
        {
            T.SetLocation(Base.InverseTransformPosition(I < 4 ? CrawlContacts[I].Target : CrawlFeet[I-4]));
            if (I == 0)
                T.SetRotation(Level * PalmAdjustment(false) * Level.Inverse() * T.GetRotation());
        }
        else if (I == 7)
        {
            T.AddToTranslation(.65 * Shift + Level.RotateVector(FVector(1.6*WeightShift, 0., -.4*Sway*Sway)));
            T.SetRotation(Tilt(-3.*WeightShift, -4.8*Twist - 3.*WeightShift,
                2.6*Sway - 2.*WeightShift) * T.GetRotation());
        }
        else if (I == 6)
        {
            T.AddToTranslation(.40 * Shift + Level.RotateVector(FVector(.7*WeightShift, 0., .6)));
            T.SetRotation(Tilt(13.*(1. - WeightShift) + 1.3*Twist, -1.7*Twist, -.8*Sway) * T.GetRotation());
        }
        H->SetGlobalTransform(EffectorControl(Controls[I]), T);
    }
    CrawlRig->Evaluate_AnyThread();
    PoseCrawlLeg(0);
    PoseCrawlLeg(1);
    const auto HeadKey = Bone("head");
    HeadMotion = H->GetInitialGlobalTransform(HeadKey).Inverse() * H->GetGlobalTransform(HeadKey);
    // Drive the phalanges after the multi-contact body solve, from the same
    // right thumb and index contact pads read by the native evaluator.
    const auto SolvedWrist = H->GetGlobalTransform(Bone("wrist_R"));
    const FQuat SolvedPalm = SolvedWrist.GetRotation() * H->GetInitialGlobalTransform(Bone("wrist_R")).GetRotation().Inverse();
    FTransform FingersPose[15];
    SolveDigits(SolvedPalm, SolvedWrist.GetLocation(), Pads, ReachBlend, FingersPose);
    for (int D = 0; D < 5; ++D)
        for (int J = 0; J < 3; ++J)
        {
            auto Key = Bone(FName(*FString::Printf(TEXT("finger%d_%d_R"), D+1,J+1)));
            H->SetGlobalTransform(Key, H->GetInitialGlobalTransform(Key) * FingersPose[3*D+J]);
        }
    for (int I = 0; I < CrawlBoneIndices.Num(); ++I)
        CrawlBody->BoneSpaceTransforms[I] = H->GetLocalTransform(CrawlBoneIndices[I]);
    CrawlBody->SetWorldTransform(Base);
    CrawlBody->RefreshBoneTransforms();
}

double AChildPlayMode::IndexSkinToObject() const
{
    const auto& LOD = CrawlBody->GetSkinnedAsset()->GetResourceForRendering()->LODRenderData[0];
    auto* Weights = CrawlBody->GetSkinWeightBuffer(0);
    TArray<FMatrix44f> Matrices;
    CrawlBody->CacheRefToLocalMatrices(Matrices);
    double Best = TNumericLimits<double>::Max();
    const FTransform ObjectFrame = Object->GetComponentTransform();
    for (int32 V : DistalIndexVertices)
    {
        const FVector WorldPoint = CrawlBody->GetComponentTransform().TransformPosition(FVector(
            USkinnedMeshComponent::GetSkinnedVertexPosition(CrawlBody, V, LOD, *Weights, Matrices)));
        // Props are authored in centimetres and spawned at unit scale.
        const FVector P = ObjectFrame.InverseTransformPosition(WorldPoint);
        for (int32 S = 0; S < Object->GetNumSections(); ++S)
        {
            const auto& Section = *Object->GetProcMeshSection(S);
            for (int32 J = 0; J + 2 < Section.ProcIndexBuffer.Num(); J += 3)
            {
                const auto* Id = &Section.ProcIndexBuffer[J];
                const auto& Vertices = Section.ProcVertexBuffer;
                const FVector Closest = FMath::ClosestPointOnTriangleToPoint(P, Vertices[Id[0]].Position,
                    Vertices[Id[1]].Position, Vertices[Id[2]].Position);
                Best = FMath::Min(Best, FVector::DistSquared(P, Closest));
            }
        }
    }
    return FMath::Sqrt(Best);
}

FString AChildPlayMode::CrawlMotionAudit() const
{
    if (CrawlFootVertices[0].IsEmpty())
        return {};
    const auto& LOD = CrawlBody->GetSkinnedAsset()->GetResourceForRendering()->LODRenderData[0];
    auto* Weights = CrawlBody->GetSkinWeightBuffer(0);
    TArray<FMatrix44f> Matrices;
    CrawlBody->CacheRefToLocalMatrices(Matrices);
    double Minimum[2] = {MAX_dbl, MAX_dbl};
    for (int I = 0; I < 2; ++I)
        for (int V : CrawlFootVertices[I])
        {
            const FVector P = Base.TransformPosition(FVector(USkinnedMeshComponent::GetSkinnedVertexPosition(
                CrawlBody, V, LOD, *Weights, Matrices)));
            Minimum[I] = FMath::Min(Minimum[I], P.Z - (P.X < -43. ? -.18 : 0.));
        }
    auto Flex = [&](FName A, FName B, FName C) {
        const FVector J = CrawlBody->GetSocketLocation(B);
        const FVector U = (J-CrawlBody->GetSocketLocation(A)).GetSafeNormal();
        const FVector V = (CrawlBody->GetSocketLocation(C)-J).GetSafeNormal();
        return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(U.Dot(V), -1., 1.)));
    };
    return FString::Printf(TEXT(",\"foot_clearance_cm\":[%.4f,%.4f],\"knee_flex_deg\":[%.3f,%.3f],"
        "\"elbow_flex_deg\":[%.3f,%.3f],\"stance\":[%d,%d,%d,%d]"),
        Minimum[0], Minimum[1], Flex("upperleg01_L","lowerleg01_L","foot_L"),
        Flex("upperleg01_R","lowerleg01_R","foot_R"), Flex("upperarm01_L","lowerarm01_L","wrist_L"),
        Flex("upperarm01_R","lowerarm01_R","wrist_R"), CrawlContacts[0].Planted,
        CrawlContacts[1].Planted && ReachBlend < .01, CrawlContacts[2].Planted, CrawlContacts[3].Planted);
}

FString AChildPlayMode::CrawlTelemetry() const
{
    auto WorldBone = [&](FName Name) { return CrawlBody->GetSocketLocation(Name); };
    const FVector L = WorldBone("wrist_L");
    const FTransform Bind = CrawlRig->GetHierarchy()->GetInitialGlobalTransform(Bone("wrist_L"));
    const FVector PalmPoint = Bind.InverseTransformPosition(FVector(28.31,-14.46,10.07));
    const FVector SurfacePoint = CrawlBody->GetSocketTransform("wrist_L").TransformPosition(PalmPoint);
    return FString::Printf(TEXT(",\"crawl_rig\":{\"release\":%.5f,\"shift\":%.5f,\"left_planted\":%d,"
        "\"left_palm\":%s,\"wrist_target\":%s,\"left_wrist\":%s,\"left_knee\":%s,\"right_knee\":%s,"
        "\"pelvis\":%s,\"thumb_error_cm\":%.5f,\"index_error_cm\":%.5f,"
        "\"index_skin_vertices\":%d,\"index_skin_target_cm\":%.5f%s}"),
        ReachBlend, WeightShift, CrawlContacts[0].Planted, *VecJSON(SurfacePoint), *VecJSON(CrawlContacts[0].Target),
        *VecJSON(L), *VecJSON(WorldBone("lowerleg01_L")), *VecJSON(WorldBone("lowerleg01_R")),
        *VecJSON(WorldBone("root")), FVector::Dist(WorldBone("tip1_R"), Fingers[0]->GetComponentLocation()),
        FVector::Dist(WorldBone("tip2_R"), Fingers[1]->GetComponentLocation()), DistalIndexVertices.Num(),
        FirstContact >= 0 ? IndexSkinToObject() : -1., *CrawlMotionAudit());
}
