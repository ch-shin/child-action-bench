#include "Misc/Base64.h"
#include "ChildReachMode.h"
#include "Components/BoxComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "PhysicsEngine/BodySetup.h"
#include "HAL/PlatformMisc.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "String/LexFromString.h"
#include "TextureResource.h"
#include "ProceduralMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Serialization/MemoryReader.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include <cerrno>
#include <sys/socket.h>

namespace
{
constexpr int32 ControlTicks = 3, Horizon = 36, Width = 384, Height = 288;
constexpr double GoalHalf = 4.20, ActionLimit = 1.8;

void RestoreBody(UPrimitiveComponent* Body, const FVector& Location)
{
    Body->SetSimulatePhysics(false);
    Body->SetWorldLocationAndRotation(Location, FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
    Body->SetSimulatePhysics(true);
    Body->SetPhysicsLinearVelocity(FVector::ZeroVector);
    Body->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
    Body->WakeAllRigidBodies();
}

FString VectorJSON(const FVector& V)
{
    return FString::Printf(TEXT("[%.6f,%.6f,%.6f]"), V.X, V.Y, V.Z);
}
}

bool AChildReachMode::AddExternalHead()
{
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Reach/view_head.bin"))) ||
        Bytes.Num()<8 || FMemory::Memcmp(Bytes.GetData(),"CVH1",4)!=0) return false;
    FMemoryReader Reader(Bytes);
    Reader.Seek(4);
    int32 Parts;
    Reader<<Parts;
    if (Parts<1 || Parts>8) return false;
    auto* Head=NewObject<UProceduralMeshComponent>(Fixture,TEXT("ExternalViewHead"));
    Fixture->AddInstanceComponent(Head);
    Head->RegisterComponent();
    Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    for (int32 Section=0; Section<Parts; ++Section)
    {
        int32 N,M,IsSkin; float Red,Green,Blue;
        Reader<<N<<M<<IsSkin<<Red<<Green<<Blue;
        if (N<=0 || M<3 || M%3 || int64(N)*32+int64(M)*4>Reader.TotalSize()-Reader.Tell()) return false;
        TArray<FVector> V,Normals; TArray<FVector2D> UV; TArray<FLinearColor> Colors;
        for (int32 I=0; I<N; ++I)
        {
            float X,Y,Z,NX,NY,NZ,U,W; Reader<<X<<Y<<Z<<NX<<NY<<NZ<<U<<W;
            V.Emplace(X,Y,Z); Normals.Emplace(NX,NY,NZ); UV.Emplace(U,W); Colors.Emplace(Red,Green,Blue,1.f);
        }
        TArray<int32> Indices; Indices.SetNum(M);
        for (int32& K : Indices) { Reader<<K; if (K<0 || K>=N) return false; }
        Head->CreateMeshSection_LinearColor(Section,V,Indices,Normals,UV,{},{},{},Colors,{},false,false);
        Head->SetMaterial(Section,Skin->GetMaterial(IsSkin ? 0 : 1));
    }
    Camera->HideComponent(Head);
    return !Reader.IsError() && Reader.Tell()==Reader.TotalSize();
}

