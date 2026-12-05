#pragma once
#include "ChildReachMode.h"
#include "Dom/JsonObject.h"
#include "ChildPlayMode.generated.h"

class UPhysicsConstraintComponent;
class UPoseableMeshComponent;
class UControlRig;
class URectLightComponent;

UCLASS()
class AChildPlayMode : public AChildReachMode
{
    GENERATED_BODY()
  public:
    virtual void StartPlay() override;
    virtual void Tick(float Dt) override;

  private:
    bool ReadAction();
    bool ResetPlay(const TSharedPtr<FJsonObject> &Spec);
    bool SendPlay();
    void Control();
    void Measure();
    bool ReadStep(const TSharedPtr<FJsonObject> &Command);
    void MoveHand(FVector &Position, const FVector &Delta, const FQuat &Rotation, bool Left) const;
    void SetBimanual(bool Enabled);
    bool IsBimanualSkill() const;
    void ControlBimanual();
    void MeasureBimanual();
    FString BimanualTelemetry() const;
    UPrimitiveComponent *BimanualBody(int32 Side) const;
    FVector BimanualPad(int32 Side, int32 Digit) const;
    FVector BimanualPalm(int32 Side) const;
    FVector LeftHand, HandZone[2], GripOffset[2];
    FQuat LeftWristRotation = FQuat::Identity;
    double LeftAperture = 5., LiftClearance = 0., BaseDrift = 0., BinTilt = 0.;
    double GripAperture[2] = {};
    bool Bimanual = false, DualGrip[2] = {}, HandContact[2] = {};
    void UpdateView();
    bool LoadPlaySkin();
    bool LoadPoseHead();
    bool LoadStride();
    FString LoadedSkinFile, LoadedHeadFile;
    UPROPERTY() TObjectPtr<UMaterialInterface> HeadBodyColorMaterial;
    void PoseLimbs();
    void AdvanceWalkSupport();
    void SolveDigits(const FQuat& PalmFrame, const FVector& W, const FVector* Pads,
                     double CurlWeight, FTransform* Transforms) const;
    bool ResetCrawlRig();
    void AdvanceCrawlSupport();
    void PoseCrawlRig();
    void PoseCrawlLeg(int32 Side);
    FVector CrawlPad(int32 Digit) const;
    FString CrawlTelemetry() const;
    UPROPERTY() TObjectPtr<UPoseableMeshComponent> CrawlBody;
    UPROPERTY() TObjectPtr<UControlRig> CrawlRig;
    TArray<int32> CrawlBoneIndices;
    TArray<int32> DistalIndexVertices;
    TArray<int32> CrawlFootVertices[2];
    FString CrawlMotionAudit() const;
    double IndexSkinToObject() const;
    struct FCrawlContact
    {
        FVector Anchor = FVector::ZeroVector, Target = FVector::ZeroVector, Landing = FVector::ZeroVector;
        double SwingProgress = 0.;
        bool Planted = false, Initialized = false, WasSwing = false;
    };
    // Left wrist, right wrist, left knee, right knee.
    FCrawlContact CrawlContacts[4];
    FVector CrawlFeet[2];
    FQuat SupportFrame;
    FTransform HeadMotion = FTransform::Identity;
    FVector RestingHand, SeatedLean = FVector::ZeroVector;
    FVector SeatedSupportArm[3];
    bool HasSeatedSupport = false;
    double ReachBlend = 0, WeightShift = 0, CrawlPhase = 0;
    bool UseCrawlRig = false, HandRequested = false;
    struct FSkinInfluence
    {
        uint8 Joint[4];
        float Weight[4];
    };
    struct FStrideSection
    {
        TArray<FVector3f> Position, Normal;
    };
    TArray<TArray<FSkinInfluence>> ArmWeights;
    FVector Knuckles[5][3];
    TArray<TArray<FStrideSection>> StrideFrames;
    double StrideBlend = 0;
    static constexpr double WalkCycle = 17.2;
    struct FWalkContact
    {
        FVector Anchor = FVector::ZeroVector;
        FVector ReleaseOffset = FVector::ZeroVector;
        FVector Correction = FVector::ZeroVector;
        bool Planted = false;
    };
    FWalkContact WalkContacts[2];
    void ClearScene();
    FVector LocalFinger(int32 Digit) const;
    UProceduralMeshComponent *Prop(const FString &Key, FVector Position, bool Dynamic, bool Collision,
                                   bool Neutral);
    bool Decorate(const TArray<TSharedPtr<FJsonValue>> &Pieces, bool Physical = true);
    void ApplyLightPreset(const FString &Preset);
    struct FStageLight
    {
        TWeakObjectPtr<URectLightComponent> Light;
        FTransform Transform;
        FLinearColor Color;
        float Intensity, Width, Height;
    };
    TArray<FStageLight> StageLights;
    FString PrimaryLight, AlternateLight, ActiveLight;
    bool AuditMasks = false;
    void SelectStyle(bool Alternate, bool Neutral);
    UPROPERTY() TObjectPtr<UMaterialInterface> NeutralMaterial;
    int32 PrimaryStageEnd = 0, AlternateStageEnd = 0;
    FString PrimaryRoom, OtherRoom;
    UPhysicsConstraintComponent *Joint(UPrimitiveComponent *Base, UPrimitiveComponent *Moving, FVector At,
                                       bool Hinge, bool Slider = false, bool FreeRotation = false,
                                       bool HingeX = false);
    UFUNCTION()
    void PlayHit(UPrimitiveComponent *Body, AActor *Other, UPrimitiveComponent *Part, FVector Impulse,
                 const FHitResult &Hit);
    UPROPERTY() TArray<TObjectPtr<AActor>> Scene;
    UPROPERTY() TArray<TObjectPtr<UPrimitiveComponent>> AuditSupports;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Object;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Lid;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Receptacle;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> AvatarHead;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Foil;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> FoilLid;
    UPROPERTY() TObjectPtr<UPrimitiveComponent> GraspBody;
    UPROPERTY() TObjectPtr<UPhysicsConstraintComponent> Grip;
    UPROPERTY() TObjectPtr<UPrimitiveComponent> Palm;
    UPROPERTY() TObjectPtr<UPrimitiveComponent> LeftPalmAnchor;
    UPROPERTY() TObjectPtr<UPhysicsConstraintComponent> PressGrip;
    UPROPERTY() TObjectPtr<UMaterialInterface> ColorsMaterial;
    UPROPERTY() TObjectPtr<UMaterialInterface> PaintMaterial;
    FTransform Base, HeldRelative;
    bool Holding = false, ShadersReady = false, BodyReview = false;
    double GoalHalf = 4.8;
    FQuat WristRotation;
    FVector Hand, Start, Goal, Pivot, SurfaceMin, SurfaceMax, Interior, LastBody, InitialBody, GripPoint;
    TArray<FVector> ShapeVertices;
    double InteriorTop = 0, Aperture = 5, BaseSpeed = 0, TurnSpeed = 0, Progress = 0, LastDistance = 0;
    double Pitch = 0, Jitter = 0, MountPitch = 0, Heading = 0, Ground = 0, Stride = 0;
    FVector BodyOffset;
    FRotator WorkspaceGaze;
    FString Skill, Situation, Route, Pose, Asset;
    int32 Limit = 0, NearTicks = 0, Hold = 0, Hits = 0, FirstContact = -1;
    bool CarriedOverGoal = false, SupportedByFixture = false;
    bool WrongTarget = false, HeldEver = false, Lifted = false, Arrived = false, Touched = false,
         WasIndex = false;
};
