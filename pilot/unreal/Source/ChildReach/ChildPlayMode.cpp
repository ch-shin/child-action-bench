#include "ChildPlayMode.h"
#include "Components/BoxComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/RectLightComponent.h"
#include "Engine/RectLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "EngineUtils.h"
#include "ProceduralMeshComponent.h"
#include "PhysicsEngine/PhysicsConstraintComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include <sys/socket.h>
#include <cerrno>

namespace
{
FVector Vec(const TArray<TSharedPtr<FJsonValue>> &A, int32 I = 0)
{
    return FVector(A[I]->AsNumber(), A[I + 1]->AsNumber(), A[I + 2]->AsNumber());
}
FVector BinaryVec(FMemoryReader &R)
{
    float X, Y, Z;
    R << X << Y << Z;
    return FVector(X, Y, Z);
}
FString JsonVec(FVector V)
{
    return FString::Printf(TEXT("[%.6f,%.6f,%.6f]"), V.X, V.Y, V.Z);
}
template <class T> T *Root(AActor *Actor)
{
    auto *M = NewObject<T>(Actor);
    Actor->AddInstanceComponent(M);
    Actor->SetRootComponent(M);
    M->SetMobility(EComponentMobility::Movable);
    M->RegisterComponent();
    return M;
}
} // namespace

void AChildPlayMode::StartPlay()
{
    Super::StartPlay();
    BodyReview = FParse::Param(FCommandLine::Get(), TEXT("PlayBodyReview"));
    if (!Ready)
        return;
    // V1's stage is replaced in v2. Keep its lights, character and camera components.
    for (TActorIterator<AActor> It(GetWorld()); It; ++It)
    {
        auto *R = It->GetRootComponent();
        if (!R || *It == Fixture)
            continue;
        const FString N = R->GetName();
        if (N == "Floor" || N == "Mat" || N == "MatSurface" || N == "BackWall" || N == "SideWall" || R == Block)
        {
            It->SetActorHiddenInGame(true);
            It->SetActorEnableCollision(false);
        }
    }
    AuditMasks = FParse::Param(FCommandLine::Get(), TEXT("PlayAuditMasks"));
    for (TActorIterator<ARectLight> It(GetWorld()); It; ++It)
    {
        auto *Light = CastChecked<URectLightComponent>(It->GetLightComponent());
        StageLights.Add({Light, Light->GetComponentTransform(), Light->GetLightColor(),
                         Light->Intensity, Light->SourceWidth, Light->SourceHeight});
    }
    StageLights.Sort([](const FStageLight &A, const FStageLight &B)
    {
        return A.Transform.GetLocation().X > B.Transform.GetLocation().X;
    });
    TArray<UStaticMeshComponent *> Props;
    Fixture->GetComponents(Props);
    for (auto *P : Props)
    {
        P->SetVisibility(false);
        P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    }
    TArray<UProceduralMeshComponent *> Meshes;
    Fixture->GetComponents(Meshes);
    for (auto *M : Meshes)
        if (M != Skin)
            AvatarHead = M;
    Block->SetSimulatePhysics(false);
    PaintMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reach/Paint.Paint"));
    ColorsMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/PlayV2/PropColor.PropColor"));
    HeadBodyColorMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reach/BodyColor.BodyColor"));
    auto *Neutral = UMaterialInstanceDynamic::Create(PaintMaterial, this);
    Neutral->SetVectorParameterValue(TEXT("Paint"), FLinearColor(.32, .36, .40));
    NeutralMaterial = Neutral;
    auto *Shirt = UMaterialInstanceDynamic::Create(PaintMaterial, Skin);
    Shirt->SetVectorParameterValue(TEXT("Paint"), FLinearColor(.16, .34, .33));
    Skin->SetMaterial(1, Shirt);
    if (AvatarHead)
        AvatarHead->SetMaterial(1, Shirt);
    auto *HandActor = GetWorld()->SpawnActor<AActor>();
    auto *AnchorMesh = Root<UBoxComponent>(HandActor);
    AnchorMesh->SetBoxExtent(FVector(.2));
    AnchorMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    AnchorMesh->SetCollisionResponseToAllChannels(ECR_Ignore);
    Palm = AnchorMesh;
    for (auto &F : Fingers)
    {
        F->SetSimulatePhysics(false);
        F->SetSphereRadius(.55f);
        F->SetCollisionObjectType(ECC_GameTraceChannel1);
    }
}

void AChildPlayMode::ClearScene()
{
    if (Grip)
    {
        Grip->BreakConstraint();
        Grip = nullptr;
    }
    if (PressGrip)
        PressGrip->BreakConstraint();
    PressGrip = nullptr;
    LeftPalmAnchor = nullptr;
    FoilLid = nullptr;
    Holding = false;
    GraspBody = nullptr;
    Object = nullptr;
    Lid = nullptr;
    Receptacle = nullptr;
    for (auto &A : Scene)
        if (IsValid(A))
            A->Destroy();
    Scene.Reset();
    AuditSupports.Reset();
    ShapeVertices.Reset();
}

UProceduralMeshComponent *AChildPlayMode::Prop(const FString &Key, FVector Position, bool Dynamic,
                                               bool Collision, bool Neutral)
{
    if (Key.IsEmpty() || Key.Contains("/") || Key.Contains("\\") || Key.Contains(".."))
        return nullptr;
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(
            Bytes, *(FPaths::ProjectContentDir() / TEXT("PlayV2") / (Key + TEXT(".mesh")))) ||
        Bytes.Num() < 16)
        return nullptr;
    FMemoryReader R(Bytes);
    uint32 Magic, N, F, H;
    R << Magic << N << F << H;
    if (Magic != 0x32565043 || !N || N > 500000 || !F || F % 3 || F > 3000000 || H > 1024 ||
        36LL * N + 4LL * F > Bytes.Num() - 16)
        return nullptr;
    TArray<FVector> V, Normals;
    TArray<FLinearColor> Colors;
    TArray<int32> Indices;
    TArray<TArray<FVector>> Hulls;
    for (uint32 I = 0; I < N; ++I)
    {
        V.Add(BinaryVec(R));
        Normals.Add(BinaryVec(R));
        auto C = BinaryVec(R);
        Colors.Add(FLinearColor::FromSRGBColor(FColor(uint8(255 * C.X), uint8(255 * C.Y), uint8(255 * C.Z))));
    }
    Indices.SetNum(F);
    for (auto &I : Indices)
    {
        R << I;
        if (I < 0 || I >= int32(N))
            return nullptr;
    }
    for (uint32 I = 0; I < H; ++I)
    {
        uint32 Count;
        R << Count;
        if (Count < 4 || 12LL * Count > R.TotalSize() - R.Tell())
            return nullptr;
        auto &Hull = Hulls.AddDefaulted_GetRef();
        for (uint32 J = 0; J < Count; ++J)
            Hull.Add(BinaryVec(R));
    }
    if (R.IsError() || R.Tell() != R.TotalSize())
        return nullptr;
    auto *A = GetWorld()->SpawnActor<AActor>();
    Scene.Add(A);
    auto *M = Root<UProceduralMeshComponent>(A);
    M->bUseComplexAsSimpleCollision = false;
    M->CreateMeshSection_LinearColor(0, V, Indices, Normals, {}, Colors, {}, false, true);
    if (Collision)
        M->SetCollisionConvexMeshes(Hulls);
    M->SetWorldLocation(Position);
    M->SetCollisionProfileName(TEXT("PhysicsActor"));
    M->SetCollisionEnabled(Collision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    if (Neutral)
    {
        auto *Mat = UMaterialInstanceDynamic::Create(PaintMaterial, M);
        Mat->SetVectorParameterValue(TEXT("Paint"), FLinearColor(.32, .36, .40));
        M->SetMaterial(0, Mat);
    }
    else
        M->SetMaterial(0, ColorsMaterial);
    if (Dynamic)
    {
        M->SetNotifyRigidBodyCollision(true);
        M->SetUseCCD(true);
        M->SetSimulatePhysics(true);
        M->SetMassOverrideInKg(NAME_None, .045f);
        M->OnComponentHit.AddDynamic(this, &AChildPlayMode::PlayHit);
        ShapeVertices.Reset();
        for (const auto &Hull : Hulls)
            ShapeVertices.Append(Hull);
    }
    return M;
}

