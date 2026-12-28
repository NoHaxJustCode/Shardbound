#include "ShardboundCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "ShardboundTown.h"
#include "UObject/ConstructorHelpers.h"

AShardboundCharacter::AShardboundCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(40.f, 90.f);

	// The mouse decides where the hero faces, not the controller or the direction of travel.
	bUseControllerRotationYaw = false;
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bOrientRotationToMovement = false;
	Movement->MaxWalkSpeed = 550.f;
	Movement->MaxAcceleration = 4000.f;
	Movement->BrakingDecelerationWalking = 4000.f;

	CameraArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraArm"));
	CameraArm->SetupAttachment(RootComponent);
	CameraArm->SetUsingAbsoluteRotation(true);
	CameraArm->SetRelativeRotation(FRotator(-55.f, 0.f, 0.f));
	CameraArm->TargetArmLength = 1500.f;
	CameraArm->bDoCollisionTest = false;
	CameraArm->bEnableCameraLag = true;
	CameraArm->CameraLagSpeed = 10.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(CameraArm);
	Camera->FieldOfView = 55.f;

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

	// Indoors the camera comes down under the ceiling and stops at the walls.
	const bool bIndoors = AShardboundTown::IsIndoors(GetActorLocation());
	CameraArm->TargetArmLength = FMath::FInterpTo(CameraArm->TargetArmLength, bIndoors ? 350.f : 1500.f, DeltaTime, 6.f);
	CameraArm->SetRelativeRotation(FMath::RInterpTo(CameraArm->GetRelativeRotation(), FRotator(bIndoors ? -30.f : -55.f, 0.f, 0.f), DeltaTime, 6.f));
	CameraArm->bDoCollisionTest = bIndoors;

	if (DodgeLeft > 0.f)
	{
		DodgeLeft -= DeltaTime;
		GetCharacterMovement()->Velocity = DodgeLeft > 0.f ? Heading * DodgeSpeed : FVector::ZeroVector;
	}
}

void AShardboundCharacter::Steer(FVector2D Direction)
{
	AddMovementInput(FVector(Direction.X, Direction.Y, 0.0));
}

void AShardboundCharacter::AimAt(const FVector& Point)
{
	const FVector Flat = (Point - GetActorLocation()).GetSafeNormal2D();
	if (!Flat.IsNearlyZero())
	{
		Aim = Flat;
		SetActorRotation(Aim.Rotation());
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

	// Dodge the way the hero is moving, or toward the cursor when standing still.
	const FVector Moving = GetCharacterMovement()->GetCurrentAcceleration().GetSafeNormal2D();
	Heading = Moving.IsNearlyZero() ? Aim : Moving;
}

bool AShardboundCharacter::IsAbilityReady(int32 Slot) const
{
	return Slot >= 0 && Slot < AbilityCount && GetWorld()->GetTimeSeconds() >= AbilityReadyAt[Slot];
}

bool AShardboundCharacter::IsDodgeReady() const
{
	return GetWorld()->GetTimeSeconds() >= DodgeReadyAt;
}
