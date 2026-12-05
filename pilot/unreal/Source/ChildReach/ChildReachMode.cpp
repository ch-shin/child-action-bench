#include "ChildReachMode.h"
#include "ProceduralMeshComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SphereComponent.h"
#include "Components/BoxComponent.h"
#include "HAL/PlatformTime.h"
#include "Components/StaticMeshComponent.h"
#include "Components/RectLightComponent.h"
#include "Engine/RectLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "TextureResource.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace
{
constexpr int32 Width = 384, Height = 288;
constexpr float HFov = 90;
constexpr int32 ShiftStep = 36, FirstContactStep = 40, LastContactStep = 85;

template<typename T>
T* Part(AActor* Owner, FName Name)
{
    T* Component = NewObject<T>(Owner, Name);
    Owner->AddInstanceComponent(Component);
    Component->RegisterComponent();
    return Component;
}

FVector ReadVec(FMemoryReader& Reader)
{
    float X, Y, Z;
    Reader << X << Y << Z;
    return FVector(X, Y, Z);
}

void Fail(const FString& Reason)
{
    UE_LOG(LogTemp, Error, TEXT("ChildReach: %s"), *Reason);
    FPlatformMisc::RequestExitWithStatus(false, 2);
}
}

AChildReachMode::AChildReachMode()
{
    DefaultPawnClass = nullptr;
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;
}

bool AChildReachMode::LoadChild(bool LegacyPose, const TCHAR* OverrideFile)
{
    TArray<uint8> Bytes;
    const TCHAR* PoseFile = OverrideFile ? OverrideFile : LegacyPose ? TEXT("Reach/seated.bin") : TEXT("Reach/seated_floor.bin");
    if (!FFileHelper::LoadFileToArray(Bytes, *(FPaths::ProjectContentDir()/PoseFile))
        || Bytes.Num() < 120 || FMemory::Memcmp(Bytes.GetData(), "CVR1", 4) != 0) return false;
    FMemoryReader R(Bytes);
    R.Seek(4);
    Shoulder = ReadVec(R); Elbow = ReadVec(R); Wrist = ReadVec(R);
    for (FVector& Tip : RestTips) Tip = ReadVec(R);
    CameraMount = ReadVec(R);
    int32 Count;
    R << Count;
    if (Count != 3) return false;
    Sections.Empty(Count);
    Sections.SetNum(Count);
    for (FReachSection& Section : Sections)
    {
        int32 N, M;
        R << N << M;
        if (N < 1 || M < 3 || M % 3 || int64(N)*52 + int64(M)*4 > R.TotalSize()-R.Tell()) return false;
        for (int32 I = 0; I < N; ++I)
        {
            Section.Rest.Add(ReadVec(R));
            Section.Normals.Add(ReadVec(R));
            FVector4f W;
            R << W.X << W.Y << W.Z << W.W;
            Section.Weights.Add(W);
            const FVector C = ReadVec(R);
            Section.Colors.Emplace(C.X, C.Y, C.Z, 1);
        }
        Section.Indices.SetNum(M);
        for (int32& Index : Section.Indices)
        {
            R << Index;
            if (Index < 0 || Index >= N) return false;
        }
        Section.Posed = Section.Rest;
        Section.PosedNormals = Section.Normals;
    }
    if (R.IsError() || R.Tell() != R.TotalSize()) return false;
    TArray<uint8> UVBytes;
    if (!FFileHelper::LoadFileToArray(UVBytes, *(FPaths::ProjectContentDir()/TEXT("Reach/seated_uv.bin")))
        || UVBytes.Num()<4 || FMemory::Memcmp(UVBytes.GetData(),"CVU1",4)!=0) return false;
    FMemoryReader UV(UVBytes);
    UV.Seek(4);
    for (FReachSection& S : Sections)
    {
        int32 N; UV << N;
        if (N!=S.Rest.Num() || int64(N)*8 > UV.TotalSize()-UV.Tell()) return false;
        for (int32 I=0; I<N; ++I)
        {
            float X,Y; UV << X << Y;
            S.UVs.Emplace(X,Y);
        }
    }
    return !UV.IsError() && UV.Tell()==UV.TotalSize();
}

