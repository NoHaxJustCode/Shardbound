// Balance check, not part of the game. Run with -game -BalanceProbe [-Reaction=0.25]: both heroes fight the
// guardian with scripted habits, through the real keys. Every fight is logged as a BALANCE line, and the run ends
// with BALANCE DONE and the number of failed expectations.
#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "InputKeyEventArgs.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/CoreDelegates.h"
#include "Misc/Parse.h"
#include "ShardboundCharacter.h"
#include "ShardboundGuardian.h"
#include "ShardboundKeyBindings.h"

DEFINE_LOG_CATEGORY_STATIC(LogBalance, Log, All);

namespace ShardboundBalance
{
	/**
	 * Careful dodges and stays out until the slam has landed, then runs in. Edge steps back to the rim of the mark
	 * while it fills, so the run in is short. Greedy keeps swinging and leaves late. Tank never leaves.
	 * The first two never swing while a mark is filling.
	 */
	enum class EHabit : uint8 { Careful, Edge, Greedy, Tank, Count };
	const TCHAR* const HabitNames[] = { TEXT("careful"), TEXT("edge"), TEXT("greedy"), TEXT("tank") };

	/** How long a person takes to answer what they see. */
	float Reaction = 0.25f;

	struct FFight
	{
		int32 Hero = 0;
		EHabit Habit = EHabit::Careful;
		double Began = 0.0;
		double WindupAt = -1.0;
		double SlamAt = -1.0;
		bool bWasWinding = false;
		bool bDodged = false;
		bool bAwaitingPunish = false;
		int32 Slams = 0, Taken = 0, FreeHits = 0, RiskyHits = 0, Punishes = 0, FreePunishes = 0;
		float PunishDelay = 0.f;
		float LastStone = 0.f, LastHealth = 0.f;
		FVector Mark = FVector::ZeroVector;
		double AttackPressed = -1.0;
		TSet<FKey> Held;
	};

	FFight Fight;
	int32 Index = -1;
	double NextAt = 0.0;
	bool bDone = false;
	int32 Failures = 0;

	void Key(APlayerController* Player, UWorld* World, FName Action, bool bDown)
	{
		const FKey Bound = GetDefault<UShardboundKeyBindings>()->KeyFor(Action);
		if (Fight.Held.Contains(Bound) == bDown)
		{
			return;
		}
		if (bDown) { Fight.Held.Add(Bound); } else { Fight.Held.Remove(Bound); }
		Player->InputKey(FInputKeyEventArgs(World->GetGameViewport()->Viewport, IPlatformInputDeviceMapper::Get().GetDefaultInputDevice(),
			Bound, bDown ? IE_Pressed : IE_Released, FPlatformTime::Cycles64()));
	}

	bool Tick(float)
	{
		UWorld* World = nullptr;
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			if (Context.World() && Context.World()->IsGameWorld()) { World = Context.World(); }
		}
		APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
		AShardboundCharacter* Hero = Player ? Player->GetPawn<AShardboundCharacter>() : nullptr;
		if (!Hero || bDone || World->GetTimeSeconds() < 3.0)
		{
			return true;
		}
		TActorIterator<AShardboundGuardian> Found(World);
		if (!Found)
		{
			return true;
		}
		AShardboundGuardian* Stone = *Found;
		const double Now = World->GetTimeSeconds();
		const FName Keys[] = { TEXT("MoveForward"), TEXT("MoveBack"), TEXT("Dodge"), TEXT("Attack") };

		if (Index < 0 || NextAt > 0.0)
		{
			if (Now < NextAt) { return true; }
			NextAt = 0.0;
			if (++Index >= AShardboundCharacter::HeroCount * static_cast<int32>(EHabit::Count))
			{
				bDone = true;
				UE_LOG(LogBalance, Display, TEXT("BALANCE DONE: %d failures"), Failures);
				UKismetSystemLibrary::QuitGame(World, Player, EQuitPreference::Quit, false);
				return true;
			}
			Fight = FFight();
			Fight.Hero = Index / static_cast<int32>(EHabit::Count);
			Fight.Habit = static_cast<EHabit>(Index % static_cast<int32>(EHabit::Count));
			Stone->Restore();
			Hero->Become(Fight.Hero);
			const FVector At = Stone->GetActorLocation();
			Hero->SetActorLocation(FVector(At.X - 500.0, At.Y, Hero->GetActorLocation().Z));
			Fight.Began = Now;
			Fight.LastStone = Stone->GetHealth();
			Fight.LastHealth = Hero->GetHealth();
			return true;
		}

		const FVector At = Hero->GetActorLocation();
		const FVector To = Stone->GetActorLocation() - At;
		const float Distance = To.Size2D();
		Player->SetControlRotation(FRotator(-10.f, To.Rotation().Yaw, 0.f));

		const bool bWinding = Stone->IsWindingUp();
		if (bWinding && !Fight.bWasWinding)
		{
			Fight.WindupAt = Now;
			Fight.Mark = At;
			Fight.bDodged = false;
			Fight.bAwaitingPunish = false;
		}
		if (!bWinding && Fight.bWasWinding)
		{
			++Fight.Slams;
			Fight.SlamAt = Now;
			Fight.bAwaitingPunish = true;
		}
		Fight.bWasWinding = bWinding;