void AChildReachMode::StartClientScene()
{
    ClientBody=Block;
    // Lightweight painted wood on a smooth mat. Fix the combine mode so the
    // engine's default support material cannot silently change this fixture.
    auto* Surface = NewObject<UPhysicalMaterial>(Block);
    Surface->Friction = .18f;
    Surface->StaticFriction = .23f;
    Surface->Restitution = 0.f;
    Surface->bOverrideFrictionCombineMode = true;
    Surface->FrictionCombineMode = EFrictionCombineMode::Min;
    Block->SetPhysMaterialOverride(Surface);
    auto* Cube = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube"));
    auto* Paint = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Reach/Paint.Paint"));
    auto Mark = [&](FName Name, USceneComponent* Parent, const FVector& Size, const FLinearColor& Color)
    {
        auto* Mesh = NewObject<UStaticMeshComponent>(Fixture, Name);
        Fixture->AddInstanceComponent(Mesh);
        Mesh->SetupAttachment(Parent);
        Mesh->SetStaticMesh(Cube);
        Mesh->SetRelativeScale3D(Size/100.);
        Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Mesh->SetCastShadow(false);
        auto* Material = UMaterialInstanceDynamic::Create(Paint,Mesh);
        Material->SetVectorParameterValue(TEXT("Paint"), Color);
        Mesh->SetMaterial(0,Material);
        Mesh->RegisterComponent();
        return Mesh;
    };
    Stripe = Mark(TEXT("PaintedBand"),Block,{4.018,4.018,.8},{.90f,.67f,.24f});
    Stripe->SetRelativeLocation({0,0,.38});
    for (int32 I=0; I<4; ++I)
    {
        GoalEdges.Add(Mark(*FString::Printf(TEXT("GoalEdge%d"),I),Fixture->GetRootComponent(),
                           I<2 ? FVector(.36,2*GoalHalf,.025) : FVector(2*GoalHalf,.36,.025),
                           {.025f,.28f,.55f}));
    }
    if (GeometryControl) return;
    FixedTarget = NewObject<UTextureRenderTarget2D>(this);
    FixedTarget->InitCustomFormat(Width,Height,PF_B8G8R8A8,false);
    FixedTarget->UpdateResourceImmediate(true);
    FixedCamera = NewObject<USceneCaptureComponent2D>(Fixture,TEXT("ExternalCamera"));
    Fixture->AddInstanceComponent(FixedCamera);
    FixedCamera->RegisterComponent();
    const FVector Location(49,37,39);
    FixedCamera->SetWorldLocationAndRotation(Location,(FVector(23,7,5)-Location).Rotation());
    FixedCamera->FOVAngle = Camera->FOVAngle;
    FixedCamera->TextureTarget = FixedTarget;
    FixedCamera->CaptureSource = Camera->CaptureSource;
    FixedCamera->bCaptureEveryFrame = false;
    FixedCamera->bCaptureOnMovement = false;
    for (auto* View : {Camera.Get(), FixedCamera.Get()})
    {
        View->bAlwaysPersistRenderingState = false;
        View->ShowFlags.SetTemporalAA(false);
        View->PostProcessSettings.bOverride_AutoExposureBias = true;
        View->PostProcessSettings.AutoExposureBias = BenchEV;
        View->PostProcessSettings.bOverride_ColorGain = true;
        View->PostProcessSettings.ColorGain = FVector4(BenchGain,BenchGain,BenchGain,1.);
    }
    if (!AddExternalHead())
    {
        UE_LOG(LogTemp,Error,TEXT("Missing or invalid external-view head"));
        FPlatformMisc::RequestExitWithStatus(false,2);
    }
    if (FParse::Param(FCommandLine::Get(),TEXT("BenchVisibility")))
    {
        DepthView=NewObject<USceneCaptureComponent2D>(Fixture,TEXT("EvaluatorDepth"));
        Fixture->AddInstanceComponent(DepthView);
        DepthView->RegisterComponent();
        auto* Depth=NewObject<UTextureRenderTarget2D>(DepthView);
        Depth->InitCustomFormat(224,168,PF_FloatRGBA,true);
        Depth->UpdateResourceImmediate(true);
        DepthView->TextureTarget=Depth;
        DepthView->FOVAngle=Camera->FOVAngle;
        DepthView->CaptureSource=ESceneCaptureSource::SCS_SceneDepth;
        DepthView->bCaptureEveryFrame=false;
        DepthView->bCaptureOnMovement=false;
        DepthView->ShowFlags.SetTemporalAA(false);
    }
#if WITH_EDITOR
    // An editor game may otherwise return the checkerboard fallback on a cold shader cache.
    FAssetCompilingManager::Get().FinishAllCompilation();
#endif
}

