#include "ShardboundTown.h"

#include "ShardboundGuardian.h"
#include "ShardboundWild.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/PointLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Misc/PackageName.h"

namespace
{
	FString PackageOf(const TCHAR* Name)
	{
		return FString::Printf(TEXT("/Game/Shardbound/Environment/Town/Meshes/%s/%s"), Name, Name);
	}
}

const FVector AShardboundTown::HouseAt(1300.0, -700.0, 0.0);

bool AShardboundTown::IsAvailable()
{
	return FPackageName::DoesPackageExist(PackageOf(TEXT("SM_House_Shell")));
}

bool AShardboundTown::IsIndoors(const FVector& Location)
{
	// The house is 8 m by 10 m and turned a quarter, so it is 10 m deep along X.
	const FVector From = Location - HouseAt;
	return IsAvailable() && FMath::Abs(From.X) < 490.0 && FMath::Abs(From.Y) < 390.0;
}

AShardboundTown::AShardboundTown()
{
	PrimaryActorTick.bCanEverTick = false;
}

void AShardboundTown::BeginPlay()
{
	Super::BeginPlay();

	// The open land all round: ground, meadow, woods, mountains and sky. Art imported before it existed keeps
	// the old paving and hills.
	const bool bWild = AShardboundWild::IsAvailable();
	AShardboundWild* Land = bWild ? GetWorld()->SpawnActor<AShardboundWild>() : nullptr;
	if (bWild)
	{
		// More casks and boxes by the stalls and in the corners.
		for (const FVector2D& At : { FVector2D(-650, 1560), FVector2D(-590, 1630), FVector2D(-1500, -1500), FVector2D(1850, -1600),
			FVector2D(120, -1600), FVector2D(2300, 1350), FVector2D(-1850, 620) })
		{
			Place(TEXT("SM_Barrel"), FVector(At, 0.0));
			Place(TEXT("SM_Crate"), FVector(At.X + 75.0, At.Y - 20.0, 0.0), static_cast<float>(At.X) * 0.1f);
		}
	}
	else
	{
		for (int32 X = -4; X <= 5; ++X)
		{
			for (int32 Y = -4; Y <= 4; ++Y)
			{
				Place(TEXT("SM_Paving_4m"), FVector(X * 400.0, Y * 400.0, 0.0));
			}
		}
		// Wooded hills all round, so that there is a horizon.
		Place(TEXT("SM_Backdrop_Hills"), FVector(200.0, 0.0, 28.0));
	}

	// Rows of houses edge the square, with gaps out to the meadow. The list is the art's own (tools/art3d/styles/preview.py).
	const TCHAR* const Far[] = { TEXT("SM_Backdrop_House_A"), TEXT("SM_Backdrop_House_B") };
	int32 Houses = 0;
	const auto House = [this, Land, &Far, &Houses](int32 Which, const FVector& At, float Yaw)
	{
		Place(Far[Which], At, Yaw);
		if (Land)
		{
			Land->Front(At, Yaw, Which == 1, Houses++);
		}
	};
	for (int32 I = 0; I < 6; ++I)
	{
		House(I % 2, FVector(2700.0 + 150.0 * (I % 3), -1650.0 + 640.0 * I, 0.0), 90.f);
		for (int32 Side = 0; Side < 2 && !(bWild && I == 3); ++Side)
		{
			const double Y = (Side == 0 ? -1.0 : 1.0) * (2150.0 + 120.0 * ((I + Side) % 2));
			House((I + Side) % 2, FVector(-1500.0 + 700.0 * I, Y, 0.0), 0.f);
		}
		if (!bWild || (I != 2 && I != 3))
		{
			House(I % 2, FVector(-2300.0, -1600.0 + 650.0 * I, 0.0), 90.f);
		}
	}

	for (const TCHAR* Part : { TEXT("SM_House_Shell"), TEXT("SM_House_Interior"), TEXT("SM_House_Roof") })
	{
		Place(Part, HouseAt, 90.f);
	}
	Place(TEXT("SM_Gate"), FVector(2000.0, 500.0, 0.0), 90.f);
	Place(TEXT("SM_Stall"), FVector(300.0, 800.0, 0.0));
	Place(TEXT("SM_Barrel"), FVector(700.0, -250.0, 0.0));
	Place(TEXT("SM_Crate"), FVector(680.0, -170.0, 0.0), 20.f);
	Place(TEXT("SM_Tree"), FVector(1200.0, 1300.0, 0.0));
	Place(TEXT("SM_Goat"), FVector(900.0, 200.0, 0.0), 200.f);
	Place(TEXT("SM_Lamp"), FVector(750.0, -550.0, 0.0), 180.f);
	Lamp(FVector(705.0, -550.0, 235.0), 800.f);

	if (AShardboundGuardian::IsAvailable())
	{
		GetWorld()->SpawnActor<AShardboundGuardian>(FVector(1650.0, 500.0, 0.0) + FVector(0.0, 0.0, 180.0), FRotator(0.f, 180.f, 0.f));
	}

	// Light by the hearth, so that the ground floor can be seen.
	Lamp(HouseAt + FVector(0.0, 0.0, 220.0), 500.f);
}

void AShardboundTown::Place(const TCHAR* Name, const FVector& At, float Yaw)
{
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.%s"), *PackageOf(Name), Name));
	if (!Mesh)
	{
		UE_LOG(LogTemp, Warning, TEXT("Town mesh %s is missing"), Name);
		return;
	}
	AStaticMeshActor* Actor = GetWorld()->SpawnActor<AStaticMeshActor>(At, FRotator(0.f, Yaw, 0.f));
	Actor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
	Actor->GetStaticMeshComponent()->SetStaticMesh(Mesh);

	// The hills surround the town, so any collision on them would trap the hero. The floor carries the hero.
	if (FCString::Strcmp(Name, TEXT("SM_Backdrop_Hills")) == 0)
	{
		Actor->SetActorEnableCollision(false);
	}
}

void AShardboundTown::Lamp(const FVector& At, float Lumens)
{
	APointLight* Light = GetWorld()->SpawnActor<APointLight>(At, FRotator::ZeroRotator);
	UPointLightComponent* Point = Cast<UPointLightComponent>(Light->GetLightComponent());
	Point->SetMobility(EComponentMobility::Movable);
	Point->SetIntensityUnits(ELightUnits::Lumens);
	Point->SetIntensity(Lumens);
	Point->SetLightColor(FLinearColor(1.f, 0.72f, 0.45f));
}
