#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "ShardboundOpeningFlow.h"
#include "ShardboundOpeningPresentation.h"
#include "ShardboundGearUI.h"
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
	bool IsInSettings() const { return !bMouseCaptured && !Bag.bOpen; }
	/** Settings or the gear screen: the hero takes no orders. */
	bool IsInMenu() const { return !bMouseCaptured; }
	const ShardboundGearUI::FState& GetBag() const { return Bag; }
	/** Opens or closes the gear screen (I), pausing the fight as settings do. */
	void ToggleBag();
	/** For the gear pictures: what a click on a listed piece does. */
	void SelectInBag(int32 Id) { Bag.Selected = Id; }

	/** Opt-in tutorial preview; default sandbox behavior is untouched. */
	ShardboundOpeningPresentation::FState& GetOpeningPresentation() { return OpeningPresentation; }
	const ShardboundOpeningPresentation::FState& GetOpeningPresentation() const { return OpeningPresentation; }
	bool IsOpeningPreview() const { return bOpeningPreview; }
	const ShardboundOpening::FFlow& GetOpeningFlow() const { return OpeningFlow; }
	bool SubmitOpeningEvent(ShardboundOpening::EEvent Event, FName Subject = NAME_None, int32 HeroIndex = INDEX_NONE);

	/** Console command, for example: Rebind Dodge LeftShift */
	UFUNCTION(Exec)
	void Rebind(FName Action, const FString& KeyName);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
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
	ShardboundGearUI::FState Bag;
	bool bOpeningPreview = false;
	bool bOpeningMusicStarted = false;
	ShardboundOpening::FFlow OpeningFlow;
	ShardboundOpeningPresentation::FState OpeningPresentation;
	bool OpeningGameplayAllowed() const;
	bool OpeningCombatAllowed(ShardboundOpening::EBeat PracticeBeat) const;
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
