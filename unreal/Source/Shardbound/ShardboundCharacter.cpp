#include "ShardboundCharacter.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ShardboundEffects.h"
#include "ShardboundGear.h"
#include "ShardboundGameMode.h"
#include "ShardboundGuardian.h"
#include "ShardboundPlayerController.h"
#include "ShardboundLancePath.h"
#include "ShardboundCombatIntent.h"
#include "ShardboundSound.h"
#include "UObject/ConstructorHelpers.h"

AShardboundCharacter::AShardboundCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(40.f, 90.f);

	// The hero turns with the camera, not with the direction of travel.
	bUseControllerRotationYaw = true;
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bOrientRotationToMovement = false;
	Movement->MaxWalkSpeed = 450.f;
	Movement->MaxAcceleration = 4000.f;
	Movement->BrakingDecelerationWalking = 4000.f;

	// Over the right shoulder. The arm shortens when a wall is in the way, and eases back out.
	CameraArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraArm"));
	CameraArm->SetupAttachment(RootComponent);
	CameraArm->SetRelativeLocation(FVector(0.f, 0.f, 60.f));
	CameraArm->bUsePawnControlRotation = true;
	CameraArm->TargetArmLength = 320.f;
	CameraArm->SocketOffset = FVector(0.f, 70.f, 20.f);
	CameraArm->bDoCollisionTest = true;
	CameraArm->ProbeSize = 14.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(CameraArm, USpringArmComponent::SocketName);
	Camera->FieldOfView = 85.f;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetStaticMesh(Cylinder.Object);
	Body->SetRelativeScale3D(FVector(0.7f, 0.7f, 1.8f));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Nose = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Nose"));
	Nose->SetupAttachment(RootComponent);
	Nose->SetStaticMesh(Cube.Object);
	Nose->SetRelativeLocation(FVector(45.f, 0.f, 40.f));
	Nose->SetRelativeScale3D(FVector(0.4f, 0.15f, 0.15f));
	Nose->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Gear = CreateDefaultSubobject<UShardboundGear>(TEXT("Gear"));
}

void AShardboundCharacter::BeginPlay()
{
	Super::BeginPlay();
	int32 Start = 0;
	FString Wanted;
	if (FParse::Value(FCommandLine::Get(), TEXT("Hero="), Wanted))
	{
		Start = Wanted == TEXT("Cael") ? 1 : 0;
	}
	Become(Start);

	// The engine shows its grey stand-in while a material is first made ready, so get that over with unseen.
	AShardboundEffect::Play(GetWorld(), 0.5f, [this](float, const FVector&, FSketch& Sketch)
	{
		const FVector Under = GetActorLocation() - FVector(0.0, 0.0, 400.0);
		Sketch.Face(Under, Under + FVector(1.0, 0.0, 0.0), Under + FVector(0.0, 1.0, 0.0), ShardboundFx::Ink);
		return true;
	});
}

const FHeroKit& AShardboundCharacter::Kit(int32 Index)
{
	static const FHeroKit Kits[HeroCount] = {
		{ TEXT("Mira"), TEXT("Spear"), TEXT("Lance_Attack"), 126.f, 406.f, 0.4f, 100.f, 10.f, 300.f },
		{ TEXT("Cael"), TEXT("Sword"), TEXT("Slash_Attack"), 128.f, 434.f, 0.37f, 130.f, 14.f, 120.f },
	};
	return Kits[FMath::Clamp(Index, 0, HeroCount - 1)];
}

