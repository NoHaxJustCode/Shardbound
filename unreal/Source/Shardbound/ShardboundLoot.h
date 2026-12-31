#pragma once

#include "CoreMinimal.h"
#include "ShardboundLoot.generated.h"

/** One piece of gear the player owns. Only what was rolled is stored; the rest comes from the tables below. */
USTRUCT()
struct FGearItem
{
	GENERATED_BODY()

	UPROPERTY()
	int32 Id = 0;

	/** Index into ShardboundLoot::Defs. Append to that table only, or old saves change. */
	UPROPERTY()
	int32 Def = 0;

	/** Indices into ShardboundLoot::Enchants. */
	UPROPERTY()
	TArray<uint8> Enchants;
};

/** The loot rules. Pure data and arithmetic, so that they can be tested without a game. Numbers are provisional. */
namespace ShardboundLoot
{
	enum class ERarity : uint8 { Common, Uncommon, Rare, Epic, Legendary, Mythic };
	enum class ESlot : uint8 { Weapon, Mantle, Charm };
	/** What a weapon does by itself, on top of its enchantments. */
	enum class ESignature : uint8 { None, Thorns, Tide, Storm, Sunfire, Shards };
	enum EEnchant : uint8
	{
		Frostbite, Emberbrand, Stormcall, FracturedSecond, Leech, Executioner, FirstCut, Spellweaver,
		BorrowedTime, QuickStep, Bulwark, EnchantCount
	};

	constexpr int32 RarityCount = 6;
	constexpr int32 MaxTier = 10;
	constexpr int32 BagSize = 28;
	/** A drop is at least Epic once this many guardians have fallen without one. */
	constexpr int32 Pity = 10;
	constexpr int32 BoostCost = 10;

	struct FDef
	{
		const TCHAR* Name;
		ESlot Slot;
		ERarity Rarity;
		/** 0 Mira, 1 Cael, -1 either. */
		int32 Hero;
		ESignature Signature;
	};

	inline const TArray<FDef>& Defs()
	{
		using R = ERarity;
		using S = ESignature;
		static const TArray<FDef> Table = {
			{ TEXT("Traveller's Spear"), ESlot::Weapon, R::Common, 0, S::None },
			{ TEXT("Thornreed"), ESlot::Weapon, R::Uncommon, 0, S::Thorns },
			{ TEXT("Tidefang"), ESlot::Weapon, R::Rare, 0, S::Tide },
			{ TEXT("Stormpiercer"), ESlot::Weapon, R::Epic, 0, S::Storm },
			{ TEXT("Dawnlance"), ESlot::Weapon, R::Legendary, 0, S::Sunfire },
			{ TEXT("Heartsplinter"), ESlot::Weapon, R::Mythic, 0, S::Shards },
			{ TEXT("Traveller's Blade"), ESlot::Weapon, R::Common, 1, S::None },
			{ TEXT("Greenedge"), ESlot::Weapon, R::Uncommon, 1, S::Thorns },
			{ TEXT("Tidecleaver"), ESlot::Weapon, R::Rare, 1, S::Tide },
			{ TEXT("Riftblade"), ESlot::Weapon, R::Epic, 1, S::Storm },
			{ TEXT("Sunsworn"), ESlot::Weapon, R::Legendary, 1, S::Sunfire },
			{ TEXT("Worldsplitter"), ESlot::Weapon, R::Mythic, 1, S::Shards },
			{ TEXT("Road Guards"), ESlot::Mantle, R::Uncommon, -1, S::None },
			{ TEXT("Rimeplate"), ESlot::Mantle, R::Rare, -1, S::None },
			{ TEXT("Stormshard Mantle"), ESlot::Mantle, R::Epic, -1, S::None },
			{ TEXT("Sunwheel Mantle"), ESlot::Mantle, R::Legendary, -1, S::None },
			{ TEXT("Wings of the Sundering"), ESlot::Mantle, R::Mythic, -1, S::None },
			{ TEXT("Moss Charm"), ESlot::Charm, R::Uncommon, -1, S::None },
			{ TEXT("Tide Charm"), ESlot::Charm, R::Rare, -1, S::None },
			{ TEXT("Storm Charm"), ESlot::Charm, R::Epic, -1, S::None },
			{ TEXT("Sun Charm"), ESlot::Charm, R::Legendary, -1, S::None },
			{ TEXT("Sundered Heart"), ESlot::Charm, R::Mythic, -1, S::None },
		};
		return Table;
	}

