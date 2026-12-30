// What fills the open land out: the river and its bridge, the dressing of the square and the houses, and the
// landmarks on the skyline. The rest of AShardboundWild is in ShardboundWild.cpp.
#include "ShardboundWild.h"

#include "ShardboundTown.h"

#include "Components/BoxComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

namespace
{
	/** The river's course, well past the side of the square. It runs straight where the bridge crosses it. */
	const FVector2D Course[] = { { -16000, -1000 }, { -10000, 1400 }, { -5600, 3300 }, { -2600, 4300 }, { -400, 3900 },
		{ 620, 3900 }, { 1700, 3900 }, { 3800, 4350 }, { 6400, 3500 }, { 9500, 3900 }, { 16000, 7000 } };
	constexpr double BridgeX = 620.0, BridgeY = 3900.0;
	constexpr double HouseHalfDepth[] = { 250.0, 220.0 };
}

double AShardboundWild::FromRiver(double X, double Y)
{
	const FVector2D Point(X, Y);
	double Nearest = TNumericLimits<double>::Max();
	for (int32 I = 0; I + 1 < UE_ARRAY_COUNT(Course); ++I)
	{
		Nearest = FMath::Min(Nearest, FVector2D::Distance(Point, FMath::ClosestPointOnSegment2D(Point, Course[I], Course[I + 1])));
	}
	return Nearest;
}

