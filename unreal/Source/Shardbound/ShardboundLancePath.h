#pragma once

#include "CoreMinimal.h"

/** Geometry/state shared by the simulation and the visual bolt, fixed at the wind-up release. */
class FShardboundLancePath
{
public:
	static constexpr float MaxRange = 900.f;
	static constexpr float Speed = 3600.f;
	static constexpr float Radius = 24.f;

	FShardboundLancePath(const FVector& Start, const FVector& Forward)
		: Origin(Start), Direction(Forward.GetSafeNormal2D()) {}

	const FVector& GetOrigin() const { return Origin; }
	const FVector& GetDirection() const { return Direction; }
	float GetDistance() const { return Distance; }
	bool IsFinished() const { return bFinished; }
	bool IsCancelled() const { return bCancelled; }
	FVector PointAt(float Along) const { return Origin + Direction * Along; }
	FVector GetHead() const { return PointAt(Distance); }

	float NextDistance(float DeltaTime) const
	{
		return bFinished ? Distance : FMath::Min(MaxRange, Distance + FMath::Max(0.f, DeltaTime) * Speed);
	}

	/** CollisionFraction is the sweep's time of impact in the current travelled interval. */
	void Advance(float Next, float CollisionFraction, bool bBlocked)
	{
		if (bFinished)
		{
			return;
		}
		Distance = FMath::Lerp(Distance, FMath::Clamp(Next, Distance, MaxRange), FMath::Clamp(CollisionFraction, 0.f, 1.f));
		bFinished = bBlocked || Distance >= MaxRange;
	}

	void Cancel() { bCancelled = bFinished = true; }

private:
	const FVector Origin;
	const FVector Direction;
	float Distance = 0.f;
	bool bFinished = false;
	bool bCancelled = false;
};
