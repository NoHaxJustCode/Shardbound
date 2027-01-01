#pragma once

#include "CoreMinimal.h"

class AShardboundPlayerController;

/**
 * Physical, provisional first-main-area arrival for the opt-in opening.
 * This builds no new canon, changes no story state and never resets the hero.
 */
namespace ShardboundOpeningArrival
{
	/** The centre of the arrival spawn capsule, before normal gravity settles it. */
	FVector SpawnLocation();

	/** A clear, visible point in the first plaza (world-space ground position). */
	FVector PlazaLocation();

	/** The actual scene's world-space horizontal footprint. */
	bool Contains(const FVector& Location);

	/** True only for the opening launch route (never the baseline smoke). */
	bool IsOpeningRoute();
	/** Pure layout helper: excludes wild dressing in the pad plus margin. */
	bool ReservedForArrival(double X, double Y, double Margin = 0.0);
	/** Pure layout helper: 1 inside the pad, falling smoothly into surrounding hills. */
	double ArrivalTerrainWeight(double X, double Y);
	/** Only from a living hero's Depart beat. Success means the scene exists and the hero arrived. */
	bool Enter(AShardboundPlayerController& Player);
}
