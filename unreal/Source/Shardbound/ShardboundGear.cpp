#include "ShardboundGear.h"

#include "GameFramework/SpringArmComponent.h"

#include "GameFramework/HUD.h"

#include "AnimationRuntime.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ShardboundCharacter.h"
#include "ShardboundEffects.h"
#include "ShardboundGuardian.h"
#include "ShardboundPlayerController.h"
#include "ShardboundSound.h"
#include "UnrealClient.h"

using namespace ShardboundLoot;

namespace
{
	const TCHAR* const SaveSlot = TEXT("ShardboundGear");
	enum { WornMira, WornCael, WornMantle, WornCharm, WornCount };

	int32 WornIndex(ESlot Slot, int32 HeroIndex)
	{
		return Slot == ESlot::Mantle ? WornMantle : Slot == ESlot::Charm ? WornCharm : HeroIndex;
	}

	UStaticMesh* GearMesh(const FString& Name)
	{
		return LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Shardbound/Gear/%s.%s"), *Name, *Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	}
}

UShardboundGear::UShardboundGear()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bTickEvenWhenPaused = true;
}

void UShardboundGear::BeginPlay()
{
	Super::BeginPlay();
	const TCHAR* Line = FCommandLine::Get();
	bShowcase = FParse::Param(Line, TEXT("GearShowcase"));
	// Tests and pictures neither read nor touch the player's gear.
	bPersist = !bShowcase && !FParse::Param(Line, TEXT("SmokeTest")) && !FParse::Param(Line, TEXT("OpeningSmokeTest"))
		&& !FParse::Param(Line, TEXT("OpeningPrototype"));
	if (bPersist && UGameplayStatics::DoesSaveGameExist(SaveSlot, 0))
	{
		Save = Cast<UShardboundGearSave>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0));
		if (!Save)
		{
			// Never write over a save that cannot be read.
			bPersist = false;
		}
	}
	if (!Save)
	{
		Save = NewObject<UShardboundGearSave>(this);
	}
	Save->Worn.SetNum(WornCount);
	Save->Bag.RemoveAll([](const FGearItem& Item) { return !Defs().IsValidIndex(Item.Def); });
	Chance.Initialize(static_cast<int32>(FPlatformTime::Cycles()));
	if (AShardboundCharacter* Wearer = Hero())
	{
		Wearer->RefreshGear();
		Wearer->SetHealth(Wearer->GetMaxHealth());
	}
}

AShardboundCharacter* UShardboundGear::Hero() const
{
	return Cast<AShardboundCharacter>(GetOwner());
}

bool UShardboundGear::IsActive() const
{
	const TCHAR* Line = FCommandLine::Get();
	return Save && !FParse::Param(Line, TEXT("SmokeTest")) && !FParse::Param(Line, TEXT("OpeningSmokeTest"))
		&& !FParse::Param(Line, TEXT("OpeningPrototype"));
}

const UShardboundGearSave& UShardboundGear::Data() const
{
	return Save ? *Save : *GetDefault<UShardboundGearSave>();
}

const FGearItem* UShardboundGear::Find(int32 Id) const
{
	return Id ? Data().Bag.FindByPredicate([Id](const FGearItem& Item) { return Item.Id == Id; }) : nullptr;
}

const FGearItem* UShardboundGear::Worn(ESlot Slot) const
{
	const AShardboundCharacter* Wearer = Hero();
	if (!IsActive() || !Wearer)
	{
		return nullptr;
	}
	const int32 Index = WornIndex(Slot, Wearer->GetHeroIndex());
	return Data().Worn.IsValidIndex(Index) ? Find(Data().Worn[Index]) : nullptr;
}

bool UShardboundGear::IsWorn(int32 Id) const
{
	return Id && Data().Worn.Contains(Id);
}

float UShardboundGear::BonusHealth() const
{
	const FGearItem* Mantle = Worn(ESlot::Mantle);
	return Mantle ? MantleHealth(Defs()[Mantle->Def].Rarity) : 0.f;
}

