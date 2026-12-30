#pragma once

#include "CoreMinimal.h"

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
	};

	/** Draw a cinematic/full completion overlay (true), or a compact gameplay objective (false). */
	bool Draw(AShardboundHUD& HUD, UCanvas& Canvas, const AShardboundPlayerController& Player);
	/** Called once per unpaused controller tick in the opt-in opening. */
	void Tick(AShardboundPlayerController& Player, float DeltaTime);
	/** Restore the previous view and pawn visibility, destroy transient cinematic actors. */
	void Reset(AShardboundPlayerController& Player);
}