		if (Hero->GetHealth() < Fight.LastHealth) { ++Fight.Taken; }
		Fight.LastHealth = Hero->GetHealth();
		if (Stone->GetHealth() < Fight.LastStone)
		{
			(bWinding ? Fight.RiskyHits : Fight.FreeHits) += 1;
			if (Fight.bAwaitingPunish)
			{
				++Fight.Punishes;
				Fight.PunishDelay += Now - Fight.SlamAt;
				Fight.FreePunishes += bWinding ? 0 : 1;
				Fight.bAwaitingPunish = false;
			}
		}
		Fight.LastStone = Stone->GetHealth();

		if (Stone->IsFallen() || !Hero->IsAlive() || Now - Fight.Began > 90.0)
		{
			UE_LOG(LogBalance, Display, TEXT("BALANCE %s %-7s: %s in %.1f s, hero %.0f, guardian %.0f, slams %d (hit by %d), hits free %d risky %d, punished %d (free %d, mean %.2f s after the slam)"),
				Hero->GetKit().Name, HabitNames[static_cast<int32>(Fight.Habit)],
				Stone->IsFallen() ? TEXT("won") : !Hero->IsAlive() ? TEXT("lost") : TEXT("timed out"), Now - Fight.Began, Hero->GetHealth(), Stone->GetHealth(),
				Fight.Slams, Fight.Taken, Fight.FreeHits, Fight.RiskyHits, Fight.Punishes, Fight.FreePunishes, Fight.Punishes ? Fight.PunishDelay / Fight.Punishes : 0.f);
			// Whoever leaves the mark must be able to win, and whoever never does must lose.
			if (Fight.Habit == EHabit::Tank ? Hero->IsAlive() : !Stone->IsFallen())
			{
				++Failures;
				UE_LOG(LogBalance, Error, TEXT("BALANCE FAIL %s %s"), Hero->GetKit().Name, HabitNames[static_cast<int32>(Fight.Habit)]);
			}
			for (const FName Action : Keys) { Key(Player, World, Action, false); }
			// Longer than the hero takes to stand up again after a loss.
			NextAt = Now + 5.0;
			return true;
		}

		const float Reach = Hero->GetKit().Reach + AShardboundGuardian::BodyRadius - 8.f;
		const bool bCautious = Fight.Habit == EHabit::Careful || Fight.Habit == EHabit::Edge;
		// Greedy leaves as late as a dodge still allows.
		const float LeaveAfter = Fight.Habit == EHabit::Greedy ? 0.7f : Reaction;
		const bool bLeaving = bWinding && Fight.Habit != EHabit::Tank && Now - Fight.WindupAt >= LeaveAfter;
		bool bForward = false, bBack = false, bDodge = false;

		if (bLeaving)
		{
			const float FromMark = FVector::Dist2D(At, Fight.Mark);
			if (!Fight.bDodged)
			{
				bBack = true;
				// A dodge goes where the hero is already heading, so only once that is backwards.
				if (FVector::DotProduct(Hero->GetVelocity(), To) < 0.0 && Hero->IsDodgeReady())
				{
					bDodge = true;
					Fight.bDodged = true;
				}
				else if (Stone->IsMarked(At) == false) { Fight.bDodged = true; }
			}
			else if (Stone->IsMarked(At)) { bBack = true; }
			else if (Fight.Habit == EHabit::Edge && FromMark > 250.f) { bForward = true; }
		}
		else if (!(bCautious && bWinding))
		{
			const bool bAnswered = bWinding || Fight.SlamAt < 0.0 || Now - Fight.SlamAt >= Reaction;
			bForward = bAnswered && Distance > Reach;
		}

		const bool bMaySwing = !(bCautious && bWinding) && !bDodge && Distance <= Reach + 8.f;
		const bool bSwing = bMaySwing && (Fight.AttackPressed < 0.0 || Now - Fight.AttackPressed > 0.1);
		Key(Player, World, TEXT("MoveForward"), bForward);
		Key(Player, World, TEXT("MoveBack"), bBack);
		Key(Player, World, TEXT("Dodge"), bDodge);
		const bool bHolding = Fight.Held.Contains(GetDefault<UShardboundKeyBindings>()->KeyFor(TEXT("Attack")));
		Key(Player, World, TEXT("Attack"), bSwing && !bHolding);
		if (bSwing && !bHolding) { Fight.AttackPressed = Now; }
		return true;
	}

	struct FStarter
	{
		FStarter()
		{
			FCoreDelegates::GetOnPostEngineInit().AddLambda([]()
			{
				if (FParse::Param(FCommandLine::Get(), TEXT("BalanceProbe")))
				{
					FParse::Value(FCommandLine::Get(), TEXT("Reaction="), Reaction);
					FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&Tick));
				}
			});
		}
	} Starter;
}
#endif
