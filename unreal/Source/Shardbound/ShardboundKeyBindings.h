#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"
#include "ShardboundKeyBindings.generated.h"

/** One action and the key the player has on it. */
USTRUCT()
struct FShardboundKeyBinding
{
	GENERATED_BODY()

	UPROPERTY()
	FName Action;

	UPROPERTY()
	FKey Key;
};

/** The player's key choices, saved per user. Anything not rebound uses its default. */
UCLASS(Config = GameUserSettings)
class UShardboundKeyBindings : public UObject
{
	GENERATED_BODY()

public:
	/** Every action the player can rebind, with its default key. */
	static const TArray<FShardboundKeyBinding>& Defaults();

	FKey KeyFor(FName Action) const;

	/** Puts Key on Action. An action that already had Key takes the old one, so no key does two things. */
	bool Rebind(FName Action, FKey Key);

private:
	UPROPERTY(Config)
	TArray<FShardboundKeyBinding> Overrides;

	void Set(FName Action, FKey Key);
};
