#include "Misc/AutomationTest.h"
#include "Kismet/GameplayStatics.h"
#include "ShardboundGear.h"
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

	// What the player owns survives being written and read again, in a slot of its own.
	const TCHAR* const Slot = TEXT("ShardboundGearTest");
	UShardboundGearSave* Written = NewObject<UShardboundGearSave>();
	Written->Bag.Add(Make(Chance, ERarity::Mythic, 0, 7));
	Written->Worn = { 7, 0, 0, 0 };
	Written->Kills = 3;
	Written->Shards = 12;
	TestTrue(TEXT("gear saves"), UGameplayStatics::SaveGameToSlot(Written, Slot, 0));
	const UShardboundGearSave* Read = Cast<UShardboundGearSave>(UGameplayStatics::LoadGameFromSlot(Slot, 0));
	if (TestNotNull(TEXT("gear loads"), Read) && TestEqual(TEXT("bag kept"), Read->Bag.Num(), 1))
	{
		TestEqual(TEXT("item kept"), Read->Bag[0].Def, Written->Bag[0].Def);
		TestTrue(TEXT("enchantments kept"), Read->Bag[0].Enchants == Written->Bag[0].Enchants);
		TestTrue(TEXT("worn kept"), Read->Worn == Written->Worn);
		TestEqual(TEXT("kills kept"), Read->Kills, 3);
		TestEqual(TEXT("shards kept"), Read->Shards, 12);
	}
	UGameplayStatics::DeleteGameInSlot(Slot, 0);
	return true;
}

#endif
