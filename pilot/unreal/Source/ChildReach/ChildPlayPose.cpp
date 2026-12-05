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

// True 1-DOF anatomical elbow hinge + continuous humeral upper-arm twist + continuous radial-ulnar
// forearm pronation twist:
//  - OutUpperSwing has 0 deg axial twist at the shoulder seam (t=0) so sleeves & deltoid skin never tear/poke.
//  - OutHumeralTwist ramps linearly along the upper arm (t=0..1) so at the elbow (t=1) it matches OutLower (0 deg jump).
//  - OutLower flexes purely around the posed elbow hinge axis (0 deg axial twist jump at elbow).
//  - OutForearmTwist ramps linearly along the forearm (t=0..1) so at the wrist (t=1) it matches HandFrame (0 deg jump).
void AlignLimb(const FVector &BindA, const FVector &BindB, const FVector &BindC,
               const FVector &PosedA, const FVector &PosedB, const FVector &PosedC,
               const FQuat &HandFrame,
               FQuat &OutUpperSwing, double &OutHumeralTwist,
               FQuat &OutLower, double &OutForearmTwist)
{
    const FVector U0 = (BindB - BindA).GetSafeNormal();
    const FVector U1 = (PosedB - PosedA).GetSafeNormal();
    const FVector L0 = (BindC - BindB).GetSafeNormal();
    const FVector L1 = (PosedC - PosedB).GetSafeNormal();
    OutUpperSwing = FQuat::FindBetweenNormals(U0, U1);
    OutHumeralTwist = 0.0;
    const FVector N0 = FVector::CrossProduct(U0, L0);
    const FVector N1 = FVector::CrossProduct(U1, L1);
    FVector Z0 = FVector::ZeroVector;
    FQuat UpperAtElbow = OutUpperSwing;
    if (N0.SizeSquared() > 1e-6 && N1.SizeSquared() > 1e-6)
    {
        Z0 = N0.GetSafeNormal();
        const FVector Z1 = N1.GetSafeNormal();
        const FVector Zsw = OutUpperSwing.RotateVector(Z0);
        const double CosT = FMath::Clamp(FVector::DotProduct(Zsw, Z1), -1., 1.);
        const double SinT = FVector::DotProduct(U1, FVector::CrossProduct(Zsw, Z1));
        const double Twist = FMath::Atan2(SinT, CosT);
        const double MaxHumeral = FMath::DegreesToRadians(68.0);
        OutHumeralTwist = FMath::Clamp(Twist, -MaxHumeral, MaxHumeral);
        UpperAtElbow = (FQuat(U1, OutHumeralTwist) * OutUpperSwing).GetNormalized();
        // Pure 1-DOF elbow hinge flexion starting from UpperAtElbow (zero axial twist jump at elbow).
        const FVector LFromU = UpperAtElbow.RotateVector(L0);
        OutLower = (FQuat::FindBetweenNormals(LFromU, L1) * UpperAtElbow).GetNormalized();
    }
    else
    {
        OutLower = (FQuat::FindBetweenNormals(OutUpperSwing.RotateVector(L0), L1) * OutUpperSwing).GetNormalized();
        FVector Spare;
        L0.FindBestAxisVectors(Z0, Spare);
    }
    // Measure radial-ulnar pronation/supination twist from elbow-aligned forearm (OutLower) to HandFrame around L1.
    const FVector RefLow = InPlane(OutLower.RotateVector(Z0), L1);
    const FVector RefHand = InPlane(HandFrame.RotateVector(Z0), L1);
    const double CosP = FMath::Clamp(FVector::DotProduct(RefLow, RefHand), -1., 1.);
    const double SinP = FVector::DotProduct(L1, FVector::CrossProduct(RefLow, RefHand));
    const double MaxPron = FMath::DegreesToRadians(85.0);
    OutForearmTwist = FMath::Clamp(FMath::Atan2(SinP, CosP), -MaxPron, MaxPron);
}

