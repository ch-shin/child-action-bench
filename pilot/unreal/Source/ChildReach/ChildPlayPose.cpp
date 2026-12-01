#include "ChildPlayMode.h"
#include "Components/SphereComponent.h"
#include "Math/DualQuat.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/MemoryReader.h"

namespace
{
bool ReadAsset(const FString &Filename, const char *Magic, TArray<uint8> &Bytes)
{
    return FFileHelper::LoadFileToArray(Bytes, *(FPaths::ProjectContentDir() / TEXT("PlayV2") / Filename))
        && Bytes.Num() >= 4 && !FMemory::Memcmp(Bytes.GetData(), Magic, 4);
}

FDualQuat BoneTransform(FVector Bind, FVector Posed, FQuat Rotation)
{
    return FDualQuat(FTransform(Rotation, Posed - Rotation.RotateVector(Bind)));
}

FVector InPlane(FVector Pole, FVector Axis)
{
    FVector V = Pole - Axis * Pole.Dot(Axis);
    if (V.IsNearlyZero())
    {
        FVector Spare;
        Axis.FindBestAxisVectors(V, Spare);
    }
    return V.GetSafeNormal();
}

// A three-link finger with coupled interphalangeal flexion. Each link keeps its
// bind length, including when a collision pad lies outside the finger's workspace.
void BendDigit(const FVector Bind[4], FVector Start, FVector Goal, FVector Pole, FQuat PalmFrame,
               FTransform *Transforms)
{
    const FVector Chord = Goal - Start;
    const FVector Axis = Chord.GetSafeNormal(UE_SMALL_NUMBER, PalmFrame.RotateVector(FVector::ForwardVector));
    const FVector Hump = InPlane(Pole, Axis);
    double Length[3];
    for (int J = 0; J < 3; ++J)
        Length[J] = (Bind[J + 1] - Bind[J]).Size();
    auto Endpoint = [&](double Flex) {
        return FVector2D(Length[0] + Length[1] * FMath::Cos(Flex) + Length[2] * FMath::Cos(1.67 * Flex),
                         Length[1] * FMath::Sin(Flex) + Length[2] * FMath::Sin(1.67 * Flex));
    };
    double Low = 0, High = 1.78;
    for (int Iter = 0; Iter < 14; ++Iter)
    {
        const double Test = .5 * (Low + High);
        if (Endpoint(Test).Size() > Chord.Size())
            Low = Test;
        else
            High = Test;
    }
    const double Flex = .5 * (High + Low);
    const FVector2D End = Endpoint(Flex);
    const double Lift = FMath::Atan2(End.Y, End.X);
    const double Angles[] = {Lift, Lift - Flex, Lift - 1.67 * Flex};
    FVector At = Start;
    for (int J = 0; J < 3; ++J)
    {
        const FVector Dir = Axis * FMath::Cos(Angles[J]) + Hump * FMath::Sin(Angles[J]);
        const FVector RestDir = PalmFrame.RotateVector((Bind[J + 1] - Bind[J]).GetSafeNormal());
        FQuat Q = FQuat::FindBetweenNormals(RestDir, Dir) * PalmFrame;
        Transforms[J] = FTransform(Q, At - Q.RotateVector(Bind[J]));
        At += Dir * Length[J];
    }
}
}

bool AChildPlayMode::LoadPlaySkin()
{
    if (ArmWeights.Num() == Sections.Num())
        return true;
    TArray<uint8> Bytes;
    if (!ReadAsset(TEXT("arm_skin.bin"), "CVA1", Bytes))
        return false;
    FMemoryReader R(Bytes);
    R.Seek(4);
    for (auto &Digit : Knuckles)
        for (FVector &P : Digit)
        {
            FVector3f V;
            R << V;
            P = FVector(V);
        }
    ArmWeights.SetNum(Sections.Num());
    for (int S = 0; S < Sections.Num(); ++S)
    {
        int32 N;
        R << N;
        if (N != Sections[S].Rest.Num() || int64(N) * 20 > R.TotalSize() - R.Tell())
            return false;
        ArmWeights[S].SetNum(N);
        for (auto &V : ArmWeights[S])
        {
            R.Serialize(V.Joint, 4);
            for (uint8 J : V.Joint)
                if (J >= 27)
                    return false;
        }
        for (auto &V : ArmWeights[S])
            R.Serialize(V.Weight, 4 * sizeof(float));
    }
    HasSeatedSupport = R.TotalSize() - R.Tell() == 3 * sizeof(FVector3f);
    if (HasSeatedSupport)
        for (FVector& Joint : SeatedSupportArm)
        {
            FVector3f V;
            R << V;
            Joint = FVector(V);
        }
    return !R.IsError() && R.Tell() == R.TotalSize();
}