bool AChildPlayMode::Decorate(const TArray<TSharedPtr<FJsonValue>> &Pieces, bool Physical)
{
    for (const auto &Value : Pieces)
    {
        const auto &P = Value->AsArray();
        if (P.Num() != 14)
            return false;
        const FString K = P[0]->AsString();
        const FVector At = Vec(P, 1), Size = Vec(P, 4), Color = Vec(P, 7);
        const bool Hit = Physical && P[10]->AsNumber() != 0;
        const FRotator Rot(P[12]->AsNumber(), P[11]->AsNumber(), P[13]->AsNumber());
        const bool Textured = K == "tile" || K == "carpet" || K == "foam_mat" ||
                              K == "plaster" || K == "cabinet_wood" || K == "grass";
        FString Path, Material;
        if (K == "cube" || K == "wood" || K == "linen" || Textured)
            Path = "/Engine/BasicShapes/Cube.Cube";
        else if (K == "sphere")
            Path = "/Engine/BasicShapes/Sphere.Sphere";
        else if (K == "cylinder")
            Path = "/Engine/BasicShapes/Cylinder.Cylinder";
        else if (K == "sofa" || K == "chair")
        {
            Path = K == "sofa" ? "/Game/Reach/Sofa.Sofa" : "/Game/Reach/Chair.Chair";
            Material = K == "sofa" ? "/Game/Reach/SofaCover.SofaCover" : "/Game/Reach/ChairPaint.ChairPaint";
        }
        else
        {
            auto *M = Prop(K, At, false, false, false);
            if (!M)
                return false;
            M->SetWorldRotation(Rot);
            M->SetWorldScale3D(Size);
            continue;
        }
        auto *Mesh = LoadObject<UStaticMesh>(nullptr, *Path);
        if (!Mesh)
            return false;
        auto *A = GetWorld()->SpawnActor<AActor>();
        Scene.Add(A);
        auto *M = Root<UStaticMeshComponent>(A);
        M->SetStaticMesh(Mesh);
        M->SetWorldRotation(Rot);
        M->SetWorldLocation(At);
        if (K == "sofa" || K == "chair")
        {
            auto Bounds = Mesh->GetBoundingBox();
            double Scale = Size.X / Bounds.GetSize().GetMax();
            M->SetWorldScale3D(FVector(Scale));
            M->AddWorldOffset(FVector(0, 0, -Scale * Bounds.Min.Z));
        }
        else
            M->SetWorldScale3D(Size / 100.);
        M->SetCollisionEnabled(Hit ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
        if (P[10]->AsNumber() != 0 && FMath::IsNearlyZero(At.Z + .5 * Size.Z))
            AuditSupports.Add(M);
        if (K == "wood")
            Material = "/Game/Reach/WoodFloor.WoodFloor";
        if (K == "linen")
            Material = "/Game/Reach/FineWeave.FineWeave";
        UMaterialInterface *Mat = nullptr;
        if (Textured)
        {
            const FString Package = TEXT("/Game/PlayV2/Surfaces/M_") + K;
            auto *SurfaceMaterial = LoadObject<UMaterialInterface>(nullptr, *(Package + TEXT(".M_") + K));
            if (!SurfaceMaterial)
                return false;
            auto *D = UMaterialInstanceDynamic::Create(SurfaceMaterial, M);
            D->SetVectorParameterValue(TEXT("Color"), FLinearColor(Color.X, Color.Y, Color.Z));
            Mat = D;
        }
        else if (Material.IsEmpty())
        {
            auto *D = UMaterialInstanceDynamic::Create(PaintMaterial, M);
            D->SetVectorParameterValue(TEXT("Paint"), FLinearColor(Color.X, Color.Y, Color.Z));
            Mat = D;
        }
        else
            Mat = LoadObject<UMaterialInterface>(nullptr, *Material);
        for (int I = 0; I < M->GetNumMaterials(); ++I)
            M->SetMaterial(I, Mat);
    }
    return true;
}

UPhysicsConstraintComponent *AChildPlayMode::Joint(UPrimitiveComponent *Parent, UPrimitiveComponent *Child,
                                                   FVector At, bool Hinge, bool Slider, bool FreeRotation,
                                                   bool HingeX)
{
    auto *A = GetWorld()->SpawnActor<AActor>();
    Scene.Add(A);
    auto *J = Root<UPhysicsConstraintComponent>(A);
    const bool AnyHinge = Hinge || HingeX;
    J->SetWorldLocationAndRotation(At, FRotator(0, Hinge ? 90. : 0., 0));
    if (Slider)
        J->ConstraintInstance.ProfileInstance.LinearLimit.bSoftConstraint = false;
    J->SetLinearYLimit(LCM_Locked, 0);
    J->SetLinearZLimit(LCM_Locked, 0);
    // Chaos shares one limit distance across all three axes.
    J->SetLinearXLimit(Slider ? LCM_Limited : LCM_Locked, Slider ? 6.5 : 0.);
    J->SetAngularSwing1Limit(FreeRotation ? ACM_Free : ACM_Locked, 0);
    J->SetAngularSwing2Limit(FreeRotation ? ACM_Free : ACM_Locked, 0);
    J->SetAngularTwistLimit(AnyHinge ? ACM_Limited : FreeRotation ? ACM_Free : ACM_Locked,
                            HingeX ? 145. : Hinge ? 112. : 0.);
    J->SetDisableCollision(!AnyHinge && !Slider);
    if (!AnyHinge && !Slider)
        J->SetLinearBreakable(true, 2500);
    J->SetConstrainedComponents(Parent, NAME_None, Child, NAME_None);
    return J;
}

namespace
{
struct FHomeLight
{
    FString Name;
    FVector KeyPosition;
    FColor KeyColor;
    float KeyGain, FillGain, KeySize;
};
const FHomeLight HomeLights[] = {
    {TEXT("morning_window"), {94, -92, 110}, {255, 239, 221}, 1.13f, .93f, 96},
    {TEXT("midday_bright"), {60, -65, 158}, {255, 249, 239}, 1.26f, 1.12f, 104},
    {TEXT("warm_lamp_evening"), {36, -75, 93}, {255, 211, 170}, .94f, .83f, 114},
    {TEXT("overcast_diffused"), {62, -69, 139}, {239, 246, 255}, .97f, 1.16f, 166},
    {TEXT("golden_afternoon"), {100, -80, 83}, {255, 221, 185}, 1.10f, .90f, 91},
};
const FHomeLight *FindHomeLight(const FString &Name)
{
    for (const auto &Profile : HomeLights)
        if (Profile.Name == Name)
            return &Profile;
    return nullptr;
}
}

void AChildPlayMode::ApplyLightPreset(const FString &Preset)
{
    if (Preset == ActiveLight)
        return;
    ActiveLight = Preset;
    const auto *Profile = FindHomeLight(Preset);
    for (int32 I = 0; I < StageLights.Num(); ++I)
    {
        const auto &Saved = StageLights[I];
        auto *Light = Saved.Light.Get();
        if (!Light)
            continue;
        const bool Key = Profile && I == 0;
        if (Key)
        {
            const auto &Position = Profile->KeyPosition;
            Light->SetWorldLocationAndRotation(Position, (FVector(25, 0, 0) - Position).Rotation());
        }
        else
            Light->SetWorldTransform(Saved.Transform);
        Light->SetIntensity(Saved.Intensity * (Profile ? (Key ? Profile->KeyGain : Profile->FillGain) : 1.f));
        Light->SetSourceWidth(Key ? Profile->KeySize : Saved.Width);
        Light->SetSourceHeight(Key ? Profile->KeySize : Saved.Height);
        Light->SetLightColor(Key ? FLinearColor(Profile->KeyColor) : Saved.Color);
    }
}

bool AChildPlayMode::ResetPlay(const TSharedPtr<FJsonObject> &S)
{
    auto ReadPreset = [&S](const TCHAR *Field, FString &Preset)
    {
        Preset.Empty();
        return !S->HasField(Field) || (S->TryGetStringField(Field, Preset) && FindHomeLight(Preset));
    };
    if (!ReadPreset(TEXT("light_preset"), PrimaryLight) ||
        !ReadPreset(TEXT("other_light_preset"), AlternateLight))
        return false;
    ClearScene();
    ApplyLightPreset(PrimaryLight);
    Situation = S->GetStringField(TEXT("situation"));
    Pose = S->GetStringField(TEXT("pose"));
    Skill = S->GetStringField(TEXT("skill"));
    bool EnableBimanual = false;
    S->TryGetBoolField(TEXT("bimanual"), EnableBimanual);
    Bimanual = false;
    if (IsBimanualSkill())
    {
        const TArray<TSharedPtr<FJsonValue>> *Zones;
        if (!EnableBimanual || !S->TryGetArrayField(TEXT("hand_zones"), Zones) || Zones->Num() != 2)
            return false;
        for (int32 Side = 0; Side < 2; ++Side)
            HandZone[Side] = Vec((*Zones)[Side]->AsArray());
    }
    Asset = S->GetStringField(TEXT("asset"));
    Route = S->GetStringField(TEXT("route"));
    Limit = S->GetIntegerField(TEXT("horizon"));
    Views = S->GetIntegerField(TEXT("views"));
    if (Views < 0 || Views > 3 || (GeometryControl && Views))
        return false;
    const bool Neutral = S->GetStringField(TEXT("finish")) == "neutral";
    if (Pose != "floor" && Pose != "stand" && Pose != "chair" && Pose != "crawl")
        return false;
    UseCrawlRig = Route == "crawl" && !FParse::Param(FCommandLine::Get(), TEXT("LegacyCrawlPose"));
    const FString File = TEXT("PlayV2/") + Pose + TEXT(".bin");
    if (!LoadChild(false, *File) || !LoadPoseHead() || ((!GeometryControl || UseCrawlRig) && (!LoadPlaySkin() || (!UseCrawlRig && !LoadStride()))))
    {
        UE_LOG(LogTemp, Error, TEXT("Invalid ChildPlay rig %s"), *File);
        return false;
    }
    if (!Decorate(S->GetArrayField(TEXT("pieces"))))
    {
        UE_LOG(LogTemp, Error, TEXT("Invalid ChildPlay scenery"));
        return false;
    }
    PrimaryStageEnd = Scene.Num();
    PrimaryRoom = S->GetStringField(TEXT("room"));
    OtherRoom.Empty();
    if (S->HasField(TEXT("other_pieces")))
    {
        OtherRoom = S->GetStringField(TEXT("other_room"));
        if (!Decorate(S->GetArrayField(TEXT("other_pieces")), false))
            return false;
    }
    AlternateStageEnd = Scene.Num();
    for (int I = PrimaryStageEnd; I < AlternateStageEnd; ++I)
        Scene[I]->SetActorHiddenInGame(true);
    Start = Vec(S->GetArrayField(TEXT("start")));
    Goal = Vec(S->GetArrayField(TEXT("goal")));
    Pivot = Vec(S->GetArrayField(TEXT("pivot")));
    const auto &Bounds = S->GetArrayField(TEXT("bounds"));
    SurfaceMin = Vec(Bounds[0]->AsArray());
    SurfaceMax = Vec(Bounds[1]->AsArray());
    const auto &Cavity = S->GetArrayField(TEXT("interior"));
    Interior = Vec(Cavity);
    InteriorTop = Cavity[3]->AsNumber();
    UPrimitiveComponent *DrawerFrame = nullptr;
    if (Skill == "pull_drawer")
    {
        const int32 FrameStart = Scene.Num();
        if (!Decorate(S->GetArrayField(TEXT("fixture"))) || Scene.Num() == FrameStart)
            return false;
        DrawerFrame = Cast<UPrimitiveComponent>(Scene[FrameStart]->GetRootComponent());
        if (!DrawerFrame)
            return false;
    }
    const bool StaticBase = Skill == "open" || Skill == "open_book";
    const FString BaseMesh = Skill == "open_book" ? (Asset + "_base") : Asset;
    Object = Prop(BaseMesh, Start, !StaticBase, true, Neutral);
    if (!Object)
        return false;
    if (Skill == "bimanual_lift")
        Object->SetAngularDamping(3.f);
    if (Skill == "open" || Skill == "open_book" || Skill == "hold_and_open")
    {
        Lid = Prop(Asset + "_lid", Start + Pivot, true, true, Neutral);
        if (!Lid)
            return false;
        if (Skill == "hold_and_open")
        {
            Object->SetMassOverrideInKg(NAME_None, .18f);
            Lid->SetMassOverrideInKg(NAME_None, .025f);
            auto *Actor = GetWorld()->SpawnActor<AActor>();
            Scene.Add(Actor);
            auto *Anchor = Root<UBoxComponent>(Actor);
            Anchor->SetBoxExtent(FVector(.2));
            Anchor->SetCollisionResponseToAllChannels(ECR_Ignore);
            Anchor->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
            LeftPalmAnchor = Anchor;
        }
        const bool BookHinge = Skill == "open_book";
        Joint(Object, Lid, Start + Pivot, !BookHinge, false, false, BookHinge);
        GraspBody = Lid;
    }
    else
        GraspBody = Object;
    if (Skill == "pull_drawer")
    {
        // The drawer starts at the positive stop of a 13 cm X-only slide.
        auto *Slide = Joint(DrawerFrame, Object, Start - FVector(6.5, 0, 0), false, true);
        Slide->SetConstraintReferencePosition(EConstraintFrame::Frame2, FVector::ZeroVector);
    }
    if (Skill == "stack" || Skill == "insert")
    {
        Receptacle = Prop(Skill == "stack" ? TEXT("stack_base") : TEXT("ring_peg"),
                          FVector(Goal.X, Goal.Y, 0), false, true, Neutral);
        if (!Receptacle)
            return false;
    }
    if (Skill == "push" || Skill == "roll" || Skill == "pull_drawer")
        Object->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Block);
    const FString FoilKey = S->GetStringField(TEXT("foil"));
    const FVector FoilAt = Vec(S->GetArrayField(TEXT("foil_at")));
    auto TargetVertices = MoveTemp(ShapeVertices);
    const auto &OtherPivot = S->GetArrayField(TEXT("foil_pivot"));
    Foil = Prop(FoilKey, FoilAt, OtherPivot.IsEmpty(), true, Neutral);
    if (!OtherPivot.IsEmpty())
    {
        const FVector At = FoilAt + Vec(OtherPivot);
        FoilLid = Prop(FoilKey + "_lid", At, true, true, Neutral);
        if (!FoilLid || !Foil)
            return false;
        Joint(Foil, FoilLid, At, true);
    }
    ShapeVertices = MoveTemp(TargetVertices);
    if (!Foil)
        return false;
    if (Skill == "place" || Skill == "pour")
    {
        Receptacle = Prop(S->GetStringField(TEXT("receiver")), Goal, false, true, Neutral);
        if (!Receptacle)
            return false;
    }
    GoalHalf = FMath::Max(4.8, FMath::Max(SurfaceMax.X - SurfaceMin.X, SurfaceMax.Y - SurfaceMin.Y) * .5 + 1.8);
    if (Skill == "roll")
    {
        const FVector Dir = (Goal - Start).GetSafeNormal2D();
        const bool AlongX = FMath::Abs(Dir.X) >= FMath::Abs(Dir.Y);
        for (int I = 0; I < 4; ++I)
            GoalEdges[I]->SetVisibility(I == 0);
        GoalEdges[0]->SetWorldLocation(Goal);
        GoalEdges[0]->SetWorldScale3D((AlongX ? FVector(.45, 14., .08) : FVector(14., .45, .08)) / 100.);
    }
    else
    {
        for (int I = 0; I < 4; ++I)
        {
            GoalEdges[I]->SetVisibility(Skill == "push");
            const FVector Edges[] = {{-GoalHalf, 0, 0}, {GoalHalf, 0, 0}, {0, -GoalHalf, 0}, {0, GoalHalf, 0}};
            GoalEdges[I]->SetWorldLocation(Goal + Edges[I]);
            GoalEdges[I]->SetWorldScale3D(
                (I < 2 ? FVector(.35, 2 * GoalHalf, .08) : FVector(2 * GoalHalf, .35, .08)) / 100.);
        }
    }
    BodyOffset = FVector(0, 0, Pose == "chair" ? -9. : Pose == "stand" ? -8. : Pose == "crawl" ? 5. : 0.);
    Pitch = Pose == "crawl" ? -25. : 0.;
    Heading = 0;
    Stride = 0;
    StrideBlend = 0;
    for (auto &Contact : WalkContacts)
        Contact = FWalkContact();
    if (!Route.IsEmpty())
    {
        BodyOffset.X -= S->GetNumberField(TEXT("distance"));
        S->TryGetNumberField(TEXT("lateral_start"), BodyOffset.Y);
    }
    Hand = Vec(S->GetArrayField(TEXT("hand")));
    RestingHand = Hand;
    SeatedLean = FVector::ZeroVector;
    HeadMotion = FTransform::Identity;
    Aperture = 5.;
    WristRotation = FQuat::Identity;
    SetBimanual(EnableBimanual);
    BaseSpeed = 0;
    TurnSpeed = 0;
    Jitter = S->GetNumberField(TEXT("yaw_jitter"));
    MountPitch = (Route.IsEmpty() ? -82. : -26.) + S->GetNumberField(TEXT("pitch_jitter"));
    Base = FTransform(FRotator(Pitch, Heading, 0), BodyOffset);
    WorkspaceGaze = (Start + (SurfaceMin + SurfaceMax) * .5 - Base.TransformPosition(CameraMount)).Rotation();
    if (!ResetCrawlRig())
        return false;
    for (int I = 0; I < 5; ++I)
        Fingers[I]->SetWorldLocation(Base.TransformPosition(LocalFinger(I)), false, nullptr,
                                     ETeleportType::TeleportPhysics);
    WrongTarget = false;
    Arrived = false;
    HeldEver = false;
    Lifted = false;
    CarriedOverGoal = SupportedByFixture = false;
    Touched = false;
    WasIndex = false;
    Success = false;
    Decision = Step = Hold = Hits = NearTicks = 0;
    FirstContact = -1;
    Progress = 0;
    Remaining = 0;
    Warmup = 12;
#if WITH_EDITOR
    if (Views && !ShadersReady)
    {
        FAssetCompilingManager::Get().FinishAllCompilation();
        ShadersReady = true;
    }
#endif
    InitialBody = LastBody = Object->GetComponentLocation();
    ClientEpisode = true;
    Control();
    return true;
}

