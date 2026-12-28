#include "ShardboundPlayerController.h"

#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "ShardboundCharacter.h"
#include "ShardboundKeyBindings.h"

AShardboundPlayerController::AShardboundPlayerController()
{
	bShowMouseCursor = false;
}

void AShardboundPlayerController::BeginPlay()
{
	Super::BeginPlay();

	CaptureMouse(true);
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
		ClientMessage(FString::Printf(TEXT("No action %s or key %s"), *Action.ToString(), *KeyName));
	}
}

void AShardboundPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);

	// Escape frees the mouse, for example to close the window, and takes it back.
	if (WasInputKeyJustPressed(EKeys::Escape))
	{
		CaptureMouse(!bMouseCaptured);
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
	if (AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>())
	{
		Hero->Steer(Direction);
	}
}

void AShardboundPlayerController::Attack()
{
	if (AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>())
	{
		Hero->Attack();
	}
}

void AShardboundPlayerController::Ability(int32 Slot)
{
	if (AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>())
	{
		Hero->UseAbility(Slot);
	}
}

void AShardboundPlayerController::Dodge()
{
	if (AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>())
	{
		Hero->Dodge();
	}
}