void AShardboundWild::Wall(const FVector& At, const FVector& Extent, float Yaw, bool bStopsCamera)
{
	UBoxComponent* Box = NewObject<UBoxComponent>(this);
	Box->SetupAttachment(RootComponent);
	Box->SetBoxExtent(Extent);
	Box->SetWorldLocationAndRotation(At, FRotator(0.0, Yaw, 0.0));
	// Blocks the hero only: the camera, the sight lines and the sun's shade trace pass through.
	Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Box->SetCollisionObjectType(ECC_WorldStatic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	if (bStopsCamera)
	{
		Box->SetCollisionResponseToChannel(ECC_Camera, ECR_Block);
	}
	Box->RegisterComponent();
}

void AShardboundWild::River()
{
	TArray<FVector> Points, Normals;
	TArray<FColor> Colours;
	TArray<int32> Triangles;
	// Across the stream: the bank's foam, the shallows, the middle, and the same again.
	const double Across[] = { -350.0, -260.0, 0.0, 260.0, 350.0 };
	constexpr int32 Lanes = UE_ARRAY_COUNT(Across);
	for (int32 Leg = 0; Leg + 1 < UE_ARRAY_COUNT(Course); ++Leg)
	{
		const FVector2D A = Course[Leg], B = Course[Leg + 1];
		const int32 Steps = FMath::Max(1, FMath::RoundToInt32(FVector2D::Distance(A, B) / 150.0));
		for (int32 Step = 0; Step <= Steps; ++Step)
		{
			const FVector2D On = FMath::Lerp(A, B, static_cast<double>(Step) / Steps);
			const FVector2D Way = (B - A).GetSafeNormal();
			const FVector2D Side(-Way.Y, Way.X);
			const int32 First = Points.Num();
			for (int32 Lane = 0; Lane < Lanes; ++Lane)
			{
				Points.Add(FVector(On + Side * Across[Lane], -45.0));
				Normals.Add(FVector::UpVector);
				Colours.Add(FColor(80, 160, 190, Lane == 0 || Lane == Lanes - 1 ? 255 : 0));
			}
			for (int32 Lane = 0; Step > 0 && Lane + 1 < Lanes; ++Lane)
			{
				const int32 Now = First + Lane, Before = Now - Lanes;
				Triangles.Append({ Before, Before + 1, Now, Now, Before + 1, Now + 1 });
			}

			// Unseen banks keep the hero dry; the bridge is the way over.
			if (Step < Steps)
			{
				const FVector2D Middle = FMath::Lerp(A, B, (Step + 0.5) / Steps);
				const double Half = FVector2D::Distance(A, B) / Steps / 2.0 + 20.0;
				for (const double Bank : { -340.0, 340.0 })
				{
					const FVector2D At = Middle + Side * Bank;
					if (FVector2D::Distance(At, Centre) < WalkRadius + 300.0 && FMath::Abs(At.X - BridgeX) > 210.0 + Half)
					{
						Wall(FVector(At, 100.0), FVector(Half, 20.0, 200.0), FMath::RadiansToDegrees(FMath::Atan2(Way.Y, Way.X)));
					}
					else if (FMath::Abs(At.X - BridgeX) <= 210.0 + Half && FMath::Abs(At.X - BridgeX) > 210.0 - Half)
					{
						// The last piece of bank runs right up to the bridge.
						const double From = BridgeX + FMath::Sign(At.X - BridgeX) * 195.0;
						const double To = At.X + FMath::Sign(At.X - BridgeX) * Half;
						Wall(FVector((From + To) / 2.0, At.Y, 100.0), FVector(FMath::Abs(To - From) / 2.0, 20.0, 200.0), 0.f);
					}
				}
			}
		}
	}
	UProceduralMeshComponent* Water = NewObject<UProceduralMeshComponent>(this);
	Water->SetupAttachment(RootComponent);
	Water->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Water->RegisterComponent();
	Water->CreateMeshSection(0, Points, Triangles, Normals, TArray<FVector2D>(), Colours, TArray<FProcMeshTangent>(), false);
	Water->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Shardbound/Environment/Wild/Materials/M_Water.M_Water")));
	Water->SetCastShadow(false);

	Put(TEXT("bridge"), FVector(BridgeX, BridgeY, 0.0), 90.f, 1.f);
	for (const double Side : { -184.0, 184.0 })
	{
		Wall(FVector(BridgeX + Side, BridgeY, 100.0), FVector(22.0, 480.0, 200.0), 0.f);
	}
}

void AShardboundWild::Hang(const FVector& From, const FVector& To)
{
	const FVector Along = To - From;
	// Put() makes the kind; the instance is then stretched along its own length only.
	const FVector Middle = (From + To) / 2.0;
	Put(TEXT("bunting"), Middle, Along.Rotation().Yaw, 1.f);
	UHierarchicalInstancedStaticMeshComponent* Flags = Kinds[TEXT("bunting")];
	Flags->UpdateInstanceTransform(Flags->GetInstanceCount() - 1,
		FTransform(FRotator(0.0, Along.Rotation().Yaw, 0.0), Middle, FVector(Along.Size() / 1000.0, 1.0, 1.0)), true, true);
}

void AShardboundWild::Dress()
{
	FRandomStream Random(31);
	// The square, round its edge. The middle is left open for the fight, and the ways out stay clear.
	struct FThing { const TCHAR* Name; double X, Y; float Yaw; double HalfX, HalfY; };
	const FThing Things[] = {
		{ TEXT("stall0"), -300, 1500, 0, 160, 90 }, { TEXT("stall1"), -1250, 1500, 0, 160, 90 },
		{ TEXT("stall1"), -350, -1550, 180, 160, 90 }, { TEXT("stall0"), -1350, -1540, 180, 160, 90 },
		{ TEXT("cart"), -1550, 900, 35, 110, 70 }, { TEXT("cart"), 1900, -1350, 200, 110, 70 },
		{ TEXT("well"), -1200, -1000, 20, 115, 115 }, { TEXT("fountain"), 1550, 1350, 0, 180, 180 },
		{ TEXT("bench"), 1130, 1480, 90, 30, 95 }, { TEXT("bench"), 1950, 1120, -30, 95, 30 },
		{ TEXT("sacks"), -90, 1600, 0, 50, 50 }, { TEXT("sacks"), -1120, -1620, 70, 50, 50 },
		{ TEXT("hay"), -1800, 1380, 20, 120, 40 }, { TEXT("hay"), -1780, -1360, 110, 40, 120 },
		{ TEXT("signpost"), -1400, 270, -20, 12, 12 }, { TEXT("lantern"), -900, 640, -90, 18, 18 },
		{ TEXT("lantern"), -900, -640, 90, 18, 18 }, { TEXT("lantern"), 700, 1600, -90, 18, 18 },
		{ TEXT("lantern"), 800, -1520, 90, 18, 18 }, { TEXT("lantern"), -1800, -340, 0, 18, 18 },
		{ TEXT("bed0"), -1750, 1780, 0, 105, 40 }, { TEXT("bed1"), -800, 1780, 0, 105, 40 }, { TEXT("bed2"), 150, 1780, 0, 105, 40 },
		{ TEXT("bed0"), 1180, 1780, 0, 105, 40 }, { TEXT("bed1"), 1950, 1780, 0, 105, 40 },
		{ TEXT("bed2"), -1750, -1760, 0, 105, 40 }, { TEXT("bed0"), -850, -1760, 0, 105, 40 }, { TEXT("bed1"), 150, -1760, 0, 105, 40 },
		{ TEXT("bed2"), 1000, -1760, 0, 105, 40 }, { TEXT("bed0"), 1850, -1760, 0, 105, 40 },
		{ TEXT("bed1"), 2320, -1250, 90, 40, 105 }, { TEXT("bed2"), 2320, -420, 90, 40, 105 },
		{ TEXT("bed1"), -1930, 1000, 90, 40, 105 }, { TEXT("bed2"), -1930, -1000, 90, 40, 105 } };
	for (const FThing& Thing : Things)
	{
		Put(Thing.Name, FVector(Thing.X, Thing.Y, 0.0), Thing.Yaw, 1.f);
		// Roofed things also hold the camera out, or it would end up inside their awnings.
		const bool bRoofed = FCString::Strncmp(Thing.Name, TEXT("stall"), 5) == 0 || FCString::Strcmp(Thing.Name, TEXT("well")) == 0;
		const double Half = bRoofed ? 160.0 : 100.0;
		Wall(FVector(Thing.X, Thing.Y, Half), FVector(Thing.HalfX, Thing.HalfY, Half), 0.f, bRoofed);
	}

	// Fences along the two ways out, broken here and there.
	for (int32 I = 0; I < 8; ++I)
	{
		for (const double Y : { -340.0, 430.0 })
		{
			if ((I + (Y > 0.0 ? 2 : 0)) % 4 != 3)
			{
				const double X = -2750.0 - 215.0 * I;
				Put(TEXT("fence"), FVector(X, Y, 0.0), 0.f, 1.f);
				Wall(FVector(X, Y, 60.0), FVector(100.0, 8.0, 60.0), 0.f);
			}
		}
	}
	for (int32 I = 0; I < 5; ++I)
	{
		for (const double X : { 390.0, 850.0 })
		{
			const double Y = 2520.0 + 215.0 * I;
			Put(TEXT("fence"), FVector(X, Y, 0.0), 90.f, 1.f);
			Wall(FVector(X, Y, 60.0), FVector(8.0, 100.0, 60.0), 0.f);
		}
	}

	// Flags strung over the square, from house to house.
	for (const double X : { -1250.0, 80.0, 1900.0 })
	{
		Hang(FVector(X, -1900.0, 640.0), FVector(X + 180.0, 0.0, 610.0));
		Hang(FVector(X + 180.0, 0.0, 610.0), FVector(X, 1900.0, 640.0));
	}

	// Trees and bushes that soften the square's corners.
	const FVector2D Trees[] = { { -1850, -640 }, { -1880, 1720 }, { -1900, -1750 }, { 2250, 1760 }, { 2300, -1750 }, { -1000, 1750 } };
	for (const FVector2D& Spot : Trees)
	{
		const float Size = Random.FRandRange(0.62f, 0.85f);
		Put(*FString::Printf(TEXT("tree%d"), Random.RandHelper(3)), FVector(Spot, 0.0), Random.FRandRange(0.f, 360.f), Size);
		Stop(FVector(Spot, 0.0), 32.f * Size);
	}

	// Grass, flowers and stones creeping along the edges of the cobbles and against every wall.
	for (int32 I = 0; I < 9000; ++I)
	{
		const FVector At(Random.FRandRange(-2100.0, 2450.0), Random.FRandRange(-1880.0, 1880.0), 0.0);
		const double Path = FromPath(At.X, At.Y);
		const bool bEdge = Path > 215.0 && Path < 330.0;
		const bool bByWall = FMath::Abs(At.Y) > 1640.0 || At.X < -1850.0 || At.X > 2250.0;
		if ((bEdge || bByWall) && !InHouse(At.X, At.Y, 40.0) && FVector2D::Distance(FVector2D(At), FVector2D(1650.0, 500.0)) > 650.0)
		{
			const bool bFlower = Random.FRand() < (bByWall ? 0.16f : 0.08f);
			Put(*FString::Printf(TEXT("%s%d"), bFlower ? TEXT("flower") : TEXT("grass"), Random.RandHelper(bFlower ? 5 : 3)), At,
				Random.FRandRange(0.f, 360.f), Random.FRandRange(bFlower ? 0.6f : 0.3f, bFlower ? 1.1f : 0.65f));
		}
	}

	// Reeds and stones along the water.
	for (int32 I = 0; I < 6000; ++I)
	{
		const FVector At(Random.FRandRange(-8000.0, 8500.0), Random.FRandRange(1500.0, 5200.0), -20.0);
		const double Water = FromRiver(At.X, At.Y);
		if (Water > 290.0 && Water < 470.0 && FMath::Abs(At.X - BridgeX) > 240.0)
		{
			if (I % 11 == 0)
			{
				Put(*FString::Printf(TEXT("rock%d"), Random.RandHelper(3)), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.25f, 0.7f));
			}
			else
			{
				Put(*FString::Printf(TEXT("tuft%d"), Random.RandHelper(3)), At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.4f, 0.8f));
			}
		}
	}
}

