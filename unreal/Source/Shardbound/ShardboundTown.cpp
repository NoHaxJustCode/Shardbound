#include "ShardboundTown.h"

#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/PointLight.h"
#include "Engine/SkeletalMesh.h"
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

	for (int32 X = -4; X <= 5; ++X)
	{
		for (int32 Y = -4; Y <= 4; ++Y)
		{
			Place(TEXT("SM_Paving_4m"), FVector(X * 400.0, Y * 400.0, 0.0));
		}
	}

	// Wooded hills all round, and houses past the ends of the streets, so that there is a horizon.
	Place(TEXT("SM_Backdrop_Hills"), FVector(200.0, 0.0, 28.0));
	// (The ground under the far houses is modelled 30 cm below the pivot, hence the lift.)
	Place(TEXT("SM_Backdrop_House_A"), FVector(-2500.0, -700.0, 0.0), -90.f);
	Place(TEXT("SM_Backdrop_House_B"), FVector(-2500.0, 500.0, 0.0), -90.f);
	Place(TEXT("SM_Backdrop_House_A"), FVector(3900.0, -900.0, 0.0), 90.f);
	Place(TEXT("SM_Backdrop_House_B"), FVector(3900.0, 1100.0, 0.0), 90.f);
	Place(TEXT("SM_Backdrop_House_B"), FVector(300.0, -2600.0, 0.0), 0.f);
	Place(TEXT("SM_Backdrop_House_A"), FVector(700.0, 2700.0, 0.0), 180.f);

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

	Guardian(FVector(1650.0, 500.0, 0.0), 180.f);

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

void AShardboundTown::Guardian(const FVector& At, float Yaw)
{
	const FString Home = TEXT("/Game/Shardbound/Characters/Guardian/");
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *(Home + TEXT("SK_Guardian.SK_Guardian")), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Mesh)
	{
		return;
	}
	ASkeletalMeshActor* Stone = GetWorld()->SpawnActor<ASkeletalMeshActor>(At, FRotator(0.f, Yaw, 0.f));
	Stone->GetSkeletalMeshComponent()->SetSkeletalMesh(Mesh);
	if (UAnimSequence* Idle = LoadObject<UAnimSequence>(nullptr, *(Home + TEXT("Animations/A_Guardian_Idle.A_Guardian_Idle"))))
	{
		Stone->GetSkeletalMeshComponent()->PlayAnimation(Idle, true);
		// The guardian was exported in metres. Its mesh keeps the factor of 100 on the root bone,
		// but the imported clip does not, so give it back while the clip plays.
		Stone->SetActorScale3D(FVector(100.0));
	}

	// Its body is solid. It does not fight yet.
	UBoxComponent* Solid = NewObject<UBoxComponent>(Stone);
	Solid->SetBoxExtent(FVector(80.f, 100.f, 170.f));
	Solid->SetCollisionProfileName(TEXT("BlockAll"));
	Solid->SetupAttachment(Stone->GetRootComponent());
	Solid->SetAbsolute(true, true, true);
	Solid->RegisterComponent();
	Solid->SetWorldLocationAndRotation(At + FVector(0.f, 0.f, 170.f), FRotator(0.f, Yaw, 0.f));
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
