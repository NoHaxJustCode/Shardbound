#include "ShardboundWild.h"

#include "ShardboundTown.h"
#include "ShardboundOpeningArrival.h"

#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "Misc/PackageName.h"
#include "ProceduralMeshComponent.h"

const FVector2D AShardboundWild::Centre(300.0, 0.0);

namespace
{
	const TCHAR* const Root = TEXT("/Game/Shardbound/Environment/Wild");

	template <typename T>
	T* Load(const TCHAR* Folder, const FString& Name)
	{
		return LoadObject<T>(nullptr, *FString::Printf(TEXT("%s/%s/%s.%s"), Root, Folder, *Name, *Name),
			nullptr, LOAD_NoWarn | LOAD_Quiet);
	}

	/** Blocks the hero only: the camera, the sight lines and the sun's shade trace pass through. */
	void BlockPawnsOnly(UPrimitiveComponent* Part)
	{
		Part->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Part->SetCollisionObjectType(ECC_WorldStatic);
		Part->SetCollisionResponseToAllChannels(ECR_Ignore);
		Part->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	}

	double FromSegment(const FVector2D& Point, const FVector2D& A, const FVector2D& B)
	{
		return FVector2D::Distance(Point, FMath::ClosestPointOnSegment2D(Point, A, B));
	}

	/** Above 0 inside the town square, rising from its ragged edge. */
	double InSquare(double X, double Y)
	{
		const double Edge = FMath::Min(2300.0 - FMath::Abs(X - 200.0), 1900.0 - FMath::Abs(Y));
		return Edge + 260.0 * AShardboundWild::Noise(X, Y, 500.0, 3.0);
	}

	/** The town's houses stand along these lines; nothing grows through them. */
	bool InBuildings(double X, double Y)
	{
		const bool bSides = FMath::Abs(FMath::Abs(Y) - 2210.0) < 620.0 && X > -2100.0 && X < 2600.0;
		const bool bEnds = (FMath::Abs(X - 2850.0) < 650.0 || FMath::Abs(X + 2300.0) < 520.0) && FMath::Abs(Y) < 2200.0;
		return AShardboundWild::InHouse(X, Y, 130.0) || bSides || bEnds;
	}

	FLinearColor Screen(const TCHAR* Hex)
	{
		return FColor::FromHex(Hex).ReinterpretAsLinear();
	}
}

double AShardboundWild::Noise(double X, double Y, double Size, double Seed)
{
	return FMath::PerlinNoise2D(FVector2D(X / Size + Seed, Y / Size - Seed));
}

/** Distance to the worn ways: from the back of the square to the gate, to the house door, and out to the meadow. */
double AShardboundWild::FromPath(double X, double Y)
{
	const FVector2D P(X, Y);
	const FVector2D Door(AShardboundTown::HouseAt.X - 520.0, AShardboundTown::HouseAt.Y);
	return FMath::Min3(FromSegment(P, FVector2D(-7000.0, 40.0), FVector2D(2100.0, 500.0)),
		FromSegment(P, FVector2D(150.0, 150.0), Door),
		FMath::Min(FromSegment(P, FVector2D(600.0, 300.0), FVector2D(620.0, 3400.0)),
			FromSegment(P, FVector2D(620.0, 3400.0), FVector2D(620.0, 5600.0))));
}

bool AShardboundWild::InHouse(double X, double Y, double Margin)
{
	return FMath::Abs(X - AShardboundTown::HouseAt.X) < 510.0 + Margin && FMath::Abs(Y - AShardboundTown::HouseAt.Y) < 410.0 + Margin;
}

/** Flat wherever the hero can go; hills rise beyond the fence. */
double AShardboundWild::HeightAt(double X, double Y)
{
	const double Out = FVector2D::Distance(FVector2D(X, Y), Centre) - WalkRadius - 500.0;
	const double Rise = FMath::SmoothStep(0.0, 7000.0, Out);
	const double Bank = FMath::SmoothStep(230.0, 420.0, FromRiver(X, Y));
	const double Terrain = FMath::Lerp(-120.0, Rise * (420.0 + 900.0 * Noise(X, Y, 6500.0, 9.0) + 250.0 * Noise(X, Y, 2100.0, 4.0)), Bank);
	// Keep the arrival deck clear of unmapped hills, but do not touch the
	// normal sandbox's terrain or random placement sequence.
	return ShardboundOpeningArrival::IsOpeningRoute()
		? FMath::Lerp(Terrain, 0.0, ShardboundOpeningArrival::ArrivalTerrainWeight(X, Y)) : Terrain;
}

