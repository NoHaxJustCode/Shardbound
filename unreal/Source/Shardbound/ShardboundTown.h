#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShardboundTown.generated.h"

/** The town corner, placed from the meshes that Scripts/import_town.py makes. Layout is a first draft. */
UCLASS()
class AShardboundTown : public AActor
{
	GENERATED_BODY()

public:
	/** The house's centre on the ground. Its front door faces -X, toward the start. */
	static const FVector HouseAt;

	/** True if the town meshes have been imported. */
	static bool IsAvailable();

	/** True inside the walls of the house. */
	static bool IsIndoors(const FVector& Location);

	AShardboundTown();

	virtual void BeginPlay() override;

private:
	void Place(const TCHAR* Name, const FVector& At, float Yaw = 0.f);
	void Guardian(const FVector& At, float Yaw);
	void Lamp(const FVector& At, float Lumens);
};