FVector AChildPlayMode::LocalFinger(int32 I) const
{
    const FVector Centre = (RestTips[1] + RestTips[0]) * .5;
    FVector Offset = RestTips[I] - Centre;
    const double Gap = Holding ? FMath::Max(LastDistance, Aperture) : Aperture;
    if (I < 2)
        Offset = FVector(0, I == 0 ? -Gap * .5 : Gap * .5, 0);
    else
        Offset = FVector(-2.7 - .45 * (I - 2), 2.3 + .75 * (I - 2), 2.8 + .2 * (I - 2));
    const FVector TaskPad = Hand + WristRotation.RotateVector(Offset);
    return UseCrawlRig ? FMath::Lerp(CrawlPad(I), TaskPad, ReachBlend) : TaskPad;
}

void AChildPlayMode::Control()
{
    const FRotator Facing(0, Heading, 0);
    BodyOffset += Facing.Vector() * BaseSpeed / 30.;
    BodyOffset.X = FMath::Clamp(BodyOffset.X, -145., 1.);
    BodyOffset.Y = FMath::Clamp(BodyOffset.Y, -27., 27.);
    Heading += TurnSpeed / 30.;
    Stride += BaseSpeed / 30.;
    StrideBlend = FMath::FInterpConstantTo(StrideBlend, FMath::Min(FMath::Abs(BaseSpeed) / 8., 1.), 1./30., 5.);
    Base = FTransform(FRotator(Pitch, Heading, 0), BodyOffset);
    if (Route == "walk")
        AdvanceWalkSupport();
    if (!Route.IsEmpty())
    {
        const FVector Focus = Object->GetComponentTransform().TransformPosition((SurfaceMin + SurfaceMax) * .5);
        const FRotator Desired = (Focus - Base.TransformPosition(CameraMount)).Rotation();
        WorkspaceGaze = FMath::RInterpTo(WorkspaceGaze, Desired, 1.f / 30.f, 14.f);
    }
    if (UseCrawlRig)
        AdvanceCrawlSupport();
    if (Pose == "floor" || ((Pose == "chair" || Pose == "stand") && Route != "walk"))
    {
        // Transfer the upper body toward the reaching hand(s) over several ticks.
        // Allow the support at the pelvis/hips to stay anchored while upper torso leans naturally.
        const FVector D = Bimanual
            ? FVector(.5 * (Hand.X + LeftHand.X) - RestingHand.X,
                      .5 * (Hand.Y + LeftHand.Y),
                      .5 * (Hand.Z + LeftHand.Z) - RestingHand.Z)
            : (Hand - RestingHand);
        const bool IsFloor = Pose == "floor";
        const double Gain = IsFloor ? 1.0 : 0.55;
        const FVector Desired(
            FMath::Clamp((.58 * D.X - .45 * D.Z) * Gain, IsFloor ? -3. : (Bimanual ? -2.5 : 0.), IsFloor ? 12. : 6.5),
            FMath::Clamp(.48 * D.Y * Gain, IsFloor ? -8.5 : -4.5, IsFloor ? 8.5 : 4.5),
            Bimanual ? 0. : FMath::Clamp((.30 * D.X - .38 * D.Y) * Gain, IsFloor ? -5. : -5.5, IsFloor ? 10. : 7.0));
        SeatedLean = FMath::Lerp(SeatedLean, Desired, 1. - FMath::Exp(-1. / (30. * .16)));
    }
    const FVector Centre = UseCrawlRig ? FMath::Lerp((CrawlPad(0) + CrawlPad(1)) * .5, Hand, ReachBlend) : Hand;
    Palm->SetWorldLocationAndRotation(Base.TransformPosition(Centre), Base.GetRotation() * WristRotation);
    for (int I = 0; I < 5; ++I)
    {
        auto *F = Fingers[I].Get();
        const FVector Wanted = Base.TransformPosition(LocalFinger(I));
        F->SetWorldLocation(F->GetComponentLocation() +
                            (Wanted - F->GetComponentLocation()).GetClampedToMaxSize(1.15));
    }
    if (Bimanual)
        ControlBimanual();
    if (IsBimanualSkill())
        return;
    if ((Skill == "push" || Skill == "roll") && !Warmup && FVector::DistSquared(Fingers[1]->GetComponentLocation(),Object->GetComponentLocation())<64.)
        Object->WakeAllRigidBodies();
    if (Holding && (Aperture > LastDistance + .65 || (Grip && Grip->IsBroken())))
    {
        if (Grip)
        {
            Grip->BreakConstraint();
            Grip->GetOwner()->Destroy();
            Grip = nullptr;
        }
        Holding = false;
        GraspBody->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Block);
    }
    if (Holding && !Grip)
    {
        const FTransform Desired = HeldRelative * Palm->GetComponentTransform();
        const FVector Error = Desired.GetLocation() - GraspBody->GetComponentLocation();
        if (Error.Size() > 7.)
        {
            Holding = false;
            GraspBody->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Block);
        }
        else
        {
            GraspBody->WakeAllRigidBodies();
            const FVector Acceleration =
                (Error * 650. - GraspBody->GetPhysicsLinearVelocity() * 38. + FVector(0, 0, 980.))
                    .GetClampedToMaxSize(4200.);
            GraspBody->AddForce(Acceleration, NAME_None, true);
            FQuat Q = (Desired.GetRotation() * GraspBody->GetComponentQuat().Inverse()).GetNormalized();
            if (Q.W < 0)
                Q = Q * -1.;
            FVector Axis;
            double Angle;
            Q.ToAxisAndAngle(Axis, Angle);
            GraspBody->AddTorqueInRadians(
                (Axis * Angle * 140. - GraspBody->GetPhysicsAngularVelocityInRadians() * 21.)
                    .GetClampedToMaxSize(190.),
                NAME_None, true);
        }
    }
    if (!Holding && Skill != "push" && Skill != "reach" && !Warmup)
    {
        FVector Points[2];
        bool Both = true;
        for (int I = 0; I < 2; ++I)
        {
            auto P = Fingers[I]->GetComponentLocation();
            const double D = GraspBody->GetClosestPointOnCollision(P, Points[I]);
            Both &= D >= 0 && D <= .64;
        }
        const FVector Axis =
            (Fingers[1]->GetComponentLocation() - Fingers[0]->GetComponentLocation()).GetSafeNormal();
        if (Skill == "pull_drawer")
        {
            const FVector Handle = GraspBody->GetComponentTransform().TransformPosition(FVector(-6.25, 0, 2.6));
            Both &= FVector::DistSquared(Palm->GetComponentLocation(), Handle) < 1.;
        }
        if (Both && Aperture < 4.8 && FVector::DotProduct(Points[1] - Points[0], Axis) > .60)
        {
            LastDistance = Aperture;
            GripPoint = Palm->GetComponentLocation();
            Holding = true;
            HeldEver = true;
            Touched = true;
            if (FirstContact < 0)
                FirstContact = Step;
            if (Lid)
            {
                const bool FreeLid = Skill == "open" || Skill == "open_book";
                Grip = Joint(Palm, GraspBody, GripPoint, false, false, FreeLid);
                if (FreeLid)
                {
                    GraspBody->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Ignore);
                    GraspBody->WakeAllRigidBodies();
                }
            }
            else
            {
                HeldRelative =
                    GraspBody->GetComponentTransform().GetRelativeTransform(Palm->GetComponentTransform());
                GraspBody->SetCollisionResponseToChannel(ECC_GameTraceChannel1, ECR_Ignore);
            }
        }
    }
}

