#include "ShardboundSmokeTest.h"

#include "Animation/AnimSequence.h"
#include "Animation/SkeletalMeshActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "InputKeyEventArgs.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "ShardboundCharacter.h"
#include "ShardboundKeyBindings.h"
#include "ShardboundTown.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSmoke, Log, All);

AShardboundSmokeTest::AShardboundSmokeTest()
{
	PrimaryActorTick.bCanEverTick = true;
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

	Wait -= DeltaTime;
	if (Wait > 0.f)
	{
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
			Hero->SetActorLocation(FVector(1000.0, 420.0, At.Z));
			Wait = 2.f;
		}
		else
		{
			FScreenshotRequest::RequestScreenshot(TEXT("guardian"), false, false);
			Wait = 2.f;
		}
	}
	else
	{
		UE_LOG(LogSmoke, Display, TEXT("SMOKE DONE: %d failures"), Failures);
		UKismetSystemLibrary::QuitGame(this, Player, EQuitPreference::Quit, false);
		SetActorTickEnabled(false);
	}
	++Step;
}
