#include "ShardboundGearUI.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "GameFramework/HUD.h"
#include "ShardboundCharacter.h"
#include "ShardboundGear.h"
#include "ShardboundHudScale.h"

using namespace ShardboundLoot;

namespace
{
	enum class EDo : uint8 { Select, Equip, Salvage, Inscribe, Protect, Boost };

	struct FButton
	{
		FBox2D Box;
		FString Words;
		FColor Colour;
		EDo Do;
		int32 Id;
		bool bLit;
	};

	// The screen is laid out on a 1200 x 720 sheet in the middle, scaled with the window.
	struct FSheet
	{
		float Scale;
		FVector2D Origin;
		explicit FSheet(FVector2D Screen)
		{
			Scale = ShardboundHudScale::Fit(Screen.X, Screen.Y, 1280.f, 800.f);
			Origin = (Screen - FVector2D(1200.0, 720.0) * Scale) * 0.5;
		}
		FBox2D Box(float X, float Y, float W, float H) const
		{
			const FVector2D Min = Origin + FVector2D(X, Y) * Scale;
			return FBox2D(Min, Min + FVector2D(W, H) * Scale);
		}
	};

	/** The bag as listed: best first. */
	TArray<FGearItem> Sorted(const UShardboundGear& Gear)
	{
		TArray<FGearItem> Items = Gear.Data().Bag;
		Items.Sort([](const FGearItem& A, const FGearItem& B)
		{
			const ERarity Left = Defs()[A.Def].Rarity, Right = Defs()[B.Def].Rarity;
			return Left != Right ? Left > Right : A.Def != B.Def ? A.Def < B.Def : A.Id < B.Id;
		});
		return Items;
	}

	TArray<FButton> Buttons(const UShardboundGear& Gear, const ShardboundGearUI::FState& State, const FSheet& Sheet)
	{
		TArray<FButton> All;
		const TArray<FGearItem> Items = Sorted(Gear);
		for (int32 I = 0; I < Items.Num(); ++I)
		{
			const FDef& Def = Defs()[Items[I].Def];
			const FString Words = (Gear.IsWorn(Items[I].Id) ? TEXT("* ") : TEXT("")) + FString(Def.Name);
			All.Add({ Sheet.Box(30.f + (I % 2) * 245.f, 90.f + (I / 2) * 40.f, 235.f, 34.f), Words, RarityColour(Def.Rarity), EDo::Select, Items[I].Id, State.Selected == Items[I].Id });
		}
		const FGearItem* Item = Gear.Find(State.Selected);
		if (!Item)
		{
			return All;
		}
		const FDef& Def = Defs()[Item->Def];
		const auto Add = [&All, &Sheet](float X, float Y, float W, const FString& Words, EDo Do, bool bLit)
		{
			All.Add({ Sheet.Box(X, Y, W, 40.f), Words, FColor::White, Do, 0, bLit });
		};
		Add(560.f, 540.f, 200.f, Gear.IsWorn(Item->Id) ? TEXT("Take off") : TEXT("Equip"), EDo::Equip, false);
		if (!Gear.IsWorn(Item->Id))
		{
			Add(775.f, 540.f, 220.f, FString::Printf(TEXT("Salvage (+%d)"), Salvage(Def.Rarity)), EDo::Salvage, false);
		}
		if (Def.Slot == ESlot::Weapon && Item->Enchants.Num() < Capacity(Def.Rarity))
		{
			const int32 Cost = 5 + (State.bBoost ? BoostCost : 0);
			Add(560.f, 595.f, 435.f, FString::Printf(TEXT("Inscribe: %d%% success, %d shards"),
				FMath::RoundToInt(InscribeChance(Def.Rarity, State.bBoost) * 100.f), Cost), EDo::Inscribe, Gear.Data().Shards >= Cost);
			Add(560.f, 650.f, 260.f, FString::Printf(TEXT("Protection rune: %s"), State.bProtect && Gear.Data().Runes > 0 ? TEXT("on") : TEXT("off")), EDo::Protect, State.bProtect && Gear.Data().Runes > 0);
			Add(835.f, 650.f, 260.f, FString::Printf(TEXT("+20%% for %d more: %s"), BoostCost, State.bBoost ? TEXT("on") : TEXT("off")), EDo::Boost, State.bBoost);
		}
		return All;
	}

	// Glass panels, as in the approved interface: dark, see-through, with a bright upper rim.
	void Panel(AHUD& HUD, const FBox2D& Box, const FLinearColor& Rim, float Fill, float Scale)
	{
		const FVector2D Size = Box.GetSize();
		HUD.DrawRect(FLinearColor(0.035f, 0.055f, 0.085f, Fill), Box.Min.X, Box.Min.Y, Size.X, Size.Y);
		HUD.DrawRect(FLinearColor(0.22f, 0.3f, 0.39f, 0.25f), Box.Min.X, Box.Min.Y, Size.X, FMath::Min(Size.Y * 0.35, 48.0 * Scale));
		HUD.DrawRect(Rim, Box.Min.X, Box.Min.Y, Size.X, 2.f * Scale);
	}

