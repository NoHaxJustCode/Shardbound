#pragma once

#include "CoreMinimal.h"
#include "ShardboundKeyBindings.h"

// Digital input and asset-independent combat timing, shared by the runtime and automation tests.
namespace ShardboundCombatIntent
{
	inline FVector2D DigitalMove(bool bForward, bool bBack, bool bRight, bool bLeft)
	{
		return FVector2D(static_cast<double>(bForward) - static_cast<double>(bBack),
			static_cast<double>(bRight) - static_cast<double>(bLeft));
	}

	/** Sample current key state through the same remapping source as the input mapping context. */
	inline FVector2D ReadDigitalMove(const UShardboundKeyBindings& Bindings, TFunctionRef<bool(const FKey&)> IsDown)
	{
		return DigitalMove(
			IsDown(Bindings.KeyFor(TEXT("MoveForward"))),
			IsDown(Bindings.KeyFor(TEXT("MoveBack"))),
			IsDown(Bindings.KeyFor(TEXT("MoveRight"))),
			IsDown(Bindings.KeyFor(TEXT("MoveLeft"))));
	}

	inline FVector WorldMove(FVector2D Direction, double CameraYaw)
	{
		return FRotator(0.0, CameraYaw, 0.0).RotateVector(FVector(Direction.X, Direction.Y, 0.0));
	}

	inline FVector DodgeHeading(FVector2D Direction, double CameraYaw, const FVector& Facing)
	{
		const FVector Moving = WorldMove(Direction, CameraYaw).GetSafeNormal2D();
		return Moving.IsNearlyZero() ? Facing.GetSafeNormal2D() : Moving;
	}

	inline float FallbackAttackDuration(float HitAt)
	{
		return 2.f * HitAt;
	}
}