bool AChildReachMode::SelectClientBody(int32 Asset)
{
    if (ClientBody && AssetId==Asset) return true;
    if (ClientBody)
    {
        ClientBody->SetSimulatePhysics(false);
        ClientBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        ClientBody->SetVisibility(false);
    }
    CubeVisual->SetVisibility(Asset==0);
    AssetId=Asset;
    CollisionVertices.Reset();
    if (Asset==0)
    {
        ClientBody=Block;
        BodyHalf=FVector(2.);
    }
    else
    {
        const TCHAR* Names[] = {TEXT("BabyCar"),TEXT("BunnyRacer"),TEXT("CrayonBox")};
        const FString Name=Names[Asset-1];
        ScanBodies.SetNum(3);
        ScanSurfaceMaterials.SetNum(3);
        if (!ScanBodies[Asset-1])
        {
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Reach/%s.%s"),*Name,*Name));
            auto* Surface=LoadObject<UMaterialInterface>(nullptr,*FString::Printf(TEXT("/Game/Reach/%sSurface.%sSurface"),*Name,*Name));
            if (!Mesh || !Surface || !Mesh->GetBodySetup() || Mesh->GetBodySetup()->AggGeom.ConvexElems.IsEmpty()) return false;
            auto* Actor=GetWorld()->SpawnActor<AActor>();
            auto* Prop=NewObject<UStaticMeshComponent>(Actor,*Name);
            Actor->AddInstanceComponent(Prop);
            Actor->SetRootComponent(Prop);
            Prop->SetStaticMesh(Mesh);
            Prop->SetMobility(EComponentMobility::Movable);
            Prop->SetMaterial(0,Surface);
            Prop->SetCollisionProfileName(TEXT("PhysicsActor"));
            Prop->SetPhysMaterialOverride(Block->BodyInstance.GetSimplePhysicalMaterial());
            Prop->SetNotifyRigidBodyCollision(true);
            Prop->SetUseCCD(true);
            Prop->RegisterComponent();
            Prop->OnComponentHit.AddDynamic(this,&AChildReachMode::OnBlockHit);
            ScanBodies[Asset-1]=Prop;
            ScanSurfaceMaterials[Asset-1]=Surface;
#if WITH_EDITOR
            if (!GeometryControl) FAssetCompilingManager::Get().FinishAllCompilation();
#endif
        }
        ClientBody=ScanBodies[Asset-1];
        for (const FKConvexElem& Hull : ScanBodies[Asset-1]->GetStaticMesh()->GetBodySetup()->AggGeom.ConvexElems)
            for (const FVector& V : Hull.VertexData) CollisionVertices.Add(Hull.GetTransform().TransformPosition(V));
        if (CollisionVertices.IsEmpty()) return false;
        BodyHalf=FBox(CollisionVertices).GetExtent();
    }
    ClientBody->SetVisibility(true);
    ClientBody->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    return true;
}