bool AShardboundWild::IsAvailable()
{
	return FPackageName::DoesPackageExist(FString::Printf(TEXT("%s/Materials/M_Screen"), Root));
}

AShardboundWild::AShardboundWild()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Land"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	Ball = Sphere.Object;
	Post = Cylinder.Object;
}

void AShardboundWild::BeginPlay()
{
	Super::BeginPlay();
	Light();
	Sky();
	Ground();
	Mountains();
	Grow();
	River();
	Dress();
	Skyline();
	Fence();
}

void AShardboundWild::Light()
{
	// The two-tone pass reads the light left on each surface, so there is one plain sun of strength pi and no
	// other sky or fill light. Lamps still add their own pools.
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		UDirectionalLightComponent* Sun = CastChecked<UDirectionalLightComponent>(It->GetLightComponent());
		if (Sun->CastShadows)
		{
			Sun->SetIntensity(PI);
			Sun->SetLightColor(FLinearColor::White);
			Sun->SetAtmosphereSunLight(false);
			Sun->DynamicShadowDistanceMovableLight = 14000.f;
			Sun->DynamicShadowCascades = 4;
			Sun->CascadeDistributionExponent = 3.f;
			Sun->MarkRenderStateDirty();
		}
		else
		{
			Sun->SetVisibility(false);
		}
	}
	for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It)
	{
		It->GetLightComponent()->SetVisibility(false);
	}
	for (TActorIterator<ASkyAtmosphere> It(GetWorld()); It; ++It)
	{
		It->Destroy();
	}

	APostProcessVolume* Look = GetWorld()->SpawnActor<APostProcessVolume>();
	Look->bUnbound = true;
	Look->Priority = 1.f;
	FPostProcessSettings& Settings = Look->Settings;
	// Bounced and mirrored light would muddy the reading of the sun.
	Settings.bOverride_DynamicGlobalIlluminationMethod = true;
	Settings.DynamicGlobalIlluminationMethod = EDynamicGlobalIlluminationMethod::None;
	Settings.bOverride_ReflectionMethod = true;
	Settings.ReflectionMethod = EReflectionMethod::None;
	Settings.bOverride_AmbientOcclusionIntensity = true;
	Settings.AmbientOcclusionIntensity = 0.f;
	if (UMaterialInterface* Screen = Load<UMaterialInterface>(TEXT("Materials"), TEXT("M_Screen")))
	{
		Settings.AddBlendable(Screen, 1.f);
	}
}

void AShardboundWild::Sky()
{
	AStaticMeshActor* Dome = GetWorld()->SpawnActor<AStaticMeshActor>();
	UStaticMeshComponent* Part = Dome->GetStaticMeshComponent();
	Part->SetMobility(EComponentMobility::Movable);
	Part->SetStaticMesh(Ball);
	Part->SetMaterial(0, Load<UMaterialInterface>(TEXT("Materials"), TEXT("M_Sky")));
	Part->SetCastShadow(false);
	Dome->SetActorEnableCollision(false);
	Dome->SetActorScale3D(FVector(9000.0));
}