float UShardboundGear::DamageTakenFactor() const
{
	const FGearItem* Mantle = Worn(ESlot::Mantle);
	return Mantle ? 1.f - MantleGuard(Defs()[Mantle->Def].Rarity) : 1.f;
}

float UShardboundGear::CooldownFactor() const
{
	const FGearItem* Item = Worn(ESlot::Charm);
	return Item ? 1.f - CharmHaste(Defs()[Item->Def].Rarity) : 1.f;
}

int32 UShardboundGear::Tier() const
{
	return IsActive() ? FMath::Min(Data().Kills, MaxTier) : 0;
}

FColor UShardboundGear::TrailColour(const FColor& Plain) const
{
	const FGearItem* Weapon = Worn(ESlot::Weapon);
	return Weapon && Defs()[Weapon->Def].Rarity > ERarity::Common ? RarityColour(Defs()[Weapon->Def].Rarity) : Plain;
}

UStaticMesh* UShardboundGear::WeaponMesh() const
{
	const FGearItem* Weapon = Worn(ESlot::Weapon);
	if (!Weapon || Defs()[Weapon->Def].Rarity == ERarity::Common)
	{
		return nullptr;
	}
	const FDef& Def = Defs()[Weapon->Def];
	return GearMesh(FString::Printf(TEXT("SM_Gear_%s_%s"), Def.Hero == 0 ? TEXT("Spear") : TEXT("Sword"), RarityName(Def.Rarity)));
}

TArray<UStaticMeshComponent*> UShardboundGear::Dress()
{
	for (UStaticMeshComponent* Part : Parts)
	{
		if (Part)
		{
			Part->DestroyComponent();
		}
	}
	Parts.Reset();
	TArray<UStaticMeshComponent*> Made;
	const FGearItem* Mantle = Worn(ESlot::Mantle);
	AShardboundCharacter* Wearer = Hero();
	USkeletalMesh* Figure = Wearer ? Wearer->GetMesh()->GetSkeletalMeshAsset() : nullptr;
	if (!Mantle || !Figure)
	{
		return Made;
	}
	const FReferenceSkeleton& Bones = Figure->GetRefSkeleton();
	const TCHAR* Rarity = RarityName(Defs()[Mantle->Def].Rarity);
	// Which mesh, the bone that carries it, and the joint it sits round.
	const TCHAR* const Places[][3] = { { TEXT("L"), TEXT("clavicle_l"), TEXT("upperarm_l") },
		{ TEXT("R"), TEXT("clavicle_r"), TEXT("upperarm_r") }, { TEXT("Back"), TEXT("spine_05"), TEXT("spine_05") } };
	for (const auto& Place : Places)
	{
		UStaticMesh* Mesh = GearMesh(FString::Printf(TEXT("SM_Gear_Mantle_%s_%s"), Rarity, Place[0]));
		const int32 Carrier = Bones.FindBoneIndex(Place[1]);
		const int32 Joint = Bones.FindBoneIndex(Place[2]);
		if (!Mesh || Carrier == INDEX_NONE || Joint == INDEX_NONE)
		{
			continue;
		}
		const FTransform Bone = FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones, Carrier);
		const FVector At = FAnimationRuntime::GetComponentSpaceTransformRefPose(Bones, Joint).GetLocation();
		UStaticMeshComponent* Part = NewObject<UStaticMeshComponent>(Wearer);
		Part->SetStaticMesh(Mesh);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Part->SetupAttachment(Wearer->GetMesh(), Place[1]);
		Part->RegisterComponent();
		// Upright in the figure's rest pose, whatever way the bone's own axes point.
		Part->SetRelativeTransform(FTransform(FQuat::Identity, At).GetRelativeTransform(Bone));
		Parts.Add(Part);
		Made.Add(Part);
	}
	return Made;
}