void AChildPlayMode::PlayHit(UPrimitiveComponent *HitBody, AActor *, UPrimitiveComponent *P, FVector Impulse,
                             const FHitResult &)
{
    if (Warmup || !ClientEpisode || Impulse.Size() < .005)
        return;
    if (IsBimanualSkill() && (HitBody == Foil || HitBody == FoilLid) && P == Object)
        WrongTarget = true;
    if (IsBimanualSkill())
        return;
    if (CarriedOverGoal && HitBody == GraspBody && P == Receptacle)
        SupportedByFixture = true;
    for (int I = 0; I < 5; ++I)
        if (P == Fingers[I])
        {
            if (HitBody != GraspBody)
            {
                if (FirstContact < 0 && (HitBody == Foil || HitBody == FoilLid))
                    WrongTarget = true;
                return;
            }
            Touched = true;
            WasIndex |= I == 1;
            ++Hits;
            if (FirstContact < 0)
                FirstContact = Step;
            break;
        }
}

void AChildPlayMode::Measure()
{
    if (IsBimanualSkill())
    {
        MeasureBimanual();
        return;
    }
    const FVector Pos = Object->GetComponentLocation();
    const FVector Delta = Pos - LastBody;
    LastBody = Pos;
    FVector Closest;
    const double D = GraspBody->GetClosestPointOnCollision(Fingers[1]->GetComponentLocation(), Closest);
    if (FirstContact < 0 && Foil)
    {
        FVector Point;
        double ToFoil =
            (FoilLid ? FoilLid : Foil)->GetClosestPointOnCollision(Fingers[1]->GetComponentLocation(), Point);
        if (ToFoil >= 0 && ToFoil <= .55)
            WrongTarget = true;
    }
    NearTicks = D >= 0 && D <= 1.05 ? NearTicks + 1 : 0;
    if (WasIndex || (Touched && D >= 0 && D <= .61))
        Progress += FVector::DotProduct(Delta, (Goal - Start).GetSafeNormal2D());
    WasIndex = false;
    FVector ReachPoint = Base.InverseTransformPosition(Pos + FVector(0, 0, 2));
    Arrived |= FMath::Abs(BaseSpeed) < 1 && FVector::Dist(ReachableIndex(ReachPoint), ReachPoint) < .8;
    bool Released = !Holding;
    for (auto &F : Fingers)
    {
        double Dist = GraspBody->GetClosestPointOnCollision(F->GetComponentLocation(), Closest);
        if (Dist >= 0 && Dist < .60)
            Released = false;
    }
    FBox Bounds(ForceInit);
    for (const FVector &V : ShapeVertices)
        Bounds += GraspBody->GetComponentTransform().TransformPosition(V);
    const bool Stable = Object->GetPhysicsLinearVelocity().Size() < 1 &&
                        Object->GetPhysicsAngularVelocityInDegrees().Size() < 18;
    Lifted |= Holding && Bounds.Min.Z >= InitialBody.Z + SurfaceMin.Z + 5.;
    bool Pass = false;
    if (Skill == "reach")
        Pass = NearTicks >= 2 && !WrongTarget;
    if (Skill == "lift")
        Pass = Holding && Bounds.Min.Z >= InitialBody.Z + SurfaceMin.Z + 5.;
    if (Skill == "push")
        Pass = Progress >= 1 && Released && Stable && Bounds.Min.X >= Goal.X - GoalHalf &&
               Bounds.Max.X <= Goal.X + GoalHalf && Bounds.Min.Y >= Goal.Y - GoalHalf &&
               Bounds.Max.Y <= Goal.Y + GoalHalf;
    if (Skill == "roll")
    {
        const FVector2D RollDir = FVector2D(Goal - Start).GetSafeNormal();
        const double Travel = FVector2D::DotProduct(FVector2D(Pos - Start), RollDir);
        Progress = FMath::Max(Progress, Travel);
        Pass = Touched && Progress >= 7.8 && Released;
    }
    if (Skill == "place")
        Pass = Lifted && Released && Stable && Bounds.Min.X >= Goal.X - Interior.X &&
               Bounds.Max.X <= Goal.X + Interior.X && Bounds.Min.Y >= Goal.Y - Interior.Y &&
               Bounds.Max.Y <= Goal.Y + Interior.Y && Bounds.Min.Z >= Goal.Z + Interior.Z - .15 &&
               Bounds.Min.Z <= Goal.Z + Interior.Z + .28 && Bounds.Max.Z <= Goal.Z + InteriorTop + .1;
    if (Skill == "pour")
    {
        const double DistXY = FVector::Dist2D(Pos, Goal);
        const double TiltDeg = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Object->GetUpVector().Z, -1., 1.)));
        const bool OverBowl = Holding && DistXY <= 4.5 && Bounds.Min.Z >= Goal.Z + 2.5;
        Progress = OverBowl ? TiltDeg : 0.;
        Pass = Lifted && OverBowl && TiltDeg >= 55.;
    }
    if (Skill == "stack" || Skill == "insert")
    {
        Progress = FVector::Dist2D(Pos, Goal);
        const bool Stacking = Skill == "stack";
        const double Alignment = Stacking ? 1.0 : .32;
        CarriedOverGoal |= Holding && Progress <= Alignment &&
                           Bounds.Min.Z >= (Stacking ? Goal.Z + .35 : 6.1);
        const double Up = Object->GetUpVector().Z;
        Pass = Lifted && CarriedOverGoal && SupportedByFixture && Released && Stable && Progress <= Alignment &&
               Up >= .99 && FMath::Abs(Bounds.Min.Z - Goal.Z) <= .16;
    }
    if (Skill == "pull_drawer")
    {
        Progress = Start.X - Pos.X;
        Pass = HeldEver && Progress >= 9. && Stable;
    }
    if (Skill == "open")
    {
        FVector Front = Lid->GetComponentQuat().RotateVector(FVector(-1, 0, 0));
        Progress = FMath::RadiansToDegrees(FMath::Atan2(Front.Z, -Front.X));
        Pass = (Touched || HeldEver) && Progress >= 60.;
    }
    if (Skill == "open_book")
    {
        FVector Edge = Lid->GetComponentQuat().RotateVector(FVector(0, 1, 0));
        Progress = FMath::RadiansToDegrees(FMath::Atan2(Edge.Z, Edge.Y));
        Pass = (Touched || HeldEver) && Progress >= 85.;
    }
    Hold = Pass && !WrongTarget ? Hold + 1 : 0;
    Success = Hold >= (Skill == "reach" ? 1 : Skill == "roll" ? 5 : 15) && (Route.IsEmpty() || Arrived);
}

