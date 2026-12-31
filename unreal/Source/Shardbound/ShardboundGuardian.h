#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShardboundGuardian.generated.h"

class AShardboundCharacter; class AShardboundPlayerController;
class UAnimSequence;
class UCapsuleComponent;
class USkeletalMeshComponent;

/**
 * The stone guardian. It notices the hero, walks up and slams a marked circle; standing outside the circle
 * when it fills avoids the hit. The circle drawn is the area that damages. Numbers are provisional.
 */
UCLASS()
class AShardboundGuardian : public AActor
{
	GENERATED_BODY()

public:
	static constexpr float MaxHealth = 300.f;
	static constexpr float BodyRadius = 100.f;

	static bool IsAvailable();

	AShardboundGuardian();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	/** A hit from the hero. */
	void Hurt(float Damage, bool bBasic = false);
	bool CanReceiveHit() const;
	/** Opening only: inert target, practice warning, gated trial and checkpoint. */
	void UpdateOpening(AShardboundPlayerController& Player);
	bool InteractOpening(AShardboundPlayerController& Player);
	/** Back home, standing, with full health. */
	void Restore();

	float GetHealth() const { return Health; }
	/** MaxHealth, more for each time it has been beaten. */
	float GetMaxHealth() const;
	int32 GetTier() const;
	/** Gear can slow its walk for a while. */
	void Slow(float Seconds) { SlowLeft = FMath::Max(SlowLeft, Seconds); }
	bool IsEngaged() const { return State != EState::Waiting && State != EState::Fallen; }
	bool IsFallen() const { return State == EState::Fallen; }
	bool IsWindingUp() const { return State == EState::Windup; }
	bool IsMarked(const FVector& Point) const;

private:
	enum class EState : uint8 { Waiting, Chasing, Windup, Recovering, Returning, Fallen };

	// Numbers from the prototype rules (reference/godot-rules), at two centimetres to its unit, except the recovery.
	static constexpr float Sight = 840.f;
	static constexpr float Leash = 2200.f;
	static constexpr float Pace = 300.f;
	static constexpr float Reach = 320.f;
	static constexpr float SlamRadius = 220.f;
	static constexpr float SlamDamage = 25.f;
	static constexpr float WindupSeconds = 1.2f;
	// Long enough for a short-reached hero to step out of the slam and get one swing back in. Was 0.9, which a
	// hero who dodged clear could never beat. See docs/production/unreal-balance-guardian.md.
	static constexpr float RecoverSeconds = 1.1f;
	static constexpr float RiseSeconds = 15.f;
	static constexpr float HalfHeight = 170.f;

	UPROPERTY()
	TObjectPtr<UCapsuleComponent> Solid;

	UPROPERTY()
	TObjectPtr<USkeletalMeshComponent> Figure;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Idle;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Walk;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Slam;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Current;

	EState State = EState::Waiting;
	float Health = MaxHealth;
	float Timer = 0.f;
	float SlowLeft = 0.f;
	FVector Home = FVector::ZeroVector;
	FRotator HomeFacing = FRotator::ZeroRotator;
	FVector Mark = FVector::ZeroVector;

	int32 OpeningStage = INDEX_NONE;
	bool bVillageCrossed = false;
	bool bOpeningStandIn = false;
	double PracticeStarted = -1.0;
	FVector PracticeMark = FVector::ZeroVector;
	bool bPracticeEvaded = false;
	void EnsureOpeningStandIn();

	AShardboundCharacter* Hero() const;
	/** Draws the warning on the ground for as long as this wind-up lasts. */
	void Warn();
	int32 Attack = 0;
	void Play(UAnimSequence* Animation, bool bLoop, float Rate);
	/** Walks toward a point and faces it. */
	void Head(const FVector& Target, float DeltaTime);
};