void AChildReachMode::StartPlay()
{
    Super::StartPlay();
    const bool LegacyPose = FParse::Param(FCommandLine::Get(), TEXT("ReachPoseV1"));
    if (!LoadChild(LegacyPose)) { Fail(TEXT("Invalid seated child asset")); return; }
    FParse::Value(FCommandLine::Get(), TEXT("ReachMode="), Mode);
    GeometryControl = FParse::Param(FCommandLine::Get(),TEXT("ReachGeometryControl"));
    FParse::Value(FCommandLine::Get(),TEXT("ReachClientFD="),ClientFd);
    if (ClientFd>=0)
    {
        FParse::Value(FCommandLine::Get(),TEXT("BenchScene="),BenchScene);
        FParse::Value(FCommandLine::Get(),TEXT("BenchEV="),BenchEV);
        FParse::Value(FCommandLine::Get(),TEXT("BenchPitch="),BenchPitch);
        FParse::Value(FCommandLine::Get(),TEXT("BenchGain="),BenchGain);
        if ((BenchScene!=TEXT("pilot") && BenchScene!=TEXT("woven") && BenchScene!=TEXT("linen")) ||
            !FMath::IsFinite(BenchGain) || BenchGain<=0 || BenchGain>4 || !FMath::IsFinite(BenchEV)
            || !FMath::IsFinite(BenchPitch) || BenchPitch < -89 || BenchPitch > -25)
        { Fail(TEXT("Invalid benchmark camera or scene configuration")); return; }
    }
    if (Mode.IsEmpty()) Mode = TEXT("adaptive");
    if (Mode != TEXT("adaptive") && Mode != TEXT("replay") && Mode != TEXT("high") && Mode != TEXT("static"))
    { Fail(TEXT("Unknown ReachMode")); return; }
    FString OutputRoot = FPaths::ProjectSavedDir()/TEXT("Reach");
    FParse::Value(FCommandLine::Get(), TEXT("ReachOutput="), OutputRoot);
    Output = OutputRoot/Mode;
    IFileManager::Get().MakeDirectory(*Output, true);
    Fixture = GetWorld()->SpawnActor<AActor>();
    auto* RigOrigin = Part<USceneComponent>(Fixture,TEXT("RigOrigin"));
    Fixture->SetRootComponent(RigOrigin);
    UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
    auto* Paint = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reach/Paint.Paint"));
    auto* Fabric = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reach/Fabric.Fabric"));
    auto* BodyColor = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Reach/BodyColor.BodyColor"));
    auto* SkinSurface = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Reach/SkinSurface.SkinSurface"));
    auto* FloorSurface = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Reach/WoodFloor.WoodFloor"));
    if (!Cube || !Paint || !BodyColor || !Fabric || !SkinSurface || !FloorSurface) { Fail(TEXT("Missing pilot materials or cube")); return; }
    auto Box = [&](const TCHAR* Name, FVector P, FVector Extent, FLinearColor Color)
    {
        auto* Actor = GetWorld()->SpawnActor<AActor>();
        auto* Mesh = Part<UStaticMeshComponent>(Actor, Name);
        Actor->SetRootComponent(Mesh);
        Mesh->SetMobility(EComponentMobility::Movable);
        Mesh->SetStaticMesh(Cube);
        Mesh->SetWorldLocation(P);
        Mesh->SetWorldScale3D(Extent/100.);
        auto* Mat = UMaterialInstanceDynamic::Create(Paint, Mesh);
        Mat->SetVectorParameterValue(TEXT("Paint"), Color);
        Mesh->SetMaterial(0, Mat);
        Mesh->SetCollisionProfileName(TEXT("BlockAllDynamic"));
        return Mesh;
    };
    Box(TEXT("Floor"), {0,0,-3}, {500,500,4}, {.25f,.15f,.08f})->SetMaterial(0,FloorSurface);
    auto* MatMesh = Box(TEXT("Mat"), {0,0,-.5}, {170,170,1}, {.3f,.22f,.16f});
    MatMesh->SetMaterial(0,Fabric);
    if (ClientFd>=0 && BenchScene!=TEXT("pilot"))
    {
        const TCHAR* Path=BenchScene==TEXT("linen") ? TEXT("/Game/Reach/FineWeave.FineWeave") : TEXT("/Game/Reach/BenchWeave.BenchWeave");
        auto* Weave=LoadObject<UMaterialInterface>(nullptr,Path);
        if (!Weave) { Fail(TEXT("Missing woven play surface")); return; }
        MatMesh->SetMaterial(0,Weave);
    }
    MatMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    auto* SupportActor = GetWorld()->SpawnActor<AActor>();
    auto* Support = Part<UBoxComponent>(SupportActor, TEXT("MatSurface"));
    SupportActor->SetRootComponent(Support);
    Support->SetBoxExtent({85,85,4});
    Support->SetWorldLocation({0,0,-4}, false, nullptr, ETeleportType::TeleportPhysics);
    Support->SetCollisionProfileName(TEXT("BlockAllDynamic"));
    Box(TEXT("BackWall"), {200,0,125}, {3,500,250}, {.62f,.60f,.56f});
    Box(TEXT("SideWall"), {0,200,125}, {500,3,250}, {.57f,.53f,.47f});
    auto Furniture = [&](const TCHAR* Name, const TCHAR* MeshPath, const TCHAR* MaterialPath,
                         FVector Position, double Yaw, double WidthCm)
    {
        auto* Mesh = LoadObject<UStaticMesh>(nullptr,MeshPath);
        auto* Material = LoadObject<UMaterialInterface>(nullptr,MaterialPath);
        if (!Mesh || !Material) return false;
        auto* Prop = Part<UStaticMeshComponent>(Fixture,Name);
        Prop->AttachToComponent(RigOrigin,FAttachmentTransformRules::KeepRelativeTransform);
        Prop->SetStaticMesh(Mesh);
        Prop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        const FBox Bounds = Mesh->GetBoundingBox();
        const FVector Size = Bounds.GetSize();
        const double Scale = WidthCm/FMath::Max(Size.X,Size.Y);
        Prop->SetRelativeScale3D(FVector(Scale));
        Position.Z -= Bounds.Min.Z*Scale;
        Prop->SetRelativeLocationAndRotation(Position, FRotator(0,Yaw,0));
        for (int32 Slot=0; Slot<Prop->GetNumMaterials(); ++Slot) Prop->SetMaterial(Slot,Material);
        return true;
    };
    if (!Furniture(TEXT("Sofa"),TEXT("/Game/Reach/Sofa.Sofa"),TEXT("/Game/Reach/SofaCover.SofaCover"),
                   {155,-42,-1},90,181)
        || !Furniture(TEXT("Chair"),TEXT("/Game/Reach/Chair.Chair"),TEXT("/Game/Reach/ChairPaint.ChairPaint"),
                      {127,108,-1},-32,46))
    { Fail(TEXT("Missing living-room assets")); return; }
    auto Light = [&](FVector P, float Lumens, float Size, FColor Color)
    {
        auto* Lamp = GetWorld()->SpawnActor<ARectLight>(P, (FVector(25,0,0)-P).Rotation());
        auto* L = CastChecked<URectLightComponent>(Lamp->GetLightComponent());
        L->SetMobility(EComponentMobility::Movable);
        L->SetIntensity(Lumens); L->SetSourceWidth(Size); L->SetSourceHeight(Size);
        L->SetLightColor(FLinearColor(Color));
        return L;
    };
    if (ClientFd>=0 && BenchScene!=TEXT("pilot"))
    {
        // Keep primary Key Light at highest X so ChildPlayMode's StageLights[0] preset selector always picks it.
        Light({75,-85,145},1750,155,{255,244,229});
        auto* Fill=Light({35,95,120},1150,170,{232,240,255});
        auto* Bounce=Light({-80,0,140},500,190,{255,247,239});
        auto* FrontLeftMat=Light({65,-95,35},420,220,{248,245,238});
        auto* BackLeftWall=Light({-65,-85,110},380,200,{248,244,236});
        if (BenchScene==TEXT("linen"))
        {
            Fill->SetCastShadows(false);
            Bounce->SetCastShadows(false);
            FrontLeftMat->SetCastShadows(false);
            BackLeftWall->SetCastShadows(false);
        }
    }
    else
    {
        Light({75,-85,150},2000,160,{255,246,232});
        auto* FrontLeftBounce=Light({65,-95,30},380,220,{248,245,238});
        auto* FrontRightBounce=Light({60,95,55},450,220,{245,244,240});
        auto* BackRightBounce=Light({-75,85,115},550,220,{236,243,255});
        auto* BackLeftBounce=Light({-75,-85,115},480,200,{248,244,236});
        FrontLeftBounce->SetCastShadows(false);
        FrontRightBounce->SetCastShadows(false);
        BackRightBounce->SetCastShadows(false);
        BackLeftBounce->SetCastShadows(false);
    }
    auto* Toy = GetWorld()->SpawnActor<AActor>();
    Block = Part<UBoxComponent>(Toy, TEXT("FreeBlock"));
    Toy->SetRootComponent(Block);
    Block->SetMobility(EComponentMobility::Movable);
    Block->SetBoxExtent({2,2,2});
    Block->SetWorldLocation({29,12,2.03},false,nullptr,ETeleportType::TeleportPhysics);
    auto* PaintedCube = Part<UStaticMeshComponent>(Toy,TEXT("PaintedCube"));
    CubeVisual = PaintedCube;
    PaintedCube->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    PaintedCube->AttachToComponent(Block,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
    PaintedCube->SetStaticMesh(Cube);
    PaintedCube->SetRelativeScale3D(FVector(.04));
    ToyPaint = UMaterialInstanceDynamic::Create(Paint,PaintedCube);
    ToyPaint->SetVectorParameterValue(TEXT("Paint"),FLinearColor(.52f,.009f,.005f));
    PaintedCube->SetMaterial(0,ToyPaint);
    Block->SetCollisionProfileName(TEXT("PhysicsActor"));
    Block->SetUseCCD(true);
    Block->SetNotifyRigidBodyCollision(true);
    Block->SetSimulatePhysics(true);
    Block->SetMassOverrideInKg(NAME_None, .045f);
    Block->OnComponentHit.AddDynamic(this, &AChildReachMode::OnBlockHit);

    Skin = Part<UProceduralMeshComponent>(Fixture, TEXT("SeatedChild"));
    Skin->AttachToComponent(RigOrigin,FAttachmentTransformRules::KeepRelativeTransform);
    Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    for (int32 I = 0; I < Sections.Num(); ++I)
    {
        const FReachSection& S = Sections[I];
        Skin->CreateMeshSection_LinearColor(I,S.Rest,S.Indices,S.Normals,S.UVs,{},{},{},S.Colors,{},false,false);
        if (I==2 && !LegacyPose)
        {
            auto* Denim = UMaterialInstanceDynamic::Create(Paint,Fixture);
            Denim->SetVectorParameterValue(TEXT("Paint"),S.Colors[0]);
            Skin->SetMaterial(I,Denim);
        }
        else Skin->SetMaterial(I,I==0 ? SkinSurface : BodyColor);
    }
    for (int32 I = 0; I < 5; ++I)
    {
        const FName Name(*FString::Printf(TEXT("RightFinger%d"), I+1));
        auto* Actor = GetWorld()->SpawnActor<AActor>();
        auto* Finger = Part<USphereComponent>(Actor, Name);
        Actor->SetRootComponent(Finger);
        Finger->SetMobility(EComponentMobility::Movable);
        Finger->SetSphereRadius(.48f);
        Finger->SetCollisionProfileName(TEXT("BlockAllDynamic"));
        Finger->SetNotifyRigidBodyCollision(true);
        Finger->SetWorldLocation(RestTips[I]+AimStart-RestTips[1],false,nullptr,ETeleportType::TeleportPhysics);
        Finger->SetEnableGravity(false);
        Finger->SetUseCCD(true);
        Finger->SetSimulatePhysics(true);
        Finger->SetMassOverrideInKg(NAME_None,.04f);
        Fingers.Add(Finger);
    }
    PoseArm(AimStart);
    if (!GeometryControl)
    {
        Target = NewObject<UTextureRenderTarget2D>(this);
        Target->InitCustomFormat(Width, Height, PF_B8G8R8A8, false);
        Target->UpdateResourceImmediate(true);
        Camera = Part<USceneCaptureComponent2D>(Fixture, TEXT("HeadCamera"));
        auto* Head = Part<USceneComponent>(Fixture,TEXT("HeadMount"));
        Head->AttachToComponent(RigOrigin,FAttachmentTransformRules::KeepRelativeTransform);
        Head->SetWorldLocationAndRotation(CameraMount, FRotator(ClientFd>=0 ? BenchPitch : -73.f,0,0));
        Camera->AttachToComponent(Head,FAttachmentTransformRules::SnapToTargetNotIncludingScale);
        Camera->FOVAngle = HFov;
        Camera->TextureTarget = Target;
        Camera->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
        Camera->bCaptureEveryFrame = false;
        Camera->bCaptureOnMovement = false;
        Camera->bAlwaysPersistRenderingState = true;
        Camera->PostProcessSettings.bOverride_AutoExposureBias = true;
        Camera->PostProcessSettings.AutoExposureBias = 0;
    }
    LogRows = TEXT("step,observed_step,aim_y_cm,tip_x,tip_y,tip_z,block_x,block_y,block_z,index_events,other_finger_events,lowest_corner_cm,tip_tracking_error_cm,visual_index_error_cm,capture_ms\n");
    Contacts = TEXT("step,component,impulse,eligible\n");
    if (ClientFd >= 0) StartClientScene();
    Ready = true;
}

FVector AChildReachMode::ReachableIndex(const FVector& Goal) const
{
    const double Upper = FVector::Dist(Shoulder,Elbow), Lower = FVector::Dist(Elbow,Wrist);
    const FVector Offset = RestTips[1] - Wrist;
    const FVector ToWrist = Goal - Offset - Shoulder;
    return Shoulder + ToWrist.GetClampedToSize(FMath::Abs(Upper-Lower)+.001,Upper+Lower-.001) + Offset;
}

void AChildReachMode::PoseArm(const FVector& Goal)
{
    // Two rigid arm segments and a wrist with a fixed orientation for this push.
    const double Upper = FVector::Dist(Shoulder,Elbow), Lower = FVector::Dist(Elbow,Wrist);
    const FVector Wanted = ReachableIndex(Goal) - (RestTips[1]-Wrist);
    const FVector Axis = (Wanted-Shoulder).GetSafeNormal();
    const double D = FVector::Dist(Wanted,Shoulder);
    const FVector Bend = ((Elbow-Shoulder) - Axis*FVector::DotProduct(Elbow-Shoulder,Axis)).GetSafeNormal();
    const double Along = (Upper*Upper-Lower*Lower+D*D)/(2*D);
    const FVector E = Shoulder + Axis*Along + Bend*FMath::Sqrt(FMath::Max(0.,Upper*Upper-Along*Along));
    const FVector W = Shoulder + Axis*D;
    const FQuat U = FQuat::FindBetweenNormals((Elbow-Shoulder).GetSafeNormal(),(E-Shoulder).GetSafeNormal());
    const FQuat L = FQuat::FindBetweenNormals((Wrist-Elbow).GetSafeNormal(),(W-E).GetSafeNormal());
    const FVector HandOffset = W-Wrist;
    for (int32 S = 0; S < Sections.Num(); ++S)
    {
        FReachSection& P = Sections[S];
        for (int32 I = 0; I < P.Rest.Num(); ++I)
        {
            const FVector V = P.Rest[I], N = P.Normals[I];
            const FVector4f A = P.Weights[I];
            P.Posed[I] = V*A.X + (Shoulder+U.RotateVector(V-Shoulder))*A.Y
                         + (E+L.RotateVector(V-Elbow))*A.Z + (V+HandOffset)*A.W;
            P.PosedNormals[I] = (N*(A.X+A.W) + U.RotateVector(N)*A.Y + L.RotateVector(N)*A.Z).GetSafeNormal();
        }
        Skin->UpdateMeshSection_LinearColor(S,P.Posed,P.PosedNormals,P.UVs,{},{},{},P.Colors,{},false);
    }
    ActualTip = RestTips[1]+HandOffset;
}

void AChildReachMode::DriveFingers(const FVector& Goal)
{
    // Each physical fingertip experiences bounded acceleration. Chaos resolves its
    // contact with the unrestrained cube and the support in the same solver step.
    const FVector IndexGoal = ReachableIndex(Goal);
    for (int32 I=0; I<Fingers.Num(); ++I)
    {
        auto* Finger = Fingers[I].Get();
        const bool IsIndex = I == 1;
        const FVector TipGoal = (IsIndex ? IndexGoal : ActualTip) + RestTips[I] - RestTips[1];
        const FVector Error = TipGoal - Finger->GetComponentLocation();
        const FVector HandVelocity = IsIndex ? FVector::ZeroVector : Fingers[1]->GetPhysicsLinearVelocity();
        const FVector DesiredVelocity = (HandVelocity + Error*20.).GetClampedToMaxSize(34.);
        const FVector Acceleration = ((DesiredVelocity-Finger->GetPhysicsLinearVelocity())*23.).GetClampedToMaxSize(1400.);
        Finger->AddForce(Acceleration,NAME_None,true);
    }
}

void AChildReachMode::OnBlockHit(UPrimitiveComponent*, AActor*, UPrimitiveComponent* Contact,
                                 FVector Impulse, const FHitResult&)
{
    const int32 Which = Fingers.IndexOfByPredicate([Contact](const auto& F){ return F.Get() == Contact; });
    if (Which == INDEX_NONE) return;
    if (ClientFd >= 0)
    {
        if (ClientEpisode && !Warmup && Impulse.Size() > .01)
        {
            if (Which == 1)
            {
                ++IndexHits; TouchThisTick = true; IndexImpulse += Impulse.Size();
                if (FirstIndexTick < 0) FirstIndexTick = Step+1;
            }
            else ++OtherHits;
        }
        return;
    }
    const bool Eligible = Step >= FirstContactStep && Step <= LastContactStep;
    Contacts += FString::Printf(TEXT("%d,%s,%.5f,%d\n"), Step, *Contact->GetName(), Impulse.Size(), Eligible);
    if (Eligible)
    {
        if (Which == 1) ++IndexHits;
        else ++OtherHits;
    }
}

void AChildReachMode::Observe()
{
    const double Start = FPlatformTime::Seconds();
    Camera->CaptureScene();
    auto* Surface = Target->GameThread_GetRenderTargetResource();
    FReadSurfaceDataFlags Flags(RCM_UNorm);
    Flags.SetLinearToGamma(false);
    if (!Surface || !Surface->ReadPixels(Pixels,Flags) || Pixels.Num() != Width*Height)
    { Ready = false; Fail(TEXT("Head camera readback failed")); return; }
    CaptureMs = 1000.*(FPlatformTime::Seconds()-Start);
    TArray<int32> RedX, RedY;
    for (int32 I = 0; I < Pixels.Num(); ++I)
    {
        const FColor P = Pixels[I];
        const int32 ExcessRed = P.R - FMath::Max(P.G, P.B);
        if (ExcessRed > 50 && FMath::Abs(int32(P.G)-int32(P.B)) < ExcessRed*.25)
        {
            RedX.Add(I%Width);
            RedY.Add(I/Width);
        }
    }
    // Fixed intrinsics and the known play surface are shared across conditions.
    const int32 Count = RedX.Num();
    if (Count >= 32 && Count <= Width*Height*.06)
    {
        // A few similarly colored skin pixels otherwise pull the centroid toward the hand.
        RedX.Sort();
        RedY.Sort();
        const double X = RedX[Count/2]+.5, Y = RedY[Count/2]+.5;
        const double Focal = .5*Width/FMath::Tan(FMath::DegreesToRadians(HFov*.5));
        const FVector Ray = Camera->GetForwardVector() + Camera->GetRightVector()*((X-Width*.5)/Focal)
                          - Camera->GetUpVector()*((Y-Height*.5)/Focal);
        if (Ray.Z < -.1)
        {
            const double Measured = (CameraMount + Ray*((3.-CameraMount.Z)/Ray.Z)).Y;
            if (FMath::Abs(Measured) < 30)
            {
                LastSight = Step;
                if (!Locked || (Mode != TEXT("replay") && Step <= 56)) Lateral = Measured;
            }
        }
    }
    if (Step == 10 || Step == 24 || Step == 38 || Step == 55 || Step == 69 || Step == 89)
    {
        TArray<uint8> PPM;
        const FString Header = FString::Printf(TEXT("P6\n%d %d\n255\n"), Width, Height);
        FTCHARToUTF8 H(*Header);
        PPM.Append(reinterpret_cast<const uint8*>(H.Get()), H.Length());
        for (const FColor P : Pixels) { PPM.Add(P.R); PPM.Add(P.G); PPM.Add(P.B); }
        if (!FFileHelper::SaveArrayToFile(PPM,*(Output/FString::Printf(TEXT("rgb_%03d.ppm"),Step))))
        { Ready=false; Fail(TEXT("Unable to write RGB")); }
    }
}

void AChildReachMode::Tick(float Seconds)
{
    Super::Tick(Seconds);
    if (!Ready) return;
    if (ClientFd >= 0) { ClientTick(); return; }
    if (Step == ShiftStep && Mode != TEXT("static"))
    {
        const FVector Old = Block->GetComponentLocation();
        Block->SetWorldLocation(Old+FVector(0,-6.5,0),false,nullptr,ETeleportType::TeleportPhysics);
        Block->SetPhysicsLinearVelocity(FVector::ZeroVector);
        Block->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
        Block->WakeAllRigidBodies();
    }
    if (Step == ShiftStep) Anchor = Block->GetComponentLocation();
    PoseArm(Fingers[1]->GetComponentLocation());
    if (GeometryControl)
    {
        LastSight = Step;
        if (!Locked || (Mode!=TEXT("replay") && Step<=56)) Lateral = Block->GetComponentLocation().Y;
    }
    else Observe();
    if (!Ready) return;
    if (Step == 20)
    {
        if (LastSight < 17) { Ready=false; Fail(TEXT("Controller could not see the initial block")); return; }
        Locked = true; FirstAim = Lateral;
    }
    if (Step >= 20 && Step < 86)
    {
        const double T = FMath::Clamp((Step-20)/56.,0.,1.);
        const double Z = FMath::Lerp(10., 2.65, FMath::Clamp(T*1.8,0.,1.))
                       + (Mode == TEXT("high") ? 5*FMath::Clamp((Step-ShiftStep)/12.,0.,1.) : 0.);
        const double Withdrawal = FMath::Clamp((Step-76)/9.,0.,1.);
        const FVector Goal(FMath::Lerp(21.,31.5,T)-5.*Withdrawal, Lateral+.8, Z+4.*Withdrawal);
        Command += (Goal-Command).GetClampedToMaxSize(.65);
    }
    DriveFingers(Command);
    const FVector B = Block->GetComponentLocation();
    const double HalfHeight = 2.*(FMath::Abs(Block->GetForwardVector().Z) + FMath::Abs(Block->GetRightVector().Z) + FMath::Abs(Block->GetUpVector().Z));
    LogRows += FString::Printf(TEXT("%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%.4f,%.4f,%.4f,%.2f\n"),
        Step, LastSight, Lateral, ActualTip.X,ActualTip.Y,ActualTip.Z,B.X,B.Y,B.Z,IndexHits,OtherHits,B.Z-HalfHeight,FVector::Dist(Command,ActualTip),
        FVector::Dist(Fingers[1]->GetComponentLocation(),ActualTip),CaptureMs);
    if (++Step >= 96) Finish();
}

void AChildReachMode::Finish()
{
    Ready = false;
    const FString ObservationSource = GeometryControl ? TEXT("known target") : TEXT("head RGB");
    bool Saved = FFileHelper::SaveStringToFile(ObservationSource,*(Output/TEXT("observation.txt")));
    Saved &= FFileHelper::SaveStringToFile(LogRows,*(Output/TEXT("steps.csv")));
    Saved &= FFileHelper::SaveStringToFile(Contacts,*(Output/TEXT("contacts.csv")));
    if (!Saved) { Fail(TEXT("Unable to save episode")); return; }
    UE_LOG(LogTemp, Display, TEXT("ChildReach finished %s; initial aim %.2f, final aim %.2f, forward travel %.2f cm, index events %d"),
           *Mode, FirstAim, Lateral, Block->GetComponentLocation().X-Anchor.X,IndexHits);
    FPlatformMisc::RequestExit(false);
}
