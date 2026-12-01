#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ChildReachMode.generated.h"

class UProceduralMeshComponent;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;
class UBoxComponent;
class USphereComponent;
class UPrimitiveComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

struct FReachSection
{
    TArray<FVector> Rest, Normals, Posed, PosedNormals;
    TArray<FVector4f> Weights;
    TArray<FVector2D> UVs;
    TArray<FLinearColor> Colors;
    TArray<int32> Indices;
};

UCLASS()
class AChildReachMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AChildReachMode();
    virtual void StartPlay() override;
    virtual void Tick(float Seconds) override;
protected:
    bool LoadChild(bool LegacyPose, const TCHAR* OverrideFile = nullptr);
    bool SendCameraFrames();
    FVector ReachableIndex(const FVector& Goal) const;
    void PoseArm(const FVector& Goal);
    void DriveFingers(const FVector& Goal);
    void Observe();
    void Finish();
    void StartClientScene();
    bool AddExternalHead();
    void ClientTick();
    bool ResetClient(int32 Seed, bool Push, int32 Finish, int32 Views, int32 Asset, int32 Shift);
    bool SelectClientBody(int32 Asset);
    bool SendObservation();
    bool MeasureVisibility(USceneCaptureComponent2D* View, FString& Result, const TArray<TArray<UPrimitiveComponent*>>* Groups=nullptr, FString* Masks=nullptr, FString* Luma=nullptr);
    bool ReadClientCommand();
    bool SendBytes(const void* Data, int32 Size);
    UFUNCTION()
    void OnBlockHit(UPrimitiveComponent* Self, AActor* Other, UPrimitiveComponent* Contact, FVector Impulse, const FHitResult& Hit);

    UPROPERTY() TObjectPtr<AActor> Fixture;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Skin;
    UPROPERTY() TObjectPtr<UBoxComponent> Block;
    UPROPERTY() TObjectPtr<USceneCaptureComponent2D> Camera;
    UPROPERTY() TObjectPtr<UTextureRenderTarget2D> Target;
    UPROPERTY() TObjectPtr<USceneCaptureComponent2D> FixedCamera;
    UPROPERTY() TObjectPtr<UTextureRenderTarget2D> FixedTarget;
    UPROPERTY() TObjectPtr<USceneCaptureComponent2D> DepthView;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ToyPaint;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> ToyFinishes;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> CubeVisual;
    UPROPERTY() TObjectPtr<UPrimitiveComponent> ClientBody;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ScanBodies;
    UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> ScanSurfaceMaterials;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Stripe;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> GoalEdges;
    UPROPERTY() TArray<TObjectPtr<USphereComponent>> Fingers;
    TArray<FReachSection> Sections;
    FVector Shoulder, Elbow, Wrist, CameraMount, RestTips[5], ActualTip, Anchor;
    const FVector AimStart = FVector(21, 12, 10);
    FVector Command = AimStart;
    double CaptureMs = 0;
    TArray<FColor> Pixels;
    FString Mode, Output, LogRows, Contacts;
    int32 Step = 0, LastSight = -1, IndexHits = 0, OtherHits = 0;
    double Lateral = 12, FirstAim = 0;
    bool Locked = false, Ready = false, GeometryControl = false;
    int32 ClientFd = -1, Warmup = 0, Remaining = 0, Views = 0, Decision = 0, Dwell = 0;
    bool ClientEpisode = false, PushTask = false, Success = false, TouchThisTick = false;
    FVector GoalCenter, StartBlock, BodyHalf = FVector(2.);
    TArray<FVector> CollisionVertices;
    int32 AssetId = 0, FirstIndexTick = -1, QualifyingTick = -1, QualifyingDwell = 0;
    double QualifyingTravel = 0;
    int32 ShiftSide = 0;
    bool DidShift = false;
    double IndexImpulse = 0;
    double ContactTravel = 0, GoalHalfWidth = 4.2;
    FVector PreviousBlock, PushDirection;
    FString BenchScene = TEXT("linen");
    float BenchEV = -1.f, BenchPitch = -82.f, BenchGain = .40f;
    double MinCorner = 0, MaxRigError = 0;
};