void AChildPlayMode::UpdateView()
{
    if (UseCrawlRig)
        PoseCrawlRig();
    if (!Camera)
        return;
    Skin->SetWorldTransform(Base);
    if (!UseCrawlRig)
        PoseLimbs();
    FTransform HeadWorld = HeadMotion * Base;
    FVector Eye = HeadWorld.TransformPosition(CameraMount);
    if (Route.IsEmpty())
    {
        const FQuat HeadDelta = HeadWorld.GetRotation() * Base.GetRotation().Inverse();
        double AimPitch = MountPitch;
        if (IsBimanualSkill())
        {
            // Keep the full basket & both hands inside the egocentric view even when Start.X < Eye.X (floor)!
            const FVector FocusPt = Object ? Object->GetComponentLocation() : Start;
            const double DistX = FocusPt.X - Eye.X;
            const double DistZ = FocusPt.Z + 2.0 - Eye.Z;
            const double RawPitch = FMath::RadiansToDegrees(FMath::Atan2(DistZ, FMath::Max(1.0, DistX)));
            const double MinPitch = Pose == "stand" ? -80.0 : -88.5;
            AimPitch = FMath::Clamp(RawPitch, MinPitch, -55.0) + (MountPitch + 82.);
        }
        Camera->SetWorldLocationAndRotation(Eye, HeadDelta * FRotator(AimPitch, Heading + Jitter, 0).Quaternion());
        const bool FloorCloseup = Pose == "floor" && (Skill == "place" || Situation == "patio");
        Camera->FOVAngle = FloorCloseup ? 74.f : 90.f;
    }
    else
    {
        FRotator Aim = WorkspaceGaze;
        Aim.Yaw += Jitter * .35;
        const FQuat Facing = FRotator(0, Heading, 0).Quaternion();
        const FVector Sight = Facing.UnrotateVector(Aim.Vector());
        const double NeckYaw = FMath::RadiansToDegrees(FMath::Atan2(Sight.Y, FMath::Max(.3, Sight.X)));
        const FRotator NeckTilt(FMath::Clamp(Aim.Pitch - Pitch, -45., 28.),
                               FMath::Clamp(NeckYaw, -50., 50.), 0.);
        const FVector Neck = HeadWorld.TransformPosition(CameraMount - FVector(5., 0., 7.));
        const FQuat Turn = Facing * NeckTilt.Quaternion() * Facing.Inverse();
        HeadWorld.SetLocation(Neck + Turn.RotateVector(HeadWorld.GetLocation() - Neck));
        HeadWorld.SetRotation(Turn * HeadWorld.GetRotation());
        const FVector Focus = Object->GetComponentTransform().TransformPosition((SurfaceMin + SurfaceMax) * .5);
        const FVector Mount = Base.TransformPosition(CameraMount);
        const FVector Look = Mount + Aim.Vector() * FVector::Dist(Mount, Focus);
        Eye = HeadWorld.TransformPosition(CameraMount);
        // Keep the camera's right axis aligned with the shoulders as the toy passes under the eye.
        const FQuat View = FRotationMatrix::MakeFromXY(Look - Eye, Facing.GetRightVector()).ToQuat();
        Camera->SetWorldLocationAndRotation(Eye, View);
        Camera->FOVAngle = 50.f;
    }
    if (AvatarHead)
        AvatarHead->SetWorldTransform(HeadWorld);
    FixedCamera->FOVAngle = Camera->FOVAngle;
    if (IsBimanualSkill())
    {
        const FVector Look(16., 0., 9.);
        const FVector Location(55., -34., Pose == "floor" ? 43. : 45.);
        FixedCamera->FOVAngle = 62.f;
        FixedCamera->SetWorldLocationAndRotation(Location, (Look - Location).Rotation());
    }
    else if (BodyReview)
    {
        FixedCamera->FOVAngle = 90.f;
        const FVector Centre = BodyOffset + FVector(8., 0., Pose == "stand" ? 4. : 17.);
        const FVector ReviewOffset = Route == "walk" ? FVector(18., -58., 30.) : FVector(56., 62., 27.);
        const FVector Offset = FRotator(0, Heading, 0).RotateVector(ReviewOffset);
        FixedCamera->SetWorldLocationAndRotation(Centre + Offset, (-Offset).Rotation());
    }
    else if (Skill == "stack" || Skill == "insert" || Skill == "pull_drawer")
    {
        const FVector Look = Skill == "pull_drawer" ? (Goal + Start) * .5 + FVector(0, 0, 4) :
                                                       (Goal + Start) * .5 + FVector(0, 0, 4);
        const FVector Offset = Skill == "pull_drawer" ? FVector(28, -32, 30) : FVector(25, -27, 28);
        FixedCamera->FOVAngle = 64.f;
        FixedCamera->SetWorldLocationAndRotation(Look + Offset, (-Offset).Rotation());
    }
    else if (Route.IsEmpty() && (Skill == "place" || Skill == "pour" || (Situation != "floor" && Situation != "highchair")))
    {
        // Look toward the workspace from front-left on floor (framing head + arms + compact basket)
        // and elevated front-right on table/highchair/book_nook.
        const FVector Look = Pose == "floor" ? FVector(20., 0., 9.) : FVector(24., 2., 5.);
        const FVector Location = Pose == "floor" ? FVector(52., -28., 46.) : FVector(44., 24., 53.);
        FixedCamera->FOVAngle = Pose == "floor" ? 58.f : 44.f;
        FixedCamera->SetWorldLocationAndRotation(Location, (Look - Location).Rotation());
    }
    else if (Route.IsEmpty())
    {
        // Look down from the child's front left to clear the reaching right arm.
        const bool Chair = Pose == "chair";
        const FVector Look = Chair ? FVector(24., 9., 12.) : FVector(8., 5., 14.);
        const FVector Location = Chair ? FVector(55., -7., 52.) : FVector(53., -16., 48.);
        if (Chair)
            FixedCamera->FOVAngle = 57.f;
        else if (Pose == "floor")
            FixedCamera->FOVAngle = 80.f;
        FixedCamera->SetWorldLocationAndRotation(Location, (Look - Location).Rotation());
    }
    else
    {
        const FVector Look = Start + FVector(-7., 0., Route == "walk" ? -6. : 2.);
        // The crawl support arm can hide a lifted target from the side.
        const FVector Offset = Route == "crawl" ? FVector(34., -18., 35.) : FVector(10., -39., 35.);
        const FVector Location = Start + Offset;
        FixedCamera->FOVAngle = 55.f;
        FixedCamera->SetWorldLocationAndRotation(Location, (Look - Location).Rotation());
    }
}

