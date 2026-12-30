#include "ShardboundPlayerController.h"

#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ShardboundGuardian.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "ShardboundCharacter.h"
#include "ShardboundCombatIntent.h"
#include "ShardboundKeyBindings.h"
#include "ShardboundSound.h"

AShardboundPlayerController::AShardboundPlayerController()
{
	bShowMouseCursor = false;
	// PlayerTick owns the raw settings shortcuts, so it must run during a world pause.
	PrimaryActorTick.bTickEvenWhenPaused = true;
	bShouldPerformFullTickWhenPaused = true;
}

void AShardboundPlayerController::BeginPlay()
{
	Super::BeginPlay();

	CaptureMouse(true);
	GetWorld()->SpawnActor<AShardboundMusic>();
	// The game opens on the choice of hero, unless the command line has already made it.
	FString Wanted;
	bChoosing = !FParse::Param(FCommandLine::Get(), TEXT("SmokeTest")) && !FParse::Value(FCommandLine::Get(), TEXT("Hero="), Wanted);
	if (PlayerCameraManager)
	{
		PlayerCameraManager->ViewPitchMin = -60.f;
		PlayerCameraManager->ViewPitchMax = 40.f;
	}
	SetControlRotation(FRotator(-10.f, 0.f, 0.f));
}

void AShardboundPlayerController::CaptureMouse(bool bCapture)
{
	bMouseCaptured = bCapture;
	bShowMouseCursor = !bCapture;
	if (bCapture)
	{
		FInputModeGameOnly Mode;
		Mode.SetConsumeCaptureMouseDown(false);
		SetInputMode(Mode);
	}
	else
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		SetInputMode(Mode);
	}
}

void AShardboundPlayerController::ToggleSettings()
{
	if (bMouseCaptured)
	{
		// Pause first: never take inputs away from the player while the fight is running.
		if (!IsPaused())
		{
			if (!SetPause(true))
			{
				ClientMessage(TEXT("Cannot pause the game right now."));
				return;
			}
			bPausedForSettings = true;
		}
		CaptureMouse(false);
	}
	else
	{
		// Do not remove a pause that another system owns.
		if (bPausedForSettings && IsPaused() && !SetPause(false))
		{
			ClientMessage(TEXT("Cannot resume the game right now."));
			return;
		}
		bPausedForSettings = false;
		CaptureMouse(true);
	}
}

void AShardboundPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();

	for (const FShardboundKeyBinding& Binding : UShardboundKeyBindings::Defaults())
	{
		UInputAction* Action = NewObject<UInputAction>(this, Binding.Action);
		Action->ValueType = EInputActionValueType::Boolean;
		Actions.Add(Binding.Action, Action);
	}
	// Looking is the mouse itself, so it is not one of the rebindable keys.
	LookAction = NewObject<UInputAction>(this, TEXT("Look"));
	LookAction->ValueType = EInputActionValueType::Axis2D;

	Mapping = NewObject<UInputMappingContext>(this, TEXT("ShardboundMapping"));
	BuildMapping();

	UEnhancedInputComponent* Input = CastChecked<UEnhancedInputComponent>(InputComponent);
	Input->BindAction(LookAction, ETriggerEvent::Triggered, this, &AShardboundPlayerController::Look);
	const TPair<FName, FVector2D> Moves[] = {
		{ TEXT("MoveForward"), FVector2D(1.0, 0.0) },
		{ TEXT("MoveBack"), FVector2D(-1.0, 0.0) },
		{ TEXT("MoveRight"), FVector2D(0.0, 1.0) },
		{ TEXT("MoveLeft"), FVector2D(0.0, -1.0) },
	};
	for (const TPair<FName, FVector2D>& Step : Moves)
	{
		Input->BindAction(Actions[Step.Key], ETriggerEvent::Triggered, this, &AShardboundPlayerController::Move, Step.Value);
	}
	Input->BindAction(Actions[TEXT("Attack")], ETriggerEvent::Started, this, &AShardboundPlayerController::Attack);
	Input->BindAction(Actions[TEXT("Dodge")], ETriggerEvent::Started, this, &AShardboundPlayerController::Dodge);
	for (int32 Slot = 0; Slot < 4; ++Slot)
	{
		const FName Name(*FString::Printf(TEXT("Ability%d"), Slot + 1));
		Input->BindAction(Actions[Name], ETriggerEvent::Started, this, &AShardboundPlayerController::Ability, Slot);
	}
}

void AShardboundPlayerController::BuildMapping()
{
	const UShardboundKeyBindings* Bindings = GetDefault<UShardboundKeyBindings>();
	Mapping->UnmapAll();
	for (const TPair<FName, TObjectPtr<UInputAction>>& Entry : Actions)
	{
		Mapping->MapKey(Entry.Value, Bindings->KeyFor(Entry.Key));
	}

	Mapping->MapKey(LookAction, EKeys::Mouse2D);

	if (const ULocalPlayer* Local = GetLocalPlayer())
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem = Local->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
		{
			Subsystem->RemoveMappingContext(Mapping);
			Subsystem->AddMappingContext(Mapping, 0);
		}
	}
}