void UShardboundGear::Bolt(AShardboundGuardian& Target, float Damage, const FColor& Colour, ESignature Look)
{
	if (!Target.CanReceiveHit())
	{
		return;
	}
	UWorld* World = GetWorld();
	const FVector At = Target.GetActorLocation();
	const FVector Ground(At.X, At.Y, 8.0);
	Target.Hurt(Damage);
	if (Look == ESignature::Storm)
	{
		const int32 Seed = Chance.RandRange(1, 100000);
		AShardboundEffect::Play(World, 0.25f, [At, Colour, Seed](float Age, const FVector&, FSketch& Sketch)
		{
			FRandomStream Jag(Seed + static_cast<int32>(Age * 30.f));
			TArray<FVector> Path;
			TArray<float> Width;
			for (int32 I = 0; I <= 8; ++I)
			{
				const float Part = I / 8.f;
				Path.Add(At + FVector(Jag.FRandRange(-60.f, 60.f) * (1.f - Part), Jag.FRandRange(-60.f, 60.f) * (1.f - Part), 900.f * (1.f - Part)));
				Width.Add((4.f + 22.f * Part) * (1.f - Age / 0.25f));
			}
			Sketch.Ribbon(Path, Width, FVector(1.0, -1.0, 0.0).GetSafeNormal(), Colour);
			return true;
		});
		ShardboundFx::Impact(World, At, Colour, 130.f);
		ShardboundSound::Play(Hero(), "blast");
	}
	else if (Look == ESignature::Sunfire)
	{
		AShardboundEffect::Play(World, 0.55f, [Ground, Colour](float Age, const FVector&, FSketch& Sketch)
		{
			const float Thin = FMath::Clamp((0.55f - Age) / 0.3f, 0.f, 1.f);
			const float Rise = FMath::Min(1.f, Age / 0.1f);
			Sketch.Ribbon({ Ground, Ground + FVector(0.0, 0.0, 250.0 * Rise), Ground + FVector(0.0, 0.0, 700.0 * Rise) },
				{ 150.f * Thin, 90.f * Thin, 1.f }, FVector(1.0, -1.0, 0.0).GetSafeNormal(), Colour);
			Sketch.Ribbon({ Ground, Ground + FVector(0.0, 0.0, 600.0 * Rise) }, { 60.f * Thin, 1.f }, FVector(1.0, 1.0, 0.0).GetSafeNormal(), ShardboundFx::White);
			return true;
		});
		ShardboundFx::Shockwave(World, Ground, 260.f, Colour, 0.35f);
		ShardboundFx::Cracks(World, Ground, 240.f, Colour, 0.08f, 0.8f);
		ShardboundSound::Play(Hero(), "big_blast");
		Hero()->Shake(8.f);
	}
	else if (Look == ESignature::Shards)
	{
		AShardboundEffect::Play(World, 0.35f, [At, Colour](float Age, const FVector&, FSketch& Sketch)
		{
			const float Fall = FMath::Min(1.f, Age / 0.18f);
			for (int32 I = 0; I < 3; ++I)
			{
				const float Angle = I * 2.f * PI / 3.f;
				const FVector From = At + FVector(FMath::Cos(Angle) * 320.f, FMath::Sin(Angle) * 320.f, 340.f);
				const FVector Head = FMath::Lerp(From, At, Fall);
				const FVector Way = (At - From).GetSafeNormal();
				Sketch.Gem(Head - Way * 140.f, Head + Way * 20.f, 18.f * FMath::Clamp((0.35f - Age) / 0.15f, 0.f, 1.f) + 1.f, ShardboundFx::White, Colour);
			}
			return true;
		});
		ShardboundFx::Impact(World, At, Colour, 160.f);
		ShardboundSound::Play(Hero(), "lance_hit");
	}
	else if (Look == ESignature::Tide)
	{
		ShardboundFx::Shockwave(World, Ground, 230.f, Colour, 0.35f);
		ShardboundFx::Debris(World, Ground, 200.f, 12, ShardboundFx::Ice, Colour, 16.f);
		ShardboundSound::Play(Hero(), "blast");
	}
	else
	{
		ShardboundFx::Impact(World, At + FVector(0.0, 0.0, 40.0), Colour, 90.f);
	}
}