// Smooth 2-DOF anatomical wrist comfort alignment: swings HandFrame's forward axis partway toward
// the forearm direction L1 whenever wrist flexion/deviation exceeds DeadzoneDeg, preserving axial roll.
FQuat AlignWristToForearm(const FQuat &HandFrame, const FVector &HandFwd0, const FVector &L1,
                          double DeadzoneDeg, double Share, double MaxCorrDeg)
{
    const FVector HandFwd = HandFrame.RotateVector(HandFwd0).GetSafeNormal();
    const double BendDeg = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(L1, HandFwd), -1., 1.)));
    if (BendDeg <= DeadzoneDeg)
        return HandFrame;
    const FVector SwingAxis = FVector::CrossProduct(HandFwd, L1);
    if (SwingAxis.SizeSquared() < 1e-8)
        return HandFrame;
    const double CorrDeg = FMath::Min(MaxCorrDeg, (BendDeg - DeadzoneDeg) * Share);
    return (FQuat(SwingAxis.GetSafeNormal(), FMath::DegreesToRadians(CorrDeg)) * HandFrame).GetNormalized();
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
    const FString PoseSkin = Pose + TEXT("_arm_skin.bin");
    const FString SkinFile = FPaths::FileExists(*(FPaths::ProjectContentDir() / TEXT("PlayV2") / PoseSkin))
                                 ? PoseSkin
                                 : TEXT("arm_skin.bin");
    if (ArmWeights.Num() == Sections.Num() && LoadedSkinFile == SkinFile)
        return true;
    TArray<uint8> Bytes;
    if (!ReadAsset(SkinFile, "CVA1", Bytes))
        return false;
    LoadedSkinFile = SkinFile;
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

