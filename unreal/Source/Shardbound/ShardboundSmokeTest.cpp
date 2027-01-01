#include "ShardboundSmokeTest.h"

#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "EngineUtils.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "ShardboundCharacter.h"
#include "ShardboundGuardian.h"
#include "ShardboundKeyBindings.h"
#include "ShardboundPlayerController.h"
#include "ShardboundSound.h"
#include "ShardboundTown.h"
#include "UnrealClient.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ShardboundOpeningTraining.h"
#include "ShardboundOpeningArrival.h"

DEFINE_LOG_CATEGORY_STATIC(LogSmoke, Log, All);

AShardboundSmokeTest::AShardboundSmokeTest()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
}

void AShardboundSmokeTest::Send(const FKey& Key, bool bDown)
{
	APlayerController* Player = UGameplayStatics::GetPlayerController(this, 0);
	const FInputKeyEventArgs Args(
		GetWorld()->GetGameViewport()->Viewport, IPlatformInputDeviceMapper::Get().GetDefaultInputDevice(), Key,
		bDown ? IE_Pressed : IE_Released, FPlatformTime::Cycles64());
	Player->InputKey(Args);
}

void AShardboundSmokeTest::Look(const FKey& Axis, float Delta)
{
	APlayerController* Player = UGameplayStatics::GetPlayerController(this, 0);
	const FInputKeyEventArgs Args(
		GetWorld()->GetGameViewport()->Viewport, IPlatformInputDeviceMapper::Get().GetDefaultInputDevice(), Axis,
		Delta, GetWorld()->GetDeltaSeconds(), 1, FPlatformTime::Cycles64());
	Player->InputKey(Args);
}

void AShardboundSmokeTest::Check(const TCHAR* Name, bool bPassed)
{
	Failures += bPassed ? 0 : 1;
	UE_LOG(LogSmoke, Display, TEXT("SMOKE %s: %s"), bPassed ? TEXT("PASS") : TEXT("FAIL"), Name);
}