	void FitWords(AHUD& HUD, const FString& Text, const FLinearColor& Colour, float X, float Y, float Size, float Available)
	{
		float Width = 0.f, Height = 0.f;
		HUD.GetTextSize(Text, Width, Height, GEngine->GetMediumFont(), Size);
		const float Fit = ShardboundHudScale::FitText(Size, Width, Available);
		if (Fit > 0.f)
		{
			HUD.DrawText(Text, Colour, X, Y, GEngine->GetMediumFont(), Fit);
		}
	}

	void Words(AHUD& HUD, const FSheet& Sheet, float X, float Y, const FString& Text, const FColor& Colour, float Size = 1.f, float Width = 0.f)
	{
		const FVector2D At = Sheet.Origin + FVector2D(X, Y) * Sheet.Scale;
		// ReinterpretAsLinear keeps the colour as it was written. Fit within sheet, or supplied column.
		FitWords(HUD, Text, Colour.ReinterpretAsLinear(), At.X, At.Y, Size * 1.25f * Sheet.Scale,
			(Width > 0.f ? Width : 1170.f - X) * Sheet.Scale);
	}
}

void ShardboundGearUI::Draw(AHUD& HUD, UCanvas& Canvas, const UShardboundGear& Gear, const FState& State)
{
	const FSheet Sheet(FVector2D(Canvas.ClipX, Canvas.ClipY));
	if (!GEngine || Sheet.Scale <= 0.f) { return; }
	Panel(HUD, Sheet.Box(0.f, 0.f, 1200.f, 720.f), FLinearColor(0.6f, 0.8f, 0.95f, 0.6f), 0.9f, Sheet.Scale);
	const UShardboundGearSave& Data = Gear.Data();
	Words(HUD, Sheet, 30.f, 24.f, TEXT("GEAR"), FColor::White, 1.7f, 120.f);
	Words(HUD, Sheet, 160.f, 34.f, FString::Printf(TEXT("%d of %d in the bag     Shards: %d     Protection runes: %d"),
		Data.Bag.Num(), BagSize, Data.Shards, Data.Runes), FColor(200, 208, 222), 1.f, 690.f);
	Words(HUD, Sheet, 860.f, 34.f, TEXT("I or Esc: close"), FColor(150, 160, 180));
	if (Data.Bag.IsEmpty())
	{
		Words(HUD, Sheet, 30.f, 100.f, TEXT("Nothing yet. Beat the stone guardian for gear."), FColor(200, 208, 222), 1.f, 490.f);
	}

	const FGearItem* Item = Gear.Find(State.Selected);
	if (Item)
	{
		const FDef& Def = Defs()[Item->Def];
		const ERarity Rarity = Def.Rarity;
		const FColor Colour = RarityColour(Rarity);
		Words(HUD, Sheet, 560.f, 90.f, Def.Name, Colour, 1.6f);
		const TCHAR* Kind = Def.Slot == ESlot::Mantle ? TEXT("mantle") : Def.Slot == ESlot::Charm ? TEXT("charm") : Def.Hero == 0 ? TEXT("spear, Mira") : TEXT("sword, Cael");
		Words(HUD, Sheet, 560.f, 135.f, FString::Printf(TEXT("%s %s"), RarityName(Rarity), Kind), Colour);
		float Y = 180.f;
		const auto Line = [&](const FString& Text, const FColor& Ink)
		{
			Words(HUD, Sheet, 560.f, Y, Text, Ink);
			Y += 32.f;
		};
		if (Def.Slot == ESlot::Weapon)
		{
			Line(FString::Printf(TEXT("Damage x%.2f"), WeaponDamage(Rarity)), FColor::White);
			static const TCHAR* const Does[] = { TEXT(""), TEXT("Every 3rd hit: a thorn strike"), TEXT("Every 4th hit: a tidal burst"),
				TEXT("Every 3rd hit: lightning"), TEXT("Every 4th hit: a pillar of sunfire"), TEXT("Abilities call down crystal blades") };
			if (Def.Signature != ESignature::None)
			{
				Line(Does[static_cast<int32>(Def.Signature)], Colour);
			}
			Y += 10.f;
			Line(FString::Printf(TEXT("Enchantments %d of %d"), Item->Enchants.Num(), Capacity(Rarity)), FColor(150, 160, 180));
			for (const uint8 Which : Item->Enchants)
			{
				Line(FString::Printf(TEXT("%s: %s"), Enchant(Which).Name, Enchant(Which).Words), FColor(225, 232, 245));
			}
			if (Item->Enchants.Num() < Capacity(Rarity))
			{
				const bool bSafe = State.bProtect && Data.Runes > 0;
				Words(HUD, Sheet, 560.f, 505.f, bSafe ? FString(TEXT("If it fails, the rune keeps the weapon safe."))
					: FString::Printf(TEXT("If it fails, %d%% chance the weapon breaks."), FMath::RoundToInt(BreakChance(Rarity) * 100.f)),
					bSafe ? FColor(125, 255, 138) : FColor(255, 140, 110));
			}
		}
		else if (Def.Slot == ESlot::Mantle)
		{
			Line(FString::Printf(TEXT("+%d health"), FMath::RoundToInt(MantleHealth(Rarity))), FColor::White);
			Line(FString::Printf(TEXT("Stops %d%% of each blow"), FMath::RoundToInt(MantleGuard(Rarity) * 100.f)), FColor::White);
		}
		else
		{
			Line(FString::Printf(TEXT("Abilities ready %d%% sooner"), FMath::RoundToInt(CharmHaste(Rarity) * 100.f)), FColor::White);
		}
	}
	else
	{
		Words(HUD, Sheet, 560.f, 100.f, TEXT("Click a piece to see it."), FColor(150, 160, 180));
		float Y = 160.f;
		Words(HUD, Sheet, 560.f, Y, FString::Printf(TEXT("Guardian level %d. Drop chances:"), Gear.Tier()), FColor(200, 208, 222));
		const TStaticArray<float, RarityCount> Odds = ShardboundLoot::Odds(Gear.Tier());
		for (int32 I = RarityCount - 1; I >= 0; --I)
		{
			const ERarity Rarity = static_cast<ERarity>(I);
			Words(HUD, Sheet, 560.f, Y += 34.f, FString::Printf(TEXT("%s  %.1f%%"), RarityName(Rarity), Odds[I] * 100.f), RarityColour(Rarity));
		}
		Words(HUD, Sheet, 560.f, Y + 50.f, FString::Printf(TEXT("Epic or better is certain within %d drops."),
			FMath::Max(1, Pity + 1 - Data.SinceEpic)), FColor(200, 208, 222));
	}

	for (const FButton& Button : Buttons(Gear, State, Sheet))
	{
		const FLinearColor Ink = Button.Colour.ReinterpretAsLinear();
		Panel(HUD, Button.Box, Button.bLit ? Ink : FLinearColor(Ink.R, Ink.G, Ink.B, 0.35f), Button.bLit ? 0.98f : 0.75f, Sheet.Scale);
		FitWords(HUD, Button.Words, Ink, Button.Box.Min.X + 10.f * Sheet.Scale, Button.Box.Min.Y + 8.f * Sheet.Scale,
			1.15f * Sheet.Scale, Button.Box.GetSize().X - 20.f * Sheet.Scale);
	}
}