bool AChildPlayMode::LoadPoseHead()
{
    if (!AvatarHead)
        return true;
    const FString PoseHead = TEXT("Reach/view_head_") + Pose + TEXT(".bin");
    const FString HeadFile = FPaths::FileExists(*(FPaths::ProjectContentDir() / PoseHead))
                                 ? PoseHead
                                 : TEXT("Reach/view_head.bin");
    if (LoadedHeadFile == HeadFile)
        return true;
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes, *(FPaths::ProjectContentDir() / HeadFile)) || Bytes.Num() < 8 ||
        FMemory::Memcmp(Bytes.GetData(), "CVH1", 4) != 0)
        return false;
    FMemoryReader Reader(Bytes);
    Reader.Seek(4);
    int32 Parts;
    Reader << Parts;
    if (Parts < 1 || Parts > 8)
        return false;
    AvatarHead->ClearAllMeshSections();
    for (int32 Section = 0; Section < Parts; ++Section)
    {
        int32 N, M, IsSkin;
        float Red, Green, Blue;
        Reader << N << M << IsSkin << Red << Green << Blue;
        if (N <= 0 || M < 3 || M % 3 || int64(N) * 32 + int64(M) * 4 > Reader.TotalSize() - Reader.Tell())
            return false;
        TArray<FVector> V, Normals;
        TArray<FVector2D> UV;
        TArray<FLinearColor> Colors;
        for (int32 I = 0; I < N; ++I)
        {
            float X, Y, Z, NX, NY, NZ, U, W;
            Reader << X << Y << Z << NX << NY << NZ << U << W;
            V.Emplace(X, Y, Z);
            Normals.Emplace(NX, NY, NZ);
            UV.Emplace(U, W);
            Colors.Emplace(Red, Green, Blue, 1.f);
        }
        TArray<int32> Indices;
        Indices.SetNum(M);
        for (int32 &K : Indices)
        {
            Reader << K;
            if (K < 0 || K >= N)
                return false;
        }
        AvatarHead->CreateMeshSection_LinearColor(Section, V, Indices, Normals, UV, {}, {}, {}, Colors, {}, false,
                                                  false);
        UMaterialInterface *Mat = IsSkin ? Skin->GetMaterial(0)
                                         : (Section == 1 ? Skin->GetMaterial(1) : HeadBodyColorMaterial.Get());
        if (Mat)
            AvatarHead->SetMaterial(Section, Mat);
    }
    if (Reader.IsError() || Reader.Tell() != Reader.TotalSize())
        return false;
    LoadedHeadFile = HeadFile;
    return true;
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
    const FVector HandFwd0 = (Pinch - Wrist).GetSafeNormal();
    const bool Seated = Pose == "floor";
    const bool Walking = Route == "walk";
    const bool GuardPose = Seated || Pose == "chair" || Pose == "stand";
    const bool LeanPose = GuardPose && !Walking;
    const FVector SpinePivot(LeanPose ? FMath::Max(1.5, Shoulder.X - 9.0) : 1.5, 0.,
                             Seated ? 10. : Pose == "chair" ? 9. : 8.);
    const FQuat Trunk = LeanPose ? FRotator(-SeatedLean.X, -SeatedLean.Z, SeatedLean.Y).Quaternion() : FQuat::Identity;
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

    // Start from task wrist rotation with a gentle natural resting pronation bias (except pour which sets explicit tilt).
    FQuat PalmFrame = (WristRotation * FRotator(0., 0., Skill == "pour" ? 0. : -15.).Quaternion()).GetNormalized();
    const FVector RightPole = Bimanual ? FVector(-.32, .35, -1.0) : FVector(-.28, .42, -1.0);
    FVector E = Elbow, W = Wrist;
    auto SolveRightArm = [&](const FQuat &CurPalm) {
        const FVector ToW = Contact - CurPalm.RotateVector(Pinch - Wrist) - MovingShoulder;
        const FVector Ax = ToW.GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
        const double Ext = FMath::Clamp(ToW.Size(), FMath::Abs(L1 - L2) + .001, (L1 + L2) * 0.990);
        const double Along = (L1 * L1 - L2 * L2 + Ext * Ext) / (2 * Ext);
        const FVector Bend = InPlane(RightPole, Ax);
        const double ArmRad = FMath::Sqrt(FMath::Max(0., L1 * L1 - Along * Along));
        FVector CandE = MovingShoulder + Ax * Along + Bend * ArmRad;
        const FVector CandW = MovingShoulder + Ax * Ext;
        if (GuardPose && ArmRad > 1e-3)
        {
            const FVector CapA = SpinePivot + Trunk.RotateVector(FVector(Shoulder.X - 2.2, 0., 10.5) - SpinePivot);
            const FVector CapB = SpinePivot + Trunk.RotateVector(FVector(Shoulder.X - 1.7, 0., 26.5) - SpinePivot);
            const FVector CapAxis = CapB - CapA;
            const double CapLenSq = FMath::Max(1e-4, CapAxis.SizeSquared());
            const double Rx = 5.4, Ry = 7.6;
            auto MinClearance = [&](const FVector &TestE) {
                double MinC = 1e9;
                const FVector Pts[] = {
                    FMath::Lerp(MovingShoulder, TestE, .55),
                    TestE,
                    FMath::Lerp(TestE, CandW, .30),
                    FMath::Lerp(TestE, CandW, .55),
                };
                for (const FVector &P : Pts)
                {
                    const double T = FMath::Clamp(FVector::DotProduct(P - CapA, CapAxis) / CapLenSq, 0., 1.);
                    const FVector D = P - (CapA + CapAxis * T);
                    const double Norm = FMath::Sqrt((D.X / Rx) * (D.X / Rx) + (D.Y / Ry) * (D.Y / Ry));
                    MinC = FMath::Min(MinC, Norm - 1.0);
                }
                return MinC;
            };
            const double BaseC = MinClearance(CandE);
            if (BaseC < 0.)
            {
                FVector Ortho = FVector::CrossProduct(Ax, Bend).GetSafeNormal();
                if (Ortho.Y < 0.)
                    Ortho = -Ortho;
                const double MaxDeg = FMath::Clamp(-BaseC * 135.0, 0.0, 48.0);
                double BestC = BaseC;
                FVector BestE = CandE;
                for (double Deg = 1.0; Deg <= MaxDeg; Deg += 1.0)
                {
                    const double Ang = FMath::DegreesToRadians(Deg);
                    const FVector Dir = (Bend * FMath::Cos(Ang) + Ortho * FMath::Sin(Ang)).GetSafeNormal();
                    const FVector Cand = MovingShoulder + Ax * Along + Dir * ArmRad;
                    const double Clr = MinClearance(Cand);
                    if (Clr > BestC + 1e-3)
                    {
                        BestC = Clr;
                        BestE = Cand;
                    }
                    if (BestC >= 0.)
                        break;
                }
                CandE = BestE;
            }
        }
        E = CandE;
        W = CandW;
    };
    // 2-iteration fixed-point 2-DOF anatomical wrist comfort alignment (keeps fingertip Contact exact,
    // eliminates 50-72 deg wrist kinks across pour/roll/open_book/lift/stack/bimanual while preserving roll).
    SolveRightArm(PalmFrame);
    if (GuardPose)
    {
        const FVector L1Dir = (W - E).GetSafeNormal();
        const double Share = Bimanual ? 0.55 : Skill == "pour" ? 0.65 : 0.72;
        const double MaxC = Bimanual ? 30.0 : 44.0;
        PalmFrame = AlignWristToForearm(PalmFrame, HandFwd0, L1Dir, 10.0, Share, MaxC);
        SolveRightArm(PalmFrame);
    }
    FQuat UpperSwing, Lower;
    double RightHumeralTwist = 0.0, RightForearmTwist = 0.0;
    AlignLimb(Shoulder, Elbow, Wrist, MovingShoulder, E, W, PalmFrame,
              UpperSwing, RightHumeralTwist, Lower, RightForearmTwist);
    const FVector RightU0 = (Elbow - Shoulder).GetSafeNormal();
    const FVector RightU1 = (E - MovingShoulder).GetSafeNormal();
    const FVector RightL0 = (Wrist - Elbow).GetSafeNormal();
    const FVector RightL1 = (W - E).GetSafeNormal();

    TArray<FDualQuat, TInlineAllocator<27>> Bones;
    Bones.Init(FDualQuat(FTransform::Identity), 27);
    if (LeanPose)
    {
        for (int32 I = 0; I < 5; ++I)
        {
            const FQuat Rotation = FQuat::Slerp(FQuat::Identity, Trunk, 1. - .20 * I);
            Bones[19 + I] = BoneTransform(SpinePivot, SpinePivot, Rotation);
        }
        HeadMotion = Bones[19].AsFTransform();
    }

    // Left-arm binds from rest_left_arm in seated_floor_pose.py, in Unreal centimetres.
    struct FLeftBind
    {
        FVector Elbow, Wrist, PinchOffset;
        FQuat UndoWristPose;
    };
    static const FLeftBind FloorBind = {
        {12.27, -18.52, 25.29}, {16.70, -14.60, 14.00},
        {8.422463, 2.406409, -3.656495}, {-.15312655, -.03296875, -.06423005, .98556574}};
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
    FVector LeftBind[3] = {FVector(Shoulder.X, -Shoulder.Y, Shoulder.Z), Arm.Elbow, Arm.Wrist};
    if (Seated && HasSeatedSupport)
    {
        LeftBind[0] = SeatedSupportArm[0];
        LeftBind[1] = SeatedSupportArm[1];
        LeftBind[2] = SeatedSupportArm[2];
    }

    FVector LeftShoulderPosed = LeftBind[0];
    FVector LeftWristPosed = LeftBind[2];
    FVector LeftElbowPosed = LeftBind[1];
    FQuat LeftUpperSwing = FQuat::Identity;
    FQuat LeftLower = FQuat::Identity;
    FQuat LeftHandCurlQ = FQuat::Identity;
    double LeftHumeralTwist = 0.0;
    double LeftForearmTwist = 0.0;
    bool UseLeftArmTwist = false;
    const FVector LeftU0 = (LeftBind[1] - LeftBind[0]).GetSafeNormal();
    const double LeftL1Len = FVector::Dist(LeftBind[1], LeftBind[0]);
    const FVector LeftL0 = (LeftBind[2] - LeftBind[1]).GetSafeNormal();
    const double LeftL2 = FVector::Dist(LeftBind[2], LeftBind[1]);
    FVector LeftU1 = LeftU0;
    FVector LeftL1 = LeftL0;

    if (LeanPose && !Bimanual)
    {
        if ((Seated && HasSeatedSupport) || Pose == "chair")
        {
            // Keep resting left hand planted naturally on thigh (floor) or tray (chair) while torso leans.
            // On chair/place, rest left hand cleanly near the left tray edge so fingers stay clear of the basket.
            const bool ClearBasket = Pose == "chair" && Skill == "place";
            const FVector RestWrist = ClearBasket
                ? FVector(LeftBind[2].X - 1.2, LeftBind[2].Y - 4.0, LeftBind[2].Z)
                : LeftBind[2];
            const FQuat RestHandQ = ClearBasket ? FRotator(0., -14., 0.).Quaternion() : FQuat::Identity;
            const FVector S = HeadMotion.TransformPosition(LeftBind[0]);
            const FVector ToPalm = RestWrist - S;
            const FVector AxisL = ToPalm.GetSafeNormal();
            const double UpperLen = LeftL1Len;
            const double Span = FMath::Clamp(ToPalm.Size(), FMath::Abs(UpperLen - LeftL2) + .01, (UpperLen + LeftL2) * 0.992);
            const double Fore = (UpperLen * UpperLen - LeftL2 * LeftL2 + Span * Span) / (2. * Span);
            const FVector ElbowL = S + Fore * AxisL + InPlane(LeftBind[1] - LeftBind[0], AxisL) *
                FMath::Sqrt(FMath::Max(0., UpperLen * UpperLen - Fore * Fore));
            AlignLimb(LeftBind[0], LeftBind[1], LeftBind[2], S, ElbowL, RestWrist, RestHandQ,
                      LeftUpperSwing, LeftHumeralTwist, LeftLower, LeftForearmTwist);
            Bones[24] = BoneTransform(LeftBind[0], S, LeftUpperSwing);
            Bones[25] = BoneTransform(LeftBind[1], ElbowL, LeftLower);
            if (ClearBasket)
                Bones[26] = BoneTransform(LeftBind[2], RestWrist, RestHandQ);
            LeftShoulderPosed = S;
            LeftElbowPosed = ElbowL;
            LeftU1 = (ElbowL - S).GetSafeNormal();
            LeftL1 = (RestWrist - ElbowL).GetSafeNormal();
            UseLeftArmTwist = true;
        }
        else if (Pose == "stand")
        {
            // Hanging left arm follows gentle standing torso lean cleanly without shoulder detachment.
            Bones[24] = Bones[19];
            Bones[25] = Bones[19];
            Bones[26] = Bones[19];
        }
    }
    if (Bimanual)
    {
        const FVector S = HeadMotion.TransformPosition(LeftBind[0]);
        FQuat Frame = (LeftWristRotation * FRotator(0., 0., 15.).Quaternion() * Arm.UndoWristPose).GetNormalized();
        const FVector PinchL = Base.InverseTransformPosition((BimanualPad(1, 0) + BimanualPad(1, 1)) * .5);
        const FVector HandFwd0L = Arm.PinchOffset.GetSafeNormal();
        const double UpperLen = LeftL1Len;
        FVector EL = LeftBind[1], WL = LeftBind[2];
        auto SolveLeftArm = [&](const FQuat &CurFrame) {
            const FVector ToWL = PinchL - CurFrame.RotateVector(Arm.PinchOffset) - S;
            const FVector AxisL = ToWL.GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
            const double Span = FMath::Clamp(ToWL.Size(), FMath::Abs(UpperLen - LeftL2) + .001, (UpperLen + LeftL2) * 0.990);
            const double AlongL = (UpperLen * UpperLen - LeftL2 * LeftL2 + Span * Span) / (2. * Span);
            const FVector BendL = InPlane(FVector(-.32, -.35, -1.0), AxisL);
            const double ArmRadL = FMath::Sqrt(FMath::Max(0., UpperLen * UpperLen - AlongL * AlongL));
            FVector CandE = S + AxisL * AlongL + BendL * ArmRadL;
            const FVector CandW = S + AxisL * Span;
            if (GuardPose && ArmRadL > 1e-3)
            {
                const FVector CapA = SpinePivot + Trunk.RotateVector(FVector(Shoulder.X - 2.2, 0., 10.5) - SpinePivot);
                const FVector CapB = SpinePivot + Trunk.RotateVector(FVector(Shoulder.X - 1.7, 0., 26.5) - SpinePivot);
                const FVector CapAxis = CapB - CapA;
                const double CapLenSq = FMath::Max(1e-4, CapAxis.SizeSquared());
                const double Rx = 5.4, Ry = 7.6;
                auto MinClearanceL = [&](const FVector &TestE) {
                    double MinC = 1e9;
                    const FVector Pts[] = {
                        FMath::Lerp(S, TestE, .55),
                        TestE,
                        FMath::Lerp(TestE, CandW, .30),
                        FMath::Lerp(TestE, CandW, .55),
                    };
                    for (const FVector &P : Pts)
                    {
                        const double T = FMath::Clamp(FVector::DotProduct(P - CapA, CapAxis) / CapLenSq, 0., 1.);
                        const FVector D = P - (CapA + CapAxis * T);
                        const double Norm = FMath::Sqrt((D.X / Rx) * (D.X / Rx) + (D.Y / Ry) * (D.Y / Ry));
                        MinC = FMath::Min(MinC, Norm - 1.0);
                    }
                    return MinC;
                };
                const double BaseCL = MinClearanceL(CandE);
                if (BaseCL < 0.)
                {
                    FVector OrthoL = FVector::CrossProduct(AxisL, BendL).GetSafeNormal();
                    if (OrthoL.Y > 0.)
                        OrthoL = -OrthoL;
                    const double MaxDegL = FMath::Clamp(-BaseCL * 135.0, 0.0, 48.0);
                    double BestCL = BaseCL;
                    FVector BestEL = CandE;
                    for (double Deg = 1.0; Deg <= MaxDegL; Deg += 1.0)
                    {
                        const double Ang = FMath::DegreesToRadians(Deg);
                        const FVector Dir = (BendL * FMath::Cos(Ang) + OrthoL * FMath::Sin(Ang)).GetSafeNormal();
                        const FVector Cand = S + AxisL * AlongL + Dir * ArmRadL;
                        const double Clr = MinClearanceL(Cand);
                        if (Clr > BestCL + 1e-3)
                        {
                            BestCL = Clr;
                            BestEL = Cand;
                        }
                        if (BestCL >= 0.)
                            break;
                    }
                    CandE = BestEL;
                }
            }
            EL = CandE;
            WL = CandW;
        };
        SolveLeftArm(Frame);
        if (GuardPose)
        {
            const FVector L1L = (WL - EL).GetSafeNormal();
            Frame = AlignWristToForearm(Frame, HandFwd0L, L1L, 12.0, 0.50, 28.0);
            SolveLeftArm(Frame);
        }
        AlignLimb(LeftBind[0], LeftBind[1], LeftBind[2], S, EL, WL, Frame,
                  LeftUpperSwing, LeftHumeralTwist, LeftLower, LeftForearmTwist);
        Bones[24] = BoneTransform(LeftBind[0], S, LeftUpperSwing);
        Bones[25] = BoneTransform(LeftBind[1], EL, LeftLower);
        Bones[26] = BoneTransform(LeftBind[2], WL, Frame);
        LeftShoulderPosed = S;
        LeftWristPosed = WL;
        LeftElbowPosed = EL;
        LeftU1 = (EL - S).GetSafeNormal();
        LeftL1 = (WL - EL).GetSafeNormal();
        LeftHandCurlQ = (Frame * Arm.UndoWristPose.Inverse()).GetNormalized();
        UseLeftArmTwist = true;
    }
    Bones[1] = BoneTransform(Shoulder, MovingShoulder, UpperSwing);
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
            if (LeanPose || Bimanual || Mesh.Weights[I].X < .99999f)
            {
                const auto &Influence = ArmWeights[S][I];
                FDualQuat Blend(Zero, Zero);
                int Ref = 0;
                for (int K = 1; K < 4; ++K)
                    if (Influence.Weight[K] > Influence.Weight[Ref])
                        Ref = K;
                // Continuous twist bones:
                //  - Upper arm (J=1, J=24): 0% twist at shoulder/sleeve seam -> 100% humeral twist at elbow.
                //  - Forearm  (J=2, J=25): 0% twist at elbow -> 100% radial-ulnar pronation twist at wrist.
                auto EvalBone = [&](uint8 J) -> FDualQuat {
                    if (J == 1 && FMath::Abs(RightHumeralTwist) > 1e-4)
                    {
                        const double T = FMath::Clamp(FVector::DotProduct(V - Shoulder, RightU0) / L1, 0., 1.);
                        const FQuat Q = (FQuat(RightU1, RightHumeralTwist * T) * UpperSwing).GetNormalized();
                        return BoneTransform(Shoulder, MovingShoulder, Q);
                    }
                    if (J == 2 && FMath::Abs(RightForearmTwist) > 1e-4)
                    {
                        const double T = FMath::Clamp(FVector::DotProduct(V - Elbow, RightL0) / L2, 0., 1.);
                        const FQuat Q = (FQuat(RightL1, RightForearmTwist * T) * Lower).GetNormalized();
                        return BoneTransform(Elbow, E, Q);
                    }
                    if (J == 24 && UseLeftArmTwist && FMath::Abs(LeftHumeralTwist) > 1e-4)
                    {
                        const double T = FMath::Clamp(FVector::DotProduct(V - LeftBind[0], LeftU0) / LeftL1Len, 0., 1.);
                        const FQuat Q = (FQuat(LeftU1, LeftHumeralTwist * T) * LeftUpperSwing).GetNormalized();
                        return BoneTransform(LeftBind[0], LeftShoulderPosed, Q);
                    }
                    if (J == 25 && UseLeftArmTwist && FMath::Abs(LeftForearmTwist) > 1e-4)
                    {
                        const double T = FMath::Clamp(FVector::DotProduct(V - LeftBind[1], LeftL0) / LeftL2, 0., 1.);
                        const FQuat Q = (FQuat(LeftL1, LeftForearmTwist * T) * LeftLower).GetNormalized();
                        return BoneTransform(LeftBind[1], LeftElbowPosed, Q);
                    }
                    return Bones[J];
                };
                const FQuat Reference = EvalBone(Influence.Joint[Ref]).R;
                for (int K = 0; K < 4; ++K)
                {
                    if (Influence.Weight[K] <= 0.f)
                        continue;
                    const FDualQuat Bone = EvalBone(Influence.Joint[K]);
                    const double Sign = (Reference | Bone.R) < 0 ? -1. : 1.;
                    Blend = Blend + Bone * (Influence.Weight[K] * Sign);
                }
                const FTransform Skinning = Blend.Normalized().AsFTransform();
                V = Skinning.TransformPosition(V);
                N = Skinning.TransformVectorNoScale(N);
                // Smooth procedural palmar finger curl on the un-boned left hand (J=26) during bimanual grip
                if (Bimanual && S == 0)
                {
                    float LeftHandW = 0.f;
                    for (int K = 0; K < 4; ++K)
                        if (Influence.Joint[K] == 26)
                            LeftHandW += Influence.Weight[K];
                    if (LeftHandW > 0.5f)
                    {
                        const double ClosedL = FMath::Clamp((6.0 - LeftAperture) / 4.95, 0.0, 1.0);
                        if (ClosedL > 0.02)
                        {
                            const FVector Loc = LeftHandCurlQ.UnrotateVector(V - LeftWristPosed);
                            // True anatomical MCP knuckle line (keeps palm rigid and only curls the fingers!).
                            const double KnuckleX = Seated ? 4.85 : 5.55;
                            if (Loc.X > KnuckleX)
                            {
                                const double Dist = Loc.X - KnuckleX;
                                const double ThumbScale = Loc.Y > 1.6 ? 0.35 : 1.0;
                                const double Curl = FMath::DegreesToRadians(ClosedL * ThumbScale * FMath::Min(68.0, Dist * 16.5));
                                const double C = FMath::Cos(Curl), Sn = FMath::Sin(Curl);
                                const FVector Bent(KnuckleX + Dist * C + Loc.Z * Sn, Loc.Y, -Dist * Sn + Loc.Z * C);
                                V = LeftWristPosed + LeftHandCurlQ.RotateVector(Bent);
                                const FVector LocN = LeftHandCurlQ.UnrotateVector(N);
                                N = LeftHandCurlQ.RotateVector(FVector(LocN.X * C + LocN.Z * Sn, LocN.Y, -LocN.X * Sn + LocN.Z * C));
                            }
                        }
                    }
                }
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
