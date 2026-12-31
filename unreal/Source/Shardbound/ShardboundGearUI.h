#pragma once

#include "CoreMinimal.h"

class AHUD;
class UCanvas;
class UShardboundGear;

/** The gear screen (I). One layout serves both the drawing and the clicks, so they cannot drift apart. */
namespace ShardboundGearUI
{
	/** What the screen is showing; the player's controller keeps it. */
	struct FState
	{
		bool bOpen = false;
		int32 Selected = 0;
		bool bProtect = true;
		bool bBoost = false;
	};

	void Draw(AHUD& HUD, UCanvas& Canvas, const UShardboundGear& Gear, const FState& State);
	void Click(UShardboundGear& Gear, FState& State, FVector2D Mouse, FVector2D Screen);
	/** The news line, also shown during play. */
	void DrawNews(AHUD& HUD, UCanvas& Canvas, const UShardboundGear& Gear);
}