bool AChildReachMode::ResetClient(int32 Seed, bool Push, int32 Finish, int32 NewViews, int32 Asset, int32 Shift)
{
    if (!SelectClientBody(Asset)) return false;
    FRandomStream Mix(Seed);
    const uint32 Bits = Mix.GetUnsignedInt();
    FRandomStream Rand(static_cast<int32>((Bits ^ (Bits >> 16)) * 0x85ebca6bU));
    PushTask = Push;
    ShiftSide=Shift; DidShift=false;
    Views = NewViews;
    if (Camera && BenchScene==TEXT("linen"))
    {
        FRandomStream Jitter(static_cast<int32>(Bits ^ 0x907b4acdU));
        const float Pitch=BenchPitch+Jitter.FRandRange(-1.5f,1.5f);
        const float Yaw=Jitter.FRandRange(-2.f,2.f);
        const float HeightOffset=Jitter.FRandRange(-.4f,.4f);
        Camera->SetWorldLocationAndRotation(CameraMount+FVector(0,0,HeightOffset),FRotator(Pitch,Yaw,0));
    }
    const double X = Push ? Rand.FRandRange(23.f,26.f) : Rand.FRandRange(17.5f,30.5f);
    const double Y = Push ? Rand.FRandRange(5.f,10.f) : Rand.FRandRange(.5f,14.f);
    StartBlock = {X,Y,AssetId ? .03-FBox(CollisionVertices).Min.Z : 2.03};
    const int32 Direction = Seed % 4;
    const FVector Axis[] = {{1,0,0},{0,1,0},{-1,0,0},{0,-1,0}};
    GoalCenter = StartBlock + Axis[Direction]*Rand.FRandRange(6.4f,7.4f);
    GoalCenter.Z = .032;
    GoalHalfWidth=2.2+FMath::Max(BodyHalf.X,BodyHalf.Y);
    PushDirection=Axis[Direction];
    ContactTravel=0;
    PreviousBlock=StartBlock;
    const FLinearColor Palette[] = {{.47f,.023f,.012f},{.045f,.32f,.035f},{.23f,.037f,.34f}};
    const int32 ColorIndex=Rand.RandRange(0,2);
    ToyPaint->SetVectorParameterValue(TEXT("Paint"),Palette[ColorIndex]);
    if (Finish==2)
    {
        if (ToyFinishes.IsEmpty())
        {
            for (int32 I=0; I<3; ++I)
            {
                const FString Path=FString::Printf(TEXT("/Game/Reach/ToyPrint%d.ToyPrint%d"),I,I);
                auto* Mat=LoadObject<UMaterialInterface>(nullptr,*Path);
                if (!Mat) return false;
                ToyFinishes.Add(Mat);
            }
#if WITH_EDITOR
            if (!GeometryControl) FAssetCompilingManager::Get().FinishAllCompilation();
#endif
        }
        CubeVisual->SetMaterial(0,ToyFinishes[ColorIndex]);
    }
    else CubeVisual->SetMaterial(0,ToyPaint);
    if (AssetId)
    {
        UMaterialInterface* Surface=Finish==3 ? static_cast<UMaterialInterface*>(ToyPaint.Get()) : ScanSurfaceMaterials[AssetId-1].Get();
        ScanBodies[AssetId-1]->SetMaterial(0,Surface);
    }
    Stripe->SetVisibility(!AssetId && Finish==1);
    const FVector EdgeOffset[] = {{-GoalHalfWidth,0,0},{GoalHalfWidth,0,0},{0,-GoalHalfWidth,0},{0,GoalHalfWidth,0}};
    for (int32 I=0; I<4; ++I)
    {
        GoalEdges[I]->SetWorldLocation(GoalCenter+EdgeOffset[I]);
        GoalEdges[I]->SetWorldScale3D((I<2 ? FVector(.36,2*GoalHalfWidth,.025) : FVector(2*GoalHalfWidth,.36,.025))/100.);
        GoalEdges[I]->SetVisibility(Push);
    }
    Command = FVector(Rand.FRandRange(18.f,22.f),Rand.FRandRange(7.f,13.f),Rand.FRandRange(9.f,12.f));
    RestoreBody(ClientBody,StartBlock);
    ClientBody->SetMassOverrideInKg(NAME_None,.045f);
    for (int32 I=0; I<5; ++I) RestoreBody(Fingers[I],Command+RestTips[I]-RestTips[1]);
    ActualTip = ReachableIndex(Command);
    Step = Decision = Remaining = IndexHits = OtherHits = Dwell = 0;
    MinCorner = MaxRigError = 0;
    IndexImpulse=0; FirstIndexTick=-1;
    QualifyingTick=-1; QualifyingDwell=0; QualifyingTravel=0;
    Success = TouchThisTick = false;
    Warmup = 8;
    ClientEpisode = true;
    DriveFingers(Command);
    return true;
}