bool AChildPlayMode::SendPlay()
{
    UpdateView();
    const FVector Tip = Fingers[1]->GetComponentLocation();
    const FVector Euler = WristRotation.Euler();
    const FVector Local = Base.InverseTransformPosition(Tip);
    FString HandState = FString::Printf(TEXT("[%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f]"),
                                        Local.X, Local.Y, Local.Z, Hand.X, Hand.Y, Hand.Z, Euler.X, Euler.Y,
                                        Euler.Z, Aperture, BaseSpeed, TurnSpeed);
    FString H = FString::Printf(
        TEXT("{\"views\":%d,\"step\":%d,\"tick\":%d,\"success\":%d,\"timeout\":%d,\"hand_state\":%s,\"tip\":%s,"
             "\"palm\":%s,\"object\":%s,\"goal\":%s,\"base\":%s,\"arrived\":%d,\"grip\":%d,\"lifted\":%d,"
             "\"contact_tick\":%d,\"hits\":%d,\"wrong_target\":%d,\"dwell\":%d,\"progress\":%.5f}\n"),
        Views, Decision, Step, Success, !Success && Decision >= Limit, *HandState, *JsonVec(Tip),
        *JsonVec(Palm->GetComponentLocation()), *JsonVec(Object->GetComponentLocation()), *JsonVec(Goal),
        *JsonVec(BodyOffset), Arrived, Holding, Lifted, FirstContact, Hits, WrongTarget, Hold, Progress);
    H.LeftChopInline(2);
    H += FString::Printf(TEXT(",\"object_rotation\":%s,\"foil_position\":%s,\"foil_rotation\":%s,\"lid_"
                              "rotation\":%s,\"base_yaw\":%.5f}\n"),
                         *JsonVec(Object->GetComponentQuat().Euler()), *JsonVec(Foil->GetComponentLocation()),
                         *JsonVec(Foil->GetComponentQuat().Euler()),
                         *JsonVec(Lid ? Lid->GetComponentQuat().Euler() : FVector::ZeroVector), Heading);
    if (Skill == "stack" || Skill == "insert")
    {
        H.LeftChopInline(2);
        H += FString::Printf(TEXT(",\"carried_over_goal\":%d,\"fixture_contact\":%d}\n"),
                             CarriedOverGoal, SupportedByFixture);
    }
    if (Bimanual)
    {
        H.LeftChopInline(2);
        H += BimanualTelemetry() + TEXT("}\n");
    }
    if (UseCrawlRig)
    {
        H.LeftChopInline(2);
        H += CrawlTelemetry() + TEXT("}\n");
    }
    if (DepthView)
    {
        TArray<TArray<UPrimitiveComponent *>> Groups;
        Groups.Add({Object.Get()});
        if (Lid)
            Groups[0].Add(Lid);
        if (Receptacle)
            Groups.Add({Receptacle.Get()});
        else if (Skill == "push" || Skill == "roll")
        {
            auto &Edges = Groups.AddDefaulted_GetRef();
            for (auto &Edge : GoalEdges)
                Edges.Add(Edge.Get());
        }
        Groups.Add({Foil.Get()});
        if (FoilLid)
            Groups.Last().Add(FoilLid);
        const bool Contrast = FParse::Param(FCommandLine::Get(), TEXT("BenchSurfaceContrast"));
        if (Contrast)
        {
            auto &Supports = Groups.AddDefaulted_GetRef();
            for (auto &Support : AuditSupports)
                if (!Support->GetOwner()->IsHidden())
                    Supports.Add(Support.Get());
        }
        for (int Mask : {1, 2})
            if (Views & Mask)
            {
                FString Counts, Luma;
                auto *View = Mask == 1 ? Camera.Get() : FixedCamera.Get();
                DepthView->FOVAngle = View->FOVAngle;
                FString Masks;
                if (!MeasureVisibility(View, Counts, &Groups, AuditMasks ? &Masks : nullptr, Contrast ? &Luma : nullptr))
                    return false;
                H.LeftChopInline(2);
                H += FString::Printf(TEXT(",\"%s_pixels\":%s}\n"), Mask == 1 ? TEXT("head") : TEXT("fixed"),
                                     *Counts);
                if (AuditMasks)
                {
                    H.LeftChopInline(2);
                    H += FString::Printf(TEXT(",\"%s_masks\":%s}\n"),
                                         Mask == 1 ? TEXT("head") : TEXT("fixed"), *Masks);
                }
                if (Contrast)
                {
                    H.LeftChopInline(2);
                    H += FString::Printf(TEXT(",\"%s_luma\":%s}\n"),
                        Mask == 1 ? TEXT("head") : TEXT("fixed"), *Luma);
                }
            }
    }
    FTCHARToUTF8 Bytes(*H);
    return SendBytes(Bytes.Get(), Bytes.Length()) && SendCameraFrames();
}

void AChildPlayMode::SelectStyle(bool Alternate, bool Neutral)
{
    ApplyLightPreset(Alternate ? AlternateLight : PrimaryLight);
    for (int I = 0; I < AlternateStageEnd; ++I)
        Scene[I]->SetActorHiddenInGame((I < PrimaryStageEnd) == Alternate);
    UMaterialInterface *Material = Neutral ? NeutralMaterial.Get() : ColorsMaterial.Get();
    for (auto *PropMesh : {Object.Get(), Lid.Get(), Foil.Get(), FoilLid.Get(), Receptacle.Get()})
        if (PropMesh)
            PropMesh->SetMaterial(0, Material);
}

