#include "ShardboundOpeningArrival.h"

#include "ShardboundCharacter.h"
#include "ShardboundOpeningFlow.h"
#include "ShardboundPlayerController.h"
#include "ShardboundWild.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace ShardboundOpeningArrival
{
	namespace
	{
		// South of the new wild fence, river and skyline crags. The opt-in
		// ground/dressing generator reserves this footprint; default world is unchanged.
		const FVector Centre(0.0, -14500.0, 0.0);
		const FVector Extent(2400.0, 1800.0, 0.0);
		const FVector SpawnLocal(-1850.0, 0.0, 120.0);
		const FVector PlazaLocal(600.0, 0.0, 8.0);
		constexpr double FloorTop = 8.0;

		const FName ArrivalTag(TEXT("Shardbound.Opening.Arrival"));
		const FName ReadyTag(TEXT("Shardbound.Opening.Arrival.Ready"));
		enum class ESurface : uint8 { Ground, Road, Wall, Trim, Timber, Accent, Roof };

		struct FBlock
		{
			FVector At;
			FVector Size;
			ESurface Surface = ESurface::Wall;
		};

		// All sizes below are full dimensions in centimetres. Simple explicit
		// collision replaces unknown imported collision for decorative dressing.
		const FBlock Boundaries[] =
		{
			{ {-2400, 0, 200}, {160, 3760, 400} },
			{ { 2400, 0, 200}, {160, 3760, 400} },
			{ {0, -1800, 200}, {4640, 160, 400} },
			{ {0,  1800, 200}, {4640, 160, 400} },
		};
		const FBlock Arch[] =
		{
			// A genuinely open arch: the imported town's SM_Gate is closed.
			{ {-1260, -365, 190}, {180, 160, 380} },
			{ {-1260,  365, 190}, {180, 160, 380} },
			{ {-1260, -365, 390}, {230, 230, 40}, ESurface::Trim },
			{ {-1260,  365, 390}, {230, 230, 40}, ESurface::Trim },
			{ {-1260, 0, 350}, {140, 800, 100}, ESurface::Timber },
			{ {-1260, 0, 410}, {190, 880, 30}, ESurface::Trim },
		};

		struct FBuilding
		{
			FVector At;
			FVector Size;
			const TCHAR* Mesh;
			float Yaw = 0.f;
		};

		// House-sized blocks densely frame a street and broader plaza without
		// borrowing the old village's arrangement or suggesting a final city.
		const FBuilding Buildings[] =
		{
			{ {-1850, -1250, 0}, {600, 500, 560}, TEXT("SM_Backdrop_House_A") },
			{ {-1100, -1250, 0}, {460, 440, 720}, TEXT("SM_Backdrop_House_B") },
			{ {-350,  -1250, 0}, {600, 500, 560}, TEXT("SM_Backdrop_House_A") },
			{ {400,   -1400, 0}, {460, 440, 720}, TEXT("SM_Backdrop_House_B") },
			{ {1200,  -1400, 0}, {600, 500, 560}, TEXT("SM_Backdrop_House_A") },
			{ {1970,  -1300, 0}, {460, 440, 720}, TEXT("SM_Backdrop_House_B") },

			{ {-1850, 1250, 0}, {460, 440, 720}, TEXT("SM_Backdrop_House_B"), 180.f },
			{ {-1100, 1250, 0}, {600, 500, 560}, TEXT("SM_Backdrop_House_A"), 180.f },
			{ {-350,  1250, 0}, {460, 440, 720}, TEXT("SM_Backdrop_House_B"), 180.f },
			{ {400,   1400, 0}, {600, 500, 560}, TEXT("SM_Backdrop_House_A"), 180.f },
			{ {1200,  1400, 0}, {460, 440, 720}, TEXT("SM_Backdrop_House_B"), 180.f },
			{ {1970,  1300, 0}, {600, 500, 560}, TEXT("SM_Backdrop_House_A"), 180.f },
		};

		// A larger public facade gives the street an obvious terminus; its
		// plaza-facing portico is a non-enterable silhouette for this slice.
		const FBlock EndFacade[] =
		{
			{ {2075, 0, 300}, {450, 1100, 600}, ESurface::Wall },
			{ {1810, -400, 175}, {120, 120, 350}, ESurface::Trim },
			{ {1810,  400, 175}, {120, 120, 350}, ESurface::Trim },
			{ {1810, 0, 365}, {180, 950, 50}, ESurface::Trim },
			{ {2050, 0, 620}, {520, 1200, 50}, ESurface::Roof },
			{ {1835, 0, 470}, {30, 300, 180}, ESurface::Accent },
		};

		const FBuilding Props[] =
		{
			{ {-550, -680, 0}, {280, 230, 250}, TEXT("SM_Stall") },
			{ {-550,  680, 0}, {280, 230, 250}, TEXT("SM_Stall"), 180.f },
			{ {400,  -760, 0}, {110, 110, 100}, TEXT("SM_Crate") },
			{ {650,   780, 0}, {100, 100, 125}, TEXT("SM_Barrel") },
			{ {1000, -980, 0}, {120, 120, 340}, TEXT("SM_Lamp") },
			{ {1000,  980, 0}, {120, 120, 340}, TEXT("SM_Lamp"), 180.f },
		};

		const FBlock Monument = {{1250, 0, 45}, {400, 400, 90}, ESurface::Trim};

		FLinearColor Colour(ESurface Surface)
		{
			switch (Surface)
			{
			case ESurface::Ground: return FLinearColor(.32f, .40f, .30f);
			case ESurface::Road: return FLinearColor(.53f, .48f, .42f);
			case ESurface::Wall: return FLinearColor(.72f, .65f, .52f);
			case ESurface::Trim: return FLinearColor(.84f, .79f, .68f);
			case ESurface::Timber: return FLinearColor(.24f, .16f, .12f);
			case ESurface::Accent: return FLinearColor(.10f, .32f, .34f);
			case ESurface::Roof: return FLinearColor(.47f, .19f, .15f);
			default: return FLinearColor::Gray;
			}
		}

		UStaticMesh* TownMesh(const TCHAR* Name)
		{
			return LoadObject<UStaticMesh>(nullptr, *FString::Printf(
				TEXT("/Game/Shardbound/Environment/Town/Meshes/%s/%s.%s"), Name, Name, Name),
				nullptr, LOAD_NoWarn | LOAD_Quiet);
		}

		class FSceneBuilder
		{
		public:
			explicit FSceneBuilder(UWorld& InWorld)
				: World(InWorld),
				Cube(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"))),
				Cylinder(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"))),
				BasicMaterial(LoadObject<UMaterialInterface>(nullptr,
					TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"), nullptr, LOAD_NoWarn | LOAD_Quiet))
			{}
			~FSceneBuilder()
			{
				if (!bCommitted)
				{
					for (AStaticMeshActor* Actor : Spawned)
					{
						if (IsValid(Actor)) { Actor->Destroy(); }
					}
				}
			}

			bool Build()
			{
				if (!Cube || !Cylinder) { return false; }

				// A visible continuous, solid floor (including with imported art
				// absent). The existing world floor is under this deck.
				if (!Box({ {0, 0, FloorTop - 40}, {4960, 3760, 80}, ESurface::Ground })) { return false; }

				// Continuous paving runs under the arch into the broader plaza,
				// with a primitive road if the imported tile is unavailable.
				UStaticMesh* Paving = TownMesh(TEXT("SM_Paving_4m"));
				for (int32 X = -5; X <= 5; ++X)
				{
					const int32 Width = X < 0 ? 1 : 2;
					for (int32 Y = -Width; Y <= Width; ++Y)
					{
						const FVector At(X * 400.0, Y * 400.0, FloorTop + 1.0);
						if (Paving)
						{
							if (!Spawn(Paving, At, FVector::OneVector, 0.f, false)) { return false; }
						}
						else if (!Box({At - FVector(0, 0, 1), {399, 399, 2}, ESurface::Road}, false))
						{
							return false;
						}
					}
				}

				// The original hills are purely scenery; never let their
				// arbitrary geometry trap the hero. Walls also make the limits
				// readable when all optional town assets are missing.
				if (UStaticMesh* Hills = AShardboundWild::IsAvailable() ? nullptr : TownMesh(TEXT("SM_Backdrop_Hills")))
				{
					if (!Spawn(Hills, FVector(0, 0, 0), FVector::OneVector, 0.f, false)) { return false; }
				}
				for (const FBlock& Block : Boundaries) { if (!Box(Block)) { return false; } }
				for (const FBlock& Block : Arch) { if (!Box(Block)) { return false; } }
				for (const FBuilding& Building : Buildings) { if (!Dress(Building, true)) { return false; } }
				for (const FBlock& Block : EndFacade) { if (!Box(Block)) { return false; } }
				for (const FBuilding& Prop : Props) { if (!Dress(Prop, false)) { return false; } }

				// Broad round monument; both sides stay open to walk around it.
				if (!Primitive(Cylinder, Monument) ||
					!Primitive(Cylinder, {{1250, 0, 120}, {145, 145, 120}, ESurface::Accent}) ||
					!Primitive(Cylinder, {{1250, 0, 190}, {240, 240, 30}, ESurface::Trim}))
				{
					return false;
				}
				return true;
			}

			void Commit()
			{
				// A ready marker is applied only after the hero actually arrived.
				Spawned[0]->Tags.Add(ReadyTag);
				bCommitted = true;
			}

		private:
			AStaticMeshActor* Spawn(UStaticMesh* Mesh, const FVector& Local, const FVector& Scale, float Yaw, bool bCollision)
			{
				FActorSpawnParameters Params;
				Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				AStaticMeshActor* Actor = World.SpawnActor<AStaticMeshActor>(
					Centre + Local, FRotator(0.f, Yaw, 0.f), Params);
				if (!IsValid(Actor)) { return nullptr; }
				Spawned.Add(Actor);
				Actor->Tags.Add(ArrivalTag);
				Actor->SetCanBeDamaged(false);
				UStaticMeshComponent* Component = Actor->GetStaticMeshComponent();
				Component->SetMobility(EComponentMobility::Movable);
				Component->SetStaticMesh(Mesh);
				Actor->SetActorScale3D(Scale);
				Component->SetGenerateOverlapEvents(false);
				Component->SetCollisionProfileName(TEXT("BlockAll"));
				Actor->SetActorEnableCollision(bCollision);
				if (!bCollision)
				{
					Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				}
				return Actor;
			}

			AStaticMeshActor* Primitive(UStaticMesh* Mesh, const FBlock& Block, bool bCollision = true)
			{
				AStaticMeshActor* Actor = Spawn(Mesh, Block.At, Block.Size / 100.0, 0.f, bCollision);
				if (Actor && BasicMaterial)
				{
					// Optional colour hint on the stock UE shape material; safe
					// fallback is that material's normal default appearance.
					if (UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(BasicMaterial, Actor))
					{
						Material->SetVectorParameterValue(TEXT("Color"), Colour(Block.Surface));
						Actor->GetStaticMeshComponent()->SetMaterial(0, Material);
					}
				}
				return Actor;
			}

			AStaticMeshActor* Box(const FBlock& Block, bool bCollision = true)
			{
				return Primitive(Cube, Block, bCollision);
			}

			bool Dress(const FBuilding& Building, bool bHouse)
			{
				const FBlock Bounds = {
					Building.At + FVector(0, 0, Building.Size.Z / 2 + FloorTop),
					Building.Size, bHouse ? ESurface::Wall : ESurface::Timber
				};
				if (UStaticMesh* Mesh = TownMesh(Building.Mesh))
				{
					// Only use optional art as visual dressing. Known footprint
					// box provides predictable collision in every import state.
					if (!Spawn(Mesh, Building.At + FVector(0, 0, FloorTop),
						FVector::OneVector, Building.Yaw, false)) { return false; }
					AStaticMeshActor* Collider = Box(Bounds);
					if (!Collider) { return false; }
					Collider->SetActorHiddenInGame(true);
					return true;
				}
				if (!Box(Bounds)) { return false; }
				// Separate, legible roof line in fallback mode.
				return !bHouse || Box({
					Bounds.At + FVector(0, 0, Building.Size.Z / 2 + 15),
					FVector(Building.Size.X + 60, Building.Size.Y + 60, 30), ESurface::Roof
				});
			}

			UWorld& World;
			UStaticMesh* Cube;
			UStaticMesh* Cylinder;
			UMaterialInterface* BasicMaterial;
			TArray<AStaticMeshActor*> Spawned;
			bool bCommitted = false;
		};

		bool Arrive(AShardboundCharacter& Hero, AShardboundPlayerController& Player)
		{
			FVector Target = SpawnLocation();
			// Respect any future hero's capsule instead of assuming the current
			// two heroes are the entire final roster.
			Target.Z = FloorTop + Hero.GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 22.0;
			if (!Hero.TeleportTo(Target, FRotator::ZeroRotator)) { return false; }
			Hero.GetCharacterMovement()->StopMovementImmediately();
			Hero.ConsumeMovementInputVector();
			Player.SetControlRotation(FRotator(-10.f, 0.f, 0.f));
			return true;
		}

		bool IntersectsRoute(const FBlock& Block)
		{
			const FVector Half = Block.Size / 2.0;
			// Keep a 4m wide, eye-level approach from spawn to plaza
			// free of blocking volumes, including the open arch.
			return Block.At.X + Half.X >= SpawnLocal.X &&
				Block.At.X - Half.X <= PlazaLocal.X &&
				FMath::Abs(Block.At.Y) <= Half.Y + 200.0 &&
				Block.At.Z - Half.Z < 240.0 &&
				Block.At.Z + Half.Z > FloorTop;
		}
	}

	FVector SpawnLocation() { return Centre + SpawnLocal; }
	FVector PlazaLocation() { return Centre + PlazaLocal; }

	bool Contains(const FVector& Location)
	{
		const FVector Local = Location - Centre;
		return FMath::Abs(Local.X) < Extent.X && FMath::Abs(Local.Y) < Extent.Y;
	}

	bool IsOpeningRoute()
	{
		static const bool bOpening = !FParse::Param(FCommandLine::Get(), TEXT("SmokeTest")) &&
			(FParse::Param(FCommandLine::Get(), TEXT("OpeningPrototype")) || FParse::Param(FCommandLine::Get(), TEXT("OpeningSmokeTest")));
		return bOpening;
	}

	bool ReservedForArrival(double X, double Y, double Margin)
	{
		return FMath::Abs(X - Centre.X) <= Extent.X + Margin && FMath::Abs(Y - Centre.Y) <= Extent.Y + Margin;
	}

	double ArrivalTerrainWeight(double X, double Y)
	{
		const double Outside = FMath::Max(FMath::Abs(X - Centre.X) - Extent.X, FMath::Abs(Y - Centre.Y) - Extent.Y);
		// Flatten beyond the deck, not just under it: the distant terrain grid
		// is coarse, so a generous shoulder avoids interpolated hills punching through.
		return 1.0 - FMath::SmoothStep(800.0, 1600.0, Outside);
	}

	bool Enter(AShardboundPlayerController& Player)
	{
		if (!Player.IsOpeningPreview() || Player.GetOpeningFlow().GetBeat() != ShardboundOpening::EBeat::Depart)
		{
			return false;
		}

		AShardboundCharacter* Hero = Player.GetPawn<AShardboundCharacter>();
		UWorld* World = Player.GetWorld();
		if (!IsValid(Hero) || !Hero->IsAlive() || !World) { return false; }

		// Repeated Depart requests don't duplicate the scene. No completed
		// opening can call this path again; the flow itself is controller-owned.
		TArray<AStaticMeshActor*> Incomplete;
		for (TActorIterator<AStaticMeshActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(ArrivalTag))
			{
				if (It->ActorHasTag(ReadyTag))
				{
					return Contains(Hero->GetActorLocation()) || Arrive(*Hero, Player);
				}
				Incomplete.Add(*It);
			}
		}
		for (AStaticMeshActor* Actor : Incomplete) { Actor->Destroy(); }

		FSceneBuilder Scene(*World);
		if (!Scene.Build() || !Arrive(*Hero, Player))
		{
			UE_LOG(LogTemp, Warning, TEXT("Opening arrival could not be constructed or the hero could not teleport; Depart remains available."));
			return false;
		}
		Scene.Commit();
		UE_LOG(LogTemp, Display, TEXT("Opening arrival entered at %s; plaza at %s."),
			*Hero->GetActorLocation().ToCompactString(), *PlazaLocation().ToCompactString());
		return true;
	}
}

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundOpeningArrivalLayout,
	"Shardbound.Opening.ArrivalLayout",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundOpeningArrivalLayout::RunTest(const FString& Parameters)
{
	using namespace ShardboundOpeningArrival;
	TestTrue(TEXT("Arrival spawn inside bounded scene"), Contains(SpawnLocation()));
	TestTrue(TEXT("Plaza inside bounded scene"), Contains(PlazaLocation()));
	TestFalse(TEXT("Village outside bounded scene"), Contains(FVector::ZeroVector));
	TestTrue(TEXT("Arrival footprint disjoint from new wild fence"),
		FMath::Abs(Centre.Y) - Extent.Y > AShardboundWild::WalkRadius + 1000.0);
	TestTrue(TEXT("Arrival footprint inside world floor"), FMath::Abs(Centre.Y) + Extent.Y < 30000.0);
	TestTrue(TEXT("Arrival reserve covers footprint and deck shoulder"), ReservedForArrival(Centre.X + Extent.X + 80.0, Centre.Y, 1000.0));
	TestFalse(TEXT("Village not within reserved wild dressing"), ReservedForArrival(0.0, 0.0, 1000.0));
	TestEqual(TEXT("Terrain flat at arrival"), ArrivalTerrainWeight(Centre.X, Centre.Y), 1.0);
	TestEqual(TEXT("Terrain flat at deck corner"), ArrivalTerrainWeight(Centre.X + Extent.X + 80.0, Centre.Y + Extent.Y + 80.0), 1.0);
	TestEqual(TEXT("Unrelated terrain unchanged"), ArrivalTerrainWeight(0.0, 0.0), 0.0);
	TestTrue(TEXT("Plaza ahead of arrival by walkable distance"),
		PlazaLocation().X - SpawnLocation().X > 2000.0 && FVector::Dist2D(PlazaLocation(), SpawnLocation()) < 3000.0);
	for (const FBlock& Block : Boundaries) { TestFalse(TEXT("Boundary clear of approach"), IntersectsRoute(Block)); }
	for (const FBlock& Block : Arch) { TestFalse(TEXT("Open arch clear of approach"), IntersectsRoute(Block)); }
	for (const FBuilding& Building : Buildings)
	{
		TestFalse(TEXT("Building clear of approach"), IntersectsRoute({
			Building.At + FVector(0, 0, Building.Size.Z / 2 + FloorTop), Building.Size
		}));
	}
	for (const FBuilding& Prop : Props)
	{
		TestFalse(TEXT("Dressing clear of approach"), IntersectsRoute({
			Prop.At + FVector(0, 0, Prop.Size.Z / 2 + FloorTop), Prop.Size
		}));
	}
	for (const FBlock& Block : EndFacade) { TestFalse(TEXT("Far facade clear of approach"), IntersectsRoute(Block)); }
	TestFalse(TEXT("Monument beyond plaza approach"), IntersectsRoute(Monument));
	return true;
}
#endif
