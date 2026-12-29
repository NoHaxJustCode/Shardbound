#include "ShardboundLancePath.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundLancePathTest, "Shardbound.Combat.LancePath",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundLancePathTest::RunTest(const FString& Parameters)
{
	FVector HeroLocation(100.0, 200.0, 110.0);
	FVector HeroForward(1.0, 0.0, 0.0);
	FShardboundLancePath Path(HeroLocation, HeroForward);
	HeroLocation = FVector(1000.0, 1000.0, 0.0);
	HeroForward = FVector::RightVector;
	const float Next = Path.NextDistance(0.1f);
	TestEqual(TEXT("first interval"), Next, 360.f);
	Path.Advance(Next, 0.5f, true);
	TestTrue(TEXT("contact stops flight"), Path.IsFinished());
	TestTrue(TEXT("contact stays on original path after hero moves and turns"),
		Path.GetHead().Equals(FVector(280.0, 200.0, 110.0)));
	Path.Advance(900.f, 1.f, false);
	TestEqual(TEXT("no damage sweep beyond contact"), Path.GetDistance(), 180.f);
	TestEqual(TEXT("finished flight does not advance"), Path.NextDistance(1.f), 180.f);

	FShardboundLancePath Full(FVector::ZeroVector, FVector::ForwardVector);
	Full.Advance(Full.NextDistance(1.0f), 1.f, false);
	TestEqual(TEXT("large timestep clamps to maximum range"), Full.GetDistance(), FShardboundLancePath::MaxRange);
	TestTrue(TEXT("range exhaustion finishes flight"), Full.IsFinished());

	FShardboundLancePath Cancelled(FVector::ZeroVector, FVector::ForwardVector);
	Cancelled.Cancel();
	TestTrue(TEXT("swap or death cancels the visual"), Cancelled.IsCancelled());
	TestEqual(TEXT("cancelled flight cannot advance"), Cancelled.NextDistance(1.f), 0.f);
	return true;
}
#endif
