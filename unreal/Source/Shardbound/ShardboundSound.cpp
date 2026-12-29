#include "ShardboundSound.h"

#include "Components/AudioComponent.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "ShardboundGuardian.h"
#include "Sound/SoundBase.h"

namespace
{
	/** Loudness in the mix, in decibels. Warnings sit on top because the player has to act on them. */
	struct FCue
	{
		int32 Takes;
		float Decibels;
	};

	const TMap<FName, FCue>& Cues()
	{
		static const TMap<FName, FCue> All = {
			{ "lance_hit", { 3, -8.f } }, { "sword_hit", { 3, -8.f } }, { "hero_hurt", { 3, -5.f } },
			{ "lance_cast", { 3, -11.f } }, { "cleave_cast", { 3, -11.f } }, { "rush", { 3, -11.f } },
			{ "guard", { 1, -9.f } }, { "block", { 3, -7.f } }, { "mark_cast", { 1, -11.f } }, { "big_mark", { 1, -9.f } },
			{ "blast", { 3, -8.f } }, { "big_blast", { 1, -5.f } }, { "dodge", { 3, -13.f } },
			{ "circle_warning", { 1, -4.f } }, { "slam", { 3, -6.f } }, { "enemy_down", { 1, -5.f } },
			{ "victory", { 1, -4.f } }, { "defeat", { 1, -4.f } }, { "footstep_concrete", { 5, -17.f } },
		};
		return All;
	}

	TMap<FName, int32> Counts;
	TMap<FName, int32> LastTake;

	USoundBase* Load(const FString& Name)
	{
		return LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Shardbound/Audio/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

void ShardboundSound::Play(const UObject* World, FName Cue)
{
	const FCue* Found = Cues().Find(Cue);
	if (!Found)
	{
		return;
	}
	FString Name = Cue.ToString();
	if (Found->Takes > 1)
	{
		int32& Last = LastTake.FindOrAdd(Cue);
		Last = (Last + 1 + FMath::RandHelper(Found->Takes - 1)) % Found->Takes;
		Name += Cue == "footstep_concrete" ? FString::Printf(TEXT("_%03d"), Last) : FString::Printf(TEXT("_%d"), Last);
	}
	if (USoundBase* Sound = Load(Name))
	{
		++Counts.FindOrAdd(Cue);
		const float Setting = GetDefault<UShardboundSettings>()->EffectsVolume;
		const float Volume = FMath::Pow(10.f, Found->Decibels / 20.f) * Setting * Setting;
		if (Volume > 0.f)
		{
			UGameplayStatics::PlaySound2D(World, Sound, Volume, Found->Takes > 1 ? FMath::FRandRange(0.97f, 1.03f) : 1.f);
		}
	}
}

int32 ShardboundSound::Played(FName Cue)
{
	return Counts.FindRef(Cue);
}

AShardboundMusic::AShardboundMusic()
{
	PrimaryActorTick.bCanEverTick = true;
	// The music plays on while settings pause the game, so the volume keys must still reach it.
	PrimaryActorTick.bTickEvenWhenPaused = true;
}

UAudioComponent* AShardboundMusic::Track(const TCHAR* Name)
{
	USoundBase* Sound = Load(Name);
	// A silent track is kept running, so that the town theme picks up where it was.
	UAudioComponent* Player = Sound ? UGameplayStatics::CreateSound2D(this, Sound, 1.f, 1.f, 0.f, nullptr, false, false) : nullptr;
	return Player;
}

void AShardboundMusic::BeginPlay()
{
	Super::BeginPlay();
	Town = Track(TEXT("town"));
	Fight = Track(TEXT("combat"));
	if (Town)
	{
		Town->Play();
	}
}

void AShardboundMusic::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	// Paused, only the volume changes: fades and the calm and duck timers wait.
	if (GetWorld()->IsPaused())
	{
		DeltaTime = 0.f;
	}

	bool bHunted = false;
	for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
	{
		bHunted |= It->IsEngaged();
	}
	const bool bWasCalm = CalmIn <= 0.f;
	CalmIn = bHunted ? 2.5f : CalmIn - DeltaTime;
	DuckIn -= DeltaTime;
	// Fight music starts from the top, unless it is still fading out.
	if (bWasCalm && bHunted && Fight && FightLevel <= 0.f)
	{
		Fight->Play();
	}
	const bool bFight = CalmIn > 0.f;
	FightLevel = FMath::FInterpConstantTo(FightLevel, bFight ? 1.f : 0.f, DeltaTime, bFight ? 1.f / 0.3f : 1.f / 1.2f);
	TownLevel = FMath::FInterpConstantTo(TownLevel, bFight ? 0.f : 1.f, DeltaTime, 1.f / 1.2f);

	const float Setting = GetDefault<UShardboundSettings>()->MusicVolume;
	const float All = Setting * Setting * (DuckIn > 0.f ? 0.16f : 1.f);
	if (Town)
	{
		// Never quite zero: the engine would stop the track.
		Town->SetVolumeMultiplier(FMath::Max(0.001f, All * TownLevel));
	}
	if (Fight)
	{
		Fight->SetVolumeMultiplier(FMath::Max(0.001f, All * FightLevel));
		if (FightLevel <= 0.f && Fight->IsPlaying())
		{
			Fight->Stop();
		}
	}
}

void AShardboundMusic::Duck(const UObject* World)
{
	for (TActorIterator<AShardboundMusic> It(World->GetWorld()); It; ++It)
	{
		It->DuckIn = 3.f;
	}
}
