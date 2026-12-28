#include "ShardboundCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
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
	Movement->MaxWalkSpeed = 550.f;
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

void AShardboundCharacter::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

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
	// Stands in for the sword swing until the combat rules are ported.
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
