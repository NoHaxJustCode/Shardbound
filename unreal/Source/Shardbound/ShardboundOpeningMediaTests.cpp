#include "ShardboundOpeningMedia.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundOpeningMediaInactiveTest,
	"Shardbound.Opening.Media.InactiveAndStop",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundOpeningMediaInactiveTest::RunTest(const FString& Parameters)
{
	using namespace ShardboundOpeningMedia;
	FState State;
	TestTrue(TEXT("No media is valid fallback"), GetStatus(State) == EStatus::Fallback);
	TestTrue(TEXT("Inactive media tick cannot advance the opening"), Tick(State, 60.f, false) == EStatus::Fallback);
	TestTrue(TEXT("Inactive media remains fallback when settings are open"), Tick(State, 60.f, true) == EStatus::Fallback);
	Stop(State);
	Stop(State);
	TestTrue(TEXT("Stop is idempotent"), GetStatus(State) == EStatus::Fallback);
	FState Other(MoveTemp(State));
	TestTrue(TEXT("Moved-from state safely remains fallback"), GetStatus(State) == EStatus::Fallback);
	TestTrue(TEXT("Move preserves fallback"), GetStatus(Other) == EStatus::Fallback);
	State = MoveTemp(Other);
	TestTrue(TEXT("Move assignment preserves fallback"), GetStatus(State) == EStatus::Fallback);
	return true;
}
#endif