bool AChildPlayMode::LoadStride()
{
    StrideFrames.Reset();
    if (Route.IsEmpty())
        return true;
    TArray<uint8> Bytes;
    if (!ReadAsset(Pose + TEXT("_stride.bin"), "CVG1", Bytes))
        return false;
    FMemoryReader R(Bytes);
    R.Seek(4);
    int32 Count;
    R << Count;
    if (Count != 8)
        return false;
    StrideFrames.SetNum(Count);
    for (auto &Frame : StrideFrames)
    {
        Frame.SetNum(Sections.Num());
        for (int S = 0; S < Sections.Num(); ++S)
        {
            int32 N;
            R << N;
            int32 Size = Sections[S].Rest.Num();
            if (N < 0 || N > Size || int64(N) * 28 > R.TotalSize() - R.Tell())
                return false;
            Frame[S].Position.SetNumZeroed(Size);
            Frame[S].Normal.SetNumZeroed(Size);
            TArray<int32> Ids;
            Ids.SetNum(N);
            for (auto &I : Ids)
            {
                R << I;
                if (I < 0 || I >= Size)
                    return false;
            }
            for (int32 I : Ids)
                R << Frame[S].Position[I] << Frame[S].Normal[I];
        }
    }
    return !R.IsError() && R.Tell() == R.TotalSize();
}

void AChildPlayMode::AdvanceWalkSupport()
{
    for (int Side = 0; Side < 2; ++Side)
    {
        const double Cycle = Stride / WalkCycle + .5 * Side;
        const double Phase = Cycle - FMath::FloorToDouble(Cycle);
        const double T = 2. * Phase - 1.;
        const bool Planted = Phase < .5;
        // Match the ankle path in seated_floor_pose.py's baked stand stride.
        const double Offset = Planted ? 1. - 4. * Phase : -1. - 2. * T + 12. * T * T - 8. * T * T * T;
        const FVector Ankle(6.7 + 4.3 * Offset * StrideBlend, Side == 0 ? 9.5 : -9.5, -25.4);
        const FVector WorldAnkle = Base.TransformPosition(Ankle);
        auto &Contact = WalkContacts[Side];
        if (Planted && !Contact.Planted)
            Contact.Anchor = WorldAnkle;
        else if (!Planted && Contact.Planted)
            Contact.ReleaseOffset = Contact.Anchor - WorldAnkle;
        const FVector WorldCorrection = Planted ? Contact.Anchor - WorldAnkle :
            Contact.ReleaseOffset * (1. - FMath::SmoothStep(0., 1., T));
        Contact.Correction = Base.InverseTransformVectorNoScale(WorldCorrection);
        Contact.Correction.Z = 0.;
        Contact.Planted = Planted;
    }
}