void AShardboundWild::Front(const FVector& At, float Yaw, bool bSecond, int32 Index)
{
	// The house is the same front and back; dress whichever face looks into the square.
	FVector Out = FRotator(0.0, Yaw, 0.0).RotateVector(FVector(0.0, 1.0, 0.0));
	const bool bTurned = (Out | (FVector(Centre, 0.0) - At)) < 0.0;
	Out *= bTurned ? -1.0 : 1.0;
	const TCHAR* const Kind = bSecond ? TEXT("b") : TEXT("a");
	Put(*FString::Printf(TEXT("front_%s%d"), Kind, Index % 2), At, Yaw + (bTurned ? 180.f : 0.f), 1.f);
	for (int32 End = 0; End < 2; ++End)
	{
		Put(*FString::Printf(TEXT("gable_%s%d"), Kind, (Index + End) % 2), At, Yaw + 180.f * End, 1.f);
	}

	const FVector Along(-Out.Y, Out.X, 0.0);
	const double Half = bSecond ? 230.0 : 300.0;
	FRandomStream Random(100 + Index);
	for (int32 I = 0; I < 46; ++I)
	{
		const double Side = Random.FRandRange(-Half - 40.0, Half + 40.0);
		if (FMath::Abs(Side) < 110.0)
		{
			continue; // the doorstep
		}
		const FVector Foot = At + Out * (HouseHalfDepth[bSecond] + Random.FRandRange(20.0, 90.0)) + Along * Side;
		const int32 Which = Random.RandHelper(10);
		if (Which == 0)
		{
			Put(*FString::Printf(TEXT("bush%d"), Random.RandHelper(2)), Foot, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.5f, 0.85f));
		}
		else
		{
			const bool bFlower = Which < 4;
			Put(*FString::Printf(TEXT("%s%d"), bFlower ? TEXT("flower") : TEXT("grass"), Random.RandHelper(bFlower ? 5 : 3)), Foot,
				Random.FRandRange(0.f, 360.f), Random.FRandRange(0.6f, 1.0f));
		}
	}
}

