#pragma once

#include "CoreMinimal.h"
#include "ShardboundOpeningMedia.h"

class AActor;
class ACameraActor;
class AShardboundHUD;
class AShardboundPlayerController;
class UCanvas;

/** Presentation-only state owned by each controller; never saves or changes protagonist identity. */
namespace ShardboundOpeningPresentation
{
	struct FState
	{
		TWeakObjectPtr<ACameraActor> Camera;
		TWeakObjectPtr<AActor> PreviousView;
		TWeakObjectPtr<AActor> HiddenPawn;
		TArray<TWeakObjectPtr<AActor>> Previews;
		int32 Stage = INDEX_NONE;
		float Seconds = 0.f;
		bool bPawnWasHidden = false;
		bool bCameraAttempted = false;
		bool bMediaAttempted = false;
		bool bRevealActive = false;
		float MediaSeconds = 0.f;
		ShardboundOpeningMedia::FState Media;
	};

	/** Draw a cinematic/full completion overlay (true), or a compact gameplay objective (false). */
	bool Draw(AShardboundHUD& HUD, UCanvas& Canvas, const AShardboundPlayerController& Player);
	/** Hero identity is already committed; optional reveal locks controls until end/skip. */
	void StartReveal(AShardboundPlayerController& Player, int32 HeroIndex);
	/** Pause decoder even while settings owns the controller tick. */
	void Pause(AShardboundPlayerController& Player);
	/** Called once per unpaused controller tick in the opt-in opening. */
	void Tick(AShardboundPlayerController& Player, float DeltaTime);
	/** Restore the previous view and pawn visibility, destroy transient cinematic actors. */
	void Reset(AShardboundPlayerController& Player);
}
