#include "Misc/AutomationTest.h"
#include "ShardboundLoot.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundLootTest, "Shardbound.Loot.Rules",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundLootTest::RunTest(const FString&)
{
	using namespace ShardboundLoot;
	for (int32 Tier = 0; Tier <= MaxTier; ++Tier)
	{
		float Sum = 0.f;
		for (const float Part : Odds(Tier))
		{
			TestTrue(TEXT("every rarity can drop"), Part > 0.f);
			Sum += Part;
		}
		TestTrue(TEXT("odds add up"), FMath::IsNearlyEqual(Sum, 1.f, 0.001f));
	}
	TestTrue(TEXT("higher tiers give more Mythic"), Odds(MaxTier)[5] > Odds(0)[5]);

	FRandomStream Chance(5);
	for (int32 I = 0; I < 300; ++I)
	{
		const ERarity Rarity = RollRarity(Chance, I % 11, 0);
		const int32 Hero = I % 2;
		const FGearItem Item = Make(Chance, Rarity, Hero, I);
		const FDef& Def = Defs()[Item.Def];
		TestTrue(TEXT("drop has the rolled rarity"), Def.Rarity == Rarity);
		TestEqual(TEXT("drop has its enchantments"), Item.Enchants.Num(), RolledEnchants(Rarity));
		TestEqual(TEXT("no enchantment twice"), TSet<uint8>(Item.Enchants).Num(), Item.Enchants.Num());
		TestTrue(TEXT("room to inscribe"), RolledEnchants(Rarity) < Capacity(Rarity));
		TestTrue(TEXT("pity gives Epic or better"), RollRarity(Chance, 0, Pity) >= ERarity::Epic);
		TestTrue(TEXT("protected gear is never destroyed"), RollInscribe(Chance, Rarity, false, true) != EInscribed::Destroyed);
	}
	return true;
}

#endif