void AShardboundPlayerController::Rebind(FName Action, const FString& KeyName)
{
	if (GetMutableDefault<UShardboundKeyBindings>()->Rebind(Action, FKey(*KeyName)))
	{
		BuildMapping();
	}
	else
	{
		ClientMessage(FString::Printf(TEXT("Cannot bind %s to %s (invalid, reserved or unsupported key)"), *Action.ToString(), *KeyName));
	}
}

void AShardboundPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);

	// Escape pauses combat and opens settings; the second press resumes.
	if (WasInputKeyJustPressed(EKeys::Escape))
	{
		ToggleSettings();
	}

	if (IsInSettings())
	{
		UShardboundSettings* Settings = GetMutableDefault<UShardboundSettings>();
		const float Music = (WasInputKeyJustPressed(EKeys::Two) ? 0.1f : 0.f) - (WasInputKeyJustPressed(EKeys::One) ? 0.1f : 0.f);
		const float Effects = (WasInputKeyJustPressed(EKeys::Four) ? 0.1f : 0.f) - (WasInputKeyJustPressed(EKeys::Three) ? 0.1f : 0.f);
		const bool bToggle = WasInputKeyJustPressed(EKeys::Five);
		if (Music != 0.f || Effects != 0.f || bToggle)
		{
			Settings->MusicVolume = FMath::Clamp(Settings->MusicVolume + Music, 0.f, 1.f);
			Settings->EffectsVolume = FMath::Clamp(Settings->EffectsVolume + Effects, 0.f, 1.f);
			Settings->bShake ^= bToggle;
			// The self-test must leave the player's choices alone.
			if (!FParse::Param(FCommandLine::Get(), TEXT("SmokeTest")))
			{
				Settings->SaveConfig();
			}
			ShardboundSound::Play(this, "guard");
		}
		// Settings owns its shortcuts; do not select a hero or change aim while paused.
		return;
	}

	// Tab brings the choice of hero back, but not in the middle of a fight.
	if (WasInputKeyJustPressed(EKeys::Tab))
	{
		bool bFighting = false;
		for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
		{
			bFighting |= It->IsEngaged();
		}
		bChoosing = !bFighting && !bChoosing;
	}
	if (bChoosing && !IsInSettings())
	{
		const int32 Picked = WasInputKeyJustPressed(EKeys::One) ? 0 : WasInputKeyJustPressed(EKeys::Two) ? 1 : INDEX_NONE;
		AShardboundCharacter* Chooser = GetPawn<AShardboundCharacter>();
		if (Picked != INDEX_NONE && Chooser && Chooser->IsAlive())
		{
			Chooser->Become(Picked);
			bChoosing = false;
		}
	}

	// The hero aims at whatever is under the crosshair.
	if (AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>())
	{
		FVector Eye;
		FRotator Look;
		GetPlayerViewPoint(Eye, Look);
		// Start level with the hero, so that nothing behind them is picked up.
		const FVector Way = Look.Vector();
		const FVector From = Eye + Way * FMath::Max(0.0, FVector::DotProduct(Hero->GetActorLocation() - Eye, Way));
		const FVector To = From + Way * 5000.0;
		FHitResult Hit;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, From, To, ECC_Visibility, FCollisionQueryParams(NAME_None, false, Hero));
		Hero->AimAt(bHit ? Hit.ImpactPoint : To);
	}
}

void AShardboundPlayerController::Look(const FInputActionValue& Value)
{
	if (bMouseCaptured)
	{
		const FVector2D Travel = Value.Get<FVector2D>();
		AddYawInput(Travel.X);
		AddPitchInput(-Travel.Y);
	}
}

void AShardboundPlayerController::Move(const FInputActionValue& Value, FVector2D Direction)
{
	AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>();
	if (Hero && !bChoosing && !IsInSettings())
	{
		Hero->Steer(Direction);
	}
}

void AShardboundPlayerController::Attack()
{
	AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>();
	if (Hero && !bChoosing && !IsInSettings())
	{
		Hero->Attack();
	}
}

void AShardboundPlayerController::Ability(int32 Slot)
{
	AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>();
	if (Hero && !bChoosing && !IsInSettings())
	{
		Hero->UseAbility(Slot);
	}
}

void AShardboundPlayerController::Dodge()
{
	AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>();
	if (Hero && !bChoosing && !IsInSettings())
	{
		// Enhanced Input delegates can execute before the movement delegates. PlayerInput
		// has already evaluated every key, so sample the currently mapped digital keys.
		const UShardboundKeyBindings* Bindings = GetDefault<UShardboundKeyBindings>();
		const FVector2D Direction = ShardboundCombatIntent::ReadDigitalMove(*Bindings,
			[this](const FKey& Key) { return IsInputKeyDown(Key); });
		Hero->Dodge(Direction);
	}
}