void AShardboundSmokeTest::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	const double RealNow = FPlatformTime::Seconds();
	const float RealDelta = LastRealTick > 0.0 ? static_cast<float>(RealNow - LastRealTick) : DeltaTime;
	LastRealTick = RealNow;
	Wait -= UGameplayStatics::IsGamePaused(this) ? RealDelta : DeltaTime;
	if (Wait > 0.f)
	{
		return;
	}

	if (FParse::Param(FCommandLine::Get(), TEXT("OpeningSmokeTest")) && !FParse::Param(FCommandLine::Get(), TEXT("SmokeTest")))
	{
		TickOpening();
		return;
	}

	APlayerController* Player = UGameplayStatics::GetPlayerController(this, 0);
	AShardboundCharacter* Hero = Player ? Player->GetPawn<AShardboundCharacter>() : nullptr;
	if (!Hero)
	{
		Check(TEXT("hero spawned"), false);
		UKismetSystemLibrary::QuitGame(this, Player, EQuitPreference::Quit, false);
		return;
	}

	const UShardboundKeyBindings* Keys = GetDefault<UShardboundKeyBindings>();
	const FVector At = Hero->GetActorLocation();
	Wait = 0.5f;

	// Steps 0 to 7 hold each movement key in turn.
	static const TCHAR* const Moves[] = { TEXT("MoveForward"), TEXT("MoveRight"), TEXT("MoveBack"), TEXT("MoveLeft") };
	static const FVector Ways[] = { FVector(1, 0, 0), FVector(0, 1, 0), FVector(-1, 0, 0), FVector(0, -1, 0) };
	if (Step < 8)
	{
		if (Step == 0)
		{
			// Ensure the shake assertions do not depend on a saved user preference.
			bOriginalShake = GetDefault<UShardboundSettings>()->bShake;
			GetMutableDefault<UShardboundSettings>()->bShake = true;
		}
		const int32 Move = Step / 2;
		if (Step % 2 == 0)
		{
			Start = At;
			Send(Keys->KeyFor(Moves[Move]), true);
			Wait = 0.6f;
		}
		else
		{
			Send(Keys->KeyFor(Moves[Move]), false);
			Check(Moves[Move], FVector::DotProduct(At - Start, Ways[Move]) > 150.0);
		}
	}
	else if (Step == 8)
	{
		Look(EKeys::MouseY, 60.f);
		Look(EKeys::MouseX, 90.f / 0.175f);
	}
	else if (Step == 9)
	{
		const FRotator View = Player->GetControlRotation();
		Check(TEXT("moving the mouse turns the view"), View.Yaw > 70.0 && View.Yaw < 110.0);
		Check(TEXT("moving the mouse up looks up"), FRotator::NormalizeAxis(View.Pitch) > -5.0);
		Check(TEXT("hero faces the way the camera looks"), Hero->GetActorForwardVector().Y > 0.8);
		Start = At;
		Send(Keys->KeyFor(TEXT("Dodge")), true);
	}
	else if (Step == 10)
	{
		Send(Keys->KeyFor(TEXT("Dodge")), false);
		Check(TEXT("dodge goes forward"), At.Y - Start.Y > 200.0 && !Hero->IsDodgeReady());
		for (int32 Slot = 1; Slot <= 4; ++Slot)
		{
			Send(Keys->KeyFor(*FString::Printf(TEXT("Ability%d"), Slot)), true);
		}
		Send(Keys->KeyFor(TEXT("Attack")), true);
		Wait = 0.15f;
	}
	else if (Step == 11)
	{
		for (int32 Slot = 0; Slot < 4; ++Slot)
		{
			Check(*FString::Printf(TEXT("ability %d fired"), Slot + 1), !Hero->IsAbilityReady(Slot));
			Send(Keys->KeyFor(*FString::Printf(TEXT("Ability%d"), Slot + 1)), false);
		}
		Send(Keys->KeyFor(TEXT("Attack")), false);
		FScreenshotRequest::RequestScreenshot(TEXT("smoke"), false, false);
		Wait = 2.f;
	}
	else if (Step >= 12 && Step <= 18 && AShardboundTown::IsAvailable())
	{
		// Walk at the house twice: through the door, then into the wall beside it.
		const FVector Door = AShardboundTown::HouseAt + FVector(-750.0, 0.0, At.Z);
		const FKey Forward = Keys->KeyFor(TEXT("MoveForward"));
		if (Step == 12 || Step == 14)
		{
			Player->SetControlRotation(FRotator(-10.f, 0.f, 0.f));
			Hero->SetActorLocation(Door + FVector(0.0, Step == 14 ? 250.0 : 0.0, 0.0));
			Send(Forward, true);
			Wait = 1.5f;
		}
		else if (Step == 13)
		{
			Send(Forward, false);
			Check(TEXT("walks in through the house door"), AShardboundTown::IsIndoors(At) && At.X > AShardboundTown::HouseAt.X - 350.0);
			FScreenshotRequest::RequestScreenshot(TEXT("indoors"), false, false);
			Wait = 2.f;
		}
		else if (Step == 15)
		{
			Send(Forward, false);
			Check(TEXT("the house wall blocks"), At.X < AShardboundTown::HouseAt.X - 480.0);
			Player->SetControlRotation(FRotator(0.f, -20.f, 0.f));
			Hero->SetActorLocation(FVector(0.0, -300.0, At.Z));
			Wait = 2.f;
		}
		else if (Step == 16)
		{
			FScreenshotRequest::RequestScreenshot(TEXT("town"), false, false);
			Wait = 2.f;
		}
		else if (Step == 17)
		{
			Player->SetControlRotation(FRotator(0.f, 160.f, 0.f));
			Wait = 2.f;
		}
		else
		{
			FScreenshotRequest::RequestScreenshot(TEXT("behind"), false, false);
			Wait = 2.f;
		}
	}
	else if (Step >= 19 && Step <= 27 && Hero->Playing())
	{
		// Mira: standing, running and thrusting, seen from the player's camera and then from in front.
		const FKey Forward = Keys->KeyFor(TEXT("MoveForward"));
		const FString Now = Hero->Playing()->GetName();
		if (Step == 19)
		{
			Player->SetControlRotation(FRotator(-8.f, 14.f, 0.f));
			Hero->SetActorLocation(FVector(600.0, 250.0, At.Z));
			Wait = 2.f;
		}
		else if (Step == 20)
		{
			Check(TEXT("stands idle"), Now == TEXT("A_Mira_Idle"));
			FScreenshotRequest::RequestScreenshot(TEXT("mira"), false, false);
			Send(Forward, true);
			Wait = 0.4f;
		}
		else if (Step == 21)
		{
			Check(TEXT("runs when moving"), Now == TEXT("A_Mira_Run"));
			FScreenshotRequest::RequestScreenshot(TEXT("run"), false, false);
			Send(Forward, false);
			Wait = 1.f;
		}
		else if (Step == 22)
		{
			Send(Keys->KeyFor(TEXT("Attack")), true);
			Wait = 0.45f;
		}
		else if (Step == 23)
		{
			Send(Keys->KeyFor(TEXT("Attack")), false);
			Check(TEXT("thrusts on attack"), Now == TEXT("A_Mira_Lance_Attack"));
			FScreenshotRequest::RequestScreenshot(TEXT("attack"), false, false);
			Wait = 1.5f;
		}
		else if (Step == 24)
		{
			const FVector From = At + Hero->GetActorForwardVector() * 260.0 + Hero->GetActorRightVector() * 90.0 + FVector(0.0, 0.0, 40.0);
			ACameraActor* Front = GetWorld()->SpawnActor<ACameraActor>(From, (At - From).Rotation());
			Front->GetCameraComponent()->SetConstraintAspectRatio(false);
			Player->SetViewTarget(Front);
			Wait = 2.f;
		}
		else if (Step == 25)
		{
			FScreenshotRequest::RequestScreenshot(TEXT("front"), false, false);
			Wait = 2.f;
		}
		else if (Step == 26)
		{
			Player->SetViewTarget(Hero);
			Player->SetControlRotation(FRotator(0.f, 0.f, 0.f));
			Hero->SetActorLocation(FVector(700.0, 420.0, At.Z));
			Wait = 2.f;
		}
		else
		{
			FScreenshotRequest::RequestScreenshot(TEXT("guardian"), false, false);
			Wait = 2.f;
		}
	}
	else if (Step >= 28 && Step <= 38 && TActorIterator<AShardboundGuardian>(GetWorld()))
	{
		AShardboundGuardian* Stone = *TActorIterator<AShardboundGuardian>(GetWorld());
		const auto Face = [Player, Hero, Stone]()
		{
			Hero->SetActorLocation(Stone->GetActorLocation() - FVector(300.0, 0.0, Stone->GetActorLocation().Z - Hero->GetActorLocation().Z));
			Player->SetControlRotation(FRotator(-10.f, 0.f, 0.f));
		};
		// Steps that wait for the guardian try again until it gets there, but not forever.
		const bool bWaiting = (Step == 29 && !Stone->IsWindingUp()) || (Step == 31 && !Stone->IsWindingUp())
			|| (Step == 37 && Hero->IsAlive());
		if (bWaiting && ++Tries < 60)
		{
			Wait = 0.1f;
			return;
		}
		if (bWaiting)
		{
			Check(TEXT("the guardian attacks in time"), false);
		}
		Tries = 0;
		if (Step == 28)
		{
			Player->SetControlRotation(FRotator(-10.f, 0.f, 0.f));
			Start = Stone->GetActorLocation();
			Hero->SetActorLocation(FVector(Start.X - 700.0, Start.Y, At.Z));
			Wait = 0.6f;
		}
		else if (Step == 29)
		{
			Check(TEXT("the guardian notices and walks up"), Stone->IsEngaged() && Stone->GetActorLocation().X < Start.X - 100.0);
			Check(TEXT("the slam marks where the hero stands"), Stone->IsMarked(At));
			Check(TEXT("the fight music takes over"), TActorIterator<AShardboundMusic>(GetWorld()) && TActorIterator<AShardboundMusic>(GetWorld())->IsPlayingFight());
			FScreenshotRequest::RequestScreenshot(TEXT("warning"), true, false);
			Wait = 0.3f;
		}
		else if (Step == 30)
		{
			// Wait for the blow itself, and picture it a moment after it lands.
			static bool bLanded = false;
			if (!bLanded)
			{
				bLanded = Hero->GetHealth() < Hero->GetMaxHealth();
				static int32 Looks = 0;
				if (bLanded || ++Looks < 150)
				{
					Wait = bLanded ? 0.08f : 0.02f;
					return;
				}
			}
			FScreenshotRequest::RequestScreenshot(TEXT("slam"), false, false);
			Check(TEXT("the slam shakes the view"), Hero->GetShake() > 0.f);
			Check(TEXT("standing in the mark hurts"), Hero->GetHealth() < Hero->GetMaxHealth());
		}
		else if (Step == 31)
		{
			Hero->SetHealth(Hero->GetMaxHealth());
			Send(Keys->KeyFor(TEXT("MoveBack")), true);
			Wait = 0.1f;
		}
		else if (Step == 32)
		{
			Send(Keys->KeyFor(TEXT("Dodge")), true);
			Wait = 0.5f;
		}
		else if (Step == 33)
		{
			Send(Keys->KeyFor(TEXT("Dodge")), false);
			Send(Keys->KeyFor(TEXT("MoveBack")), false);
			Wait = 0.8f;
		}
		else if (Step == 34)
		{
			Check(TEXT("dodging out of the mark avoids the slam"), Hero->GetHealth() >= Hero->GetMaxHealth());
			Face();
			Start.X = Stone->GetHealth();
			Send(Keys->KeyFor(TEXT("Attack")), true);
			Wait = 0.55f;
		}
		else if (Step == 35)
		{
			Send(Keys->KeyFor(TEXT("Attack")), false);
			Check(TEXT("the thrust hurts the guardian"), Stone->GetHealth() < Start.X);
			FScreenshotRequest::RequestScreenshot(TEXT("fight"), true, false);
			// Set up a fresh full-health encounter; no health mutation or teleport during the fight.
			Stone->Restore();
			Hero->Become(0);
			Face();
			FightTicks = 0;
			Wait = 0.6f;
		}
		else if (Step == 36)
		{
			// Exercise actual input, movement, cooldowns, and the encounter until victory or timeout.
			const FKey AttackKey = Keys->KeyFor(TEXT("Attack"));
			const FKey DodgeKey = Keys->KeyFor(TEXT("Dodge"));
			const FKey ForwardKey = Keys->KeyFor(TEXT("MoveForward"));
			const FKey BackKey = Keys->KeyFor(TEXT("MoveBack"));
			const FKey LanceKey = Keys->KeyFor(TEXT("Ability1"));
			const FKey FieldKey = Keys->KeyFor(TEXT("Ability2"));
			const FKey StarKey = Keys->KeyFor(TEXT("Ability4"));
			const FKey Pulsed[] = { AttackKey, DodgeKey, LanceKey, FieldKey, StarKey };
			if (!Stone->IsFallen() && Hero->IsAlive() && ++FightTicks < 600)
			{
				const FVector To = Stone->GetActorLocation() - At;
				Player->SetControlRotation(FRotator(-10.f, To.Rotation().Yaw, 0.f));
				const bool bDanger = Stone->IsMarked(At);
				const bool bBack = Stone->IsWindingUp() && bDanger;
				const bool bForward = !Stone->IsWindingUp() && To.Size2D() > Hero->GetKit().Reach + AShardboundGuardian::BodyRadius - 40.f;
				// A dodge goes where the hero is already heading, so back must have been held since the last look.
				const bool bWasBacking = bFightBack;
				if (bFightBack != bBack) { Send(BackKey, bBack); bFightBack = bBack; }
				if (bFightForward != bForward) { Send(ForwardKey, bForward); bFightForward = bForward; }
				if (FightTicks % 2 == 0)
				{
					// Each press is separated from the last by a release so Enhanced Input sees Started.
					if (bBack && bWasBacking && Hero->IsDodgeReady()) { Send(DodgeKey, true); }
					else if (!bDanger)
					{
						if (Hero->IsAbilityReady(0)) { Send(LanceKey, true); }
						else if (Hero->IsAbilityReady(1)) { Send(FieldKey, true); }
						else if (Hero->IsAbilityReady(3)) { Send(StarKey, true); }
						else if (To.Size2D() <= Hero->GetKit().Reach + AShardboundGuardian::BodyRadius) { Send(AttackKey, true); }
					}
				}
				else { for (const FKey& Key : Pulsed) { Send(Key, false); } }
				Wait = 0.15f;
				return;
			}
			for (const FKey& Key : Pulsed) { Send(Key, false); }
			Send(ForwardKey, false);
			Send(BackKey, false);
			bFightForward = bFightBack = false;
			Check(TEXT("the guardian can be beaten"), Stone->IsFallen() && Hero->IsAlive());
			UE_LOG(LogSmoke, Display, TEXT("Real-input fight: %d ticks, hero health %.1f, guardian health %.1f"), FightTicks, Hero->GetHealth(), Stone->GetHealth());
			FScreenshotRequest::RequestScreenshot(TEXT("won"), true, false);
			Stone->Restore();
			Face();
			Hero->SetHealth(1.f);
			Wait = 1.f;
		}
		else if (Step == 37)
		{
			Check(TEXT("the hero can lose"), !Hero->IsAlive());
			FScreenshotRequest::RequestScreenshot(TEXT("lost"), true, false);
			Wait = 5.f;
		}
		else if (Step == 38)
		{
			Check(TEXT("both start again after a loss"), Hero->GetHealth() >= Hero->GetMaxHealth()
				&& FVector::Dist2D(At, FVector::ZeroVector) < 50.0 && Stone->GetHealth() >= AShardboundGuardian::MaxHealth && !Stone->IsEngaged());
		}
	}
	else if (Step >= 39 && Step <= 42 && Hero->Playing())
	{
		// Close views of Mira in the sun and then behind the house, for judging her shading by eye.
		if (Step == 39 || Step == 41)
		{
			Hero->SetActorLocation(Step == 39 ? FVector(300.0, 100.0, At.Z) : FVector(1550.0, -130.0, At.Z));
			Player->SetControlRotation(FRotator(0.f, 180.f, 0.f));
			Wait = 0.5f;
			ACameraActor* Close = GetWorld()->SpawnActor<ACameraActor>();
			const FVector Spot = Step == 39 ? FVector(300.0, 100.0, At.Z) : FVector(1550.0, -130.0, At.Z);
			const FVector From = Spot + FVector(-240.0, -70.0, 30.0);
			Close->SetActorLocationAndRotation(From, (Spot + FVector(0.0, 0.0, 10.0) - From).Rotation());
			Close->GetCameraComponent()->SetConstraintAspectRatio(false);
			Close->GetCameraComponent()->SetFieldOfView(55.f);
			Player->SetViewTarget(Close);
			Wait = 3.f;
		}
		else
		{
			Check(Step == 40 ? TEXT("sunlit in the open") : TEXT("shaded behind the house"), Hero->IsInShade() == (Step == 42));
			FScreenshotRequest::RequestScreenshot(Step == 40 ? TEXT("sun") : TEXT("shade"), false, false);
			Wait = 2.f;
		}
	}
	else if (Step >= 43 && Step <= 52 && Hero->Playing() && TActorIterator<AShardboundGuardian>(GetWorld()))
	{
		// Mira can blink; then choose Cael with the keys and run him through the same things.
		AShardboundGuardian* Stone = *TActorIterator<AShardboundGuardian>(GetWorld());
		const FString Now = Hero->Playing()->GetName();
		if (Step == 43)
		{
			Check(TEXT("Mira has a blink"), Hero->GetMesh()->GetSkeletalMeshAsset()->FindMorphTarget(TEXT("EYE_Close")) != nullptr);
			Player->SetViewTarget(Hero);
			Stone->Restore();
			Hero->SetActorLocation(FVector(600.0, 250.0, At.Z));
			Player->SetControlRotation(FRotator(-8.f, 14.f, 0.f));
			Send(EKeys::Tab, true);
		}
		else if (Step == 44)
		{
			Send(EKeys::Tab, false);
			Check(TEXT("Tab offers the choice of hero"), CastChecked<AShardboundPlayerController>(Player)->IsChoosing());
			FScreenshotRequest::RequestScreenshot(TEXT("choose"), true, false);
			Wait = 1.f;
		}
		else if (Step == 45)
		{
			Send(EKeys::Two, true);
		}
		else if (Step == 46)
		{
			Send(EKeys::Two, false);
			Check(TEXT("2 chooses Cael"), Hero->GetHeroIndex() == 1 && Now == TEXT("A_Cael_Idle") && Hero->GetHealth() == 130.f);
			Check(TEXT("Cael has a blink and a serious face"), Hero->GetMesh()->GetSkeletalMeshAsset()->FindMorphTarget(TEXT("EYE_Close"))
				&& Hero->GetMesh()->GetSkeletalMeshAsset()->FindMorphTarget(TEXT("ALL_Serious")));
			FScreenshotRequest::RequestScreenshot(TEXT("cael"), false, false);
			Send(Keys->KeyFor(TEXT("MoveForward")), true);
			Wait = 0.4f;
		}
		else if (Step == 47)
		{
			Check(TEXT("Cael runs"), Now == TEXT("A_Cael_Run"));
			FScreenshotRequest::RequestScreenshot(TEXT("cael_run"), false, false);
			Send(Keys->KeyFor(TEXT("MoveForward")), false);
			const FVector Near = Stone->GetActorLocation() - FVector(200.0, 0.0, 0.0);
			Hero->SetActorLocation(FVector(Near.X, Near.Y, At.Z));
			Player->SetControlRotation(FRotator(-10.f, 0.f, 0.f));
			Start.X = Stone->GetHealth();
			Wait = 0.6f;
		}
		else if (Step == 48)
		{
			Send(Keys->KeyFor(TEXT("Attack")), true);
			Wait = 0.45f;
		}
		else if (Step == 49)
		{
			Send(Keys->KeyFor(TEXT("Attack")), false);
			Check(TEXT("Cael cuts the guardian"), Now == TEXT("A_Cael_Slash_Attack") && Stone->GetHealth() < Start.X);
			FScreenshotRequest::RequestScreenshot(TEXT("cael_fight"), true, false);
			Wait = 1.f;
		}
		else if (Step == 50)
		{
			const FVector From = At + Hero->GetActorForwardVector() * 230.0 + Hero->GetActorRightVector() * 60.0 + FVector(0.0, 0.0, 50.0);
			Stone->Restore();
			Hero->SetActorLocation(FVector(300.0, 100.0, At.Z));
			Player->SetControlRotation(FRotator(0.f, 180.f, 0.f));
			ACameraActor* Close = GetWorld()->SpawnActor<ACameraActor>(FVector(60.0, 30.0, At.Z + 40.0), FRotator(-6.f, 16.f, 0.f));
			Close->GetCameraComponent()->SetConstraintAspectRatio(false);
			Close->GetCameraComponent()->SetFieldOfView(55.f);
			Player->SetViewTarget(Close);
			Wait = 3.f;
		}
		else if (Step == 51)
		{
			FScreenshotRequest::RequestScreenshot(TEXT("cael_front"), false, false);
			Wait = 2.f;
		}
		else
		{
			Player->SetViewTarget(Hero);
		}
	}
	else if (Step >= 53 && Step < 53 + 4 * 2 * 4 && Hero->Playing() && TActorIterator<AShardboundGuardian>(GetWorld()))
	{
		// Every ability of both heroes against the guardian: set up, press, then look as it lands.
		AShardboundGuardian* Stone = *TActorIterator<AShardboundGuardian>(GetWorld());
		const int32 Index = (Step - 53) / 4, Part = (Step - 53) % 4;
		const int32 Who = Index / 4, Slot = Index % 4;
		const FKey Key = Keys->KeyFor(*FString::Printf(TEXT("Ability%d"), Slot + 1));
		// Seconds after the key at which the picture is best, and how far off to stand.
		static const float Moment[2][4] = { { 0.47f, 0.43f, 0.14f, 0.9f }, { 0.13f, 0.5f, 0.17f, 0.56f } };
		static const float Distance[2][4] = { { 600.f, 550.f, 330.f, 650.f }, { 250.f, 600.f, 340.f, 330.f } };
		if (Part == 0)
		{
			Stone->Restore();
			Hero->Become(Who);
			const FVector Spot = Stone->GetActorLocation() - FVector(Distance[Who][Slot], 0.0, 0.0);
			Hero->SetActorLocation(FVector(Spot.X, Spot.Y, At.Z));
			Player->SetViewTarget(Hero);
			Player->SetControlRotation(FRotator(-14.f, 0.f, 0.f));
			Wait = 0.9f;
		}
		else if (Part == 1)
		{
			Start.X = Stone->GetHealth();
			Send(Key, true);
			Wait = Moment[Who][Slot];
		}
		else if (Part == 2)
		{
			Send(Key, false);
			FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("fx_%s_%d"), Hero->GetKit().Name, Slot + 1), false, false);
			// Cael's Guard does no harm; it is the only one with a shield.
			if (Who == 1 && Slot == 1)
			{
				Check(TEXT("Guard gives a shield"), Hero->GetShield() > 0.f);
			}
			Wait = 1.5f;
		}
		else if (Who != 1 || Slot != 1)
		{
			Check(*FString::Printf(TEXT("%s ability %d hurts the guardian"), Hero->GetKit().Name, Slot + 1), Stone->GetHealth() < Start.X);
		}
	}
	else if (Step == 85)
	{
		Send(EKeys::Escape, true);
	}
	else if (Step == 86)
	{
		Send(EKeys::Escape, false);
		Check(TEXT("Escape shows the settings"), CastChecked<AShardboundPlayerController>(Player)->IsInSettings());
		Check(TEXT("settings pauses world"), UGameplayStatics::IsGamePaused(this));
		PauseHealth = Hero->GetHealth();
		PauseWorldTime = GetWorld()->GetTimeSeconds();
		PauseHeroLocation = At;
		if (TActorIterator<AShardboundGuardian> Stone(GetWorld()); Stone) { PauseGuardianLocation = Stone->GetActorLocation(); }
		Start.X = GetDefault<UShardboundSettings>()->bShake;
		Send(EKeys::Five, true);
	}
	else if (Step == 87)
	{
		Send(EKeys::Five, false);
		Check(TEXT("5 switches screen shake"), GetDefault<UShardboundSettings>()->bShake != (Start.X != 0.0));
		bool bGuardianStill = true;
		if (TActorIterator<AShardboundGuardian> Stone(GetWorld()); Stone) { bGuardianStill = Stone->GetActorLocation().Equals(PauseGuardianLocation); }
		Check(TEXT("settings freezes combat"), UGameplayStatics::IsGamePaused(this) && Hero->GetHealth() == PauseHealth && At.Equals(PauseHeroLocation) && bGuardianStill
			&& FMath::IsNearlyEqual(GetWorld()->GetTimeSeconds(), PauseWorldTime));
		FScreenshotRequest::RequestScreenshot(TEXT("settings"), true, false);
		Wait = 1.f;
	}
	else if (Step == 88)
	{
		GetMutableDefault<UShardboundSettings>()->bShake = false;
		const float PreviousShake = Hero->GetShake();
		Hero->Shake(10.f);
		Check(TEXT("no shake when it is off"), FMath::IsNearlyEqual(Hero->GetShake(), PreviousShake));
		GetMutableDefault<UShardboundSettings>()->bShake = bOriginalShake;
		for (const TCHAR* Cue : { TEXT("lance_hit"), TEXT("sword_hit"), TEXT("hero_hurt"), TEXT("lance_cast"), TEXT("cleave_cast"), TEXT("rush"),
			TEXT("guard"), TEXT("mark_cast"), TEXT("big_mark"), TEXT("blast"), TEXT("big_blast"), TEXT("dodge"), TEXT("circle_warning"),
			TEXT("slam"), TEXT("enemy_down"), TEXT("victory"), TEXT("defeat"), TEXT("footstep_concrete") })
		{
			Check(*FString::Printf(TEXT("sound %s played"), Cue), ShardboundSound::Played(Cue) > 0);
		}
	}
	else if (Step == 89)
	{
		Send(EKeys::Escape, true);
	}
	else if (Step == 90)
	{
		Send(EKeys::Escape, false);
		Check(TEXT("Escape resumes gameplay"), !UGameplayStatics::IsGamePaused(this) && !CastChecked<AShardboundPlayerController>(Player)->IsInSettings());
	}
	else if (Step == 91)
	{
		// Fresh hero and clear spawn area, independent of the earlier fight and cooldowns.
		Hero->Become(0);
		Hero->SetActorLocation(FVector(0.0, 0.0, At.Z));
		Hero->GetCharacterMovement()->StopMovementImmediately();
		Player->SetControlRotation(FRotator(-10.f, 0.f, 0.f));
		Wait = 0.2f;
	}
	else if (Step == 92)
	{
		Start = At;
		// The movement and dodge presses reach PlayerInput in the same frame.
		Send(Keys->KeyFor(TEXT("MoveBack")), true);
		Send(Keys->KeyFor(TEXT("Dodge")), true);
		Wait = 0.35f;
	}
	else if (Step == 93)
	{
		Send(Keys->KeyFor(TEXT("Dodge")), false);
		Send(Keys->KeyFor(TEXT("MoveBack")), false);
		Check(TEXT("same-frame back and dodge travels backward"), Start.X - At.X > 200.0 && !Hero->IsDodgeReady());
	}
	else
	{
		UE_LOG(LogSmoke, Display, TEXT("SMOKE DONE: %d failures"), Failures);
		UKismetSystemLibrary::QuitGame(this, Player, EQuitPreference::Quit, false);
		SetActorTickEnabled(false);
	}
	++Step;
}