void UShardboundGear::Deal(AShardboundGuardian& Target, float Damage, bool bBasic)
{
	const FGearItem* Item = Worn(ESlot::Weapon);
	AShardboundCharacter* Wearer = Hero();
	if (!Item || !Wearer || !Target.CanReceiveHit())
	{
		Target.Hurt(Damage, bBasic);
		return;
	}
	const FDef& Def = Defs()[Item->Def];
	const float Power = EnchantPower(Def.Rarity);
	const auto Has = [Item](EEnchant Which) { return Item->Enchants.Contains(static_cast<uint8>(Which)); };
	float Total = Damage * WeaponDamage(Def.Rarity);
	const float Left = Target.GetHealth() / Target.GetMaxHealth();
	if (Has(Executioner) && Left < 0.3f) { Total *= 1.f + 0.3f * Power; }
	if (Has(FirstCut) && Left > 0.8f) { Total *= 1.f + 0.25f * Power; }
	if (Has(Spellweaver) && Hits > 0 && bBasic != bLastBasic) { Total *= 1.f + 0.2f * Power; }
	bLastBasic = bBasic;
	++Hits;

	Target.Hurt(Total, bBasic);
	const FColor Colour = RarityColour(Def.Rarity);
	if (Has(Frostbite))
	{
		Target.Slow(1.f + Power);
		ShardboundFx::Debris(GetWorld(), Target.GetActorLocation() - FVector(0.0, 0.0, 150.0), 110.f, 5, ShardboundFx::Ice, ShardboundFx::Teal, 12.f);
	}
	if (Has(Emberbrand))
	{
		Burning = &Target;
		BurnLeft = 3.f;
		BurnDamage = 2.f * Power;
	}
	if (Has(Leech))
	{
		Wearer->Heal(Total * 0.05f * Power);
	}
	if (Has(Stormcall) && Hits % 4 == 0)
	{
		Bolt(Target, 14.f * Power, RarityColour(ERarity::Epic), ESignature::Storm);
	}
	if (Has(FracturedSecond) && Hits % 3 == 0)
	{
		Bolt(Target, Total * 0.35f * Power, Colour, ESignature::Thorns);
	}
	switch (Def.Signature)
	{
	case ESignature::Thorns:
		if (Hits % 3 == 0) { Bolt(Target, Total * 0.4f, Colour, Def.Signature); }
		break;
	case ESignature::Tide:
		if (Hits % 4 == 0) { Bolt(Target, Total * 0.9f, Colour, Def.Signature); }
		break;
	case ESignature::Storm:
		if (Hits % 3 == 0) { Bolt(Target, Total * 0.9f, Colour, Def.Signature); }
		break;
	case ESignature::Sunfire:
		if (Hits % 4 == 0) { Bolt(Target, Total * 1.6f, Colour, Def.Signature); }
		break;
	case ESignature::Shards:
		if (!bBasic || Hits % 3 == 0) { Bolt(Target, Total * 0.8f, Colour, Def.Signature); }
		break;
	default:
		break;
	}
}

void UShardboundGear::OnDodge()
{
	const FGearItem* Item = Worn(ESlot::Weapon);
	AShardboundCharacter* Wearer = Hero();
	if (!Item || !Wearer)
	{
		return;
	}
	const float Power = EnchantPower(Defs()[Item->Def].Rarity);
	if (Item->Enchants.Contains(static_cast<uint8>(BorrowedTime)))
	{
		Wearer->RefundCooldowns(Power);
	}
	if (Item->Enchants.Contains(static_cast<uint8>(QuickStep)))
	{
		Wearer->Heal(5.f * Power);
		ShardboundFx::Impact(GetWorld(), Wearer->GetActorLocation(), RarityColour(ERarity::Uncommon), 60.f);
	}
}

void UShardboundGear::OnAbility()
{
	const FGearItem* Item = Worn(ESlot::Weapon);
	if (Item && Item->Enchants.Contains(static_cast<uint8>(Bulwark)) && Hero())
	{
		Hero()->RaiseShield(10.f * EnchantPower(Defs()[Item->Def].Rarity), 3.f);
	}
}

