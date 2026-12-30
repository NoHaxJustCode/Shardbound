#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShardboundSound.generated.h"

class UAudioComponent;
class USoundBase;

/** The player's choices about sound and shake, saved per user. */
UCLASS(Config = GameUserSettings)
class UShardboundSettings : public UObject
{
	GENERATED_BODY()

public:
	UPROPERTY(Config)
	float MusicVolume = 0.7f;

	UPROPERTY(Config)
	float EffectsVolume = 1.f;

	UPROPERTY(Config)
	bool bShake = true;
};

/** Sound effects, played at the loudness they were mixed for (art-source/audio). */
namespace ShardboundSound
{
	/** Plays a cue, such as "slam" or "sword_hit". Cues with several takes never repeat one twice in a row. */
	void Play(const UObject* World, FName Cue);
	/** How often a cue has been played since the game started, for the self-test. */
	int32 Played(FName Cue);
}

/** The town theme, and the fight theme from when the guardian notices the hero until a little after it stops. */
UCLASS()
class AShardboundMusic : public AActor
{
	GENERATED_BODY()

public:
	AShardboundMusic();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	bool IsPlayingFight() const { return CalmIn > 0.f; }

	/** Steps back for a moment, so that a victory or defeat phrase is heard. */
	static void Duck(const UObject* World);

private:
	UPROPERTY()
	TObjectPtr<UAudioComponent> Town;

	UPROPERTY()
	TObjectPtr<UAudioComponent> Fight;

	float TownLevel = 1.f;
	float FightLevel = 0.f;
	float CalmIn = 0.f;
	float DuckIn = 0.f;

	UAudioComponent* Track(const TCHAR* Name);
};
