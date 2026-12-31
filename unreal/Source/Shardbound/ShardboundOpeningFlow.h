#pragma once

#include "CoreMinimal.h"

// UE-NAR-01a: deterministic onboarding rules. The world/controller adapter must
// validate actor identity, hits, timing, and encounter attempts before applying events.
namespace ShardboundOpening
{
	enum class EBeat : uint8 { Prologue, Select, Village, Attack, Ability, Dodge, Trial, Depart, Complete };
	enum class EEvent : uint8
	{
		PrologueFinished, HeroConfirmed, MarkerReached, InteractionCompleted, TrainingHit,
		AbilityResolved, DodgeResolved, TrialStarted, TrialDefeated, TrialFailed, Retry,
		DestinationEntered, Assist
	};

	namespace Id
	{
		inline FName Prologue() { static const FName Name(TEXT("prologue")); return Name; }
		inline FName VillageMarker() { static const FName Name(TEXT("village_marker")); return Name; }
		inline FName VillageInteraction() { static const FName Name(TEXT("village_interaction")); return Name; }
		inline FName Dummy() { static const FName Name(TEXT("dummy")); return Name; }
		inline FName PracticeHazard() { static const FName Name(TEXT("practice_hazard")); return Name; }
		inline FName TrainingOpponent() { static const FName Name(TEXT("training_opponent")); return Name; }
		inline FName Destination() { static const FName Name(TEXT("destination")); return Name; }
	}

	struct FFlow
	{
	public:
		EBeat GetBeat() const { return Beat; }
		int32 GetHeroIndex() const { return ChosenHero; }
		bool IsTrialActive() const { return Beat == EBeat::Trial && bTrialActive; }
		bool NeedsRetry() const { return Beat == EBeat::Trial && bNeedsRetry; }
		bool WasAssisted() const { return AssistedBeats != 0; }
		bool HasReachedVillageMarker() const { return bReachedVillageMarker; }
		bool HasCompletedVillageInteraction() const { return bCompletedVillageInteraction; }
		bool WasBeatAssisted(EBeat InBeat) const
		{
			return InBeat >= EBeat::Village && InBeat <= EBeat::Dodge
				&& (AssistedBeats & (1u << static_cast<uint8>(InBeat))) != 0;
		}

		void Reset() { *this = FFlow{}; }

		// Returns true only when the event was accepted and changed state (including
		// one of the two village prerequisites and trial start/retry).
		// AbilityResolved/DodgeResolved denote confirmed successes, not key presses.
		// These are preview runtime state only, not persistent story/progression data.
		bool Apply(EEvent Event, FName Subject = NAME_None, int32 HeroIndex = INDEX_NONE)
		{
			if (Event != EEvent::HeroConfirmed && HeroIndex != INDEX_NONE)
			{
				return false;
			}

			if (Event == EEvent::Assist && Subject.IsNone())
			{
				switch (Beat)
				{
				case EBeat::Village:
				case EBeat::Attack:
				case EBeat::Ability:
				case EBeat::Dodge:
					AssistedBeats |= 1u << static_cast<uint8>(Beat);
					Beat = static_cast<EBeat>(static_cast<uint8>(Beat) + 1);
					return true;
				default:
					return false; // No bypass of identity, encounter or departure.
				}
			}

			switch (Beat)
			{
			case EBeat::Prologue:
				if (Event == EEvent::PrologueFinished && Subject == Id::Prologue())
				{
					Beat = EBeat::Select;
					return true;
				}
				break;
			case EBeat::Select:
				if (Event == EEvent::HeroConfirmed && Subject.IsNone() && (HeroIndex == 0 || HeroIndex == 1))
				{
					ChosenHero = HeroIndex; // Two preview kits only; immutable until Reset.
					Beat = EBeat::Village;
					return true;
				}
				break;
			case EBeat::Village:
				if (Event == EEvent::MarkerReached && Subject == Id::VillageMarker() && !bReachedVillageMarker)
				{
					bReachedVillageMarker = true;
				}
				else if (Event == EEvent::InteractionCompleted && Subject == Id::VillageInteraction() && !bCompletedVillageInteraction)
				{
					bCompletedVillageInteraction = true;
				}
				else
				{
					return false;
				}
				if (bReachedVillageMarker && bCompletedVillageInteraction)
				{
					Beat = EBeat::Attack;
				}
				return true;
			case EBeat::Attack:
				if (Event == EEvent::TrainingHit && Subject == Id::Dummy())
				{
					Beat = EBeat::Ability;
					return true;
				}
				break;
			case EBeat::Ability:
				if (Event == EEvent::AbilityResolved && Subject == Id::Dummy())
				{
					Beat = EBeat::Dodge;
					return true;
				}
				break;
			case EBeat::Dodge:
				if (Event == EEvent::DodgeResolved && Subject == Id::PracticeHazard())
				{
					Beat = EBeat::Trial;
					return true;
				}
				break;
			case EBeat::Trial:
				if (Subject != Id::TrainingOpponent())
				{
					break;
				}
				if (Event == EEvent::TrialStarted && !bTrialActive && !bNeedsRetry)
				{
					bTrialActive = true;
					return true;
				}
				if (Event == EEvent::TrialFailed && bTrialActive)
				{
					bTrialActive = false;
					bNeedsRetry = true;
					return true;
				}
				if (Event == EEvent::Retry && bNeedsRetry)
				{
					bNeedsRetry = false;
					// Return to the ready state. Start the next attempt explicitly.
					return true;
				}
				if (Event == EEvent::TrialDefeated && bTrialActive)
				{
					bTrialActive = false;
					Beat = EBeat::Depart;
					return true;
				}
				break;
			case EBeat::Depart:
				if (Event == EEvent::DestinationEntered && Subject == Id::Destination())
				{
					Beat = EBeat::Complete;
					return true;
				}
				break;
			case EBeat::Complete:
				break;
			}
			return false;
		}

	private:
		EBeat Beat = EBeat::Prologue;
		int32 ChosenHero = INDEX_NONE;
		uint32 AssistedBeats = 0;
		bool bReachedVillageMarker = false;
		bool bCompletedVillageInteraction = false;
		bool bTrialActive = false;
		bool bNeedsRetry = false;
	};
}
