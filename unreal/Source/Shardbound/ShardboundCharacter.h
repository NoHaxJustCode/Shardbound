#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "ShardboundCharacter.generated.h"

class UAnimSequence;
class UCameraComponent;
class UMaterialInstanceDynamic;
class USpringArmComponent;
class UShardboundGear;
class UStaticMeshComponent;
class FShardboundLancePath;
/** What sets one playable hero apart. Distances are centimetres; numbers are provisional. */
struct FHeroKit
{
	const TCHAR* Name;
	const TCHAR* Weapon;
	const TCHAR* AttackClip;
	/** The speeds the walk and run clips were made for. */
	float WalkPace;
	float RunPace;
	/** Seconds into the attack clip when the hit lands. */
	float HitAt;
	float Health;
	float Damage;
	float Reach;
};

/** The hero the player controls, seen from a camera behind their right shoulder. A cylinder until they are imported. */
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
	void Dodge(FVector2D Direction = FVector2D::ZeroVector);
	/** Actual accepted dodge, used only to validate the opening practice. */
	double GetLastDodgeTime() const { return LastDodgeTime; }
	FVector GetLastDodgeStart() const { return LastDodgeStart; }
	void ResetOpeningCheckpoint(const FVector& At);

	bool IsAbilityReady(int32 Slot) const;
	bool IsDodgeReady() const;
	/** Time remaining on the same deadlines used to validate action requests. */
	float GetAbilityCooldownRemaining(int32 Slot) const;
	float GetDodgeCooldownRemaining() const;

	static constexpr int32 HeroCount = 2;
	static const FHeroKit& Kit(int32 Index);

	/** Becomes the given hero, fresh and at full health. */
	void Become(int32 Index);
	int32 GetHeroIndex() const { return HeroIndex; }
	const FHeroKit& GetKit() const { return Kit(HeroIndex); }
	float GetMaxHealth() const;
	UShardboundGear* GetGear() const { return Gear; }
	/** Puts the worn weapon and mantle on the figure, keeping the fight as it is. */
	void RefreshGear();
	void Heal(float Amount);
	/** A shield from gear; as with Guard, the larger wins. */
	void RaiseShield(float Amount, float Seconds);
	void RefundCooldowns(float Seconds);

	/** A blow that has landed. */
	void TakeHit(float Damage);
	bool IsAlive() const { return Health > 0.f; }
	float GetHealth() const { return Health; }
	void SetHealth(float Value) { Health = Value; }
	float GetShield() const { return Shield; }

	/** A jolt of the view, in centimetres, that dies away at once. Does nothing if the player turned shake off. */
	void Shake(float Strength);
	float GetShake() const { return ShakeStrength; }

	/** The animation playing now, or nothing without Mira. */
	const UAnimSequence* Playing() const { return Current; }

	/** True while a building stands between Mira and the sun. */
	bool IsInShade() const { return bInShade; }

private:
	static constexpr int32 AbilityCount = 4;
	static constexpr float DodgeSpeed = 2600.f;
	static constexpr float DodgeSeconds = 0.15f;
	static constexpr float DashSeconds = 0.18f;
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
	float Health = 100.f;
	int32 HeroIndex = 0;
	float BlinkIn = 2.f;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Weapon;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UShardboundGear> Gear;

	/** Blinking, and Cael's serious face while a fight is on. */
	void Emote(float DeltaTime);
	/** Seconds until the thrust in progress lands, and how long until the hero stands up again. */
	float StrikeIn = 0.f;
	float DownLeft = 0.f;

	/** Hurts the guardian if it is in reach in front of the hero. */
	void Strike(float Range, float Arc, float Damage, bool bBasic = false);

	void Animate(float DeltaTime);
	void Play(UAnimSequence* Animation, bool bLoop, float Rate);

	FVector Aim = FVector::ForwardVector;
	FVector Heading = FVector::ForwardVector;
	float DodgeLeft = 0.f;
	float DashSpeed = DodgeSpeed;
	float Shield = 0.f;
	float ShieldLeft = 0.f;
	float PauseLeft = 0.f;
	float ShakeStrength = 0.f;
	float Stride = 0.f;
	void Jolt(float DeltaTime);
	void Step(float DeltaTime);

	/** Blows that are on their way: seconds until each lands. */
	TArray<TPair<float, TFunction<void()>>> Pending;
	void After(float Seconds, TFunction<void()> Land) { Pending.Emplace(Seconds, MoveTemp(Land)); }

	/** Plays the attack clip from the start, with a streak behind the weapon. */
	void Swing();
	void Trail(float From, float To, const FColor& Colour);
	/** The far end of the weapon, where it is now. */
	FVector WeaponTip() const;
	/** Where an ability that lands on the ground will land. */
	FVector GroundAim(float Range) const;
	/** Hurts the guardian if it is within Radius of the point, or of the line to it. */
	void Blast(const FVector& From, const FVector& To, float Radius, float Damage, const FColor& Colour);
	TSharedPtr<FShardboundLancePath> ActiveLance;
	void LaunchLance();
	void AdvanceLance(float DeltaTime);
	void CancelLance();
	void MiraAbility(int32 Slot);
	void CaelAbility(int32 Slot);
	void Dash(float Distance);
	double DodgeReadyAt = 0.0;
	double LastDodgeTime = -1.0;
	FVector LastDodgeStart = FVector::ZeroVector;
	double AbilityReadyAt[AbilityCount] = {};
};