void UShardboundGear::Say(const FString& Words, const FColor& Colour)
{
	Toast = Words;
	ToastColour = Colour;
	ToastUntil = FPlatformTime::Seconds() + 4.0;
}

bool UShardboundGear::HasNews() const
{
	return FPlatformTime::Seconds() < ToastUntil;
}

void UShardboundGear::Store()
{
	if (bPersist)
	{
		UGameplayStatics::SaveGameToSlot(Save, SaveSlot, 0);
	}
}

void UShardboundGear::OnGuardianFallen(const FVector& At)
{
	AShardboundCharacter* Wearer = Hero();
	if (!IsActive() || !Wearer)
	{
		return;
	}
	const int32 Strength = Tier();
	++Save->Kills;
	const int32 Count = Chance.FRand() < 0.3f ? 2 : 1;
	for (int32 I = 0; I < Count; ++I)
	{
		const ERarity Rarity = RollRarity(Chance, Strength, Save->SinceEpic);
		Save->SinceEpic = Rarity >= ERarity::Epic ? 0 : Save->SinceEpic + 1;
		const FVector Off(Chance.FRandRange(-120.f, 120.f) - 150.f, (I ? 130.f : -40.f), 0.f);
		Drops.Add({ Make(Chance, Rarity, Wearer->GetHeroIndex(), Save->NextId++), FVector(At.X + Off.X, At.Y + Off.Y, 0.0) });
		Beacon(Drops.Last());
	}
	if (Chance.FRand() < 0.25f)
	{
		++Save->Runes;
		Say(TEXT("Found a protection rune"), RarityColour(ERarity::Rare));
	}
	Store();
}

void UShardboundGear::Beacon(const FDrop& Drop)
{
	const ERarity Rarity = Defs()[Drop.Item.Def].Rarity;
	const FColor Colour = RarityColour(Rarity);
	const FVector At = Drop.At;
	const int32 Id = Drop.Item.Id;
	const float High = 220.f + 110.f * static_cast<int32>(Rarity);
	TWeakObjectPtr<UShardboundGear> Self(this);
	AShardboundEffect::Play(GetWorld(), 3600.f, [Self, At, Id, Colour, High](float Age, const FVector&, FSketch& Sketch)
	{
		if (!Self.IsValid() || !Self->Drops.ContainsByPredicate([Id](const FDrop& Entry) { return Entry.Item.Id == Id; }))
		{
			return false;
		}
		const FVector Floor = At + FVector(0.0, 0.0, 8.0);
		Sketch.Arc(Floor, FVector::ForwardVector, FVector::RightVector, 55.f + 6.f * FMath::Sin(Age * 4.f), 9.f, 0.f, 360.f, Colour);
		Sketch.Ribbon({ Floor, Floor + FVector(0.0, 0.0, High * 0.5), Floor + FVector(0.0, 0.0, High) }, { 16.f, 8.f, 1.f }, FVector(1.0, -1.0, 0.0).GetSafeNormal(), Colour, 0.f);
		const FVector Hover = Floor + FVector(0.0, 0.0, 70.0 + 12.0 * FMath::Sin(Age * 2.5f));
		Sketch.Gem(Hover - FVector(0.0, 0.0, 26.0), Hover + FVector(0.0, 0.0, 30.0), 18.f, ShardboundFx::White, Colour);
		return true;
	});
}

void UShardboundGear::Collect(const FGearItem& Item)
{
	const FDef& Def = Defs()[Item.Def];
	if (Save->Bag.Num() >= BagSize)
	{
		Save->Shards += ShardboundLoot::Salvage(Def.Rarity);
		Say(FString::Printf(TEXT("Bag full: %s became shards"), Def.Name), RarityColour(Def.Rarity));
	}
	else
	{
		Save->Bag.Add(Item);
		Say(FString::Printf(TEXT("%s  %s   (I to equip)"), RarityName(Def.Rarity), Def.Name), RarityColour(Def.Rarity));
	}
	ShardboundSound::Play(Hero(), Def.Rarity >= ERarity::Epic ? "victory" : "guard");
	Store();
}