void AChildPlayMode::PoseLimbs()
{
    const FVector Pinch = (RestTips[0] + RestTips[1]) * .5;
    FVector Pads[5];
    for (int D = 0; D < 5; ++D)
        Pads[D] = Base.InverseTransformPosition(Fingers[D]->GetComponentLocation());
    const double L1 = (Elbow - Shoulder).Size(), L2 = (Wrist - Elbow).Size();
    const FVector Contact = (Pads[0] + Pads[1]) * .5;
    const double Tuck = FMath::Clamp((25. - Contact.X) / 7., 0., 1.) *
                        FMath::Clamp((Contact.Z - 10.) / 9., 0., 1.);
    const FQuat PalmFrame = WristRotation * FRotator(36. * Tuck, -14. * Tuck, -18.).Quaternion();
    const bool Seated = Pose == "floor";
    const FVector SpinePivot(1.5, 0., 10.);
    const FQuat Trunk = Seated ? FRotator(-SeatedLean.X, -SeatedLean.Z, SeatedLean.Y).Quaternion() : FQuat::Identity;
    const bool Walking = Route == "walk";
    const double WalkPhase = 2. * UE_PI * Stride / WalkCycle;
    const FQuat WalkLean = FRotator(-2.8 * StrideBlend, 0.,
        2.2 * StrideBlend * FMath::Sin(WalkPhase)).Quaternion();
    const FVector WalkShift(0., .65 * StrideBlend * FMath::Sin(WalkPhase),
        .45 * StrideBlend * FMath::Square(FMath::Cos(WalkPhase)));
    const auto WalkTorso = [&](const FVector &V)
    {
        return SpinePivot + WalkShift + WalkLean.RotateVector(V - SpinePivot);
    };
    const FVector MovingShoulder = Walking ? WalkTorso(Shoulder) :
        SpinePivot + Trunk.RotateVector(Shoulder - SpinePivot);
    if (Walking)
        HeadMotion = FTransform(WalkLean, WalkTorso(FVector::ZeroVector));
    const FVector ToWrist = Contact - PalmFrame.RotateVector(Pinch - Wrist) - MovingShoulder;
    const FVector Axis = ToWrist.GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
    const double Extension = FMath::Clamp(ToWrist.Size(), FMath::Abs(L1 - L2) + .001, L1 + L2 - .001);
    const double Along = (L1 * L1 - L2 * L2 + Extension * Extension) / (2 * Extension);
    const FVector Bend = InPlane(FVector(-.55, .50, -1.), Axis);
    const FVector E = MovingShoulder + Axis * Along + Bend * FMath::Sqrt(FMath::Max(0., L1 * L1 - Along * Along));
    const FVector W = MovingShoulder + Axis * Extension;
    const FQuat Upper = FQuat::FindBetweenVectors(Elbow - Shoulder, E - MovingShoulder);
    const FQuat Lower = FQuat::FindBetweenVectors(Wrist - Elbow, W - E);
    TArray<FDualQuat, TInlineAllocator<27>> Bones;
    Bones.Init(FDualQuat(FTransform::Identity), 27);
    if (Seated)
    {
        for (int32 I = 0; I < 5; ++I)
        {
            const FQuat Rotation = FQuat::Slerp(FQuat::Identity, Trunk, 1. - .20 * I);
            Bones[19 + I] = BoneTransform(SpinePivot, SpinePivot, Rotation);
        }
        HeadMotion = Bones[19].AsFTransform();
        if (HasSeatedSupport && !Bimanual)
        {
            const auto& A = SeatedSupportArm;
            const FVector S = HeadMotion.TransformPosition(A[0]);
            const FVector ToPalm = A[2] - S;
            const FVector AxisL = ToPalm.GetSafeNormal();
            const double UpperLen = FVector::Dist(A[0], A[1]), LowerLen = FVector::Dist(A[1], A[2]);
            const double Span = FMath::Clamp(ToPalm.Size(), FMath::Abs(UpperLen-LowerLen)+.01, UpperLen+LowerLen-.01);
            const double Fore = (UpperLen*UpperLen - LowerLen*LowerLen + Span*Span)/(2.*Span);
            const FVector ElbowL = S + Fore * AxisL + InPlane(A[1] - A[0], AxisL) *
                FMath::Sqrt(FMath::Max(0.,UpperLen*UpperLen - Fore*Fore));
            Bones[24] = BoneTransform(A[0], S, FQuat::FindBetweenVectors(A[1]-A[0], ElbowL-S));
            Bones[25] = BoneTransform(A[1], ElbowL, FQuat::FindBetweenVectors(A[2]-A[1], A[2]-ElbowL));
        }
    }
    if (Bimanual)
    {
        // Left-arm binds from rest_left_arm in seated_floor_pose.py, in Unreal centimetres.
        // The chair and standing meshes bake different left elbow and wrist positions.
        struct FLeftBind
        {
            FVector Elbow, Wrist, PinchOffset;
            FQuat UndoWristPose;
        };
        static const FLeftBind FloorBind = {
            {15.773478, -20.032240, 28.299302}, {10.300002, -12.000008, 20.050001},
            {7.551467, 2.038680, -1.781660}, {-.05232804, .00091333, .01742859, .99847728}};
        static const FLeftBind ChairBind = {
            {9.443487, -15.330319, 18.634674}, {20.199996, -13.299997, 12.099996},
            {6.945002, 3.235447, -2.377823}, {-.03236037, -.03722639, -.06845643, .99643403}};
        static const FLeftBind StandBind = {
            {8.244603, -14.126870, 18.525735}, {11.499998, -14.199996, 6.199995},
            {4.704657, 2.606489, -5.952112}, {-.26195550, -.38425493, .13506086, .87492049}};
        static const FLeftBind CrawlBind = {
            {15.407926, -14.554611, 16.635850}, {26.699999, -13.099995, 10.899994},
            {7.736441, 1.833263, 1.068553}, {.00347948, .19933738, .01710206, .97977543}};
        const FLeftBind &Arm = Seated ? FloorBind : Pose == "chair" ? ChairBind : Pose == "stand" ? StandBind : CrawlBind;
        const FVector Bind[] = {FVector(Shoulder.X, -Shoulder.Y, Shoulder.Z), Arm.Elbow, Arm.Wrist};
        const FVector S = HeadMotion.TransformPosition(Bind[0]);
        const FQuat Frame = (LeftWristRotation * FRotator(0., 0., 18.).Quaternion() *
                             Arm.UndoWristPose).GetNormalized();
        const FVector PinchL = (BimanualPad(1, 0) + BimanualPad(1, 1)) * .5;
        const FVector ToWristL = Base.InverseTransformPosition(PinchL) - Frame.RotateVector(Arm.PinchOffset) - S;
        const FVector AxisL = ToWristL.GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
        const double UpperLen = FVector::Dist(Bind[1], Bind[0]);
        const double LowerLen = FVector::Dist(Bind[2], Bind[1]);
        const double Span = FMath::Clamp(ToWristL.Size(), FMath::Abs(UpperLen - LowerLen) + .001,
                                         UpperLen + LowerLen - .001);
        const double AlongL = (UpperLen * UpperLen - LowerLen * LowerLen + Span * Span) / (2. * Span);
        const FVector EL = S + AxisL * AlongL + InPlane(FVector(-.55, -.50, -1.), AxisL) *
                           FMath::Sqrt(FMath::Max(0., UpperLen * UpperLen - AlongL * AlongL));
        const FVector WL = S + AxisL * Span;
        Bones[24] = BoneTransform(Bind[0], S, FQuat::FindBetweenVectors(Bind[1] - Bind[0], EL - S));
        Bones[25] = BoneTransform(Bind[1], EL, FQuat::FindBetweenVectors(Bind[2] - Bind[1], WL - EL));
        Bones[26] = BoneTransform(Bind[2], WL, Frame);
    }
    Bones[1] = BoneTransform(Shoulder, MovingShoulder, Upper);
    Bones[2] = BoneTransform(Elbow, E, Lower);
    Bones[3] = BoneTransform(Wrist, W, PalmFrame);
    FTransform Digits[15];
    SolveDigits(PalmFrame, W, Pads, 1., Digits);
    for (int I = 0; I < 15; ++I)
        Bones[4 + I] = FDualQuat(Digits[I]);
    int Frame = 0, Next = 0;
    float Fraction = 0;
    const bool Moving = !StrideFrames.IsEmpty() && StrideBlend > 0;
    if (Moving)
    {
        double Cycle = Stride / (Route == "crawl" ? 12.4 : WalkCycle);
        double Phase = (Cycle - FMath::FloorToDouble(Cycle)) * StrideFrames.Num();
        Frame = FMath::FloorToInt(Phase) % StrideFrames.Num();
        Next = (Frame + 1) % StrideFrames.Num();
        Fraction = float(FMath::Frac(Phase));
    }
    const int Before = Moving ? (Frame + StrideFrames.Num() - 1) % StrideFrames.Num() : 0;
    const int After = Moving ? (Next + 1) % StrideFrames.Num() : 0;
    const FQuat Zero(0, 0, 0, 0);
    for (int S = 0; S < Sections.Num(); ++S)
    {
        auto &Mesh = Sections[S];
        for (int I = 0; I < Mesh.Rest.Num(); ++I)
        {
            FVector V = Mesh.Rest[I], N = Mesh.Normals[I];
            if (Moving)
            {
                const auto &A = StrideFrames[Frame][S], &B = StrideFrames[Next][S];
                if (Walking)
                {
                    const auto &P = StrideFrames[Before][S], &Q = StrideFrames[After][S];
                    const FVector3f Travel = FMath::CubicInterp(A.Position[I], .5f * (B.Position[I] - P.Position[I]),
                        B.Position[I], .5f * (Q.Position[I] - A.Position[I]), Fraction);
                    V += StrideBlend * FVector(Travel);
                    V.Z = FMath::Max(V.Z, -28.98);
                }
                else
                    V += StrideBlend * FVector(FMath::Lerp(A.Position[I], B.Position[I], Fraction));
                N += StrideBlend * FVector(FMath::Lerp(A.Normal[I], B.Normal[I], Fraction));
            }
            if (Seated || Bimanual || Mesh.Weights[I].X < .99999f)
            {
                const auto &Influence = ArmWeights[S][I];
                FDualQuat Blend(Zero, Zero);
                int Ref = 0;
                for (int K = 1; K < 4; ++K)
                    if (Influence.Weight[K] > Influence.Weight[Ref])
                        Ref = K;
                const FQuat &Reference = Bones[Influence.Joint[Ref]].R;
                for (int K = 0; K < 4; ++K)
                {
                    const auto &Bone = Bones[Influence.Joint[K]];
                    const double Sign = (Reference | Bone.R) < 0 ? -1. : 1.;
                    Blend = Blend + Bone * (Influence.Weight[K] * Sign);
                }
                const FTransform Skinning = Blend.Normalized().AsFTransform();
                V = Skinning.TransformPosition(V);
                N = Skinning.TransformVectorNoScale(N);
            }
            else if (Walking)
            {
                const double Weight = FMath::SmoothStep(-8., 20., Mesh.Rest[I].Z);
                V = FMath::Lerp(V, WalkTorso(V), Weight);
                N = FMath::Lerp(N, WalkLean.RotateVector(N), Weight);
            }
            if (Walking)
            {
                const FVector &Rest = Mesh.Rest[I];
                const double FootWeight = 1. - FMath::SmoothStep(-25.4, -9., Rest.Z);
                V += FootWeight * WalkContacts[Rest.Y >= 0. ? 0 : 1].Correction;
            }
            Mesh.Posed[I] = V;
            Mesh.PosedNormals[I] = N.GetSafeNormal();
        }
        Skin->UpdateMeshSection_LinearColor(S, Mesh.Posed, Mesh.PosedNormals, Mesh.UVs, {}, {}, {}, Mesh.Colors,
                                            {}, false);
    }
}