void AShardboundCharacter::Become(int32 Index)
{
	HeroIndex = FMath::Clamp(Index, 0, HeroCount - 1);
	const FHeroKit& Hero = GetKit();
	Health = GetMaxHealth();
	StrikeIn = LanceLeft = DodgeLeft = Shield = ShieldLeft = PauseLeft = 0.f;
	Pending.Reset();
	CancelLance();
	DodgeReadyAt = 0.0;
	LastDodgeTime = -1.0;
	for (double& ReadyAt : AbilityReadyAt)
	{
		ReadyAt = 0.0;
	}

	const FString Home = FString::Printf(TEXT("/Game/Shardbound/Characters/%s/"), Hero.Name);
	const FString MeshName = FString::Printf(TEXT("SK_%s"), Hero.Name);
	USkeletalMesh* Figure = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("%s%s.%s"), *Home, *MeshName, *MeshName), nullptr, LOAD_NoWarn | LOAD_Quiet);
	// Always clear the old hero's visuals, even when the selected mesh is not imported.
	// Preserve the selected kit and use the same stand-in as the initial prototype.
	Idle = Walk = Run = Lance = Current = nullptr;
	Skins.Reset();
	GetMesh()->EmptyOverrideMaterials();
	GetMesh()->ClearMorphTargets();
	GetMesh()->SetSkeletalMesh(nullptr);
	GetMesh()->SetVisibility(false);
	Body->SetVisibility(true);
	Nose->SetVisibility(true);
	if (Weapon)
	{
		Weapon->DestroyComponent();
		Weapon = nullptr;
	}
	if (!Figure)
	{
		return;
	}
	auto Clip = [&Home, &Hero](const TCHAR* Which)
	{
		const FString Name = FString::Printf(TEXT("A_%s_%s"), Hero.Name, Which);
		return LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("%sAnimations/%s.%s"), *Home, *Name, *Name));
	};
	Idle = Clip(TEXT("Idle"));
	Walk = Clip(TEXT("Walk"));
	Run = Clip(TEXT("Run"));
	Lance = Clip(Hero.AttackClip);
	// The pivot is between the feet, at the bottom of the capsule.
	GetMesh()->SetSkeletalMesh(Figure);
	GetMesh()->SetVisibility(true);
	GetMesh()->SetRelativeLocation(FVector(0.f, 0.f, -90.f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetVisibility(false);
	Nose->SetVisibility(false);

	RefreshGear();
	Health = GetMaxHealth();
	Play(Idle, true, 1.f);
}

void AShardboundCharacter::RefreshGear()
{
	Health = FMath::Min(Health, GetMaxHealth());
	if (Weapon)
	{
		Weapon->DestroyComponent();
		Weapon = nullptr;
	}
	Skins.Reset();
	GetMesh()->EmptyOverrideMaterials();
	if (!GetMesh()->GetSkeletalMeshAsset())
	{
		return;
	}
	const FHeroKit& Hero = GetKit();
	const FString Arm = FString::Printf(TEXT("SM_%s_%s"), Hero.Name, Hero.Weapon);
	UStaticMesh* Held3D = Gear->WeaponMesh();
	if (!Held3D)
	{
		Held3D = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Shardbound/Characters/%s/%s.%s"), Hero.Name, *Arm, *Arm));
	}
	if (Held3D)
	{
		UStaticMeshComponent* Held = NewObject<UStaticMeshComponent>(this);
		Weapon = Held;
		Held->SetStaticMesh(Held3D);
		Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Held->SetupAttachment(GetMesh(), TEXT("weapon_r"));
		Held->RegisterComponent();
		Draw(Held);
	}
	for (UStaticMeshComponent* Part : Gear->Dress())
	{
		Draw(Part);
	}
	Draw(GetMesh());
}

float AShardboundCharacter::GetMaxHealth() const
{
	return GetKit().Health + Gear->BonusHealth();
}

void AShardboundCharacter::Heal(float Amount)
{
	if (IsAlive())
	{
		Health = FMath::Min(GetMaxHealth(), Health + Amount);
	}
}

void AShardboundCharacter::RaiseShield(float Amount, float Seconds)
{
	if (IsAlive() && Amount > Shield)
	{
		Shield = Amount;
		ShieldLeft = Seconds;
	}
}

void AShardboundCharacter::RefundCooldowns(float Seconds)
{
	for (double& ReadyAt : AbilityReadyAt)
	{
		ReadyAt -= Seconds;
	}
}

void AShardboundCharacter::Draw(UMeshComponent* Part)
{
	// Her outline is a second skin, and the stencil tells the town's ink pass to leave her alone.
	Part->SetOverlayMaterial(LoadObject<UMaterialInterface>(
		nullptr, TEXT("/Game/Shardbound/Characters/Mira/Materials/M_Mira_Line.M_Mira_Line"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	Part->SetRenderCustomDepth(true);
	Part->SetCustomDepthStencilValue(1);
	for (int32 Index = 0; Index < Part->GetNumMaterials(); ++Index)
	{
		Skins.Add(Part->CreateDynamicMaterialInstance(Index));
	}
}

void AShardboundCharacter::Emote(float DeltaTime)
{
	// A blink takes 0.15 s, every few seconds.
	constexpr float BlinkSeconds = 0.15f;
	BlinkIn -= DeltaTime;
	if (BlinkIn < -BlinkSeconds)
	{
		BlinkIn = FMath::FRandRange(2.f, 5.f);
	}
	const float Shut = !IsAlive() ? 1.f : BlinkIn < 0.f ? FMath::Sin(PI * -BlinkIn / BlinkSeconds) : 0.f;
	GetMesh()->SetMorphTarget(TEXT("EYE_Close"), Shut);

	bool bFighting = false;
	for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
	{
		bFighting |= It->IsEngaged();
	}
	GetMesh()->SetMorphTarget(TEXT("ALL_Serious"), bFighting ? 1.f : 0.f);
}

void AShardboundCharacter::FallIntoShade(float DeltaTime)
{
	const FVector Sun = -AShardboundGameMode::SunAngle.Vector();
	const FVector Chest = GetActorLocation() + FVector(0.0, 0.0, 30.0);
	FHitResult Hit;
	bInShade = GetWorld()->LineTraceSingleByChannel(Hit, Chest, Chest + Sun * 5000.0, ECC_Visibility, FCollisionQueryParams(NAME_None, false, this));
	Shade = FMath::FInterpTo(Shade, bInShade ? 1.f : 0.f, DeltaTime, 8.f);
	for (UMaterialInstanceDynamic* Skin : Skins)
	{
		if (Skin)
		{
			Skin->SetScalarParameterValue(TEXT("InShadow"), Shade);
			Skin->SetVectorParameterValue(TEXT("SunDirection"), FLinearColor(Sun.X, Sun.Y, Sun.Z, 0.f));
		}
	}
}

void AShardboundCharacter::Shake(float Strength)
{
	if (GetDefault<UShardboundSettings>()->bShake)
	{
		ShakeStrength = FMath::Max(ShakeStrength, Strength);
	}
}

void AShardboundCharacter::Jolt(float DeltaTime)
{
	// The camera alone moves, sideways and up, so the aim stays where it was.
	ShakeStrength = FMath::Max(0.f, ShakeStrength - FMath::Max(ShakeStrength * 9.f, 4.f) * DeltaTime);
	const float Time = GetWorld()->GetTimeSeconds() * 55.f;
	Camera->SetRelativeLocation(FVector(0.f, FMath::PerlinNoise1D(Time), FMath::PerlinNoise1D(Time + 37.3f)) * ShakeStrength * 2.f);
}

void AShardboundCharacter::Step(float DeltaTime)
{
	const float Speed = FVector2D(GetVelocity().X, GetVelocity().Y).Size();
	if (Speed < 50.f || DodgeLeft > 0.f || !GetCharacterMovement()->IsMovingOnGround())
	{
		// So that the first step is heard soon after setting off.
		Stride = 60.f;
		return;
	}
	Stride += Speed * DeltaTime;
	if (Stride >= (Speed < 220.f ? 90.f : 170.f))
	{
		Stride = 0.f;
		ShardboundSound::Play(this, "footstep_concrete");
	}
}

void AShardboundCharacter::Animate(float DeltaTime)
{
	// Recovery is gameplay state, even if no locomotion/attack clips were imported.
	LanceLeft = FMath::Max(0.f, LanceLeft - DeltaTime);
	if (!Idle || LanceLeft > 0.f)
	{
		return;
	}

	// Playing at the speeds the clips were made for keeps the feet from sliding much.
	const float WalkPace = GetKit().WalkPace;
	const float RunPace = GetKit().RunPace;
	const FVector Flat(GetVelocity().X, GetVelocity().Y, 0.0);
	const float Speed = Flat.Size();
	// Backing away plays the same steps in reverse.
	const float Way = FVector::DotProduct(Flat, GetActorForwardVector()) < -0.3f * Speed ? -1.f : 1.f;
	if (Speed < 10.f)
	{
		Play(Idle, true, 1.f);
	}
	else if (Speed < 220.f)
	{
		Play(Walk, true, Way * Speed / WalkPace);
	}
	else
	{
		Play(Run, true, Way * Speed / RunPace);
	}
}

void AShardboundCharacter::Play(UAnimSequence* Animation, bool bLoop, float Rate)
{
	if (!Animation)
	{
		return;
	}
	if (Current != Animation)
	{
		Current = Animation;
		GetMesh()->PlayAnimation(Animation, bLoop);
	}
	GetMesh()->SetPlayRate(Rate);
}

void AShardboundCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	FallIntoShade(DeltaTime);
	Emote(DeltaTime);
	Jolt(DeltaTime);
	Step(DeltaTime);
	if (!IsAlive())
	{
		// The opening has an explicit checkpoint retry. Do not auto-respawn or change its selected hero.
		if (const AShardboundPlayerController* Player = Cast<AShardboundPlayerController>(Controller); Player && Player->IsOpeningPreview())
		{
			return;
		}
		// Back at the start after a moment, and the guardian back at its post.
		if ((DownLeft -= DeltaTime) <= 0.f)
		{
			Health = GetMaxHealth();
			GetMesh()->SetRelativeRotation(FRotator::ZeroRotator);
			SetActorLocation(FVector(0.0, 0.0, GetActorLocation().Z));
			if (Controller)
			{
				Controller->SetControlRotation(FRotator(-10.f, 0.f, 0.f));
			}
			for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
			{
				It->Restore();
			}
		}
		return;
	}
	// The pause on a hit holds the pose and the clocks that go with it.
	PauseLeft -= DeltaTime;
	GetMesh()->GlobalAnimRateScale = PauseLeft > 0.f ? 0.f : 1.f;
	if (ShieldLeft > 0.f && (ShieldLeft -= DeltaTime) <= 0.f)
	{
		Shield = 0.f;
	}
	AdvanceLance(DeltaTime);
	// Taken out first, because a blow that lands may set up the next one.
	TArray<TFunction<void()>> Due;
	for (int32 I = Pending.Num() - 1; I >= 0; --I)
	{
		if ((Pending[I].Key -= DeltaTime) <= 0.f)
		{
			Due.Add(MoveTemp(Pending[I].Value));
			Pending.RemoveAt(I);
		}
	}
	for (const TFunction<void()>& Land : Due)
	{
		Land();
	}
	Animate(DeltaTime);
	if (StrikeIn > 0.f && (StrikeIn -= DeltaTime) <= 0.f)
	{
		Strike(GetKit().Reach, 0.5f, GetKit().Damage, true);
	}

	if (DodgeLeft > 0.f)
	{
		DodgeLeft -= DeltaTime;
		GetCharacterMovement()->Velocity = DodgeLeft > 0.f ? Heading * DashSpeed : FVector::ZeroVector;
	}
}

void AShardboundCharacter::Steer(FVector2D Direction)
{
	if (!IsAlive())
	{
		return;
	}
	AddMovementInput(ShardboundCombatIntent::WorldMove(Direction, GetControlRotation().Yaw));
}

void AShardboundCharacter::AimAt(const FVector& Point)
{
	const FVector Way = (Point - GetActorLocation()).GetSafeNormal();
	if (!Way.IsNearlyZero())
	{
		Aim = Way;
	}
}

void AShardboundCharacter::Strike(float Range, float Arc, float Damage, bool bBasic)
{
	const FColor Colour = HeroIndex == 0 ? ShardboundFx::Teal : ShardboundFx::Amber;
	for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
	{
		const FVector Origin = GetActorLocation() + FVector(0.0, 0.0, 20.0);
		const FVector Target = It->GetActorLocation();
		const UCapsuleComponent* Capsule = It->FindComponentByClass<UCapsuleComponent>();
		const float HalfHeight = Capsule ? Capsule->GetScaledCapsuleHalfHeight() : AShardboundGuardian::BodyRadius;
		FVector Way = Target - Origin;
		Way.Z = 0.0;
		// A direct swing must be within the target's vertical extent and not pass through a wall.
		FHitResult Block;
		const FVector End(Target.X, Target.Y, Origin.Z);
		FCollisionObjectQueryParams SolidObjects;
		SolidObjects.AddObjectTypesToQuery(ECC_WorldStatic);
		SolidObjects.AddObjectTypesToQuery(ECC_WorldDynamic);
		const FCollisionQueryParams Query(NAME_None, false, this);
		if (It->CanReceiveHit() && FMath::Abs(Origin.Z - Target.Z) <= HalfHeight
			&& Way.Size() - AShardboundGuardian::BodyRadius <= Range
			&& FVector::DotProduct(Way.GetSafeNormal(), GetActorForwardVector()) >= Arc
			&& !GetWorld()->LineTraceSingleByObjectType(Block, Origin, End, SolidObjects, Query))
		{
			Gear->Deal(**It, Damage, bBasic);
			const FVector Spot = It->GetActorLocation() - Way.GetSafeNormal() * AShardboundGuardian::BodyRadius;
			ShardboundFx::Impact(GetWorld(), FVector(Spot.X, Spot.Y, GetActorLocation().Z + 20.0), Colour, 70.f);
			// A beat of stillness sells the hit. Only her animation stops, never the game.
			PauseLeft = 0.08f;
			ShardboundSound::Play(this, HeroIndex == 0 ? "lance_hit" : "sword_hit");
			Shake(4.f);
		}
	}
}

void AShardboundCharacter::Blast(const FVector& From, const FVector& To, float Radius, float Damage, const FColor& Colour)
{
	for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
	{
		const FVector At = It->GetActorLocation();
		const FVector Flat(At.X, At.Y, From.Z);
		if (It->CanReceiveHit() && FMath::PointDistToSegment(Flat, From, FVector(To.X, To.Y, From.Z)) <= Radius + AShardboundGuardian::BodyRadius)
		{
			Gear->Deal(**It, Damage, false);
			const FVector Near = At + (GetActorLocation() - At).GetSafeNormal2D() * AShardboundGuardian::BodyRadius;
			ShardboundFx::Impact(GetWorld(), Near, Colour, 100.f);
			ShardboundSound::Play(this, HeroIndex == 0 ? "lance_hit" : "sword_hit");
		}
	}
}

FVector AShardboundCharacter::WeaponTip() const
{
	if (!Weapon || !Weapon->GetStaticMesh())
	{
		return GetActorLocation() + GetActorForwardVector() * 100.f;
	}
	// The end of the mesh's longest side that is farther from the grip.
	const FBox Box = Weapon->GetStaticMesh()->GetBoundingBox();
	const FVector Size = Box.GetSize();
	const int32 Long = Size.X > Size.Y ? (Size.X > Size.Z ? 0 : 2) : (Size.Y > Size.Z ? 1 : 2);
	FVector Tip = Box.GetCenter();
	Tip[Long] = FMath::Abs(Box.Max[Long]) > FMath::Abs(Box.Min[Long]) ? Box.Max[Long] : Box.Min[Long];
	return Weapon->GetComponentTransform().TransformPosition(Tip);
}

void AShardboundCharacter::Trail(float From, float To, const FColor& Colour)
{
	// Remembers where the weapon has been and draws a streak through those places.
	TWeakObjectPtr<AShardboundCharacter> Self(this);
	struct FMark { float Age; FVector Tip; FVector Inner; };
	TSharedRef<TArray<FMark>> Marks = MakeShared<TArray<FMark>>();
	AShardboundEffect::Play(GetWorld(), To + 0.2f, [Self, Marks, From, To, Colour](float Age, const FVector&, FSketch& Sketch)
	{
		if (!Self.IsValid() || !Self->IsAlive())
		{
			return false;
		}
		if (Age >= From && Age <= To)
		{
			const FVector Tip = Self->WeaponTip();
			const FVector Grip = Self->Weapon ? Self->Weapon->GetComponentLocation() : Self->GetActorLocation();
			Marks->Add({ Age, Tip, FMath::Lerp(Grip, Tip, 0.55f) });
		}
		Marks->RemoveAll([Age](const FMark& Mark) { return Age - Mark.Age > 0.14f; });
		for (int32 I = 0; I + 1 < Marks->Num(); ++I)
		{
			const FMark& A = (*Marks)[I];
			const FMark& B = (*Marks)[I + 1];
			// Narrow where it is old, full width at the blade.
			const float ThinA = FMath::Max(0.f, 1.f - (Age - A.Age) / 0.14f);
			const float ThinB = FMath::Max(0.f, 1.f - (Age - B.Age) / 0.14f);
			const FVector InnerA = FMath::Lerp(A.Tip, A.Inner, ThinA), InnerB = FMath::Lerp(B.Tip, B.Inner, ThinB);
			Sketch.Quad(A.Tip, B.Tip, InnerB, InnerA, Colour);
			Sketch.Ribbon({ A.Tip, B.Tip }, { 7.f * ThinA, 7.f * ThinB }, FVector::CrossProduct(B.Tip - A.Tip, A.Inner - A.Tip).GetSafeNormal(), ShardboundFx::White);
		}
		return true;
	});
}

void AShardboundCharacter::Swing()
{
	if (!Lance)
	{
		return;
	}
	Current = nullptr;
	Play(Lance, false, 1.f);
	LanceLeft = Lance->GetPlayLength();
	const float Hit = GetKit().HitAt;
	Trail(Hit - 0.17f, Hit + 0.08f, Gear->TrailColour(HeroIndex == 0 ? ShardboundFx::Teal : ShardboundFx::Amber));
}

FVector AShardboundCharacter::GroundAim(float Range) const
{
	FVector Eye = GetActorLocation() + FVector(0.0, 0.0, 100.0);
	FRotator View = GetControlRotation();
	if (const APlayerController* Player = Cast<APlayerController>(Controller))
	{
		Player->GetPlayerViewPoint(Eye, View);
	}
	const FVector Way = View.Vector();
	const FVector Flat = FVector(Way.X, Way.Y, 0.0).GetSafeNormal();
	const FVector Feet(GetActorLocation().X, GetActorLocation().Y, 0.0);

	// The guardian, if the crosshair is on or close beside it.
	for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
	{
		const FVector To = FVector(It->GetActorLocation().X, It->GetActorLocation().Y, 0.0) - Feet;
		const double Along = FVector::DotProduct(To, Flat);
		if (It->CanReceiveHit() && Along > 0.0 && To.Size() <= Range + AShardboundGuardian::BodyRadius && (To - Flat * Along).Size() < 180.0)
		{
			return Feet + To;
		}
	}
	// Otherwise where the crosshair meets the ground, no farther than the reach.
	const FVector Spot = Way.Z < -0.02 ? Eye - Way * (Eye.Z / Way.Z) : Feet + Flat * Range;
	const FVector From = FVector(Spot.X, Spot.Y, 0.0) - Feet;
	return Feet + From.GetClampedToMaxSize(Range);
}

void AShardboundCharacter::TakeHit(float Damage)
{
	if (!IsAlive())
	{
		return;
	}
	Damage *= Gear->DamageTakenFactor();
	// A shield takes the blow first, and shatters when it is spent.
	if (Shield > 0.f)
	{
		const float Taken = FMath::Min(Shield, Damage);
		Shield -= Taken;
		Damage -= Taken;
		ShardboundSound::Play(this, "block");
		Shake(6.f);
		ShardboundFx::Impact(GetWorld(), GetActorLocation() + FVector(0.0, 0.0, 20.0), ShardboundFx::Gold, Shield > 0.f ? 80.f : 150.f);
		if (Shield <= 0.f)
		{
			ShardboundFx::Debris(GetWorld(), FVector(GetActorLocation().X, GetActorLocation().Y, 0.0), 160.f, 10, ShardboundFx::Gold, ShardboundFx::DeepAmber, 14.f);
		}
	}
	else
	{
		ShardboundFx::Impact(GetWorld(), GetActorLocation() + FVector(0.0, 0.0, 30.0), ShardboundFx::Red, 55.f);
		ShardboundSound::Play(this, "hero_hurt");
		Shake(10.f);
	}
	Health = FMath::Max(0.f, Health - Damage);
	if (!IsAlive())
	{
		DownLeft = 4.f;
		ShardboundSound::Play(this, "defeat");
		AShardboundMusic::Duck(this);
		StrikeIn = 0.f;
		Pending.Reset();
		CancelLance();
		LanceLeft = 0.f;
		DodgeLeft = 0.f;
		GetCharacterMovement()->StopMovementImmediately();
		// No falling clip yet: she keels over.
		GetMesh()->SetRelativeRotation(FRotator(0.f, 0.f, 90.f));
		GetMesh()->SetPlayRate(0.f);
		Current = nullptr;
	}
}

void AShardboundCharacter::Attack()
{
	if (!IsAlive() || LanceLeft > 0.f || StrikeIn > 0.f)
	{
		return;
	}
	// Keep wind-up, hit validation and feedback identical with or without a skeletal asset.
	if (Lance)
	{
		Swing();
	}
	else
	{
		// Placeholder recovery: one hit-time to wind up and the same time to recover.
		LanceLeft = ShardboundCombatIntent::FallbackAttackDuration(GetKit().HitAt);
	}
	StrikeIn = GetKit().HitAt;
	// The shape of the blow, drawn as it lands: a straight streak for the spear, a crescent for the sword.
	After(GetKit().HitAt - 0.04f, [this]()
	{
		const FVector Front = GetActorForwardVector(), Right = GetActorRightVector(), From = GetActorLocation() + FVector(0.0, 0.0, 15.0);
		if (HeroIndex == 0)
		{
			AShardboundEffect::Play(GetWorld(), 0.18f, [=](float Age, const FVector&, FSketch& Sketch)
			{
				const float Out = 90.f + FMath::Min(1.f, Age / 0.06f) * 220.f;
				const float Thin = 1.f - Age / 0.18f;
				const FVector Base = From + Right * 25.f;
				Sketch.Ribbon({ Base + Front * 60.f, Base + Front * (60.f + Out) * 0.6f, Base + Front * Out }, { 1.f, 34.f * Thin, 1.f }, (FVector::UpVector + Right).GetSafeNormal(), ShardboundFx::Teal);
				Sketch.Ribbon({ Base + Front * 100.f + FVector(0, 0, 2), Base + Front * Out * 0.95f + FVector(0, 0, 2) }, { 1.f, 6.f * Thin }, FVector::UpVector, ShardboundFx::White);
				return true;
			});
		}
		else
		{
			const FVector Across = (Right - FVector::UpVector * 0.55f).GetSafeNormal();
			AShardboundEffect::Play(GetWorld(), 0.2f, [=](float Age, const FVector&, FSketch& Sketch)
			{
				const float Sweep = FMath::Min(1.f, Age / 0.08f);
				const float Thin = FMath::Clamp((0.2f - Age) / 0.12f, 0.f, 1.f);
				Sketch.Arc(From, Across, Front, 135.f, 52.f * Thin, 15.f, 15.f + 150.f * Sweep, ShardboundFx::Amber, true);
				Sketch.Arc(From, Across, Front, 148.f, 14.f * Thin, 30.f, 30.f + 120.f * Sweep, ShardboundFx::Gold, true);
				return true;
			});
		}
	});
}

void AShardboundCharacter::UseAbility(int32 Slot)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (!IsAlive() || Slot < 0 || Slot >= AbilityCount || Now < AbilityReadyAt[Slot])
	{
		return;
	}
	// Cooldowns carried over from the prototype rules, which also charged a resource that is not here yet.
	static const double Cooldowns[HeroCount][AbilityCount] = { { 3.0, 8.0, 9.0, 25.0 }, { 4.0, 10.0, 7.0, 25.0 } };
	AbilityReadyAt[Slot] = Now + Cooldowns[HeroIndex][Slot] * Gear->CooldownFactor();
	Gear->OnAbility();
	if (HeroIndex == 0)
	{
		MiraAbility(Slot);
	}
	else
	{
		CaelAbility(Slot);
	}
}

void AShardboundCharacter::Dash(float Distance)
{
	const FVector Moving = GetCharacterMovement()->GetCurrentAcceleration().GetSafeNormal2D();
	Heading = Moving.IsNearlyZero() ? GetActorForwardVector() : Moving;
	DashSpeed = Distance / DashSeconds;
	DodgeLeft = DashSeconds;
	ShardboundSound::Play(this, "rush");

	const FColor Colour = HeroIndex == 0 ? ShardboundFx::Teal : ShardboundFx::Amber;
	const FColor Second = HeroIndex == 0 ? ShardboundFx::White : ShardboundFx::Gold;
	const FVector Start = GetActorLocation();
	TWeakObjectPtr<AShardboundCharacter> Self(this);
	AShardboundEffect::Play(GetWorld(), 0.42f, [=](float Age, const FVector&, FSketch& Sketch)
	{
		if (!Self.IsValid())
		{
			return false;
		}
		// Speed lines from where the dash began to where she is, pulling in at the tail.
		const FVector End = Age < DashSeconds ? Self->GetActorLocation() : Start + (Self->GetActorLocation() - Start);
		const FVector Tail = FMath::Lerp(Start, End, FMath::Clamp((Age - 0.1f) / 0.32f, 0.3f, 1.f));
		const FVector Side = FVector::CrossProduct(FVector::UpVector, (End - Start).GetSafeNormal());
		const float Thin = FMath::Clamp((0.42f - Age) / 0.25f, 0.f, 1.f);
		const float Heights[] = { -45.f, 5.f, 50.f }, Sides[] = { 35.f, -40.f, 20.f };
		for (int32 I = 0; I < 3; ++I)
		{
			const FVector Lift = Side * Sides[I] + FVector(0.0, 0.0, Heights[I]);
			Sketch.Ribbon({ Tail + Lift, FMath::Lerp(Tail, End, 0.7f) + Lift, End + Lift }, { 1.f, (I == 1 ? 30.f : 14.f) * Thin, 1.f }, Side, I == 1 ? Colour : Second);
		}
		return true;
	});
	const FVector Ground(Start.X, Start.Y, 0.0);
	ShardboundFx::Debris(GetWorld(), Ground, 110.f, 7, ShardboundFx::Dust, ShardboundFx::Stone, 11.f);
	After(DashSeconds, [this, Start, Colour]()
	{
		const FVector End = GetActorLocation();
		ShardboundFx::Debris(GetWorld(), FVector(End.X, End.Y, 0.0), 110.f, 7, ShardboundFx::Dust, ShardboundFx::Stone, 11.f);
		Blast(Start, End, 60.f, HeroIndex == 0 ? 12.f : 15.f, Colour);
	});
}

void AShardboundCharacter::CancelLance()
{
	if (ActiveLance)
	{
		ActiveLance->Cancel();
		ActiveLance.Reset();
	}
}

void AShardboundCharacter::LaunchLance()
{
	CancelLance();
	// Lock world-space origin and direction when the wind-up releases. Damage and VFX now
	// share this path; later player movement/camera rotation cannot redirect the launched bolt.
	const FVector Origin = GetActorLocation() + FVector(0.0, 0.0, 20.0);
	const TSharedRef<FShardboundLancePath> Path = MakeShared<FShardboundLancePath>(Origin, GetActorForwardVector());
	ActiveLance = Path;
	AShardboundEffect::Play(GetWorld(), FShardboundLancePath::MaxRange / FShardboundLancePath::Speed + 0.16f,
		[Path](float Age, const FVector&, FSketch& Sketch)
	{
		if (Path->IsCancelled())
		{
			return false;
		}
		const FVector From = Path->GetOrigin(), Head = Path->GetHead(), Front = Path->GetDirection();
		const float Thin = Path->IsFinished() ?
			FMath::Clamp(1.f - (Age - Path->GetDistance() / FShardboundLancePath::Speed) / 0.16f, 0.f, 1.f) : 1.f;
		if (Thin <= 0.f)
		{
			return false;
		}
		Sketch.Ribbon({ From, FMath::Lerp(From, Head, 0.6f), Head }, { 1.f, 36.f * Thin, 8.f * Thin }, FVector::UpVector, ShardboundFx::Teal);
		Sketch.Ribbon({ From, Head }, { 1.f, 22.f * Thin }, FVector::CrossProduct(Front, FVector::UpVector), ShardboundFx::White);
		if (!Path->IsFinished() && Path->GetDistance() > 1.f)
		{
			Sketch.Gem(Path->PointAt(FMath::Max(0.f, Path->GetDistance() - 110.f)), Head, 24.f, ShardboundFx::Ice, ShardboundFx::Teal);
		}
		return true;
	});
}

void AShardboundCharacter::AdvanceLance(float DeltaTime)
{
	if (!ActiveLance)
	{
		return;
	}
	const TSharedPtr<FShardboundLancePath> Path = ActiveLance;
	const float Next = Path->NextDistance(DeltaTime);
	if (Next <= Path->GetDistance())
	{
		return;
	}
	FHitResult Hit;
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	const FCollisionQueryParams Query(NAME_None, false, this);
	// Sweep each travelled interval, so a wall or guardian is hit at the first contact,
	// with real capsule height and no tunnelling across frames.
	const bool bBlocked = GetWorld()->SweepSingleByObjectType(Hit, Path->GetHead(), Path->PointAt(Next),
		FQuat::Identity, Objects, FCollisionShape::MakeSphere(FShardboundLancePath::Radius), Query);
	const float Fraction = bBlocked ? Hit.Time : 1.f;
	Path->Advance(Next, Fraction, bBlocked);
	if (!Path->IsFinished())
	{
		return;
	}
	const FVector End = bBlocked ? Hit.ImpactPoint : Path->GetHead();
	if (AShardboundGuardian* Guardian = bBlocked ? Cast<AShardboundGuardian>(Hit.GetActor()) : nullptr)
	{
		if (Guardian->CanReceiveHit())
		{
			Gear->Deal(*Guardian, 20.f, false);
			PauseLeft = 0.08f;
			ShardboundSound::Play(this, "lance_hit");
			Shake(4.f);
		}
	}
	ShardboundFx::Impact(GetWorld(), End, ShardboundFx::Ice, 110.f);
	ShardboundFx::Debris(GetWorld(), FVector(End.X, End.Y, End.Z - 40.0), 130.f, 9, ShardboundFx::Ice, ShardboundFx::Teal, 13.f);
	ActiveLance.Reset();
}

void AShardboundCharacter::MiraAbility(int32 Slot)
{
	UWorld* World = GetWorld();
	if (Slot == 0)
	{
		// Lance: frost gathers on the spear, then a crystal bolt flies along the way she faces.
		Swing();
		ShardboundSound::Play(this, "lance_cast");
		const float Release = GetKit().HitAt;
		TWeakObjectPtr<AShardboundCharacter> Self(this);
		AShardboundEffect::Play(World, Release, [Self, Release](float Age, const FVector&, FSketch& Sketch)
		{
			if (!Self.IsValid())
			{
				return false;
			}
			const FVector Tip = Self->WeaponTip();
			for (int32 I = 0; I < 6; ++I)
			{
				const FVector Way = FRotator(I * 67.f - 60.f, I * 60.f + Age * 300.f, 0.f).Vector();
				const float Far = 90.f * (1.f - Age / Release) + 14.f;
				Sketch.Gem(Tip + Way * (Far + 30.f), Tip + Way * Far, 7.f, ShardboundFx::Ice, ShardboundFx::Teal);
			}
			return true;
		});
		After(Release, [this]() { LaunchLance(); });
	}
	else if (Slot == 1)
	{
		// Shatterfield: frost races over a circle, then spikes of ice break out of it.
		const FVector At = GroundAim(800.f);
		const float Delay = 0.35f, Radius = 220.f;
		ShardboundSound::Play(this, "mark_cast");
		AShardboundEffect::Play(World, Delay + 0.75f, [=](float Age, const FVector&, FSketch& Sketch)
		{
			const float Grow = FMath::Min(1.f, Age / Delay);
			const float Thin = FMath::Clamp((Delay + 0.75f - Age) / 0.25f, 0.f, 1.f);
			const FVector Floor = At + FVector(0.0, 0.0, 9.0);
			Sketch.Arc(Floor, FVector::ForwardVector, FVector::RightVector, Radius, 14.f * Thin, 0.f, 360.f, ShardboundFx::Teal);
			Sketch.Arc(Floor, FVector::ForwardVector, FVector::RightVector, Radius * Grow * 0.8f, 8.f * Thin, 0.f, 360.f, ShardboundFx::Ice);
			if (Age > Delay)
			{
				FRandomStream Chance(7);
				const float Rise = FMath::Min(1.f, (Age - Delay) / 0.07f) * Thin;
				for (int32 I = 0; I < 16; ++I)
				{
					const float Angle = 2.f * PI * I / 11.f + Chance.FRand();
					const float Far = Radius * (I < 11 ? Chance.FRandRange(0.65f, 0.95f) : Chance.FRandRange(0.1f, 0.4f));
					const FVector Base = At + FVector(FMath::Cos(Angle) * Far, FMath::Sin(Angle) * Far, 0.0);
					const FVector Lean(FMath::Cos(Angle) * 0.3, FMath::Sin(Angle) * 0.3, 1.0);
					Sketch.Gem(Base - Lean * 15.f, Base + Lean * Chance.FRandRange(80.f, 180.f) * Rise, 22.f * Rise + 1.f, ShardboundFx::Ice, ShardboundFx::Teal);
				}
			}
			return true;
		});
		ShardboundFx::Cracks(World, At, Radius, ShardboundFx::Ice, Delay, 0.6f);
		After(Delay, [this, At, Radius]()
		{
			ShardboundFx::Shockwave(GetWorld(), At, Radius + 30.f, ShardboundFx::White, 0.25f);
			ShardboundSound::Play(this, "blast");
			Shake(6.f);
			Blast(At, At, Radius, 12.f, ShardboundFx::Ice);
		});
	}
	else if (Slot == 2)
	{
		Dash(440.f);
	}
	else
	{
		// Starfall: a star is drawn on the ground, and a comet comes down on it.
		const FVector At = GroundAim(900.f);
		const float Delay = 0.8f, Radius = 300.f;
		Swing();
		ShardboundSound::Play(this, "big_mark");
		AShardboundEffect::Play(World, Delay, [=](float Age, const FVector&, FSketch& Sketch)
		{
			const float Grow = FMath::Min(1.f, Age / 0.3f);
			const FVector Floor = At + FVector(0.0, 0.0, 9.0);
			Sketch.Arc(Floor, FVector::ForwardVector, FVector::RightVector, Radius, 16.f, 0.f, 360.f * Grow, ShardboundFx::Teal);
			Sketch.Arc(Floor, FVector::ForwardVector, FVector::RightVector, Radius * 0.72f, 7.f, 0.f, -360.f * Grow, ShardboundFx::White);
			// A five-pointed star, turning slowly.
			TArray<FVector> Path;
			TArray<float> Width;
			for (int32 I = 0; I <= 5; ++I)
			{
				const float Angle = Age * 0.8f + I * 4.f * PI / 5.f;
				Path.Add(Floor + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.0) * Radius * 0.72f * Grow);
				Width.Add(9.f);
			}
			Sketch.Ribbon(Path, Width, FVector::UpVector, ShardboundFx::Teal);
			// The comet.
			const float Fall = FMath::Square(Age / Delay);
			const FVector Sky = At + FVector(-500.0, -250.0, 1500.0);
			const FVector Head = FMath::Lerp(Sky, At, Fall);
			const FVector Back = (Sky - At).GetSafeNormal();
			Sketch.Ribbon({ Head + Back * 650.f * Fall, Head + Back * 200.f * Fall, Head }, { 1.f, 60.f, 90.f }, FVector(1.0, -1.0, 0.0).GetSafeNormal(), ShardboundFx::Teal);
			Sketch.Gem(Head + Back * 130.f, Head - Back * 60.f, 60.f, ShardboundFx::White, ShardboundFx::Ice, 4.f);
			return true;
		});
		After(Delay, [this, At, Radius]()
		{
			UWorld* Ground = GetWorld();
			ShardboundFx::Impact(Ground, At + FVector(0.0, 0.0, 80.0), ShardboundFx::Teal, 280.f);
			ShardboundFx::Shockwave(Ground, At, Radius + 80.f, ShardboundFx::White, 0.35f);
			ShardboundFx::Debris(Ground, At, Radius, 18, ShardboundFx::Stone, ShardboundFx::DarkStone, 26.f);
			ShardboundFx::Cracks(Ground, At, Radius, ShardboundFx::Teal, 0.08f, 1.f);
			ShardboundSound::Play(this, "big_blast");
			Shake(14.f);
			Blast(At, At, Radius, 60.f, ShardboundFx::Ice);
		});
	}
}

void AShardboundCharacter::CaelAbility(int32 Slot)
{
	UWorld* World = GetWorld();
	TWeakObjectPtr<AShardboundCharacter> Self(this);
	if (Slot == 0)
	{
		// Cleave: a full turn of the blade.
		Swing();
		ShardboundSound::Play(this, "cleave_cast");
		AShardboundEffect::Play(World, 0.42f, [Self](float Age, const FVector&, FSketch& Sketch)
		{
			if (!Self.IsValid())
			{
				return false;
			}
			const float Sweep = FMath::Min(1.f, Age / 0.22f);
			const float Thin = FMath::Clamp((0.42f - Age) / 0.2f, 0.f, 1.f);
			const FVector Centre = Self->GetActorLocation() + FVector(0.0, 0.0, -5.0);
			const FVector U = Self->GetActorRightVector(), V = Self->GetActorForwardVector();
			const float Head = 400.f * Sweep;
			Sketch.Arc(Centre, U, V, 185.f, 70.f * Thin, Head - 330.f, Head, ShardboundFx::Amber, true);
			Sketch.Arc(Centre, U, V, 212.f, 16.f * Thin, Head - 250.f, Head, ShardboundFx::Gold, true);
			Sketch.Arc(Centre, U, V, 140.f, 9.f * Thin, Head - 200.f, Head - 20.f, ShardboundFx::White, true);
			return true;
		});
		const FVector Feet(GetActorLocation().X, GetActorLocation().Y, 0.0);
		ShardboundFx::Debris(World, Feet, 240.f, 12, ShardboundFx::Gold, ShardboundFx::DeepAmber, 9.f);
		After(0.15f, [this]()
		{
			Strike(220.f, -1.f, 30.f);
		});
	}
	else if (Slot == 1)
	{
		// Guard: plates of gold circle him until they are spent or their time is up.
		Shield = 40.f;
		ShieldLeft = 4.f;
		ShardboundSound::Play(this, "guard");
		AShardboundEffect::Play(World, 4.f, [Self](float Age, const FVector&, FSketch& Sketch)
		{
			if (!Self.IsValid() || Self->Shield <= 0.f)
			{
				return false;
			}
			const float In = FMath::Min(1.f, Age / 0.18f);
			const FVector Centre = Self->GetActorLocation();
			for (int32 Plate = 0; Plate < 3; ++Plate)
			{
				const float From = Age * 110.f + Plate * 120.f;
				const float Radius = 95.f + 60.f * (1.f - In);
				const auto At = [&Centre, Radius](float Degrees, float High)
				{
					return Centre + FVector(FMath::Cos(FMath::DegreesToRadians(Degrees)) * Radius, FMath::Sin(FMath::DegreesToRadians(Degrees)) * Radius, High);
				};
				for (int32 Step = 0; Step < 4; ++Step)
				{
					const float A = From + Step * 11.f, B = A + 11.f;
					Sketch.Quad(At(A, -12.f), At(B, -12.f), At(B, 34.f), At(A, 34.f), Step < 2 ? ShardboundFx::Gold : ShardboundFx::Amber);
				}
				for (const float High : { -12.f, 34.f })
				{
					Sketch.Arc(Centre + FVector(0.0, 0.0, High), FVector::ForwardVector, FVector::RightVector, Radius, 4.f, From, From + 44.f, ShardboundFx::Ink, false, 0.f);
				}
				for (const float Edge : { From, From + 44.f })
				{
					Sketch.Ribbon({ At(Edge, -12.f), At(Edge, 34.f) }, { 4.f, 4.f }, (At(Edge, 0.f) - Centre).GetSafeNormal(), ShardboundFx::Ink, 0.f);
				}
			}
			return true;
		});
	}
	else if (Slot == 2)
	{
		// Lunge: blade forward, and a cut mark on what he passes through.
		Swing();
		Dash(480.f);
		After(DashSeconds + 0.02f, [this]()
		{
			const FVector At = GetActorLocation() + GetActorForwardVector() * 110.f + FVector(0.0, 0.0, 20.0);
			const FVector Right = GetActorRightVector();
			AShardboundEffect::Play(GetWorld(), 0.28f, [At, Right](float Age, const FVector&, FSketch& Sketch)
			{
				const float Thin = FMath::Clamp((0.28f - Age) / 0.18f, 0.f, 1.f);
				for (const float Lean : { 1.f, -1.f })
				{
					const FVector Arm = (Right * Lean + FVector::UpVector).GetSafeNormal() * 120.f;
					Sketch.Ribbon({ At - Arm, At, At + Arm }, { 1.f, 24.f * Thin, 1.f }, FVector::CrossProduct(Right, FVector::UpVector), Lean > 0.f ? ShardboundFx::Amber : ShardboundFx::White);
				}
				return true;
			});
		});
	}
	else
	{
		// Faultline: the sword is driven down, the ground splits and slabs heave up.
		Swing();
		const FVector At(GetActorLocation().X, GetActorLocation().Y, 0.0);
		const float Delay = 0.5f, Radius = 380.f;
		ShardboundSound::Play(this, "big_mark");
		ShardboundFx::Cracks(World, At, Radius, ShardboundFx::Amber, Delay, 0.8f);
		After(Delay, [this, At, Radius]()
		{
			AShardboundEffect::Play(GetWorld(), 0.75f, [At, Radius](float Age, const FVector&, FSketch& Sketch)
			{
				FRandomStream Chance(11);
				const float Rise = FMath::Min(1.f, Age / 0.08f) * FMath::Clamp((0.75f - Age) / 0.3f, 0.f, 1.f);
				for (int32 I = 0; I < 14; ++I)
				{
					const float Angle = 2.f * PI * I / 14.f + Chance.FRand() * 0.3f;
					const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0.0);
					const FVector Base = At + Way * Radius * (I % 2 ? 0.55f : 0.85f);
					Sketch.Gem(Base - FVector(0.0, 0.0, 30.0), Base + (FVector::UpVector + Way * 0.5f) * Chance.FRandRange(90.f, 170.f) * Rise, 38.f * Rise + 1.f, ShardboundFx::Stone, ShardboundFx::DarkStone, 3.f);
				}
				return true;
			});
			ShardboundFx::Shockwave(GetWorld(), At, Radius + 40.f, ShardboundFx::Gold, 0.3f);
			ShardboundFx::Debris(GetWorld(), At, Radius, 16, ShardboundFx::Amber, ShardboundFx::DeepAmber, 14.f);
			ShardboundSound::Play(this, "big_blast");
			Shake(14.f);
			Blast(At, At, Radius, 65.f, ShardboundFx::Amber);
		});
	}
}