bool AChildReachMode::SendBytes(const void* Data, int32 Size)
{
    const uint8* Bytes = static_cast<const uint8*>(Data);
    while (Size > 0)
    {
        const ssize_t Sent = send(ClientFd, Bytes, Size, MSG_NOSIGNAL);
        if (Sent < 0 && errno == EINTR) continue;
        if (Sent <= 0) return false;
        Bytes += Sent;
        Size -= Sent;
    }
    return true;
}

bool AChildReachMode::MeasureVisibility(USceneCaptureComponent2D* View, FString& Result, const TArray<TArray<UPrimitiveComponent*>>* Groups, FString* Masks, FString* Luma)
{
    DepthView->SetWorldTransform(View->GetComponentTransform());
    DepthView->ClearShowOnlyComponents();
    DepthView->HiddenComponents=View->HiddenComponents;
    DepthView->PrimitiveRenderMode=ESceneCapturePrimitiveRenderMode::PRM_RenderScenePrimitives;
    auto Read=[&](TArray<FFloat16Color>& Data)
    {
        DepthView->CaptureScene();
        auto* Resource=DepthView->TextureTarget->GameThread_GetRenderTargetResource();
        FReadSurfaceDataFlags Flags(RCM_MinMax);
        return Resource && Resource->ReadFloat16Pixels(Data,Flags) && Data.Num()==224*168;
    };
    TArray<FFloat16Color> Scene,Silhouette;
    if (!Read(Scene)) return false;
    DepthView->PrimitiveRenderMode=ESceneCapturePrimitiveRenderMode::PRM_UseShowOnlyList;
    constexpr int32 DepthWidth = 224, DepthHeight = 168;
    FIntRect TargetRect(DepthWidth, DepthHeight, 0, 0);
    TArray<FColor> RGB;
    TArray<float> TargetLuma, SupportLuma;
    if (Luma)
    {
        View->CaptureScene();
        auto* Resource = View->TextureTarget->GameThread_GetRenderTargetResource();
        FReadSurfaceDataFlags Flags(RCM_UNorm);
        Flags.SetLinearToGamma(false);
        if (!Resource || !Resource->ReadPixels(RGB, Flags) || RGB.Num() != Width * Height)
            return false;
    }
    if (Masks) *Masks=TEXT("[");
    const int32 Kinds = Groups ? Groups->Num() : (PushTask ? 2 : 1);
    Result=TEXT("[");
    for (int32 Kind=0; Kind<Kinds; ++Kind)
    {
        const bool SampleSupport = Luma && Kind == Kinds - 1;
        if (SampleSupport)
            TargetRect.InflateRect(10);
        DepthView->ClearShowOnlyComponents();
        if (Groups){for(auto* Component:(*Groups)[Kind]) DepthView->ShowOnlyComponent(Component);}
        else if (Kind==0)
        {
            DepthView->ShowOnlyComponent(AssetId ? ScanBodies[AssetId-1].Get() : CubeVisual.Get());
            if (!AssetId && Stripe->IsVisible()) DepthView->ShowOnlyComponent(Stripe);
        }
        else for (const auto& Edge : GoalEdges) DepthView->ShowOnlyComponent(Edge);
        if (!Read(Silhouette)) return false;
        int32 Projected=0,Visible=0;
        TArray<uint8> Packed;
        constexpr int32 MaskBytes=224*168/8;
        if (Masks) Packed.SetNumZeroed(2*MaskBytes);
        for (int32 I=0; I<Scene.Num(); ++I)
        {
            const float Z=Silhouette[I].R.GetFloat();
            if (Z<=.1f || Z>=180.f || !FMath::IsFinite(Z)) continue;
            ++Projected;
            const bool Seen=FMath::Abs(Z-Scene[I].R.GetFloat())<=.12f;
            if (Seen) ++Visible;
            if (Masks)
            {
                const uint8 Bit=1u<<(I%8);
                Packed[I/8] |= Bit;
                if (Seen) Packed[MaskBytes+I/8] |= Bit;
            }
            if (!Seen || !Luma)
                continue;
            const int32 X = I % DepthWidth, Y = I / DepthWidth;
            const auto& Color = RGB[((2 * Y + 1) * Height / (2 * DepthHeight)) * Width
                                   + (2 * X + 1) * Width / (2 * DepthWidth)];
            const float Value = (.2126f * Color.R + .7152f * Color.G + .0722f * Color.B) / 255.f;
            if (Kind == 0)
            {
                TargetRect.Min.X = FMath::Min(X, TargetRect.Min.X);
                TargetRect.Min.Y = FMath::Min(Y, TargetRect.Min.Y);
                TargetRect.Max.X = FMath::Max(X + 1, TargetRect.Max.X);
                TargetRect.Max.Y = FMath::Max(Y + 1, TargetRect.Max.Y);
                TargetLuma.Add(Value);
            }
            else if (SampleSupport && TargetRect.Contains(FIntPoint(X, Y)))
                SupportLuma.Add(Value);
        }
        // The last group in a contrast audit is the support surface, not a prop.
        if (SampleSupport)
            continue;
        if (Kind) Result+=TEXT(",");
        Result+=FString::Printf(TEXT("[%d,%d]"),Projected,Visible);
        if (Masks)
            *Masks+=FString::Printf(TEXT("%s\"%s\""), Kind ? TEXT(",") : TEXT(""), *FBase64::Encode(Packed));
    }
    Result+=TEXT("]");
    if (Masks) *Masks+=TEXT("]");
    if (Luma)
    {
        TargetLuma.Sort();
        SupportLuma.Sort();
        if (TargetLuma.IsEmpty() || SupportLuma.IsEmpty())
            *Luma = TEXT("null");
        else
        {
            const float TargetMedian = TargetLuma[TargetLuma.Num() / 2];
            const float SupportMedian = SupportLuma[SupportLuma.Num() / 2];
            *Luma = FString::Printf(TEXT("[%.5f,%.5f,%.5f,%d,%d]"), TargetMedian,
                SupportMedian, FMath::Abs(TargetMedian - SupportMedian), TargetLuma.Num(), SupportLuma.Num());
        }
    }
    return true;
}

