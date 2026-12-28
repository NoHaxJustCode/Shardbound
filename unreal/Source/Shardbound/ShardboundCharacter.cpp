#include "ShardboundCharacter.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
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

	const FString Home = TEXT("/Game/Shardbound/Characters/Mira/");
	USkeletalMesh* Mira = LoadObject<USkeletalMesh>(nullptr, *(Home + TEXT("SK_Mira.SK_Mira")), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Mira)
	{
		return;
	}
	auto Clip = [&Home](const TCHAR* Name)
	{
		return LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("%sAnimations/%s.%s"), *Home, Name, Name));
	};
	Idle = Clip(TEXT("A_Mira_Idle"));
	Walk = Clip(TEXT("A_Mira_Walk"));
	Run = Clip(TEXT("A_Mira_Run"));
	Lance = Clip(TEXT("A_Mira_Lance_Attack"));

	// Her pivot is between her feet, at the bottom of the capsule.
	GetMesh()->SetSkeletalMesh(Mira);
	GetMesh()->SetRelativeLocation(FVector(0.f, 0.f, -90.f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetVisibility(false);
	Nose->SetVisibility(false);

	if (UStaticMesh* Spear = LoadObject<UStaticMesh>(nullptr, *(Home + TEXT("SM_Mira_Spear.SM_Mira_Spear"))))
	{
		UStaticMeshComponent* Held = NewObject<UStaticMeshComponent>(this);
		Held->SetStaticMesh(Spear);
		Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Held->SetupAttachment(GetMesh(), TEXT("weapon_r"));
		Held->RegisterComponent();
	}
	Play(Idle, true, 1.f);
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

	// The speeds the walk and run were made for, so that her feet do not slide much.
	constexpr float WalkPace = 126.f;
	constexpr float RunPace = 406.f;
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
	Animate(DeltaTime);

	if (DodgeLeft > 0.f)
	{
		DodgeLeft -= DeltaTime;
		GetCharacterMovement()->Velocity = DodgeLeft > 0.f ? Heading * DodgeSpeed : FVector::ZeroVector;
	}
}

void AShardboundCharacter::Steer(FVector2D Direction)
{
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

void AShardboundCharacter::Attack()
{
	if (Lance)
	{
		// One thrust at a time.
		if (LanceLeft <= 0.f)
		{
			Current = nullptr;
			Play(Lance, false, 1.f);
			LanceLeft = Lance->GetPlayLength();
		}
		return;
	}
	// Without Mira, a line stands in for the thrust.
	DrawDebugLine(GetWorld(), GetActorLocation(), GetActorLocation() + Aim * 180.f, FColor::White, false, 0.15f, 0, 8.f);
}

void AShardboundCharacter::UseAbility(int32 Slot)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (Slot < 0 || Slot >= AbilityCount || Now < AbilityReadyAt[Slot])
	{
		return;
	}
	AbilityReadyAt[Slot] = Now + 1.0;

	// Stands in for the real effect: shows that the key and the aim arrive.
	static const FColor Colours[AbilityCount] = { FColor::Cyan, FColor::Green, FColor::Orange, FColor::Magenta };
	DrawDebugSphere(GetWorld(), GetActorLocation() + Aim * 400.f, 80.f, 16, Colours[Slot], false, 0.4f, 0, 3.f);
}

void AShardboundCharacter::Dodge()
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < DodgeReadyAt)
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