void AShardboundWild::Ground()
{
	// Lines of the grid: close together where the hero walks, wider apart towards the horizon.
	TArray<double> Lines;
	for (double At = 0.0, Step = 80.0; At < 42000.0; At += Step, Step = At < 8200.0 ? 80.0 : Step * 1.07)
	{
		Lines.Add(At);
	}
	TArray<double> Across;
	for (int32 I = Lines.Num() - 1; I > 0; --I)
	{
		Across.Add(-Lines[I]);
	}
	Across.Append(Lines);

	const int32 Count = Across.Num();
	TArray<FVector> Points, Normals;
	TArray<FColor> Colours;
	TArray<int32> Triangles;
	for (int32 I = 0; I < Count; ++I)
	{
		for (int32 J = 0; J < Count; ++J)
		{
			const double X = Across[I], Y = Across[J];
			Points.Add(FVector(X, Y, HeightAt(X, Y)));
			Normals.Add(FVector(HeightAt(X - 100.0, Y) - HeightAt(X + 100.0, Y),
				HeightAt(X, Y - 100.0) - HeightAt(X, Y + 100.0), 200.0).GetSafeNormal());

			// Mottled greens, drier in patches.
			const double Mottle = Noise(X, Y, 900.0, 1.0) + 0.45 * Noise(X, Y, 230.0, 2.0);
			FLinearColor Colour = FMath::Lerp(Screen(TEXT("5f8c34")), Screen(TEXT("a2b64a")), FMath::SmoothStep(-0.4, 0.5, Mottle));
			if (Noise(X, Y, 1700.0, 11.0) > 0.25)
			{
				Colour = FMath::Lerp(Colour, Screen(TEXT("c9b65a")), 0.4f);
			}
			// The square: grass worn through to earth in patches, with cobbled ways across it.
			const float Square = FMath::SmoothStep(-120.0, 260.0, InSquare(X, Y));
			const float Worn = FMath::SmoothStep(-0.15, 0.3, Noise(X, Y, 420.0, 5.0) + 0.3 * Noise(X, Y, 130.0, 8.0));
			Colour = FMath::Lerp(Colour, Screen(TEXT("b29a6c")), Square * Worn);
			const float Way = 1.f - FMath::SmoothStep(130.0, 240.0, FromPath(X, Y) + 70.0 * Noise(X, Y, 180.0, 6.0));
			Colour = FMath::Lerp(Colour, Screen(TEXT("b9a57c")), Way);
			const double Water = FromRiver(X, Y) + 45.0 * Noise(X, Y, 200.0, 17.0);
			// Cobbles on the ways, and on the ground before the gate.
			const float Yard = 1.f - FMath::SmoothStep(420.0, 700.0, FVector2D::Distance(FVector2D(X, Y), FVector2D(1650.0, 500.0))
				+ 180.0 * Noise(X, Y, 260.0, 14.0));
			const float Cobbles = Water < 420.0 ? 0.f : FMath::Max(Way * (X > -3200.0 && Y < 2300.0 ? 1.f : 0.f), Yard);
			// Sand along the banks and a darker bed.
			Colour = FMath::Lerp(Colour, Screen(TEXT("cdbb8a")), 1.f - static_cast<float>(FMath::SmoothStep(390.0, 500.0, Water)));
			Colour = FMath::Lerp(Colour, Screen(TEXT("5c7a6a")), 1.f - static_cast<float>(FMath::SmoothStep(240.0, 320.0, Water)));
			const bool bFloor = InHouse(X, Y, 0.0);
			FColor Painted = (bFloor ? Screen(TEXT("8a7458")) : Colour).QuantizeRound();
			Painted.A = bFloor ? 0 : static_cast<uint8>(255.f * Cobbles);
			Colours.Add(Painted);
		}
	}
	for (int32 I = 0; I + 1 < Count; ++I)
	{
		for (int32 J = 0; J + 1 < Count; ++J)
		{
			const int32 A = I * Count + J, B = A + Count;
			Triangles.Append({ A, A + 1, B, B, A + 1, B + 1 });
		}
	}

	UProceduralMeshComponent* Land = NewObject<UProceduralMeshComponent>(this);
	Land->SetupAttachment(RootComponent);
	// The game mode's floor carries the hero; this is only what is seen.
	Land->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Land->RegisterComponent();
	Land->CreateMeshSection(0, Points, Triangles, Normals, TArray<FVector2D>(), Colours, TArray<FProcMeshTangent>(), false);
	Land->SetMaterial(0, Load<UMaterialInterface>(TEXT("Materials"), TEXT("M_Ground")));
	Land->SetCastShadow(false);
}

void AShardboundWild::Mountains()
{
	UStaticMesh* Range = Load<UStaticMesh>(TEXT("Meshes"), TEXT("SM_Wild_Mount"));
	// The sheet covers half the horizon, so it is set three times to close the ring.
	const float Turns[] = { 0.f, 180.f, 92.f, 272.f };
	for (const float Turn : Turns)
	{
		AStaticMeshActor* Actor = GetWorld()->SpawnActor<AStaticMeshActor>(FVector::ZeroVector, FRotator(0.f, Turn, 0.f));
		UStaticMeshComponent* Part = Actor->GetStaticMeshComponent();
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetStaticMesh(Range);
		Part->SetCastShadow(false);
		Actor->SetActorEnableCollision(false);
		const double Across = Turn == 92.f || Turn == 272.f ? 1.35 : 1.5;
		// Taller than they were modelled, to stand over the far woods.
		Actor->SetActorScale3D(FVector(Across, Across, Across * 1.7));
	}
}