bool AChildReachMode::SendObservation()
{
    const FVector Tip = Fingers[1]->GetComponentLocation();
    const FVector B = ClientBody->GetComponentLocation();
    FString Header = FString::Printf(TEXT("{\"step\":%d,\"tick\":%d,\"success\":%d,\"timeout\":%d,\"views\":%d,\"tip\":%s,\"command\":%s,\"velocity\":%s,\"block\":%s,\"goal\":%s,\"index_hits\":%d,\"other_hits\":%d,\"dwell\":%d,\"min_corner_cm\":%.5f,\"rig_error_cm\":%.5f,\"asset\":%d,\"half_cm\":%s,\"first_index_tick\":%d,\"index_impulse\":%.5f,\"contact_travel_cm\":%.5f,\"head_pitch\":%.2f,\"exposure_ev\":%.2f,\"color_gain\":%.3f,\"scene\":\"%s\""),
        Decision,Step,Success,(!Success && Decision>=Horizon),Views,*VectorJSON(Tip),*VectorJSON(Command),
        *VectorJSON(Fingers[1]->GetPhysicsLinearVelocity()),*VectorJSON(B),*VectorJSON(GoalCenter),IndexHits,OtherHits,Dwell,MinCorner,MaxRigError,
        AssetId,*VectorJSON(BodyHalf),FirstIndexTick,IndexImpulse,ContactTravel,BenchPitch,BenchEV,BenchGain,*BenchScene);
    Header+=FString::Printf(TEXT(",\"qualifying_tick\":%d,\"qualifying_dwell\":%d,\"qualifying_travel_cm\":%.5f"),
        QualifyingTick,QualifyingDwell,QualifyingTravel);
    if (DepthView)
    {
        for (int32 Mask : {1,2}) if (Views & Mask)
        {
            FString Counts;
            if (!MeasureVisibility(Mask==1 ? Camera.Get() : FixedCamera.Get(),Counts)) return false;
            Header+=FString::Printf(TEXT(",\"visibility_%s\":%s"),Mask==1 ? TEXT("head") : TEXT("fixed"),*Counts);
        }
    }
    if (!Decision && Camera)
    {
        Header+=FString::Printf(TEXT(",\"head_xyz_cm\":%s,\"head_forward\":%s,\"fixed_xyz_cm\":%s,\"fixed_forward\":%s,\"hfov_deg\":%.2f"),
            *VectorJSON(Camera->GetComponentLocation()),*VectorJSON(Camera->GetForwardVector()),
            *VectorJSON(FixedCamera->GetComponentLocation()),*VectorJSON(FixedCamera->GetForwardVector()),Camera->FOVAngle);
    }
    Header+=FString::Printf(TEXT(",\"imposed_y_cm\":%.2f}\n"),DidShift ? 5.*ShiftSide : 0.);
    FTCHARToUTF8 Bytes(*Header);
    return SendBytes(Bytes.Get(),Bytes.Length()) && SendCameraFrames();
}

