#pragma once

#include "CoreMinimal.h"

class APlayerController;
class UCanvas;

// Optional MP4 player. No state transitions or character selection in this adapter.
namespace ShardboundOpeningMedia
{
	enum class EClip : uint8 { Prologue, Mira, Cael };
	enum class EStatus : uint8 { Fallback, Opening, Playing, Paused, Finished };

	struct FPlayback;
	struct FState
	{
		FState();
		~FState();
		FState(const FState&) = delete;
		FState& operator=(const FState&) = delete;
		FState(FState&& Other) noexcept;
		FState& operator=(FState&& Other) noexcept;

		// Opaque playback implementation holds strong UObject references.
		TUniquePtr<FPlayback> Playback;
		EStatus Status = EStatus::Fallback;
	};

	// Call once upon entering a beat. Missing media is not an error for progression.
	bool Start(FState& State, APlayerController& Owner, EClip Clip);
	// Call each frame, including settings open/close. Paused time does not count toward timeouts.
	EStatus Tick(FState& State, float DeltaSeconds, bool bPaused);
	// True only if an actual frame is visible; caller owns UI and must preserve the skip control.
	bool Draw(const FState& State, UCanvas& Canvas, const FVector2D& Position, const FVector2D& Size);
	// Call on beat exit, skip, EndPlay, reset. Safe repeatedly.
	void Stop(FState& State);
	EStatus GetStatus(const FState& State);
}
