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

	/** Keyboard/mouse and digital input keys, excluding the fixed menu shortcuts. */
	static bool IsAssignableKey(FKey Key);

	/** Restore a unique, valid mapping from potentially stale or corrupt config entries. */
	static TArray<FShardboundKeyBinding> Resolve(const TArray<FShardboundKeyBinding>& Saved);

	/** Puts Key on Action, swapping any old owner. bPersist=false applies only in memory. */
	bool Rebind(FName Action, FKey Key, bool bPersist = true);

private:
	UPROPERTY(Config)
	TArray<FShardboundKeyBinding> Overrides;
};