// Fixture moves between lessons deliberately isolate the real input paths from map navigation.
// No synthetic completion events, direct damage, cooldown resets or forced victories.
void AShardboundSmokeTest::TickOpening()
{
	using namespace ShardboundOpening;
	AShardboundPlayerController* Player = Cast<AShardboundPlayerController>(UGameplayStatics::GetPlayerController(this, 0));
	AShardboundCharacter* Hero = Player ? Player->GetPawn<AShardboundCharacter>() : nullptr;
	const UShardboundKeyBindings* Keys = GetDefault<UShardboundKeyBindings>();
	const auto Key = [this, Keys](const TCHAR* Action, bool bDown) { Send(Keys->KeyFor(FName(Action)), bDown); };
	const auto Finish = [this, Player, &Key]()
	{
		for (const TCHAR* Action : { TEXT("MoveForward"), TEXT("MoveBack"), TEXT("Attack"), TEXT("Ability1"), TEXT("Dodge") }) { Key(Action, false); }
		UE_LOG(LogSmoke, Display, TEXT("OPENING SMOKE DONE: %d failures"), Failures);
		SetActorTickEnabled(false);
		UKismetSystemLibrary::QuitGame(this, Player, EQuitPreference::Quit, false);
	};
	const auto Expect = [this, &Finish](const TCHAR* Name, bool bPassed)
	{
		UE_LOG(LogSmoke, Display, TEXT("OPENING SMOKE %s: %s"), bPassed ? TEXT("PASS") : TEXT("FAIL"), Name);
		if (!bPassed) { ++Failures; Finish(); }
		return bPassed;
	};
	if (!Player || !Hero)
	{
		UE_LOG(LogSmoke, Error, TEXT("OPENING SMOKE FAIL: controller or hero missing"));
		++Failures;
		SetActorTickEnabled(false);
		UKismetSystemLibrary::QuitGame(this, Player, EQuitPreference::Quit, false);
		return;
	}
	const auto& Flow = Player->GetOpeningFlow();
	const auto Place = [Hero, Player](FVector Spot, float Yaw = 0.f)
	{
		Hero->GetCharacterMovement()->StopMovementImmediately();
		Hero->SetActorLocation(Spot + FVector(0, 0, 120));
		Player->SetControlRotation(FRotator(-10.f, Yaw, 0));
	};
	FString Choice;
	FParse::Value(FCommandLine::Get(), TEXT("OpeningHero="), Choice);
	const int32 Pick = Choice.Equals(TEXT("Cael"), ESearchCase::IgnoreCase) ? 1 : 0;
	Wait = 0.3f;
	if (Step == 0)
	{
		UE_LOG(LogSmoke, Display, TEXT("OPENING SMOKE HERO: %s"), Pick == 0 ? TEXT("Mira") : TEXT("Cael"));
		if (!Expect(TEXT("prologue starts with no chosen hero"), Player->IsOpeningPreview() && Flow.GetBeat() == EBeat::Prologue && Flow.GetHeroIndex() == INDEX_NONE)) { return; }
		Send(EKeys::One, true);
		Key(TEXT("MoveForward"), true);
		Start = Hero->GetActorLocation();
	}
	else if (Step == 1)
	{
		Send(EKeys::One, false);
		Key(TEXT("MoveForward"), false);
		if (!Expect(TEXT("prologue locks selection and movement"), Flow.GetBeat() == EBeat::Prologue && FVector::Dist2D(Start, Hero->GetActorLocation()) < 10.f)) { return; }
		if (FParse::Param(FCommandLine::Get(), TEXT("OpeningWatch"))) { Wait = 0.5f; FightTicks = 0; }
		else { Send(EKeys::Enter, true); }
	}
	else if (Step == 2)
	{
		Send(EKeys::Enter, false);
        if (Flow.GetBeat() == EBeat::Prologue && FParse::Param(FCommandLine::Get(), TEXT("OpeningWatch")) && ++FightTicks < 260)
        {
            Wait = 0.5f;
            return;
        }
        FightTicks = 0;
        if (!Expect(TEXT("prologue reaches explicit choice"), Flow.GetBeat() == EBeat::Select && Flow.GetHeroIndex() == INDEX_NONE)) { return; }
		FScreenshotRequest::RequestScreenshot(TEXT("opening_choice"), false, false);
		Send(Pick == 0 ? EKeys::One : EKeys::Two, true);
	}
	else if (Step == 3)
	{
		Send(Pick == 0 ? EKeys::One : EKeys::Two, false);
        if (Player->GetOpeningPresentation().bRevealActive && ++FightTicks < 90)
        {
            Wait = 0.3f;
            return;
        }
        if (!Expect(TEXT("chosen hero enters village"), Flow.GetBeat() == EBeat::Village && Flow.GetHeroIndex() == Pick && Hero->GetHeroIndex() == Pick && !Player->GetOpeningPresentation().bRevealActive)) { return; }
		Place(FVector(100, 0, 0));
		Key(TEXT("MoveForward"), true);
		Wait = 0.65f;
	}
	else if (Step == 4)
	{
		Key(TEXT("MoveForward"), false);
		if (!Expect(TEXT("movement reaches village marker"), Flow.HasReachedVillageMarker())) { return; }
		Key(TEXT("Attack"), true);
	}
	else if (Step == 5)
	{
		Key(TEXT("Attack"), false);
		if (!Expect(TEXT("context click completes village"), Flow.GetBeat() == EBeat::Attack)) { return; }
		TActorIterator<AShardboundGuardian> Stone(GetWorld());
		if (!Expect(TEXT("practice target available"), static_cast<bool>(Stone))) { return; }
		const FVector At = Stone->GetActorLocation();
		Place(FVector(At.X - 220, At.Y, 0));
	}
	else if (Step == 6)
	{
		Key(TEXT("Attack"), true);
		Wait = 1.f;
	}
	else if (Step == 7)
	{
		Key(TEXT("Attack"), false);
		if (!Expect(TEXT("actual basic hit completes practice"), Flow.GetBeat() == EBeat::Ability)) { return; }
		Key(TEXT("Ability1"), true);
		Wait = 1.5f;
	}
	else if (Step == 8)
	{
		Key(TEXT("Ability1"), false);
		if (!Expect(TEXT("actual ability hit completes practice"), Flow.GetBeat() == EBeat::Dodge)) { return; }
		Place(FVector(350, 0, 0));
	}
	else if (Step == 9)
	{
		Key(TEXT("Attack"), true);
		Wait = 0.3f;
	}
	else if (Step == 10)
	{
		Key(TEXT("Attack"), false);
		Key(TEXT("MoveBack"), true);
		Key(TEXT("Dodge"), true);
		Wait = 0.3f;
	}
	else if (Step == 11)
	{
		Key(TEXT("Dodge"), false);
		Key(TEXT("MoveBack"), false);
		Wait = 1.2f;
	}
	else if (Step == 12)
	{
		if (!Expect(TEXT("timed actual dodge exits harmless warning"), Flow.GetBeat() == EBeat::Trial && Hero->GetHealth() == Hero->GetMaxHealth())) { return; }
		Place(FVector(1100, 450, 0));
	}
	else if (Step == 13)
	{
		Key(TEXT("Attack"), true);
	}
	else if (Step == 14)
	{
		Key(TEXT("Attack"), false);
		if (!Expect(TEXT("trial explicitly starts"), Flow.GetBeat() == EBeat::Trial && Flow.IsTrialActive())) { return; }
		FightTicks = 0;
	}
	else if (Step == 15)
	{
		// Actual movement and basic attack, with a frame-rate-independent bounded timeout.
		TActorIterator<AShardboundGuardian> Stone(GetWorld());
		if (!Stone) { Expect(TEXT("guardian available for trial"), false); return; }
		const auto Report = [this, &Stone, Hero]()
		{
			UE_LOG(LogSmoke, Display, TEXT("Opening trial: %d ticks, hero health %.1f, guardian health %.1f"), FightTicks, Hero->GetHealth(), Stone->GetHealth());
		};
		if (Flow.GetBeat() == EBeat::Depart)
		{
			Key(TEXT("MoveForward"), false); Key(TEXT("MoveBack"), false); Key(TEXT("Attack"), false); Key(TEXT("Dodge"), false);
			Report();
			if (!Expect(TEXT("trial won through real actions"), Hero->IsAlive())) { return; }
			Place(FVector(-650, 0, 0));
		}
		else
		{
			if (Flow.NeedsRetry() || !Hero->IsAlive() || ++FightTicks > 1500)
			{
				Report();
				Expect(TEXT("trial won through real actions"), false);
				return;
			}
			const FVector To = Stone->GetActorLocation() - Hero->GetActorLocation();
			Player->SetControlRotation(FRotator(-10.f, To.Rotation().Yaw, 0.f));
			const float Reach = Hero->GetKit().Reach + AShardboundGuardian::BodyRadius - 8.f;
			const bool bBack = Stone->IsWindingUp() && Stone->IsMarked(Hero->GetActorLocation());
			const bool bForward = !Stone->IsWindingUp() && To.Size2D() > Reach;
			if (bBack != bFightBack) { Key(TEXT("MoveBack"), bBack); bFightBack = bBack; }
			if (bForward != bFightForward) { Key(TEXT("MoveForward"), bForward); bFightForward = bForward; }
			// Walks out of the mark without dodging: a dodge on every wind-up throws the Blade so far that
			// he never gets back into range. The dodge key itself is checked in the dodge lesson.
			Key(TEXT("Attack"), !Stone->IsWindingUp() && To.Size2D() <= Reach + 8.f && FightTicks % 2 == 0);
			Wait = 0.08f;
			return;
		}
	}
	else if (Step == 16)
	{
		Key(TEXT("Attack"), true);
	}
	else if (Step == 17)
	{
		Key(TEXT("Attack"), false);
		if (!Expect(TEXT("explicit departure keeps protagonist"), Flow.GetBeat() == EBeat::Complete && Flow.GetHeroIndex() == Pick && !Flow.WasAssisted())) { return; }
        if (!Expect(TEXT("physical arrival scene entered"), ShardboundOpeningArrival::Contains(Hero->GetActorLocation()) &&
            FVector::Dist2D(Hero->GetActorLocation(), ShardboundOpeningArrival::SpawnLocation()) < 300.f)) { return; }
        FScreenshotRequest::RequestScreenshot(TEXT("opening_arrival"), false, false);
        Start = Hero->GetActorLocation();
        Key(TEXT("MoveForward"), true);
        FightTicks = 0;
        Wait = 0.5f;
    }
    else if (Step == 18)
    {
        const FVector At = Hero->GetActorLocation();
        const bool bReachedPlaza = FVector::Dist2D(At, ShardboundOpeningArrival::PlazaLocation()) < 300.f;
        if (!bReachedPlaza && ShardboundOpeningArrival::Contains(At) && ++FightTicks < 24) { Wait = 0.35f; return; }
        Key(TEXT("MoveForward"), false);
        if (!Expect(TEXT("arrival remains navigable"), bReachedPlaza && ShardboundOpeningArrival::Contains(At) &&
            At.X - Start.X > 2000.f)) { return; }
        FScreenshotRequest::RequestScreenshot(TEXT("opening_arrival_walk"), false, false);
        FightTicks = 0;
    }
    else if (Step == 19)
    {
        if (!Hero->IsDodgeReady() && ++FightTicks < 30) { Wait = 0.5f; return; }
        Start = Hero->GetActorLocation();
        Key(TEXT("MoveBack"), true);
        Key(TEXT("Dodge"), true);
        Wait = 0.4f;
    }
    else if (Step == 20)
    {
        Key(TEXT("MoveBack"), false);
        Key(TEXT("Dodge"), false);
        if (!Expect(TEXT("arrival permits learned dodge"), !Hero->IsDodgeReady() &&
            ShardboundOpeningArrival::Contains(Hero->GetActorLocation()) &&
            Start.X - Hero->GetActorLocation().X > 150.f)) { return; }
        Finish();
        return;
	}
	++Step;
}
