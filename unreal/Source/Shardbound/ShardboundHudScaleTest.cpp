#include "ShardboundHudScale.h"
#include "ShardboundActionHUD.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundHudScaleTest, "Shardbound.HUD.ResolutionScale",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundHudScaleTest::RunTest(const FString& Parameters)
{
	using namespace ShardboundHudScale;
	TestTrue(TEXT("720p"), FMath::IsNearlyEqual(Viewport(1280.f, 720.f), 0.8f));
	TestTrue(TEXT("900p reference"), FMath::IsNearlyEqual(Viewport(1600.f, 900.f), 1.f));
	TestTrue(TEXT("1080p"), FMath::IsNearlyEqual(Viewport(1920.f, 1080.f), 1.2f));
	TestTrue(TEXT("1440p"), FMath::IsNearlyEqual(Viewport(2560.f, 1440.f), 1.6f));
	TestTrue(TEXT("4K no artificial cap"), FMath::IsNearlyEqual(Viewport(3840.f, 2160.f), 2.4f));
	TestTrue(TEXT("Ultrawide height constrained"), FMath::IsNearlyEqual(Viewport(3440.f, 1440.f), 1.6f));
	TestTrue(TEXT("Narrow window width constrained"), FMath::IsNearlyEqual(Viewport(540.f, 960.f), 540.f / 1280.f));
	TestEqual(TEXT("Invalid width"), Viewport(0.f, 2160.f), 0.f);
	TestEqual(TEXT("Invalid height"), Viewport(3840.f, -1.f), 0.f);
	TestEqual(TEXT("Invalid reference"), Fit(1920.f, 1080.f, 0.f, 900.f), 0.f);

	TestEqual(TEXT("Preserve fits"), FitText(2.f, 50.f, 100.f), 2.f);
	TestEqual(TEXT("Exact fit"), FitText(2.f, 100.f, 100.f), 2.f);
	TestEqual(TEXT("Shrink long names"), FitText(2.f, 200.f, 100.f), 1.f);
	TestEqual(TEXT("No available width"), FitText(2.f, 100.f, 0.f), 0.f);

	// Gear Draw and Click both use this exact reference scale.
	const float GearScale = Fit(3840.f, 2160.f, 1280.f, 800.f);
	TestTrue(TEXT("4K gear sheet scales and fits"), FMath::IsNearlyEqual(GearScale, 2.7f) &&
		1200.f * GearScale < 3840.f && 720.f * GearScale < 2160.f);

	const ShardboundActionHUD::FLayout Strip = ShardboundActionHUD::Layout(3840.f, 2160.f);
	TestTrue(TEXT("4K action strip text/panel scale match"), FMath::IsNearlyEqual(Strip.Scale, 2.4f));
	TestTrue(TEXT("4K strip above health/shield"), Strip.Top + Strip.CardHeight < 2160.f - 72.f * Strip.Scale);
	return true;
}
#endif
