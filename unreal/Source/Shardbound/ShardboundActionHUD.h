#pragma once

#include "CoreMinimal.h"

namespace ShardboundActionHUD
{
	enum class EState : uint8 { Ready, Recharging, Down };

	inline constexpr int32 Count = 5;

	inline EState State(bool bAlive, bool bReady)
	{
		return !bAlive ? EState::Down : bReady ? EState::Ready : EState::Recharging;
	}

	inline const TCHAR* StateText(EState Value)
	{
		switch (Value)
		{
		case EState::Ready: return TEXT("READY");
		case EState::Recharging: return TEXT("RECHARGING");
		default: return TEXT("DOWN");
		}
	}

	inline const TCHAR* ActionName(int32 HeroIndex, int32 Slot)
	{
		static const TCHAR* const Names[2][Count] = {
			{ TEXT("Lance"), TEXT("Shatterfield"), TEXT("Vault"), TEXT("Starfall"), TEXT("Dodge") },
			{ TEXT("Cleave"), TEXT("Guard"), TEXT("Lunge"), TEXT("Faultline"), TEXT("Dodge") },
		};
		return HeroIndex >= 0 && HeroIndex < 2 && Slot >= 0 && Slot < Count ? Names[HeroIndex][Slot] : TEXT("");
	}

	struct FLayout
	{
		float Scale;
		float Left;
		float Top;
		float CardWidth;
		float CardHeight;
		float Gap;

		float CardLeft(int32 Slot) const { return Left + Slot * (CardWidth + Gap); }
	};

	// Leave room below the action strip for the existing health label and bar.
	inline FLayout Layout(float ScreenWidth, float ScreenHeight)
	{
		constexpr float BaseWidth = 128.f;
		constexpr float BaseHeight = 68.f;
		constexpr float BaseGap = 8.f;
		constexpr float TotalWidth = Count * BaseWidth + (Count - 1) * BaseGap;
		const float PreferredScale = FMath::Clamp(ScreenHeight / 900.f, 0.8f, 1.2f);
		const float Scale = FMath::Min(PreferredScale, FMath::Max(0.f, ScreenWidth - 32.f) / TotalWidth);
		return { Scale, (ScreenWidth - TotalWidth * Scale) * 0.5f, ScreenHeight - 88.f - BaseHeight * Scale,
			BaseWidth * Scale, BaseHeight * Scale, BaseGap * Scale };
	}
}