	inline const TCHAR* RarityName(ERarity Rarity)
	{
		static const TCHAR* const Names[] = { TEXT("Common"), TEXT("Uncommon"), TEXT("Rare"), TEXT("Epic"), TEXT("Legendary"), TEXT("Mythic") };
		return Names[static_cast<int32>(Rarity)];
	}

	/** The same colours as the glowing parts in tools/art3d/gear/make_gear.py. */
	inline FColor RarityColour(ERarity Rarity)
	{
		static const FColor Colours[] = { FColor(214, 219, 228), FColor(125, 255, 138), FColor(89, 200, 255), FColor(194, 123, 255), FColor(255, 179, 59), FColor(255, 79, 123) };
		return Colours[static_cast<int32>(Rarity)];
	}

	struct FEnchantDef
	{
		const TCHAR* Name;
		const TCHAR* Words;
		/** Chance that inscribing it works. */
		float Chance;
	};

	inline const FEnchantDef& Enchant(int32 Index)
	{
		static const FEnchantDef Table[EnchantCount] = {
			{ TEXT("Frostbite"), TEXT("Hits slow the enemy"), 0.7f },
			{ TEXT("Emberbrand"), TEXT("Hits set the enemy burning"), 0.6f },
			{ TEXT("Stormcall"), TEXT("Every 4th hit calls lightning"), 0.5f },
			{ TEXT("Fractured Second"), TEXT("Every 3rd hit strikes again"), 0.6f },
			{ TEXT("Leech"), TEXT("Hits give back health"), 0.5f },
			{ TEXT("Executioner"), TEXT("More damage to a badly hurt enemy"), 0.7f },
			{ TEXT("First Cut"), TEXT("More damage to a fresh enemy"), 0.8f },
			{ TEXT("Spellweaver"), TEXT("Switching attack and ability hits harder"), 0.5f },
			{ TEXT("Borrowed Time"), TEXT("Dodging shortens cooldowns"), 0.6f },
			{ TEXT("Quick Step"), TEXT("Dodging heals"), 0.8f },
			{ TEXT("Bulwark"), TEXT("Abilities raise a shield"), 0.6f },
		};
		return Table[FMath::Clamp(Index, 0, EnchantCount - 1)];
	}

	/** How much stronger an enchantment is on better gear. */
	inline float EnchantPower(ERarity Rarity) { return 0.8f + 0.2f * static_cast<int32>(Rarity); }
	/** Enchantments a fresh drop carries. */
	inline int32 RolledEnchants(ERarity Rarity) { static const int32 Count[] = { 0, 1, 1, 2, 2, 3 }; return Count[static_cast<int32>(Rarity)]; }
	/** The most it can hold after inscribing. */
	inline int32 Capacity(ERarity Rarity) { static const int32 Count[] = { 1, 2, 2, 3, 3, 4 }; return Count[static_cast<int32>(Rarity)]; }

	inline float WeaponDamage(ERarity Rarity) { static const float Factor[] = { 1.f, 1.15f, 1.3f, 1.5f, 1.75f, 2.1f }; return Factor[static_cast<int32>(Rarity)]; }
	inline float MantleHealth(ERarity Rarity) { static const float Extra[] = { 0.f, 10.f, 20.f, 35.f, 50.f, 75.f }; return Extra[static_cast<int32>(Rarity)]; }
	/** Part of each blow that a mantle stops. */
	inline float MantleGuard(ERarity Rarity) { static const float Part[] = { 0.f, 0.03f, 0.06f, 0.1f, 0.14f, 0.2f }; return Part[static_cast<int32>(Rarity)]; }
	/** Part of each ability cooldown that a charm takes away. */
	inline float CharmHaste(ERarity Rarity) { static const float Part[] = { 0.f, 0.05f, 0.08f, 0.12f, 0.17f, 0.25f }; return Part[static_cast<int32>(Rarity)]; }

	/** The guardian rises stronger after each defeat, and drops better gear. */
	inline float TierHealth(int32 Tier) { return 1.f + 0.3f * Tier; }
	inline float TierDamage(int32 Tier) { return 1.f + 0.08f * Tier; }

