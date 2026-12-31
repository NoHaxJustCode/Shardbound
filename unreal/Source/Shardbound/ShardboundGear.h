#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GameFramework/SaveGame.h"
#include "ShardboundLoot.h"
#include "ShardboundGear.generated.h"

class AShardboundCharacter;
class AShardboundGuardian;
class UStaticMesh;
class UStaticMeshComponent;

/** What is kept between sessions. */
UCLASS()
class UShardboundGearSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY()
	int32 Version = 1;

	UPROPERTY()
	TArray<FGearItem> Bag;

	/** Item ids: Mira's weapon, Cael's weapon, mantle, charm. Zero is the plain weapon or nothing. */
	UPROPERTY()
	TArray<int32> Worn;

	UPROPERTY()
	int32 NextId = 1;

	UPROPERTY()
	int32 Kills = 0;

	UPROPERTY()
	int32 SinceEpic = 0;

	UPROPERTY()
	int32 Shards = 0;

	UPROPERTY()
	int32 Runes = 0;
};

/**
 * The hero's gear: what they own and wear, what it does in a fight, what the guardian drops and how it looks.
 * It does nothing in the self-tests and the opening preview, which are balanced for a hero without gear.
 */
UCLASS()
class UShardboundGear : public UActorComponent
{
	GENERATED_BODY()

public:
	UShardboundGear();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* TickFunction) override;

	bool IsActive() const;

	const UShardboundGearSave& Data() const;
	const FGearItem* Find(int32 Id) const;
	/** The item worn in a slot by the hero now played, or nothing. */
	const FGearItem* Worn(ShardboundLoot::ESlot Slot) const;
	bool IsWorn(int32 Id) const;

	float BonusHealth() const;
	float DamageTakenFactor() const;
	float CooldownFactor() const;
	/** The guardian's strength now. */
	int32 Tier() const;
	/** Colour of the weapon's trail, or Plain without better gear. */
	FColor TrailColour(const FColor& Plain) const;
	/** The mesh of the worn weapon, or nothing for the plain one. */
	UStaticMesh* WeaponMesh() const;
	/** Puts the mantle on the hero's figure; returns the new parts. */
	TArray<UStaticMeshComponent*> Dress();

	/** A blow of the hero's that lands on the guardian. */
	void Deal(AShardboundGuardian& Target, float Damage, bool bBasic);
	void OnDodge();
	void OnAbility();
	void OnGuardianFallen(const FVector& At);

	void Equip(int32 Id);
	void Salvage(int32 Id);
	void Inscribe(int32 Id, bool bProtect, bool bBoost);

	/** The newest news, for the screen. */
	const FString& News() const { return Toast; }
	FColor NewsColour() const { return ToastColour; }
	bool HasNews() const;

private:
	UPROPERTY()
	TObjectPtr<UShardboundGearSave> Save;

	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Parts;

	struct FDrop
	{
		FGearItem Item;
		FVector At;
	};
	TArray<FDrop> Drops;

	FRandomStream Chance;
	bool bPersist = false;
	FString Toast;
	FColor ToastColour = FColor::White;
	double ToastUntil = 0.0;

	int32 Hits = 0;
	bool bLastBasic = false;
	TWeakObjectPtr<AShardboundGuardian> Burning;
	float BurnLeft = 0.f;
	float BurnDamage = 0.f;
	float BurnTick = 0.f;
	float CharmIn = 0.f;

	AShardboundCharacter* Hero() const;
	void Store();
	void Say(const FString& Words, const FColor& Colour);
	void Collect(const FGearItem& Item);
	/** Takes whatever drop the hero is standing on. */
	void PickUp();
	/** Draws the pillar of light over a drop, and the charm's motes round the hero. */
	void Beacon(const FDrop& Drop);
	void Charm(ShardboundLoot::ERarity Rarity);
	/** The extra strikes of signatures and enchantments. */
	void Bolt(AShardboundGuardian& Target, float Damage, const FColor& Colour, ShardboundLoot::ESignature Look);

	/** -GearShowcase: wears each rarity in turn, checks the loot loop, saves pictures and quits. */
	bool bShowcase = false;
	int32 ShowStep = 0;
	float ShowWait = 3.f;
	void Show(float DeltaTime);
};