void AShardboundCharacter::Dodge(FVector2D Direction)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (!IsAlive() || Now < DodgeReadyAt)
	{
		return;
	}
	LastDodgeTime = Now;
	Gear->OnDodge();
	LastDodgeStart = GetActorLocation();
	DodgeReadyAt = Now + DodgeCooldown;
	DodgeLeft = DodgeSeconds;
	DashSpeed = DodgeSpeed;
	ShardboundSound::Play(this, "dodge");
	ShardboundFx::Debris(GetWorld(), FVector(GetActorLocation().X, GetActorLocation().Y, 0.0), 90.f, 6, ShardboundFx::Dust, ShardboundFx::Stone, 10.f);

	// Input state was sampled by the controller in this input pass, not the previous movement tick.
	Heading = ShardboundCombatIntent::DodgeHeading(Direction, GetControlRotation().Yaw, GetActorForwardVector());
}

void AShardboundCharacter::ResetOpeningCheckpoint(const FVector& At)
{
	Become(HeroIndex);
	DownLeft = 0.f;
	GetMesh()->SetRelativeRotation(FRotator::ZeroRotator);
	GetMesh()->GlobalAnimRateScale = 1.f;
	GetCharacterMovement()->StopMovementImmediately();
	SetActorLocation(At);
	if (Controller)
	{
		Controller->SetControlRotation(FRotator(-10.f, 0.f, 0.f));
	}
}

bool AShardboundCharacter::IsAbilityReady(int32 Slot) const
{
	return Slot >= 0 && Slot < AbilityCount && GetWorld() && GetWorld()->GetTimeSeconds() >= AbilityReadyAt[Slot];
}

bool AShardboundCharacter::IsDodgeReady() const
{
	return GetWorld() && GetWorld()->GetTimeSeconds() >= DodgeReadyAt;
}

float AShardboundCharacter::GetAbilityCooldownRemaining(int32 Slot) const
{
	const UWorld* World = GetWorld();
	return Slot >= 0 && Slot < AbilityCount && World
		? static_cast<float>(FMath::Max(0.0, AbilityReadyAt[Slot] - World->GetTimeSeconds())) : 0.f;
}

float AShardboundCharacter::GetDodgeCooldownRemaining() const
{
	const UWorld* World = GetWorld();
	return World ? static_cast<float>(FMath::Max(0.0, DodgeReadyAt - World->GetTimeSeconds())) : 0.f;
}
