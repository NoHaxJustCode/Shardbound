#pragma once

#include "CoreMinimal.h"

/** Canvas HUD dimensions are actual viewport pixels, not physical monitor DPI.
 * Fit a common reference sheet continuously, including high-DPI/4K and narrow windows.
 */
namespace ShardboundHudScale
{
	inline float Fit(float Width, float Height, float ReferenceWidth, float ReferenceHeight)
	{
		if (!FMath::IsFinite(Width) || !FMath::IsFinite(Height) ||
			!FMath::IsFinite(ReferenceWidth) || !FMath::IsFinite(ReferenceHeight) ||
			Width <= 0.f || Height <= 0.f || ReferenceWidth <= 0.f || ReferenceHeight <= 0.f)
		{
			return 0.f;
		}
		return FMath::Min(Width / ReferenceWidth, Height / ReferenceHeight);
	}

	// At 1600x900 this is 1. At 3840x2160 it is 2.4, without a small-pixel cap.
	inline float Viewport(float Width, float Height)
	{
		return Fit(Width, Height, 1280.f, 900.f);
	}

	// Width must be measured at DesiredScale. Return a uniform, shrink-only fit.
	inline float FitText(float DesiredScale, float MeasuredWidth, float AvailableWidth)
	{
		if (!FMath::IsFinite(DesiredScale) || !FMath::IsFinite(MeasuredWidth) ||
			!FMath::IsFinite(AvailableWidth) || DesiredScale <= 0.f || AvailableWidth <= 0.f)
		{
			return 0.f;
		}
		return MeasuredWidth > AvailableWidth ? DesiredScale * AvailableWidth / MeasuredWidth : DesiredScale;
	}
}