void AChildPlayMode::SolveDigits(const FQuat& PalmFrame, const FVector& W, const FVector* Pads,
                                double CurlWeight, FTransform* Transforms) const
{
    for (int D = 0; D < 5; ++D)
    {
        const FVector Bind[] = {Knuckles[D][0], Knuckles[D][1], Knuckles[D][2], RestTips[D]};
        FVector At = W + PalmFrame.RotateVector(Bind[0] - Wrist);
        if (D < 2)
        {
            const FVector Pole = PalmFrame.RotateVector(D == 0 ? FVector(.3, -1., .2) : FVector(1., 0., .55));
            BendDigit(Bind, At, Pads[D], Pole, PalmFrame, &Transforms[3 * D]);
            continue;
        }
        // The three ulnar digits follow the grip synergy. Their simplified
        // contact proxies lie above the palm and cannot serve as anatomical IK targets.
        const double Closed = FMath::Clamp((6. - FVector::Dist(Pads[0], Pads[1])) / 4.95, 0., 1.);
        const FVector Hinge = FVector::CrossProduct(FVector::UpVector, Bind[1] - Bind[0]).GetSafeNormal();
        const double Curl[] = {8. + Closed * 34., 20. + Closed * 83., 26. + Closed * 116.};
        for (int J = 0; J < 3; ++J)
        {
            const FQuat Q = PalmFrame * FQuat(Hinge, FMath::DegreesToRadians((Curl[J] + (D - 2) * 2.) * CurlWeight));
            Transforms[3 * D + J] = FTransform(Q, At - Q.RotateVector(Bind[J]));
            At += Q.RotateVector(Bind[J + 1] - Bind[J]);
        }
    }
}
