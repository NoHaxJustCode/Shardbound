#include "ShardboundOpeningTraining.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "ShardboundGuardian.h"
#include "ShardboundOpeningFlow.h"
#include "ShardboundPlayerController.h"

namespace
{
	// The town makes one guardian. The opt-in greybox also works before art imports.
	AShardboundGuardian* FindTrainingTarget(AShardboundPlayerController& Player, bool bCreate)
	{
		UWorld* World = Player.GetWorld();
		if (!World || !Player.IsOpeningPreview())
		{
			return nullptr;
		}
		for (TActorIterator<AShardboundGuardian> It(World); It; ++It)
		{
			return *It;
		}
		if (!bCreate)
		{
			return nullptr;
		}
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		return World->SpawnActor<AShardboundGuardian>(ShardboundOpeningTraining::TargetLocation,
			FRotator(0.f, 180.f, 0.f), Params);
	}
}

void ShardboundOpeningTraining::Tick(AShardboundPlayerController& Player, float DeltaTime)
{
	(void)DeltaTime;
	if (AShardboundGuardian* Target = FindTrainingTarget(Player, true))
	{
		Target->UpdateOpening(Player);
	}
}

bool ShardboundOpeningTraining::Interact(AShardboundPlayerController& Player)
{
	if (AShardboundGuardian* Target = FindTrainingTarget(Player, false))
	{
		return Target->InteractOpening(Player);
	}
	return false;
}

bool ShardboundOpeningTraining::GetObjectiveLocation(const AShardboundPlayerController& Player, FVector& OutLocation)
{
	using namespace ShardboundOpening;
	if (!Player.IsOpeningPreview())
	{
		return false;
	}
	switch (Player.GetOpeningFlow().GetBeat())
	{
	case EBeat::Village:
	case EBeat::Dodge:
		OutLocation = VillageMarker;
		return true;
	case EBeat::Attack:
	case EBeat::Ability:
		OutLocation = TargetLocation;
		return true;
	case EBeat::Trial:
		OutLocation = Player.GetOpeningFlow().IsTrialActive() ? TargetLocation : TrialMarker;
		return true;
	case EBeat::Depart:
		OutLocation = DepartureMarker;
		return true;
	default:
		return false;
	}
}