void UShardboundGear::Equip(int32 Id)
{
	const FGearItem* Item = Find(Id);
	AShardboundCharacter* Wearer = Hero();
	if (!IsActive() || !Item || !Wearer)
	{
		return;
	}
	const FDef& Def = Defs()[Item->Def];
	// A weapon goes to the hero it was made for.
	const int32 Index = WornIndex(Def.Slot, Def.Hero);
	Save->Worn[Index] = Save->Worn[Index] == Id ? 0 : Id;
	Hits = 0;
	Wearer->RefreshGear();
	ShardboundSound::Play(Wearer, "guard");
	Store();
}

void UShardboundGear::Salvage(int32 Id)
{
	const FGearItem* Item = Find(Id);
	if (!IsActive() || !Item || IsWorn(Id))
	{
		return;
	}
	const int32 Gain = ShardboundLoot::Salvage(Defs()[Item->Def].Rarity);
	Save->Shards += Gain;
	Say(FString::Printf(TEXT("Salvaged for %d shards"), Gain), FColor::White);
	Save->Bag.RemoveAll([Id](const FGearItem& Entry) { return Entry.Id == Id; });
	Store();
}

void UShardboundGear::Inscribe(int32 Id, bool bProtect, bool bBoost)
{
	FGearItem* Item = Save ? Save->Bag.FindByPredicate([Id](const FGearItem& Entry) { return Entry.Id == Id; }) : nullptr;
	if (!IsActive() || !Item)
	{
		return;
	}
	const FDef& Def = Defs()[Item->Def];
	if (Def.Slot != ESlot::Weapon || Item->Enchants.Num() >= Capacity(Def.Rarity) || Save->Shards < 5 + (bBoost ? BoostCost : 0))
	{
		return;
	}
	bProtect = bProtect && Save->Runes > 0;
	Save->Shards -= 5 + (bBoost ? BoostCost : 0);
	const EInscribed Result = RollInscribe(Chance, Def.Rarity, bBoost, bProtect);
	if (Result == EInscribed::Success)
	{
		AddEnchant(Chance, Item->Enchants);
		Say(FString::Printf(TEXT("Inscribed %s on %s"), Enchant(Item->Enchants.Last()).Name, Def.Name), RarityColour(Def.Rarity));
		ShardboundSound::Play(Hero(), "victory");
	}
	else
	{
		if (bProtect)
		{
			--Save->Runes;
		}
		if (Result == EInscribed::Destroyed)
		{
			Say(FString::Printf(TEXT("The inscription failed. %s broke."), Def.Name), FColor(255, 90, 70));
			for (int32& Held : Save->Worn)
			{
				Held = Held == Id ? 0 : Held;
			}
			Save->Bag.RemoveAll([Id](const FGearItem& Entry) { return Entry.Id == Id; });
			Hero()->RefreshGear();
		}
		else
		{
			Say(bProtect ? TEXT("The inscription failed. The rune saved your gear.") : TEXT("The inscription failed."), FColor(255, 160, 90));
		}
		ShardboundSound::Play(Hero(), "hero_hurt");
	}
	Store();
}

void UShardboundGear::Charm(ERarity Rarity)
{
	const FColor Colour = RarityColour(Rarity);
	const int32 Motes = static_cast<int32>(Rarity);
	TWeakObjectPtr<AShardboundCharacter> Wearer(Hero());
	const float Start = GetWorld()->GetTimeSeconds();
	// Redrawn every second, so that a change of charm shows at once.
	AShardboundEffect::Play(GetWorld(), 1.f, [Wearer, Colour, Motes, Start](float Age, const FVector&, FSketch& Sketch)
	{
		if (!Wearer.IsValid() || !Wearer->IsAlive())
		{
			return false;
		}
		const float Time = Start + Age;
		for (int32 I = 0; I < Motes; ++I)
		{
			const float Angle = Time * 1.6f + I * 2.f * PI / Motes;
			const FVector At = Wearer->GetActorLocation() + FVector(FMath::Cos(Angle) * 75.f, FMath::Sin(Angle) * 75.f, -20.f + 18.f * FMath::Sin(Time * 2.f + I));
			Sketch.Gem(At - FVector(0.0, 0.0, 9.0), At + FVector(0.0, 0.0, 11.0), 5.f, ShardboundFx::White, Colour, 1.2f);
		}
		return true;
	});
}

