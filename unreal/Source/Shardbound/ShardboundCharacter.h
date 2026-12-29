#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "ShardboundCharacter.generated.h"

class UAnimSequence;
class UCameraComponent;
class UMaterialInstanceDynamic;
class USpringArmComponent;
class UStaticMeshComponent;

/** The hero the player controls, seen from a camera behind their right shoulder. Mira if she is imported, otherwise a cylinder. */
UCLASS()
class AShardboundCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AShardboundCharacter();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	/** X is away from the camera, Y is to the right. */
	void Steer(FVector2D Direction);
	void AimAt(const FVector& Point);
	void Attack();
	void UseAbility(int32 Slot);
	void Dodge();

	bool IsAbilityReady(int32 Slot) const;
	bool IsDodgeReady() const;

	static constexpr float MaxHealth = 100.f;

	/** A blow that has landed. */
	void TakeHit(float Damage);
	bool IsAlive() const { return Health > 0.f; }
	float GetHealth() const { return Health; }
	void SetHealth(float Value) { Health = Value; }

	/** The animation playing now, or nothing without Mira. */
	const UAnimSequence* Playing() const { return Current; }

	/** True while a building stands between Mira and the sun. */
	bool IsInShade() const { return bInShade; }

private:
	static constexpr int32 AbilityCount = 4;
	static constexpr float DodgeSpeed = 2600.f;
	static constexpr float DodgeSeconds = 0.15f;
	static constexpr float DodgeCooldown = 2.f;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USpringArmComponent> CameraArm;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UCameraComponent> Camera;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> Nose;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Idle;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Walk;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Run;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Lance;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Current;

	/** Mira's materials, which are unlit and so are told when she is in shadow. */
	UPROPERTY()
	TArray<TObjectPtr<UMaterialInstanceDynamic>> Skins;

	bool bInShade = false;
	float Shade = 0.f;
	void Draw(UMeshComponent* Part);
	void FallIntoShade(float DeltaTime);

	float LanceLeft = 0.f;
	float Health = MaxHealth;
	/** Seconds until the thrust in progress lands, and how long until the hero stands up again. */
	float StrikeIn = 0.f;
	float DownLeft = 0.f;

	/** Hurts the guardian if it is in reach in front of the hero. */
	void Strike(float Range, float Arc, float Damage);

	void Animate(float DeltaTime);
	void Play(UAnimSequence* Animation, bool bLoop, float Rate);

	FVector Aim = FVector::ForwardVector;
	FVector Heading = FVector::ForwardVector;
	float DodgeLeft = 0.f;
	double DodgeReadyAt = 0.0;
	double AbilityReadyAt[AbilityCount] = {};
};
