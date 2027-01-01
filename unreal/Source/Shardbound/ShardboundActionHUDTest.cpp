#include "ShardboundActionHUD.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundActionHUDTest, "Shardbound.HUD.ActionStrip", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundActionHUDTest::RunTest(const FString& Parameters)
{
	using namespace ShardboundActionHUD;
	TestEqual(TEXT("Mira begins with Lance"), FString(ActionName(0, 0)), FString(TEXT("Lance")));
	TestEqual(TEXT("Mira second action"), FString(ActionName(0, 1)), FString(TEXT("Shatterfield")));
	TestEqual(TEXT("Mira third action"), FString(ActionName(0, 2)), FString(TEXT("Vault")));
	TestEqual(TEXT("Mira ultimate"), FString(ActionName(0, 3)), FString(TEXT("Starfall")));
	TestEqual(TEXT("Cael begins with Cleave"), FString(ActionName(1, 0)), FString(TEXT("Cleave")));
	TestEqual(TEXT("Cael second action"), FString(ActionName(1, 1)), FString(TEXT("Guard")));
	TestEqual(TEXT("Cael third action"), FString(ActionName(1, 2)), FString(TEXT("Lunge")));
	TestEqual(TEXT("Cael ultimate"), FString(ActionName(1, 3)), FString(TEXT("Faultline")));
	TestEqual(TEXT("Shared dodge"), FString(ActionName(0, 4)), FString(ActionName(1, 4)));
	TestTrue(TEXT("Unknown hero has no label"), FString(ActionName(2, 0)).IsEmpty());
	TestTrue(TEXT("Unknown slot has no label"), FString(ActionName(0, Count)).IsEmpty());
	TestTrue(TEXT("Ready while alive"), State(true, true) == EState::Ready);
	TestTrue(TEXT("Recharging while alive"), State(true, false) == EState::Recharging);
	TestTrue(TEXT("Down overrides ready"), State(false, true) == EState::Down);
	TestTrue(TEXT("Down overrides recharging"), State(false, false) == EState::Down);

	TestEqual(TEXT("Ready remains textual"), CooldownStatusText(EState::Ready, 1.f), FString(TEXT("READY")));
	TestEqual(TEXT("Down hides the timer"), CooldownStatusText(EState::Down, 5.f), FString(TEXT("DOWN")));
	TestEqual(TEXT("Long cooldown rounds upward"), CooldownStatusText(EState::Recharging, 12.01f), FString(TEXT("13 s")));
	TestEqual(TEXT("Exactly ten seconds"), CooldownStatusText(EState::Recharging, 10.f), FString(TEXT("10 s")));
	TestEqual(TEXT("Short cooldown rounds upward"), CooldownStatusText(EState::Recharging, 1.21f), FString(TEXT("1.3 s")));
	TestEqual(TEXT("Last fraction is never zero"), CooldownStatusText(EState::Recharging, 0.001f), FString(TEXT("0.1 s")));
	TestEqual(TEXT("No fabricated timer without a positive deadline"), CooldownStatusText(EState::Recharging, 0.f), FString(TEXT("RECHARGING")));
	TestEqual(TEXT("Negative timer cannot appear"), CooldownStatusText(EState::Recharging, -1.f), FString(TEXT("RECHARGING")));

	for (const FVector2D& Screen : { FVector2D(1024, 768), FVector2D(1920, 1080), FVector2D(1280, 720), FVector2D(640, 480), FVector2D(2560, 1440), FVector2D(3840, 2160), FVector2D(3440, 1440), FVector2D(540, 960) })
	{
		const FLayout Strip = Layout(Screen.X, Screen.Y);
		TestTrue(TEXT("Positive layout"), Strip.Scale > 0.f && Strip.Top > 0.f);
		TestTrue(TEXT("Left safety margin"), Strip.Left >= 16.f * Strip.Scale - 0.1f);
		TestTrue(TEXT("Right safety margin"), Strip.CardLeft(Count - 1) + Strip.CardWidth <= Screen.X - 16.f * Strip.Scale + 0.1f);
		TestTrue(TEXT("Strip above health label"), Strip.Top + Strip.CardHeight <= Screen.Y - 88.f * Strip.Scale + 0.01f);
		TestTrue(TEXT("Adjacent cards do not overlap"), Strip.CardLeft(1) >= Strip.CardLeft(0) + Strip.CardWidth);
		TestTrue(TEXT("Same scale as health/labels"), FMath::IsNearlyEqual(Strip.Scale, ShardboundHudScale::Viewport(Screen.X, Screen.Y)));
	}
	return true;
}
#endif