void AShardboundWild::Skyline()
{
	FRandomStream Random(57);
	// Rock pillars with pines on their heads, standing out of the woods all round.
	struct FCrag { double Angle, Out; float Size, Tall; };
	const FCrag Crags[] = { { -36, 10000, 7, 10 }, { 34, 11500, 5, 12 }, { 58, 16000, 10, 15 }, { 104, 11000, 8, 14 },
		{ 150, 9800, 6, 9 }, { 201, 12500, 11, 15 }, { 258, 10000, 5, 9 }, { 300, 15000, 8, 13 }, { 342, 18000, 10, 16 },
		{ 14, 19000, 8, 14 }, { 9, 10500, 9, 6 } };
	for (const FCrag& Crag : Crags)
	{
		const double A = FMath::DegreesToRadians(Crag.Angle);
		const double X = Centre.X + Crag.Out * FMath::Cos(A), Y = Centre.Y + Crag.Out * FMath::Sin(A);
		const FVector Base(X, Y, HeightAt(X, Y) - 150.0);
		Put(*FString::Printf(TEXT("crag%d"), Random.RandHelper(3)), Base, Random.FRandRange(0.f, 360.f), Crag.Size, Crag.Tall);
		const FVector Top = Base + FVector(0.0, 0.0, 260.0 * Crag.Tall - 25.0);
		if (Crag.Angle == 9)
		{
			// The old tower, seen over the gate, with shards of crystal circling its broken head.
			Put(TEXT("tower"), Top - FVector(0.0, 0.0, 60.0), 0.f, 0.85f);
			const FVector Crown = Top + FVector(0.0, 0.0, 2150.0);
			Put(TEXT("shard"), Crown, 0.f, 3.5f);
			for (int32 I = 0; I < 7; ++I)
			{
				const double Turn = UE_DOUBLE_TWO_PI * I / 7.0;
				Put(TEXT("shard"), Crown + FVector(480.0 * FMath::Cos(Turn), 480.0 * FMath::Sin(Turn), Random.FRandRange(-350.0, 250.0)),
					Random.FRandRange(0.f, 90.f), Random.FRandRange(1.1f, 1.8f));
			}
			continue;
		}
		for (int32 I = 0; I < 9; ++I)
		{
			const FVector Head(Random.FRandRange(-0.55f, 0.55f) * Crag.Size * 100.0, Random.FRandRange(-0.55f, 0.55f) * Crag.Size * 100.0, 0.0);
			Put(*FString::Printf(TEXT("pine%d"), Random.RandHelper(2)), Top + Head, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.5f, 0.8f));
		}
	}

	// The deep woods, thick from the fence to the foot of the mountains. Plainer trees stand in the far part.
	for (int32 I = 0; I < 42000; ++I)
	{
		const double R = FMath::Sqrt(Random.FRandRange(FMath::Square(WalkRadius + 150.0), FMath::Square(27000.0)));
		const double A = Random.FRandRange(0.0, UE_DOUBLE_TWO_PI);
		const double X = Centre.X + R * FMath::Cos(A), Y = Centre.Y + R * FMath::Sin(A);
		if (Noise(X, Y, 2000.0, 21.0) + 0.35 * Noise(X, Y, 600.0, 8.0) < -0.12 || FromRiver(X, Y) < 480.0 || FromPath(X, Y) < 450.0)
		{
			continue;
		}
		const FVector At(X, Y, HeightAt(X, Y));
		const bool bPine = Noise(X, Y, 3600.0, 40.0) > 0.08;
		const bool bFar = R > 11500.0;
		const FString Tree = bPine ? (bFar ? FString(TEXT("farpine")) : FString::Printf(TEXT("pine%d"), Random.RandHelper(2)))
			: FString::Printf(TEXT("%s%d"), bFar ? TEXT("fartree") : TEXT("tree"), Random.RandHelper(bFar ? 2 : 3));
		Put(*Tree, At, Random.FRandRange(0.f, 360.f), Random.FRandRange(0.7f, 1.25f));
	}
}