bool AChildPlayMode::ReadAction()
{
    FString Line;
    char C;
    for (;;)
    {
        Line.Reset();
        for (;;)
        {
            ssize_t N = recv(ClientFd, &C, 1, 0);
            if (N < 0 && errno == EINTR)
                continue;
            if (N != 1 || Line.Len() > 64000)
                return false;
            if (C == '\n')
                break;
            Line.AppendChar(C);
        }
        if (!Line.StartsWith(TEXT("view ")))
            break;
        TArray<FString> Args;
        Line.ParseIntoArrayWS(Args);
        if (!ClientEpisode || Args.Num() != 4 || (Args[1] != PrimaryRoom && Args[1] != OtherRoom) ||
            (Args[2] != "neutral" && Args[2] != "familiar"))
            return false;
        int Mask;
        if (!LexTryParseString(Mask, *Args[3]) || Mask < 0 || Mask > 3 || (GeometryControl && Mask))
            return false;
        Views = Mask;
        SelectStyle(Args[1] != PrimaryRoom, Args[2] == "neutral");
        if (!SendPlay())
            return false;
    }
    if (Line.StartsWith(TEXT("{")))
    {
        TSharedPtr<FJsonObject> S;
        auto R = TJsonReaderFactory<>::Create(Line);
        if (!FJsonSerializer::Deserialize(R, S) || !S.IsValid())
            return false;
        return S->HasField(TEXT("action")) ? ReadStep(S) : ResetPlay(S);
    }
    TArray<FString> Tokens;
    Line.ParseIntoArrayWS(Tokens);
    if (Tokens.Num() == 5 && Tokens[0] == "step")
    {
        auto Command = MakeShared<FJsonObject>();
        TArray<TSharedPtr<FJsonValue>> Action;
        for (int32 I = 1; I < Tokens.Num(); ++I)
        {
            double Value;
            if (!LexTryParseString(Value, *Tokens[I]) || !FMath::IsFinite(Value))
                return false;
            Action.Add(MakeShared<FJsonValueNumber>(Value));
        }
        Command->SetArrayField(TEXT("action"), Action);
        return ReadStep(Command);
    }
    const int Expected = Route.IsEmpty() ? 7 : 9;
    if (Tokens.Num() != Expected + 1 || Tokens[0] != "step" || Success || WrongTarget || Decision >= Limit)
        return false;
    double A[9] = {};
    for (int I = 0; I < Expected; ++I)
        if (!LexTryParseString(A[I], *Tokens[I + 1]) || !FMath::IsFinite(A[I]))
            return false;
    const FVector D = FVector(A[0], A[1], A[2]).GetClampedToMaxSize(1.8);
    FVector R = FVector(A[3], A[4], A[5]).GetClampedToMaxSize(12);
    if (UseCrawlRig && (!D.IsNearlyZero() || !R.IsNearlyZero() || A[6] < .8))
        HandRequested = true;
    if (!R.IsNearlyZero())
        WristRotation =
            (FQuat(R.GetSafeNormal(), FMath::DegreesToRadians(R.Size())) * WristRotation).GetNormalized();
    Aperture = FMath::Lerp(1.05, 6.0, FMath::Clamp(A[6], 0., 1.));
    const FVector Centre = (RestTips[1] + RestTips[0]) * .5;
    const FVector WristOffset = WristRotation.RotateVector(Centre - Wrist);
    FVector ReachShoulder = Shoulder;
    if (Pose == "floor" || ((Pose == "chair" || Pose == "stand") && Route != "walk"))
    {
        const FVector SpinePivot(FMath::Max(1.5, Shoulder.X - 9.0), 0.,
                                 Pose == "floor" ? 10. : Pose == "chair" ? 9. : 8.);
        const FQuat Trunk = FRotator(-SeatedLean.X, -SeatedLean.Z, SeatedLean.Y).Quaternion();
        ReachShoulder = SpinePivot + Trunk.RotateVector(Shoulder - SpinePivot);
    }
    const FVector ToWrist = Hand + D - WristOffset - ReachShoulder;
    const double L1 = FVector::Dist(Shoulder, Elbow), L2 = FVector::Dist(Elbow, Wrist);
    Hand = ReachShoulder + ToWrist.GetClampedToSize(FMath::Abs(L1 - L2) + .001, L1 + L2 - .001) + WristOffset;
    BaseSpeed = FMath::Clamp(A[7], -1., 1.) * (Route == "crawl" ? 18. : 32.);
    TurnSpeed = FMath::Clamp(A[8], -1., 1.) * 65.;
    ++Decision;
    Remaining = 3;
    Control();
    return true;
}

void AChildPlayMode::Tick(float Dt)
{
    AGameModeBase::Tick(Dt);
    if (!Ready)
        return;
    bool Okay = true;
    if (ClientEpisode)
    {
        if (Warmup)
        {
            --Warmup;
            if (!Warmup)
            {
                InitialBody = LastBody = Object->GetComponentLocation();
            }
        }
        else
        {
            ++Step;
            --Remaining;
            Measure();
        }
        if ((Warmup || Remaining > 0) && !Success && !WrongTarget)
        {
            Control();
            return;
        }
        Okay = SendPlay();
    }
    if (!Okay || !ReadAction())
    {
        Ready = false;
        shutdown(ClientFd, SHUT_RDWR);
        FPlatformMisc::RequestExit(false);
    }
}

bool AChildPlayMode::IsBimanualSkill() const
{
    return Skill == "bimanual_lift" || Skill == "hold_and_open";
}

void AChildPlayMode::SetBimanual(bool Enabled)
{
    Bimanual = Enabled;
    LeftHand = FVector(Hand.X, -Hand.Y, Hand.Z);
    LeftAperture = 5.;
    for (int32 Side = 0; Side < 2; ++Side)
    {
        DualGrip[Side] = HandContact[Side] = false;
        GripOffset[Side] = FVector::ZeroVector;
        if (!IsBimanualSkill())
            HandZone[Side] = FVector::ZeroVector;
    }
    LiftClearance = BaseDrift = BinTilt = 0.;
    if (Enabled && (Pose == "floor" || Pose == "stand"))
        WristRotation = FQuat(FVector::RightVector, FMath::DegreesToRadians(Pose == "floor" ? 22. : 14.));
    LeftWristRotation = WristRotation;
    for (auto &Finger : Fingers)
        Finger->SetCollisionEnabled(IsBimanualSkill() ? ECollisionEnabled::NoCollision
                                                     : ECollisionEnabled::QueryAndPhysics);
}

void AChildPlayMode::MoveHand(FVector &Position, const FVector &Delta, const FQuat &Rotation, bool Left) const
{
    const FVector Mirror(1., Left ? -1. : 1., 1.);
    const FVector Offset = Rotation.RotateVector(((RestTips[0] + RestTips[1]) * .5 - Wrist) * Mirror);
    FVector S = Shoulder * Mirror;
    if (Pose == "floor")
    {
        const FVector SpinePivot(FMath::Max(1.5, Shoulder.X - 9.0), 0., 10.);
        const FQuat Trunk = FRotator(-SeatedLean.X, -SeatedLean.Z, SeatedLean.Y).Quaternion();
        S = SpinePivot + Trunk.RotateVector(S - SpinePivot);
    }
    const double Upper = FVector::Dist(Shoulder, Elbow), Lower = FVector::Dist(Elbow, Wrist);
    const FVector ToWrist = Position + Delta.GetClampedToMaxSize(1.8) - Offset - S;
    Position = S + ToWrist.GetClampedToSize(FMath::Abs(Upper - Lower) + .001, Upper + Lower - .001) + Offset;
}

bool AChildPlayMode::ReadStep(const TSharedPtr<FJsonObject> &Command)
{
    if (!ClientEpisode || Success || WrongTarget || Decision >= Limit)
        return false;
    const TArray<TSharedPtr<FJsonValue>> *Values;
    if (!Command->TryGetArrayField(TEXT("action"), Values) || (Values->Num() != 4 && Values->Num() != 8))
        return false;
    const TArray<TSharedPtr<FJsonValue>> *Left = nullptr;
    if (Command->HasField(TEXT("left_action")) &&
        (!Command->TryGetArrayField(TEXT("left_action"), Left) || Left->Num() != 4 || Values->Num() != 4))
        return false;
    double A[8] = {0, 0, 0, 1, 0, 0, 0, 1};
    auto ReadValues = [&](const TArray<TSharedPtr<FJsonValue>> &Source, int32 Offset)
    {
        for (int32 I = 0; I < Source.Num(); ++I)
            if (!Source[I]->TryGetNumber(A[Offset + I]) || !FMath::IsFinite(A[Offset + I]))
                return false;
        return true;
    };
    if (!ReadValues(*Values, 0) || (Left && !ReadValues(*Left, 4)))
        return false;
    const bool HasLeft = Left || Values->Num() == 8;
    if (HasLeft && !Bimanual)
        SetBimanual(true);
    MoveHand(Hand, FVector(A[0], A[1], A[2]), WristRotation, false);
    Aperture = FMath::Lerp(1.05, 6., FMath::Clamp(A[3], 0., 1.));
    if (Bimanual)
    {
        MoveHand(LeftHand, FVector(A[4], A[5], A[6]), LeftWristRotation, true);
        LeftAperture = FMath::Lerp(1.05, 6., FMath::Clamp(A[7], 0., 1.));
    }
    if (UseCrawlRig && (FVector(A[0], A[1], A[2]).SizeSquared() > 0. || A[3] < .8))
        HandRequested = true;
    ++Decision;
    Remaining = 3;
    Control();
    return true;
}

