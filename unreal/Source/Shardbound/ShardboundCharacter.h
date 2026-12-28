#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "ShardboundCharacter.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UStaticMeshComponent;

/** The hero the player controls, seen from a camera behind their right shoulder. Placeholder shapes and tuning. */
UCLASS()
class AShardboundCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AShardboundCharacter();

	virtual void Tick(float DeltaTime) override;

	/** X is away from the camera, Y is to the right. */
	void Steer(FVector2D Direction);
	void AimAt(const FVector& Point);
	void Attack();
	void UseAbility(int32 Slot);
	void Dodge();

	bool IsAbilityReady(int32 Slot) const;
	bool IsDodgeReady() const;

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

	FVector Aim = FVector::ForwardVector;
	FVector Heading = FVector::ForwardVector;
	float DodgeLeft = 0.f;
	double DodgeReadyAt = 0.0;
	double AbilityReadyAt[AbilityCount] = {};
};
