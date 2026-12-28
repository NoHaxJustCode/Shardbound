#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ShardboundGameMode.generated.h"

/** Builds a plain test yard on the engine's empty map and puts the hero in it. */
UCLASS()
class AShardboundGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AShardboundGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual void StartPlay() override;
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer, const FTransform& SpawnTransform) override;

private:
	AActor* Block(const FVector& Location, const FVector& Scale);
};
