#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShardboundWild.generated.h"

class UHierarchicalInstancedStaticMeshComponent;

/**
 * The open land the town stands in: painted ground, meadow, woods, rocks, mountains and sky, and the light the
 * two-tone look needs. The assets are made by Scripts/wild_land.py. Placement is seeded, so it never changes.
 */
UCLASS()
class AShardboundWild : public AActor
{
	GENERATED_BODY()

public:
	/** True if the land's assets have been imported. */
	static bool IsAvailable();

	/** The hero can walk this far from Centre; an unseen fence stands there. */
	static constexpr double WalkRadius = 7500.0;
	static const FVector2D Centre;

	AShardboundWild();

	virtual void BeginPlay() override;

private:
	void Light();
	void Sky();
	void Ground();
	void Mountains();
	void Grow();
	void Fence();

	/** Adds one of the wild meshes, or one more of it, at a place on the ground. */
	void Put(const TCHAR* Name, const FVector& At, float Yaw, float Scale, float Height = 0.f);
	/** An unseen cylinder that stops the hero, for trunks and boulders within reach. */
	void Stop(const FVector& At, float Radius);

	UPROPERTY()
	TMap<FString, TObjectPtr<UHierarchicalInstancedStaticMeshComponent>> Kinds;

	UPROPERTY()
	TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Stops;

	/** Engine shapes, held from the constructor so that a packaged game has them. */
	UPROPERTY()
	TObjectPtr<UStaticMesh> Ball;

	UPROPERTY()
	TObjectPtr<UStaticMesh> Post;
};
