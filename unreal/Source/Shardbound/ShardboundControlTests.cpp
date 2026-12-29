#include "ShardboundKeyBindings.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"
#include "UObject/UObjectGlobals.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundControlEligibilityTest,
	"Shardbound.Controls.KeyEligibility", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundControlEligibilityTest::RunTest(const FString& Parameters)
{
	for (const FShardboundKeyBinding& Binding : UShardboundKeyBindings::Defaults())
	{
		TestTrue(*FString::Printf(TEXT("Default %s is assignable"), *Binding.Action.ToString()),
			UShardboundKeyBindings::IsAssignableKey(Binding.Key));
	}
	TestTrue(TEXT("Left Shift is assignable"), UShardboundKeyBindings::IsAssignableKey(EKeys::LeftShift));
	for (const FKey& Key : { EKeys::Escape, EKeys::Tab, EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five,
		EKeys::MouseX, EKeys::Mouse2D, EKeys::Gamepad_LeftTriggerAxis, EKeys::AnyKey, EKeys::Invalid })
	{
		TestFalse(*FString::Printf(TEXT("Reject %s"), *Key.ToString()), UShardboundKeyBindings::IsAssignableKey(Key));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundControlResolveTest,
	"Shardbound.Controls.ResolveSavedBindings", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundControlResolveTest::RunTest(const FString& Parameters)
{
	const TArray<FShardboundKeyBinding> Saved = {
		{ TEXT("Dodge"), EKeys::Escape }, // Invalid menu shortcut must be ignored.
		{ TEXT("NotAnAction"), EKeys::LeftShift }, // Unknown action must not reserve the key.
		{ TEXT("Dodge"), EKeys::LeftShift }, // First valid entry wins.
		{ TEXT("Ability1"), EKeys::E }, { TEXT("Ability2"), EKeys::R }, { TEXT("Ability3"), EKeys::Q },
		{ TEXT("Attack"), EKeys::LeftShift }, // Duplicate key cannot steal the valid Dodge override.
		{ TEXT("Dodge"), EKeys::T }, // Duplicate action ignored.
	};
	const TArray<FShardboundKeyBinding> Resolved = UShardboundKeyBindings::Resolve(Saved);
	const auto KeyFor = [&Resolved](FName Name)
	{
		const FShardboundKeyBinding* Found = Resolved.FindByPredicate([Name](const FShardboundKeyBinding& Entry) { return Entry.Action == Name; });
		return Found ? Found->Key : EKeys::Invalid;
	};
	TestEqual(TEXT("All known actions are preserved"), Resolved.Num(), UShardboundKeyBindings::Defaults().Num());
	TSet<FKey> Keys;
	for (const FShardboundKeyBinding& Binding : Resolved)
	{
		TestTrue(TEXT("Valid resolved key"), UShardboundKeyBindings::IsAssignableKey(Binding.Key));
		Keys.Add(Binding.Key);
	}
	TestEqual(TEXT("No duplicate effective keys"), Keys.Num(), Resolved.Num());
	TestTrue(TEXT("Dodge kept usable override"), KeyFor(TEXT("Dodge")) == EKeys::LeftShift);
	TestTrue(TEXT("Attack kept original after duplicate"), KeyFor(TEXT("Attack")) == EKeys::LeftMouseButton);
	TestTrue(TEXT("Three-way swap survives reload"), KeyFor(TEXT("Ability1")) == EKeys::E
		&& KeyFor(TEXT("Ability2")) == EKeys::R && KeyFor(TEXT("Ability3")) == EKeys::Q);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundControlSwapTest,
	"Shardbound.Controls.RebindWithoutSaving", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundControlSwapTest::RunTest(const FString& Parameters)
{
	// A transient config object and bPersist=false keep the player's saved preferences untouched.
	UShardboundKeyBindings* Bindings = NewObject<UShardboundKeyBindings>(GetTransientPackage());
	const FKey OriginalDodge = Bindings->KeyFor(TEXT("Dodge"));
	const FKey OriginalAttack = Bindings->KeyFor(TEXT("Attack"));
	TestFalse(TEXT("Reserved input rejected"), Bindings->Rebind(TEXT("Dodge"), EKeys::Tab, false));
	TestFalse(TEXT("Unknown action rejected"), Bindings->Rebind(TEXT("NotAnAction"), EKeys::LeftShift, false));
	TestTrue(TEXT("Rejected bind doesn't change existing map"), Bindings->KeyFor(TEXT("Dodge")) == OriginalDodge);
	TestTrue(TEXT("Conflicting valid key swaps"), Bindings->Rebind(TEXT("Dodge"), OriginalAttack, false));
	TestTrue(TEXT("New Dodge key"), Bindings->KeyFor(TEXT("Dodge")) == OriginalAttack);
	TestTrue(TEXT("Previous owner gets old Dodge key"), Bindings->KeyFor(TEXT("Attack")) == OriginalDodge);
	return true;
}
#endif