void AShardboundWild::Put(const TCHAR* Name, const FVector& At, float Yaw, float Scale, float Height)
{
	// Still consume all random placement choices at the caller, so the
	// rest of the opening world's seeded dressing remains stable.
	if (ShardboundOpeningArrival::IsOpeningRoute() && ShardboundOpeningArrival::ReservedForArrival(At.X, At.Y, 1200.0))
	{
		return;
	}
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent>& Kind = Kinds.FindOrAdd(Name);
	if (!Kind)
	{
		const FString Which(Name);
		const bool bLow = Which.StartsWith(TEXT("grass")) || Which.StartsWith(TEXT("tuft")) || Which.StartsWith(TEXT("flower"));
		const bool bDistant = Which.StartsWith(TEXT("far")) || Which == TEXT("shard");
		Kind = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		Kind->SetupAttachment(RootComponent);
		Kind->SetStaticMesh(Load<UStaticMesh>(TEXT("Meshes"), TEXT("SM_Wild_") + Which));
		Kind->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Kind->SetCastShadow(!bLow && !bDistant);
		if (bLow)
		{
			Kind->SetCullDistances(5000, 6500);
		}
		Kind->RegisterComponent();
	}
	Kind->AddInstance(FTransform(FRotator(0.f, Yaw, 0.f), At, FVector(Scale, Scale, Height > 0.f ? Height : Scale)), true);
}

void AShardboundWild::Stop(const FVector& At, float Radius)
{
	if (ShardboundOpeningArrival::IsOpeningRoute() && ShardboundOpeningArrival::ReservedForArrival(At.X, At.Y, 1200.0)) { return; }
	if (!Stops)
	{
		Stops = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
		Stops->SetupAttachment(RootComponent);
		Stops->SetStaticMesh(Post);
		BlockPawnsOnly(Stops);
		Stops->SetVisibility(false);
		Stops->SetCastShadow(false);
		Stops->RegisterComponent();
	}
	// The engine's cylinder is 100 across and 100 tall.
	Stops->AddInstance(FTransform(FRotator::ZeroRotator, At + FVector(0.0, 0.0, 150.0), FVector(Radius / 50.0, Radius / 50.0, 3.0)), true);
}

