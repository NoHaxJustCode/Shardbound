#pragma once

#include "CoreMinimal.h"

class AShardboundPlayerController;

// Runtime boundary for the opt-in opening. No persistent save data or alternate sandbox path.
namespace ShardboundOpeningTraining
{
	void Tick(AShardboundPlayerController& Player, float DeltaTime);
	/** Returns true when a contextual interaction consumed the normal attack input. */
	bool Interact(AShardboundPlayerController& Player);
	bool GetObjectiveLocation(const AShardboundPlayerController& Player, FVector& OutLocation);

	inline const FVector VillageMarker(350.0, 0.0, 0.0);
	inline const FVector TargetLocation(1650.0, 500.0, 180.0);
	inline const FVector TrialMarker(1100.0, 450.0, 0.0);
	inline const FVector DepartureMarker(-650.0, 0.0, 0.0);
	inline constexpr float CrossingDistance = 120.f;
	inline constexpr float InteractionDistance = 175.f;
	inline constexpr float TrialInteractionDistance = 200.f;
	inline constexpr float PracticeRadius = 220.f;
	inline constexpr float PracticeWindup = 1.2f;
	inline constexpr float DodgeExitWindow = 0.35f;
}
