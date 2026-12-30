#include "ShardboundCombatIntent.h"
#include "ShardboundCharacter.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundDodgeIntentTest, "Shardbound.Combat.DodgeIntent",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundDodgeIntentTest::RunTest(const FString& Parameters)
{
	using namespace ShardboundCombatIntent;
	const FVector Facing = FVector::ForwardVector;
	TestTrue(TEXT("First-frame back dodges backward"), DodgeHeading(DigitalMove(false, true, false, false), 0.0, Facing).Equals(-Facing));
	TestTrue(TEXT("Forward supersedes a previous back input"), DodgeHeading(DigitalMove(true, false, false, false), 0.0, -Facing).Equals(Facing));
	TestTrue(TEXT("Right uses current camera yaw"), DodgeHeading(DigitalMove(false, false, true, false), 90.0, Facing).Equals(-Facing));
	const FVector Diagonal = DodgeHeading(DigitalMove(false, true, true, false), 0.0, Facing);
	TestTrue(TEXT("Back-right has correct normalized direction"), Diagonal.Equals(FVector(-1.0, 1.0, 0.0).GetSafeNormal2D()));
	TestTrue(TEXT("Diagonal rolls do not gain speed"), FMath::IsNearlyEqual(Diagonal.Size(), 1.0));
	UShardboundKeyBindings* Bindings = NewObject<UShardboundKeyBindings>();
	TestTrue(TEXT("A new digital move key can be bound"), Bindings->Rebind(TEXT("MoveBack"), EKeys::P, false));
	const FVector2D Remapped = ReadDigitalMove(*Bindings, [](const FKey& Key) { return Key == EKeys::P; });
	TestTrue(TEXT("Remapped back key produces back intent"), Remapped.Equals(FVector2D(-1.0, 0.0)));
	TestTrue(TEXT("Opposed input cancels"), DigitalMove(true, true, true, true).IsNearlyZero());
	TestTrue(TEXT("No movement falls back to aim/facing"), DodgeHeading(DigitalMove(false, false, false, false), 90.0, Facing).Equals(Facing));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundFallbackRecoveryTest, "Shardbound.Combat.FallbackAttackRecovery",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundFallbackRecoveryTest::RunTest(const FString& Parameters)
{
	for (int32 Hero = 0; Hero < AShardboundCharacter::HeroCount; ++Hero)
	{
		const float HitAt = AShardboundCharacter::Kit(Hero).HitAt;
		const float Recovery = ShardboundCombatIntent::FallbackAttackDuration(HitAt);
		TestTrue(TEXT("Placeholder attack keeps positive wind-up for each kit"), HitAt > 0.f);
		TestTrue(TEXT("Placeholder recovery lasts beyond hit time"), Recovery > HitAt);
	}
	return true;
}
#endif
