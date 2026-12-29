#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "ShardboundPlayerController.generated.h"

class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

/** Turns the player's keys and mouse into orders for the hero. */
UCLASS()
class AShardboundPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AShardboundPlayerController();

	virtual void PlayerTick(float DeltaTime) override;

	/** True while the choice of hero is on screen. */
	bool IsChoosing() const { return bChoosing; }
	/** True while Escape has freed the mouse, which also shows the sound and shake settings. */
	bool IsInSettings() const { return !bMouseCaptured; }

	/** Console command, for example: Rebind Dodge LeftShift */
	UFUNCTION(Exec)
	void Rebind(FName Action, const FString& KeyName);

protected:
	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;

private:
	UPROPERTY()
	TObjectPtr<UInputMappingContext> Mapping;

	UPROPERTY()
	TObjectPtr<UInputAction> LookAction;

	UPROPERTY()
	TMap<FName, TObjectPtr<UInputAction>> Actions;

	bool bMouseCaptured = true;
	bool bChoosing = false;
	bool bPausedForSettings = false;

	void CaptureMouse(bool bCapture);
	void ToggleSettings();
	void BuildMapping();
	void Look(const FInputActionValue& Value);
	void Move(const FInputActionValue& Value, FVector2D Direction);
	void Attack();
	void Ability(int32 Slot);
	void Dodge();
};
