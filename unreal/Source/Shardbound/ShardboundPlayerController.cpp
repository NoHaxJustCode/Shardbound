#include "ShardboundPlayerController.h"

#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "ShardboundCharacter.h"
#include "ShardboundKeyBindings.h"

AShardboundPlayerController::AShardboundPlayerController()
{
	bShowMouseCursor = true;
	DefaultMouseCursor = EMouseCursor::Crosshairs;
}

void AShardboundPlayerController::BeginPlay()
{
	Super::BeginPlay();

	FInputModeGameAndUI Mode;
	Mode.SetHideCursorDuringCapture(false);
	Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
	SetInputMode(Mode);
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
	Mapping = NewObject<UInputMappingContext>(this, TEXT("ShardboundMapping"));
	BuildMapping();

	UEnhancedInputComponent* Input = CastChecked<UEnhancedInputComponent>(InputComponent);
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

	// The hero faces the point on the ground under the cursor, at the hero's own height.
	AShardboundCharacter* Hero = GetPawn<AShardboundCharacter>();
	FVector Origin, Direction;
	if (Hero && DeprojectMousePositionToWorld(Origin, Direction) && !FMath::IsNearlyZero(Direction.Z))
	{
		const double Distance = (Hero->GetActorLocation().Z - Origin.Z) / Direction.Z;
		if (Distance > 0.0)
		{
			Hero->AimAt(Origin + Direction * Distance);
		}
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