UPrimitiveComponent *AChildPlayMode::BimanualBody(int32 Side) const
{
    return Side == 0 ? GraspBody.Get() : Object.Get();
}

FVector AChildPlayMode::BimanualPalm(int32 Side) const
{
    return Base.TransformPosition(Side == 0 ? Hand : LeftHand);
}

FVector AChildPlayMode::BimanualPad(int32 Side, int32 Digit) const
{
    const double Sign = Side == 0 ? 1. : -1.;
    double Gap = Side == 0 ? Aperture : LeftAperture;
    if (DualGrip[Side])
        Gap = FMath::Max(Gap, GripAperture[Side]);
    const FQuat Rotation = Side == 0 ? WristRotation : LeftWristRotation;
    const FVector Offset = Digit < 2 ? FVector(0, Sign * (Digit == 0 ? -.5 : .5) * Gap, 0)
        : FVector(-2.7 - .45 * (Digit - 2), Sign * (2.3 + .75 * (Digit - 2)), 2.8 + .2 * (Digit - 2));
    return BimanualPalm(Side) + Base.TransformVectorNoScale(Rotation.RotateVector(Offset));
}

namespace
{
bool NearCollision(UPrimitiveComponent *Body, FVector Position, double Tolerance)
{
    FVector Closest;
    const double Distance = Body->GetClosestPointOnCollision(Position, Closest);
    return Distance >= 0. && Distance <= Tolerance;
}
}

void AChildPlayMode::ControlBimanual()
{
    if (Warmup)
        return;

    const bool Bin = Skill == "bimanual_lift";
    const bool Open = Skill == "hold_and_open";
    if (Open)
        LeftPalmAnchor->SetWorldLocation(BimanualPalm(1));
    for (int32 Side = 0; Side < 2; ++Side)
    {
        auto *Body = BimanualBody(Side);
        const FVector PalmAt = BimanualPalm(Side);
        const FVector Thumb = BimanualPad(Side, 0), Index = BimanualPad(Side, 1);
        const double Gap = Side == 0 ? Aperture : LeftAperture;
        const bool Press = Open && Side == 1;
        HandContact[Side] = NearCollision(Body, Index, .65) || NearCollision(Body, Thumb, .65) ||
                            (Press && NearCollision(Body, PalmAt, .65));
        const auto BodyFrame = Body->GetComponentTransform();
        const FVector Zone = BodyFrame.TransformPosition(HandZone[Side]);
        const bool AtZone = !IsBimanualSkill() || FVector::DistSquared(Zone, PalmAt) < .85 * .85;
        const bool Pinch = NearCollision(Body, Thumb, .62) && NearCollision(Body, Index, .62);
        const FVector Anchor = BodyFrame.TransformPosition(GripOffset[Side]);
        if (DualGrip[Side])
        {
            // A press is unilateral and must stay in contact with the surface.
            const double Reach = Press ? 1.2 : 3.5;
            auto *Constraint = (Side == 0 ? Grip : PressGrip).Get();
            DualGrip[Side] = Gap < GripAperture[Side] + .7 && FVector::DistSquared(PalmAt, Anchor) < Reach * Reach &&
                             (!Press || (HandContact[Side] && PalmAt.Z - Anchor.Z < .35)) &&
                             (!Constraint || !Constraint->IsBroken());
            if (Open && !DualGrip[Side] && Constraint)
            {
                Constraint->BreakConstraint();
                Constraint->GetOwner()->Destroy();
                (Side == 0 ? Grip : PressGrip) = nullptr;
            }
        }
        else if ((Side == 1 || IsBimanualSkill()) && Body->IsSimulatingPhysics() &&
                 AtZone && Gap < 3.6 && (Press ? HandContact[Side] : Pinch))
        {
            GripOffset[Side] = BodyFrame.InverseTransformPosition(PalmAt);
            GripAperture[Side] = Gap;
            DualGrip[Side] = true;
            if (Open)
            {
                auto *Constraint = Joint(Side == 0 ? Palm.Get() : LeftPalmAnchor.Get(), Body, PalmAt, false, false, !Press);
                (Side == 0 ? Grip : PressGrip) = Constraint;
            }
        }
        HandContact[Side] |= DualGrip[Side];

        for (int32 Digit = 0; Digit < 2; ++Digit)
        {
            const FVector At = BimanualPad(Side, Digit);
            if ((IsBimanualSkill() || FirstContact < 0) &&
                (NearCollision(Foil, At, .55) || (FoilLid && NearCollision(FoilLid, At, .55))))
                WrongTarget = true;
        }
    }

    for (int32 Side = 0; Side < 2; ++Side)
    {
        if (!DualGrip[Side] || Open)
            continue;
        auto *Body = BimanualBody(Side);
        const FVector Anchor = Body->GetComponentTransform().TransformPosition(GripOffset[Side]);
        const FVector Error = BimanualPalm(Side) - Anchor;
        const FVector Velocity = Body->GetPhysicsLinearVelocityAtPoint(Anchor);
        const double Mass = Body->GetMass();
        FVector Accel;
        if (Bin)
        {
            // Two independent force-limited handles. Either by itself supplies less than the bin's weight.
            Accel = Error * 110. - Velocity * 7. + FVector(0, 0, 490.);
            Accel.Z = FMath::Clamp(Accel.Z, -750., 750.);
        }
        else
            Accel = Error * 320. - Velocity * 18.;
        Body->AddForceAtLocation(Accel.GetClampedToMaxSize(2200.) * Mass, Anchor);
    }

    if (IsBimanualSkill())
    {
        Holding = DualGrip[0];
        HeldEver |= Holding;
        if (HandContact[0] || HandContact[1])
        {
            Touched = true;
            if (FirstContact < 0)
                FirstContact = Step;
        }
    }
}

void AChildPlayMode::MeasureBimanual()
{
    bool Pass;
    int32 RequiredTicks;
    if (Skill == "bimanual_lift")
    {
        const FTransform Frame = Object->GetComponentTransform();
        LiftClearance = TNumericLimits<double>::Max();
        for (const FVector &Vertex : ShapeVertices)
            LiftClearance = FMath::Min(LiftClearance, Frame.TransformPosition(Vertex).Z);
        BinTilt = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Frame.GetRotation().GetUpVector().Z, -1., 1.)));
        Progress = LiftClearance;
        const double NeedClearance = Pose == "floor" ? 8. : 5.5;
        Pass = DualGrip[0] && DualGrip[1] && LiftClearance >= NeedClearance && BinTilt <= 10. &&
               Object->GetPhysicsLinearVelocity().Size() < 8.;
        Lifted |= Pass;
        RequiredTicks = 11;
    }
    else
    {
        const FQuat Relative = Object->GetComponentQuat().Inverse() * Lid->GetComponentQuat();
        const FVector Front = Relative.RotateVector(FVector(-1, 0, 0));
        Progress = FMath::RadiansToDegrees(FMath::Atan2(Front.Z, -Front.X));
        BaseDrift = FMath::Max(BaseDrift, FVector::Dist(InitialBody, Object->GetComponentLocation()));
        Pass = DualGrip[0] && DualGrip[1] && HandContact[1] && BaseDrift < 3. && Progress >= 60.;
        RequiredTicks = 9;
    }
    Hold = Pass && !WrongTarget ? Hold + 1 : 0;
    Success = Hold >= RequiredTicks;
}

FString AChildPlayMode::BimanualTelemetry() const
{
    return FString::Printf(
        TEXT(",\"bimanual\":true,\"right_palm_cm\":%s,\"right_tip_cm\":%s,\"right_grip\":%d,"
             "\"right_contact\":%d,\"right_aperture_cm\":%.5f,\"left_palm_cm\":%s,\"left_tip_cm\":%s,"
             "\"left_grip\":%d,\"left_contact\":%d,\"left_aperture_cm\":%.5f,"
             "\"lift_clearance_cm\":%.5f,\"bin_tilt_deg\":%.5f,\"base_drift_cm\":%.5f,\"lid_position_cm\":%s"),
        *JsonVec(BimanualPalm(0)), *JsonVec(BimanualPad(0, 1)), IsBimanualSkill() ? DualGrip[0] : Holding,
        HandContact[0], Aperture, *JsonVec(BimanualPalm(1)), *JsonVec(BimanualPad(1, 1)),
        DualGrip[1], HandContact[1], LeftAperture, LiftClearance, BinTilt, BaseDrift,
        *JsonVec(Lid ? Lid->GetComponentLocation() : FVector::ZeroVector));
}