void UShardboundGear::PickUp()
{
	const AShardboundCharacter* Wearer = Hero();
	for (int32 I = Drops.Num() - 1; I >= 0; --I)
	{
		if (Wearer && Wearer->IsAlive() && FVector::Dist2D(Wearer->GetActorLocation(), Drops[I].At) < 170.f)
		{
			const FGearItem Item = Drops[I].Item;
			Drops.RemoveAt(I);
			Collect(Item);
		}
	}
}

void UShardboundGear::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* TickFunction)
{
	Super::TickComponent(DeltaTime, TickType, TickFunction);
	AShardboundCharacter* Wearer = Hero();
	if (!Wearer || !Save)
	{
		return;
	}
	if (bShowcase)
	{
		Show(FApp::GetDeltaTime());
	}
	if (GetWorld()->IsPaused())
	{
		return;
	}
	PickUp();
	if (BurnLeft > 0.f && Burning.IsValid())
	{
		BurnLeft -= DeltaTime;
		if ((BurnTick -= DeltaTime) <= 0.f && Burning->CanReceiveHit() && Burning->IsEngaged())
		{
			BurnTick = 0.5f;
			Burning->Hurt(BurnDamage);
			ShardboundFx::Impact(GetWorld(), Burning->GetActorLocation() + FVector(0.0, 0.0, 60.0), ShardboundFx::Flame, 45.f);
		}
	}
	if ((CharmIn -= DeltaTime) <= 0.f)
	{
		CharmIn = 1.f;
		if (const FGearItem* Item = Worn(ESlot::Charm))
		{
			Charm(Defs()[Item->Def].Rarity);
		}
	}
}