	/** Chances of each rarity, adding up to 1. */
	inline TStaticArray<float, RarityCount> Odds(int32 Tier)
	{
		const float T = static_cast<float>(FMath::Clamp(Tier, 0, MaxTier));
		TStaticArray<float, RarityCount> Weight;
		const float Base[] = { 45.f, 30.f, 16.f, 7.f, 1.7f, 0.3f };
		const float Grow[] = { -0.07f, -0.03f, 0.05f, 0.2f, 0.3f, 0.4f };
		float Sum = 0.f;
		for (int32 I = 0; I < RarityCount; ++I)
		{
			Weight[I] = Base[I] * (1.f + Grow[I] * T);
			Sum += Weight[I];
		}
		for (float& Value : Weight)
		{
			Value /= Sum;
		}
		return Weight;
	}

	inline ERarity RollRarity(FRandomStream& Chance, int32 Tier, int32 SinceEpic)
	{
		const TStaticArray<float, RarityCount> Weight = Odds(Tier);
		float Draw = Chance.FRand();
		int32 Picked = 0;
		while (Picked < RarityCount - 1 && Draw >= Weight[Picked])
		{
			Draw -= Weight[Picked++];
		}
		if (SinceEpic >= Pity)
		{
			Picked = FMath::Max(Picked, static_cast<int32>(ERarity::Epic));
		}
		return static_cast<ERarity>(Picked);
	}

	/** Adds one enchantment the item does not have yet. */
	inline bool AddEnchant(FRandomStream& Chance, TArray<uint8>& Have)
	{
		TArray<uint8> Open;
		for (uint8 I = 0; I < EnchantCount; ++I)
		{
			if (!Have.Contains(I))
			{
				Open.Add(I);
			}
		}
		if (Open.IsEmpty())
		{
			return false;
		}
		Have.Add(Open[Chance.RandRange(0, Open.Num() - 1)]);
		return true;
	}

	/** A new drop of the given rarity; weapons are mostly for the hero being played. */
	inline FGearItem Make(FRandomStream& Chance, ERarity Rarity, int32 Hero, int32 Id)
	{
		const int32 For = Chance.FRand() < 0.75f ? Hero : 1 - Hero;
		TArray<int32> Fit;
		for (int32 I = 0; I < Defs().Num(); ++I)
		{
			const FDef& Def = Defs()[I];
			if (Def.Rarity == Rarity && (Def.Hero < 0 || Def.Hero == For))
			{
				Fit.Add(I);
			}
		}
		FGearItem Item;
		Item.Id = Id;
		Item.Def = Fit[Chance.RandRange(0, Fit.Num() - 1)];
		for (int32 I = 0; I < RolledEnchants(Rarity); ++I)
		{
			AddEnchant(Chance, Item.Enchants);
		}
		return Item;
	}

	inline int32 Salvage(ERarity Rarity) { static const int32 Shards[] = { 1, 2, 4, 8, 16, 40 }; return Shards[static_cast<int32>(Rarity)]; }
	/** Chance that a failed inscription destroys the gear (owner rule D031). */
	inline float BreakChance(ERarity Rarity) { static const float Part[] = { 0.1f, 0.2f, 0.3f, 0.4f, 0.5f, 0.5f }; return Part[static_cast<int32>(Rarity)]; }
	/** Chance that inscribing works; shown to the player before they commit. */
	inline float InscribeChance(ERarity Rarity, bool bBoost)
	{
		static const float Part[] = { 0.8f, 0.7f, 0.6f, 0.5f, 0.4f, 0.3f };
		return FMath::Min(0.95f, Part[static_cast<int32>(Rarity)] + (bBoost ? 0.2f : 0.f));
	}

	enum class EInscribed : uint8 { Success, Failed, Destroyed };

	inline EInscribed RollInscribe(FRandomStream& Chance, ERarity Rarity, bool bBoost, bool bProtected)
	{
		if (Chance.FRand() < InscribeChance(Rarity, bBoost))
		{
			return EInscribed::Success;
		}
		return !bProtected && Chance.FRand() < BreakChance(Rarity) ? EInscribed::Destroyed : EInscribed::Failed;
	}
}