bool AChildReachMode::SendCameraFrames()
{
    for (int32 Mask : {1,2})
    {
        if (!(Views & Mask)) continue;
        auto* View = Mask==1 ? Camera.Get() : FixedCamera.Get();
        View->CaptureScene();
        auto* Surface = View->TextureTarget->GameThread_GetRenderTargetResource();
        FReadSurfaceDataFlags Flags(RCM_UNorm);
        Flags.SetLinearToGamma(false);
        if (!Surface || !Surface->ReadPixels(Pixels,Flags) || Pixels.Num()!=Width*Height) return false;
        // The wire format is BGRA8 on Linux x86-64.
        if (!SendBytes(Pixels.GetData(),Pixels.Num()*sizeof(FColor))) return false;
    }
    return true;
}

bool AChildReachMode::ReadClientCommand()
{
    FString Line;
    for (;;)
    {
        char C;
        const ssize_t N = recv(ClientFd,&C,1,0);
        if (N<0 && errno==EINTR) continue;
        if (N!=1 || Line.Len()>160) return false;
        if (C=='\n') break;
        Line.AppendChar(static_cast<TCHAR>(C));
    }
    TArray<FString> Tokens;
    Line.ParseIntoArrayWS(Tokens);
    if (Tokens.Num()>=5 && Tokens.Num()<=7 && Tokens[0]==TEXT("reset"))
    {
        int32 Seed, Task, Finish, ViewMask;
        if (!LexTryParseString(Seed,*Tokens[1]) || !LexTryParseString(Task,*Tokens[2])
            || !LexTryParseString(Finish,*Tokens[3]) || !LexTryParseString(ViewMask,*Tokens[4])
            || Seed<0 || Task<0 || Task>1 || Finish<0 || Finish>3 || ViewMask<0 || ViewMask>3
            || (GeometryControl && ViewMask)) return false;
        int32 Asset=0;
        if (Tokens.Num()>=6 && (!LexTryParseString(Asset,*Tokens[5]) || Asset<0 || Asset>3)) return false;
        if ((Asset && Finish!=0 && Finish!=3) || (!Asset && Finish==3)) return false;
        int32 Shift=0;
        if (Tokens.Num()==7 && (!LexTryParseString(Shift,*Tokens[6]) || Shift < -1 || Shift > 1 || Task || Asset)) return false;
        return ResetClient(Seed,Task==1,Finish,ViewMask,Asset,Shift);
    }
    if (Tokens.Num()!=4 || Tokens[0]!=TEXT("step") || !ClientEpisode || Success || Decision>=Horizon)
        return false;
    FVector Delta;
    if (!LexTryParseString(Delta.X,*Tokens[1]) || !LexTryParseString(Delta.Y,*Tokens[2])
        || !LexTryParseString(Delta.Z,*Tokens[3]) || Delta.ContainsNaN()) return false;
    Command = ReachableIndex(Command + Delta.GetClampedToMaxSize(ActionLimit));
    Remaining = ControlTicks;
    ++Decision;
    DriveFingers(Command);
    return true;
}

