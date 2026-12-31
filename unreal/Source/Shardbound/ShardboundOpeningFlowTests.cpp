#include "ShardboundOpeningFlow.h"

#if WITH_DEV_AUTOMATION_TESTS
#include "Misc/AutomationTest.h"

using namespace ShardboundOpening;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundOpeningFlowTest, "Shardbound.Opening.Flow",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundOpeningFlowTest::RunTest(const FString& Parameters)
{
	// Both preview protagonists can finish; choice is required even after prologue skip.
	for (int32 Hero = 0; Hero <= 1; ++Hero)
	{
		FFlow Flow;
		TestTrue(TEXT("Fresh run starts in prologue"), Flow.GetBeat() == EBeat::Prologue);
		TestEqual(TEXT("No initial hero"), Flow.GetHeroIndex(), INDEX_NONE);
		TestFalse(TEXT("Cannot choose before prologue finishes"), Flow.Apply(EEvent::HeroConfirmed, NAME_None, Hero));
		TestFalse(TEXT("Cannot skip choosing via assist"), Flow.Apply(EEvent::Assist));
		TestFalse(TEXT("Reject unrelated prologue media"), Flow.Apply(EEvent::PrologueFinished, FName(TEXT("other"))));
		TestTrue(TEXT("Finish or skip the intended prologue"), Flow.Apply(EEvent::PrologueFinished, Id::Prologue()));
		TestTrue(TEXT("Explicit choice still required"), Flow.GetBeat() == EBeat::Select);
		TestFalse(TEXT("Duplicate prologue finish rejected"), Flow.Apply(EEvent::PrologueFinished, Id::Prologue()));
		TestFalse(TEXT("Reject no hero"), Flow.Apply(EEvent::HeroConfirmed));
		TestFalse(TEXT("Reject unsupported preview hero"), Flow.Apply(EEvent::HeroConfirmed, NAME_None, 2));
		TestFalse(TEXT("Reject foreign selection subject"), Flow.Apply(EEvent::HeroConfirmed, Id::Dummy(), Hero));
		TestFalse(TEXT("Reject assist on selection"), Flow.Apply(EEvent::Assist));
		TestTrue(TEXT("Explicit selection accepted"), Flow.Apply(EEvent::HeroConfirmed, NAME_None, Hero));
		TestEqual(TEXT("Chosen hero preserved"), Flow.GetHeroIndex(), Hero);
		TestFalse(TEXT("Protagonist cannot change"), Flow.Apply(EEvent::HeroConfirmed, NAME_None, 1 - Hero));

		// Village prerequisites valid in either order, with duplicates forbidden.
		TestFalse(TEXT("Reject premature basic attack"), Flow.Apply(EEvent::TrainingHit, Id::Dummy()));
		TestFalse(TEXT("Reject foreign marker"), Flow.Apply(EEvent::MarkerReached, Id::Destination()));
		TestFalse(TEXT("Reject HeroIndex on non-selection event"), Flow.Apply(EEvent::MarkerReached, Id::VillageMarker(), Hero));
		if (Hero == 0)
		{
			TestTrue(TEXT("Marker accepted first"), Flow.Apply(EEvent::MarkerReached, Id::VillageMarker()));
			TestFalse(TEXT("Duplicate marker rejected"), Flow.Apply(EEvent::MarkerReached, Id::VillageMarker()));
			TestTrue(TEXT("Still in village"), Flow.GetBeat() == EBeat::Village);
			TestTrue(TEXT("Interaction completes visit"), Flow.Apply(EEvent::InteractionCompleted, Id::VillageInteraction()));
		}
		else
		{
			TestTrue(TEXT("Interaction accepted first"), Flow.Apply(EEvent::InteractionCompleted, Id::VillageInteraction()));
			TestFalse(TEXT("Duplicate interaction rejected"), Flow.Apply(EEvent::InteractionCompleted, Id::VillageInteraction()));
			TestTrue(TEXT("Still in village"), Flow.GetBeat() == EBeat::Village);
			TestTrue(TEXT("Marker completes visit"), Flow.Apply(EEvent::MarkerReached, Id::VillageMarker()));
		}
		TestTrue(TEXT("Village prerequisites recorded"), Flow.HasReachedVillageMarker() && Flow.HasCompletedVillageInteraction());
		TestTrue(TEXT("Now attack lesson"), Flow.GetBeat() == EBeat::Attack);
		TestFalse(TEXT("Reject wrong dummy"), Flow.Apply(EEvent::TrainingHit, Id::TrainingOpponent()));
		TestFalse(TEXT("Ability before basic lesson rejected"), Flow.Apply(EEvent::AbilityResolved, Id::Dummy()));
		TestTrue(TEXT("Damaged intended dummy"), Flow.Apply(EEvent::TrainingHit, Id::Dummy()));
		TestTrue(TEXT("Now ability lesson"), Flow.GetBeat() == EBeat::Ability);
		TestFalse(TEXT("Duplicate basic hit rejected"), Flow.Apply(EEvent::TrainingHit, Id::Dummy()));
		TestFalse(TEXT("Reject unrelated ability target"), Flow.Apply(EEvent::AbilityResolved, Id::TrainingOpponent()));
		TestTrue(TEXT("Resolved actual ability on dummy"), Flow.Apply(EEvent::AbilityResolved, Id::Dummy()));
		TestTrue(TEXT("Now dodge lesson"), Flow.GetBeat() == EBeat::Dodge);
		TestFalse(TEXT("Reject foreign hazard"), Flow.Apply(EEvent::DodgeResolved, Id::Dummy()));
		TestTrue(TEXT("Resolved dodge practice"), Flow.Apply(EEvent::DodgeResolved, Id::PracticeHazard()));
		TestTrue(TEXT("Trial is ready but not active"), Flow.GetBeat() == EBeat::Trial && !Flow.IsTrialActive() && !Flow.NeedsRetry());
		TestFalse(TEXT("Reject early departure"), Flow.Apply(EEvent::DestinationEntered, Id::Destination()));
		TestFalse(TEXT("Reject defeat without start"), Flow.Apply(EEvent::TrialDefeated, Id::TrainingOpponent()));
		TestFalse(TEXT("Reject trial assist"), Flow.Apply(EEvent::Assist));
		TestFalse(TEXT("Reject retry before loss"), Flow.Apply(EEvent::Retry, Id::TrainingOpponent()));
		TestFalse(TEXT("Reject foreign trial"), Flow.Apply(EEvent::TrialStarted, Id::Dummy()));
		TestTrue(TEXT("Explicitly start trial"), Flow.Apply(EEvent::TrialStarted, Id::TrainingOpponent()));
		TestTrue(TEXT("Trial active"), Flow.IsTrialActive());
		TestFalse(TEXT("Duplicate start rejected"), Flow.Apply(EEvent::TrialStarted, Id::TrainingOpponent()));
		TestTrue(TEXT("Loss enters retry gate"), Flow.Apply(EEvent::TrialFailed, Id::TrainingOpponent()));
		TestTrue(TEXT("No active trial while waiting for retry"), !Flow.IsTrialActive() && Flow.NeedsRetry());
		TestFalse(TEXT("Stale loss rejected"), Flow.Apply(EEvent::TrialFailed, Id::TrainingOpponent()));
		TestFalse(TEXT("Cannot start while retry needed"), Flow.Apply(EEvent::TrialStarted, Id::TrainingOpponent()));
		TestFalse(TEXT("Cannot win while retry needed"), Flow.Apply(EEvent::TrialDefeated, Id::TrainingOpponent()));
		TestFalse(TEXT("Foreign retry rejected"), Flow.Apply(EEvent::Retry, Id::Dummy()));
		TestTrue(TEXT("Explicit retry accepted"), Flow.Apply(EEvent::Retry, Id::TrainingOpponent()));
		TestTrue(TEXT("Retry restores ready state"), !Flow.IsTrialActive() && !Flow.NeedsRetry());
		TestEqual(TEXT("Retry preserves hero"), Flow.GetHeroIndex(), Hero);
		TestFalse(TEXT("Duplicate retry rejected"), Flow.Apply(EEvent::Retry, Id::TrainingOpponent()));
		TestFalse(TEXT("Stale defeat after retry rejected before start"), Flow.Apply(EEvent::TrialDefeated, Id::TrainingOpponent()));
		TestTrue(TEXT("Start new attempt"), Flow.Apply(EEvent::TrialStarted, Id::TrainingOpponent()));
		TestTrue(TEXT("Defeat valid in active trial"), Flow.Apply(EEvent::TrialDefeated, Id::TrainingOpponent()));
		TestTrue(TEXT("Trial complete, departure ready"), Flow.GetBeat() == EBeat::Depart && !Flow.IsTrialActive());
		TestFalse(TEXT("Duplicate defeat rejected"), Flow.Apply(EEvent::TrialDefeated, Id::TrainingOpponent()));
		TestFalse(TEXT("Cannot bypass destination with assist"), Flow.Apply(EEvent::Assist));
		TestFalse(TEXT("Foreign destination rejected"), Flow.Apply(EEvent::DestinationEntered, Id::VillageMarker()));
		TestTrue(TEXT("Explicit correct arrival"), Flow.Apply(EEvent::DestinationEntered, Id::Destination()));
		TestTrue(TEXT("Complete"), Flow.GetBeat() == EBeat::Complete);
		TestFalse(TEXT("Duplicate arrival rejected"), Flow.Apply(EEvent::DestinationEntered, Id::Destination()));
		TestFalse(TEXT("Completion does not require assistance"), Flow.WasAssisted());
		TestEqual(TEXT("Hero fixed through completion"), Flow.GetHeroIndex(), Hero);

		Flow.Reset();
		TestTrue(TEXT("Reset begins clean"), Flow.GetBeat() == EBeat::Prologue && !Flow.IsTrialActive() && !Flow.NeedsRetry());
		TestEqual(TEXT("Reset unset hero"), Flow.GetHeroIndex(), INDEX_NONE);
		TestFalse(TEXT("Reset clears marker"), Flow.HasReachedVillageMarker());
		TestFalse(TEXT("Reset clears interaction"), Flow.HasCompletedVillageInteraction());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShardboundOpeningAssistTest, "Shardbound.Opening.Assist",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FShardboundOpeningAssistTest::RunTest(const FString& Parameters)
{
	FFlow Flow;
	TestTrue(TEXT("Prologue"), Flow.Apply(EEvent::PrologueFinished, Id::Prologue()));
	TestTrue(TEXT("Select"), Flow.Apply(EEvent::HeroConfirmed, NAME_None, 1));
	TestTrue(TEXT("Partial village mastery"), Flow.Apply(EEvent::MarkerReached, Id::VillageMarker()));
	TestFalse(TEXT("Reject foreign assist"), Flow.Apply(EEvent::Assist, Id::Dummy()));
	TestTrue(TEXT("Village assistance accepted"), Flow.Apply(EEvent::Assist));
	TestTrue(TEXT("Assisted village flag"), Flow.WasBeatAssisted(EBeat::Village));
	TestFalse(TEXT("Assistance does not fabricate an interaction"), Flow.HasCompletedVillageInteraction());
	TestTrue(TEXT("Attack mastery"), Flow.Apply(EEvent::TrainingHit, Id::Dummy()));
	TestFalse(TEXT("Attack was not assisted"), Flow.WasBeatAssisted(EBeat::Attack));
	TestTrue(TEXT("Ability assist"), Flow.Apply(EEvent::Assist));
	TestTrue(TEXT("Dodge assist"), Flow.Apply(EEvent::Assist));
	TestTrue(TEXT("Assist advances only to trial"), Flow.GetBeat() == EBeat::Trial);
	TestFalse(TEXT("Assist cannot advance trial"), Flow.Apply(EEvent::Assist));
	TestTrue(TEXT("Any assistance flag"), Flow.WasAssisted());
	TestTrue(TEXT("Ability and dodge flags"), Flow.WasBeatAssisted(EBeat::Ability) && Flow.WasBeatAssisted(EBeat::Dodge));
	TestFalse(TEXT("Trial cannot be marked assisted"), Flow.WasBeatAssisted(EBeat::Trial));
	Flow.Reset();
	TestFalse(TEXT("Reset clears assisted flags"), Flow.WasAssisted());
	TestEqual(TEXT("Reset clears hero"), Flow.GetHeroIndex(), INDEX_NONE);
	return true;
}

#endif