void AShardboundWild::Grow()
{
	FRandomStream Random(12);
	const auto Spot = [&Random](double From, double To)
	{
		// Spread evenly over the ring between the two radii.
		const double R = FMath::Sqrt(Random.FRandRange(From * From, To * To));
		const double A = Random.FRandRange(0.0, UE_DOUBLE_TWO_PI);
		const double X = Centre.X + R * FMath::Cos(A), Y = Centre.Y + R * FMath::Sin(A);
		return FVector(X, Y, HeightAt(X, Y));
	};
	const auto Pick = [&Random](const TCHAR* Stem, int32 Kinds)
	{
		return FString::Printf(TEXT("%s%d"), Stem, Random.RandHelper(Kinds));
	};
	const auto Open = [](const FVector& At, double PathRoom)
	{
		return !InBuildings(At.X, At.Y) && FromPath(At.X, At.Y) > PathRoom && FromRiver(At.X, At.Y) > 440.0;
	};

	// Meadow grass and tall tufts, everywhere but the square, the ways and the walls.
	for (int32 I = 0; I < 16000; ++I)
	{
		const FVector At = Spot(0.0, 6800.0);
		if (Open(At, 170.0) && InSquare(At.X, At.Y) < 60.0)
		{
			Put(*Pick(TEXT("grass"), 3), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.65f, 1.15f));
		}
	}
	for (int32 I = 0; I < 9000; ++I)
	{
		const FVector At = Spot(1800.0, WalkRadius + 1500.0);
		if (Open(At, 220.0) && InSquare(At.X, At.Y) < -100.0)
		{
			Put(*Pick(TEXT("tuft"), 3), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.4f, 0.85f));
		}
	}
	// The square's own planting: bushes and flowers along the house fronts, and a tree in each corner.
	for (int32 I = 0; I < 260; ++I)
	{
		const bool bSide = I % 3 != 0;
		const double Sign = Random.FRand() < 0.5f ? -1.0 : 1.0;
		const FVector At = bSide
			? FVector(Random.FRandRange(-1900.0, 2300.0), Sign * Random.FRandRange(1680.0, 1880.0), 0.0)
			: FVector(Sign > 0.0 ? Random.FRandRange(2250.0, 2450.0) : Random.FRandRange(-1980.0, -1800.0), Random.FRandRange(-1800.0, 1800.0), 0.0);
		if (FromPath(At.X, At.Y) > 280.0 && !InHouse(At.X, At.Y, 200.0))
		{
			if (I % 4 == 0)
			{
				Put(*Pick(TEXT("bush"), 2), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.7f, 1.2f));
			}
			else
			{
				Put(*Pick(TEXT("flower"), 5), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.8f, 1.5f));
			}
		}
	}
	const FVector Corners[] = { { -1650.0, 1480.0, 0.0 }, { -1700.0, -1500.0, 0.0 }, { 2150.0, -1550.0, 0.0 },
		{ 150.0, -1700.0, 0.0 }, { 2150.0, 1550.0, 0.0 } };
	for (const FVector& At : Corners)
	{
		const float Size = Random.FRandRange(0.8f, 1.f);
		Put(*Pick(TEXT("tree"), 3), At, Random.FRandRange(0.f, 360.f), Size);
		Stop(At, 35.f * Size);
	}
	// Small clumps of grass over the square, thick at its edges and against its walls, off the cobbles.
	for (int32 I = 0; I < 5200; ++I)
	{
		const FVector At = Spot(0.0, 2900.0);
		const double Edge = InSquare(At.X, At.Y);
		const bool bByWall = InHouse(At.X, At.Y, 200.0) && !InHouse(At.X, At.Y, 40.0) && At.X > AShardboundTown::HouseAt.X - 500.0;
		const bool bYard = FVector2D::Distance(FVector2D(At.X, At.Y), FVector2D(1650.0, 500.0)) < 700.0;
		if (FromPath(At.X, At.Y) > 230.0 && !InHouse(At.X, At.Y, 40.0) && !bYard
			&& (bByWall || (Edge > 0.0 && Edge < 420.0) || Noise(At.X, At.Y, 420.0, 5.0) < -0.02))
		{
			Put(*Pick(TEXT("grass"), 3), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.35f, 0.75f));
		}
	}
	for (int32 I = 0; I < 2600; ++I)
	{
		const FVector At = Spot(1900.0, 6500.0);
		if (Open(At, 180.0) && InSquare(At.X, At.Y) < -50.0 && Noise(At.X, At.Y, 800.0, 33.0) > 0.05)
		{
			const int32 Colour = FMath::Abs(FMath::FloorToInt32(Noise(At.X, At.Y, 1600.0, 50.0) * 9.0)) % 5;
			Put(*FString::Printf(TEXT("flower%d"), Colour), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(1.f, 2.2f));
		}
	}

	// Woods in groups within reach, with bushes between.
	for (int32 I = 0; I < 2600; ++I)
	{
		const FVector At = Spot(2600.0, WalkRadius + 100.0);
		const double Wood = Noise(At.X, At.Y, 2000.0, 21.0) + 0.35 * Noise(At.X, At.Y, 600.0, 8.0);
		if (!Open(At, 450.0) || InSquare(At.X, At.Y) > -500.0)
		{
			continue;
		}
		if (Wood > 0.06)
		{
			const bool bPine = Noise(At.X, At.Y, 3600.0, 40.0) > 0.08;
			const FString Tree = bPine ? Pick(TEXT("pine"), 2)
				: Random.FRand() < 0.03f ? FString(TEXT("tree4")) : Random.FRand() < 0.07f ? FString(TEXT("tree3")) : Pick(TEXT("tree"), 3);
			const float Size = Random.FRandRange(0.65f, 1.15f);
			Put(*Tree, At, Random.FRandRange(0.f, 360.f), Size);
			Stop(At, 35.f * Size);
		}
		else if (Random.FRand() < 0.2f)
		{
			Put(*Pick(TEXT("bush"), 2), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.8f, 1.7f));
		}
	}

	// Boulders.
	for (int32 I = 0; I < 420; ++I)
	{
		const FVector At = Spot(2600.0, 16000.0);
		const float Size = FMath::Square(Random.FRandRange(0.25f, 1.f)) * 1.9f + 0.2f;
		if (Open(At, 350.0) && InSquare(At.X, At.Y) < -400.0)
		{
			Put(*Pick(TEXT("rock"), 3), At - FVector(0.0, 0.0, Size * 20.0), Random.FRandRange(0.f, 360.f), Size);
			if (Size > 0.6f && FVector2D::Distance(FVector2D(At.X, At.Y), Centre) < WalkRadius)
			{
				Stop(At, 85.f * Size);
			}
		}
	}
}

void AShardboundWild::Fence()
{
	constexpr int32 Sides = 48;
	for (int32 I = 0; I < Sides; ++I)
	{
		const double Angle = UE_DOUBLE_TWO_PI * I / Sides;
		UBoxComponent* Rail = NewObject<UBoxComponent>(this);
		Rail->SetupAttachment(RootComponent);
		Rail->SetBoxExtent(FVector(50.0, UE_DOUBLE_PI * WalkRadius / Sides + 60.0, 600.0));
		Rail->SetWorldLocationAndRotation(FVector(Centre.X + WalkRadius * FMath::Cos(Angle), Centre.Y + WalkRadius * FMath::Sin(Angle), 600.0),
			FRotator(0.0, FMath::RadiansToDegrees(Angle), 0.0));
		BlockPawnsOnly(Rail);
		Rail->RegisterComponent();
	}
}
