#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShardboundGuardian.generated.h"

class AShardboundCharacter;
class UAnimSequence;
class UCapsuleComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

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
	void Hurt(float Damage);
	/** Back home, standing, with full health. */
	void Restore();

	float GetHealth() const { return Health; }
	bool IsEngaged() const { return State != EState::Waiting && State != EState::Fallen; }
	bool IsFallen() const { return State == EState::Fallen; }
	bool IsWindingUp() const { return State == EState::Windup; }
	bool IsMarked(const FVector& Point) const;

private:
	enum class EState : uint8 { Waiting, Chasing, Windup, Recovering, Returning, Fallen };

	// The Godot game's numbers, at two centimetres to its unit.
	static constexpr float Sight = 840.f;
	static constexpr float Leash = 2200.f;
	static constexpr float Pace = 300.f;
	static constexpr float Reach = 320.f;
	static constexpr float SlamRadius = 220.f;
	static constexpr float SlamDamage = 25.f;
	static constexpr float WindupSeconds = 1.2f;
	static constexpr float RecoverSeconds = 0.9f;
	static constexpr float RiseSeconds = 15.f;
	static constexpr float HalfHeight = 170.f;

	UPROPERTY()
	TObjectPtr<UCapsuleComponent> Solid;

	UPROPERTY()
	TObjectPtr<USkeletalMeshComponent> Figure;

	/** The warning: the whole area, and the part that fills as the timer runs. */
	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Edge;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Fill;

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
	float FlashLeft = 0.f;
	FVector Home = FVector::ZeroVector;
	FRotator HomeFacing = FRotator::ZeroRotator;
	FVector Mark = FVector::ZeroVector;

	AShardboundCharacter* Hero() const;
	UStaticMeshComponent* Disc(const FLinearColor& Colour);
	void Show(UStaticMeshComponent* Shown, float Radius, float Height);
	void Play(UAnimSequence* Animation, bool bLoop, float Rate);
	/** Walks toward a point and faces it. */
	void Head(const FVector& Target, float DeltaTime);
};
