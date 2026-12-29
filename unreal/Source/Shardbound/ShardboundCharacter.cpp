#include "ShardboundCharacter.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "EngineUtils.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ShardboundGameMode.h"
#include "ShardboundGuardian.h"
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
	Health = Hero.Health;
	StrikeIn = LanceLeft = DodgeLeft = 0.f;
	for (double& ReadyAt : AbilityReadyAt)
	{
		ReadyAt = 0.0;
	}

	const FString Home = FString::Printf(TEXT("/Game/Shardbound/Characters/%s/"), Hero.Name);
	const FString MeshName = FString::Printf(TEXT("SK_%s"), Hero.Name);
	USkeletalMesh* Figure = LoadObject<USkeletalMesh>(nullptr, *FString::Printf(TEXT("%s%s.%s"), *Home, *MeshName, *MeshName), nullptr, LOAD_NoWarn | LOAD_Quiet);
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
	Current = nullptr;
	Skins.Reset();

	// The pivot is between the feet, at the bottom of the capsule.
	GetMesh()->EmptyOverrideMaterials();
	GetMesh()->ClearMorphTargets();
	GetMesh()->SetSkeletalMesh(Figure);
	GetMesh()->SetRelativeLocation(FVector(0.f, 0.f, -90.f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetVisibility(false);
	Nose->SetVisibility(false);

	if (Weapon)
	{
		Weapon->DestroyComponent();
		Weapon = nullptr;
	}
	const FString Arm = FString::Printf(TEXT("SM_%s_%s"), Hero.Name, Hero.Weapon);
	if (UStaticMesh* Held3D = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s%s.%s"), *Home, *Arm, *Arm)))
	{
		UStaticMeshComponent* Held = NewObject<UStaticMeshComponent>(this);
		Weapon = Held;
		Held->SetStaticMesh(Held3D);
		Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Held->SetupAttachment(GetMesh(), TEXT("weapon_r"));
		Held->RegisterComponent();
		Draw(Held);
	}
	Draw(GetMesh());
	Play(Idle, true, 1.f);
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

void AShardboundCharacter::Animate(float DeltaTime)
{
	if (!Idle)
	{
		return;
	}
	LanceLeft -= DeltaTime;
	if (LanceLeft > 0.f)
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
	if (!IsAlive())
	{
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
	Animate(DeltaTime);
	if (StrikeIn > 0.f && (StrikeIn -= DeltaTime) <= 0.f)
	{
		Strike(GetKit().Reach, 0.5f, GetKit().Damage);
	}

	if (DodgeLeft > 0.f)
	{
		DodgeLeft -= DeltaTime;
		GetCharacterMovement()->Velocity = DodgeLeft > 0.f ? Heading * DodgeSpeed : FVector::ZeroVector;
	}
}

void AShardboundCharacter::Steer(FVector2D Direction)
{
	if (!IsAlive())
	{
		return;
	}
	const FRotator Yaw(0.f, GetControlRotation().Yaw, 0.f);
	AddMovementInput(Yaw.RotateVector(FVector(Direction.X, Direction.Y, 0.0)));
}

void AShardboundCharacter::AimAt(const FVector& Point)
{
	const FVector Way = (Point - GetActorLocation()).GetSafeNormal();
	if (!Way.IsNearlyZero())
	{
		Aim = Way;
	}
}

void AShardboundCharacter::Strike(float Range, float Arc, float Damage)
{
	for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
	{
		FVector Way = It->GetActorLocation() - GetActorLocation();
		Way.Z = 0.0;
		if (!It->IsFallen() && Way.Size() - AShardboundGuardian::BodyRadius <= Range
			&& FVector::DotProduct(Way.GetSafeNormal(), GetActorForwardVector()) >= Arc)
		{
			It->Hurt(Damage);
			// A small spark where the hit lands, until there are real effects.
			const FVector Spot = It->GetActorLocation() - Way.GetSafeNormal() * AShardboundGuardian::BodyRadius;
			DrawDebugSphere(GetWorld(), FVector(Spot.X, Spot.Y, GetActorLocation().Z), 20.f, 8, FColor::White, false, 0.15f, 0, 3.f);
		}
	}
}

void AShardboundCharacter::TakeHit(float Damage)
{
	if (!IsAlive())
	{
		return;
	}
	Health = FMath::Max(0.f, Health - Damage);
	if (!IsAlive())
	{
		DownLeft = 4.f;
		StrikeIn = 0.f;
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
	if (!IsAlive())
	{
		return;
	}
	if (Lance)
	{
		// One thrust at a time.
		if (LanceLeft <= 0.f)
		{
			Current = nullptr;
			Play(Lance, false, 1.f);
			LanceLeft = Lance->GetPlayLength();
			StrikeIn = GetKit().HitAt;
		}
		return;
	}
	// Without Mira, a line stands in for the thrust.
	DrawDebugLine(GetWorld(), GetActorLocation(), GetActorLocation() + Aim * 180.f, FColor::White, false, 0.15f, 0, 8.f);
	Strike(GetKit().Reach, 0.5f, GetKit().Damage);
}

void AShardboundCharacter::UseAbility(int32 Slot)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (!IsAlive() || Slot < 0 || Slot >= AbilityCount || Now < AbilityReadyAt[Slot])
	{
		return;
	}
	AbilityReadyAt[Slot] = Now + 1.0;

	if (Slot == 0 && HeroIndex == 1)
	{
		// Cleave: everything around him, 30 damage, every four seconds.
		AbilityReadyAt[Slot] = Now + 4.0;
		DrawDebugCircle(GetWorld(), GetActorLocation(), 220.f, 32, FColor::Orange, false, 0.25f, 0, 8.f, FVector::ForwardVector, FVector::RightVector, false);
		Strike(220.f, -1.f, 30.f);
		return;
	}
	if (Slot == 0)
	{
		// Lance: a bolt along the way she faces, 20 damage, every three seconds.
		AbilityReadyAt[Slot] = Now + 3.0;
		const FVector Tip = GetActorLocation() + GetActorForwardVector() * 900.f;
		DrawDebugLine(GetWorld(), GetActorLocation() + GetActorForwardVector() * 60.f, Tip, FColor::Cyan, false, 0.25f, 0, 10.f);
		Strike(900.f, 0.95f, 20.f);
		return;
	}

	// Stands in for the real effect: shows that the key and the aim arrive.
	static const FColor Colours[AbilityCount] = { FColor::Cyan, FColor::Green, FColor::Orange, FColor::Magenta };
	DrawDebugSphere(GetWorld(), GetActorLocation() + Aim * 400.f, 80.f, 16, Colours[Slot], false, 0.4f, 0, 3.f);
}

void AShardboundCharacter::Dodge()
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (!IsAlive() || Now < DodgeReadyAt)
	{
		return;
	}
	DodgeReadyAt = Now + DodgeCooldown;
	DodgeLeft = DodgeSeconds;

	// Dodge the way the hero is moving, or forward when standing still.
	const FVector Moving = GetCharacterMovement()->GetCurrentAcceleration().GetSafeNormal2D();
	Heading = Moving.IsNearlyZero() ? GetActorForwardVector() : Moving;
}

bool AShardboundCharacter::IsAbilityReady(int32 Slot) const
{
	return Slot >= 0 && Slot < AbilityCount && GetWorld()->GetTimeSeconds() >= AbilityReadyAt[Slot];
}

bool AShardboundCharacter::IsDodgeReady() const
{
	return GetWorld()->GetTimeSeconds() >= DodgeReadyAt;
}