void UShardboundGear::Show(float DeltaTime)
{
	AShardboundCharacter* Wearer = Hero();
	AShardboundPlayerController* Player = Wearer ? Cast<AShardboundPlayerController>(Wearer->GetController()) : nullptr;
	if (!Player || (ShowWait -= DeltaTime) > 0.f)
	{
		return;
	}
	ShowWait = 1.5f;
	static int32 Failures = 0;
	const auto Check = [](const TCHAR* Name, bool bPassed)
	{
		Failures += bPassed ? 0 : 1;
		UE_LOG(LogTemp, Display, TEXT("GEAR %s: %s"), bPassed ? TEXT("PASS") : TEXT("FAIL"), Name);
	};
	const int32 HeroIndex = Wearer->GetHeroIndex();
	// Steps 1 to 20: each rarity from in front and from behind, posing in one step and saving the picture in the next.
	const int32 Pose = (ShowStep - 1) / 2;
	const ERarity Rarity = static_cast<ERarity>(Pose / 2 + 1);
	const bool bFront = Pose % 2 == 0;
	if (ShowStep == 0)
	{
		Wearer->bUseControllerRotationYaw = false;
		// The whole figure in the middle, with nothing over it.
		if (USpringArmComponent* Arm = Wearer->FindComponentByClass<USpringArmComponent>())
		{
			Arm->SocketOffset = FVector(0.0, 0.0, 10.0);
			Arm->TargetArmLength = 390.f;
		}
		Player->GetHUD()->bShowHUD = false;
		for (int32 I = 0; I < Defs().Num(); ++I)
		{
			FGearItem Item;
			Item.Id = Save->NextId++;
			Item.Def = I;
			Save->Bag.Add(Item);
		}
	}
	else if (ShowStep <= 20 && ShowStep % 2 == 1)
	{
		if (bFront)
		{
			for (const FGearItem& Item : TArray<FGearItem>(Save->Bag))
			{
				const FDef& Def = Defs()[Item.Def];
				if (Def.Rarity == Rarity && (Def.Hero < 0 || Def.Hero == HeroIndex) && !IsWorn(Item.Id))
				{
					Equip(Item.Id);
				}
			}
			Check(*FString::Printf(TEXT("%s weapon mesh imported"), RarityName(Rarity)), WeaponMesh() != nullptr);
			Check(*FString::Printf(TEXT("%s mantle on the figure"), RarityName(Rarity)), Parts.Num() >= 2);
		}
		Player->SetControlRotation(FRotator(-8.f, bFront ? 155.f : 25.f, 0.f));
	}
	else if (ShowStep <= 20)
	{
		FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("gear_%s_%s_%s"), Wearer->GetKit().Name,
			RarityName(Rarity), bFront ? TEXT("front") : TEXT("back")), false, false);
	}
	if (ShowStep == 21)
	{
		if (USpringArmComponent* Arm = Wearer->FindComponentByClass<USpringArmComponent>())
		{
			Arm->SocketOffset = FVector(0.0, 70.0, 20.0);
			Arm->TargetArmLength = 320.f;
		}
		Player->GetHUD()->bShowHUD = true;
		Player->ToggleBag();
	}
	else if (ShowStep == 22)
	{
		FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("gear_%s_bag"), Wearer->GetKit().Name), true, false);
	}
	else if (ShowStep == 23 || ShowStep == 25)
	{
		const bool bFull = ShowStep == 23;
		Save->Shards = 20;
		Save->Runes = 1;
		for (FGearItem& Item : Save->Bag)
		{
			const FDef& Def = Defs()[Item.Def];
			if (Def.Slot == ESlot::Weapon && Def.Hero == HeroIndex && Def.Rarity == (bFull ? ERarity::Mythic : ERarity::Legendary))
			{
				// The longest words the screen has to hold.
				Item.Enchants = { FracturedSecond };
				while (bFull && Item.Enchants.Num() < Capacity(Def.Rarity) && AddEnchant(Chance, Item.Enchants))
				{
				}
				Player->SelectInBag(Item.Id);
			}
		}
	}
	else if (ShowStep == 24 || ShowStep == 26)
	{
		FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("gear_%s_%s"), Wearer->GetKit().Name,
			ShowStep == 24 ? TEXT("full") : TEXT("inscribe")), true, false);
	}
	else if (ShowStep == 27)
	{
		Player->ToggleBag();
		Wearer->bUseControllerRotationYaw = true;
		Player->SetControlRotation(FRotator(-10.f, 17.f, 0.f));
		Check(TEXT("the mantle adds health"), Wearer->GetMaxHealth() > Wearer->GetKit().Health);
		TActorIterator<AShardboundGuardian> Guardian(GetWorld());
		if (Guardian)
		{
			const int32 Before = Save->Kills;
			Deal(**Guardian, 100000.f, true);
			Check(TEXT("a beaten guardian drops gear"), Save->Kills == Before + 1 && !Drops.IsEmpty());
		}
		else
		{
			Check(TEXT("guardian present"), false);
		}
		ShowWait = 1.f;
	}
	else if (ShowStep == 28)
	{
		FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("gear_%s_drops"), Wearer->GetKit().Name), true, false);
	}
	else if (ShowStep == 29)
	{
		const int32 Had = Save->Bag.Num();
		Save->Bag.RemoveAll([this](const FGearItem& Item) { return !IsWorn(Item.Id); });
		const int32 Kept = Save->Bag.Num();
		for (const FDrop& Drop : TArray<FDrop>(Drops))
		{
			Wearer->SetActorLocation(FVector(Drop.At.X, Drop.At.Y, Wearer->GetActorLocation().Z));
			PickUp();
		}
		Check(TEXT("walking over a drop collects it"), Had > 0 && Drops.IsEmpty() && Save->Bag.Num() > Kept);
		UE_LOG(LogTemp, Display, TEXT("GEAR DONE: %d failures"), Failures);
		UKismetSystemLibrary::QuitGame(this, Player, EQuitPreference::Quit, false);
	}
	++ShowStep;
}