void AChildReachMode::ClientTick()
{
    if (ClientEpisode)
    {
        const FVector Tip = Fingers[1]->GetComponentLocation();
        ActualTip = ReachableIndex(Tip);
        if (Warmup) --Warmup;
        else
        {
            ++Step;
            --Remaining;
            const FVector B = ClientBody->GetComponentLocation();
            if (TouchThisTick) ContactTravel+=FVector::DotProduct(B-PreviousBlock,PushDirection);
            PreviousBlock=B;
            const FQuat Rotation = ClientBody->GetComponentQuat();
            const FVector Half = 2.*(Rotation.GetAxisX().GetAbs()+Rotation.GetAxisY().GetAbs()+Rotation.GetAxisZ().GetAbs());
            FBox Shape(B-Half,B+Half);
            if (AssetId)
            {
                Shape.Init();
                for (const FVector& V : CollisionVertices) Shape+=Rotation.RotateVector(V)+B;
            }
            MinCorner = FMath::Min(MinCorner,Shape.Min.Z);
            MaxRigError = FMath::Max(MaxRigError,FVector::Dist(ActualTip,Tip));
            if (!PushTask) Success |= TouchThisTick && (!ShiftSide || DidShift);
            else
            {
                bool Released = true;
                for (const auto& Finger : Fingers)
                {
                    if (AssetId)
                    {
                        FVector Closest;
                        if (ClientBody->GetClosestPointOnCollision(Finger->GetComponentLocation(),Closest)<.56) Released=false;
                    }
                    else
                    {
                        const FVector Local = Rotation.UnrotateVector(Finger->GetComponentLocation()-B).GetAbs();
                        if ((Local-FVector(2.)).ComponentMax(FVector::ZeroVector).Size() < .56) Released = false;
                    }
                }
                const bool Inside = Shape.Min.X>=GoalCenter.X-GoalHalfWidth && Shape.Max.X<=GoalCenter.X+GoalHalfWidth &&
                                    Shape.Min.Y>=GoalCenter.Y-GoalHalfWidth && Shape.Max.Y<=GoalCenter.Y+GoalHalfWidth;
                const bool Settled = ClientBody->GetPhysicsLinearVelocity().Size()<1.0 &&
                                     ClientBody->GetPhysicsAngularVelocityInDegrees().Size()<18.;
                Dwell = ContactTravel>=1. && Released && Inside && Settled ? Dwell+1 : 0;
                Success |= Dwell>=5;
            }
        }
        // A success may occur between two policy observations. Preserve its physics-tick evidence.
        if (Success && QualifyingTick < 0)
        {
            QualifyingTick=Step;
            QualifyingDwell=Dwell;
            QualifyingTravel=ContactTravel;
        }
        TouchThisTick = false;
        if (Warmup || Remaining>0) { DriveFingers(Command); return; }
        if (ShiftSide && Decision==2 && !DidShift)
        {
            const FVector NewLocation=ClientBody->GetComponentLocation()+FVector(0,5.*ShiftSide,0);
            ClientBody->SetWorldLocation(NewLocation,false,nullptr,ETeleportType::TeleportPhysics);
            ClientBody->SetPhysicsLinearVelocity(FVector::ZeroVector);
            ClientBody->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
            ClientBody->WakeAllRigidBodies();
            PreviousBlock=NewLocation;
            IndexHits=OtherHits=0; FirstIndexTick=-1; IndexImpulse=ContactTravel=0;
            DidShift=true;
        }
        if (Views) PoseArm(Tip);
        if (!SendObservation()) { Ready=false; FPlatformMisc::RequestExit(false); return; }
    }
    if (!ReadClientCommand()) { Ready=false; FPlatformMisc::RequestExit(false); }
}