void ShardboundGearUI::Click(UShardboundGear& Gear, FState& State, FVector2D Mouse, FVector2D Screen)
{
	const FSheet Sheet(Screen);
	if (Sheet.Scale <= 0.f) { return; }
	for (const FButton& Button : Buttons(Gear, State, Sheet))
	{
		if (!Button.Box.IsInside(Mouse))
		{
			continue;
		}
		switch (Button.Do)
		{
		case EDo::Select: State.Selected = Button.Id; break;
		case EDo::Equip: Gear.Equip(State.Selected); break;
		case EDo::Salvage: Gear.Salvage(State.Selected); State.Selected = 0; break;
		case EDo::Inscribe: Gear.Inscribe(State.Selected, State.bProtect, State.bBoost); break;
		case EDo::Protect: State.bProtect = !State.bProtect; break;
		case EDo::Boost: State.bBoost = !State.bBoost; break;
		}
		return;
	}
}

void ShardboundGearUI::DrawNews(AHUD& HUD, UCanvas& Canvas, const UShardboundGear& Gear)
{
	if (!GEngine || !Gear.HasNews())
	{
		return;
	}
	const float Scale = ShardboundHudScale::Fit(Canvas.ClipX, Canvas.ClipY, 1280.f, 800.f);
	if (Scale <= 0.f) { return; }
	float Width = 0.f;
	float Height = 0.f;
	const float PreferredScale = 1.4f * Scale;
	HUD.GetTextSize(Gear.News(), Width, Height, GEngine->GetMediumFont(), PreferredScale);
	const float TextScale = ShardboundHudScale::FitText(PreferredScale, Width, Canvas.ClipX - 48.f * Scale);
	Width *= TextScale / PreferredScale;
	Height *= TextScale / PreferredScale;
	const float X = (Canvas.ClipX - Width) * 0.5f;
	const float Y = Canvas.ClipY * 0.17f;
	Panel(HUD, FBox2D(FVector2D(X - 16.f * Scale, Y - 8.f * Scale), FVector2D(X + Width + 16.f * Scale, Y + Height + 8.f * Scale)),
		Gear.NewsColour().ReinterpretAsLinear(), 0.8f, Scale);
	HUD.DrawText(Gear.News(), Gear.NewsColour().ReinterpretAsLinear(), X, Y, GEngine->GetMediumFont(), TextScale);
}
