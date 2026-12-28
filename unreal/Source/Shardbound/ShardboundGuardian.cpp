#include "ShardboundGuardian.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ShardboundCharacter.h"
#include "UObject/ConstructorHelpers.h"

#define GUARDIAN_HOME TEXT("/Game/Shardbound/Characters/Guardian/")

bool AShardboundGuardian::IsAvailable()
{
	return LoadObject<USkeletalMesh>(nullptr, GUARDIAN_HOME TEXT("SK_Guardian.SK_Guardian"), nullptr, LOAD_NoWarn | LOAD_Quiet) != nullptr;
}

AShardboundGuardian::AShardboundGuardian()
{
	PrimaryActorTick.bCanEverTick = true;
	Solid = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Solid"));
	Solid->InitCapsuleSize(BodyRadius, HalfHeight);
	Solid->SetCollisionProfileName(TEXT("Pawn"));
	RootComponent = Solid;

	Figure = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Figure"));
	Figure->SetupAttachment(Solid);
	Figure->SetRelativeLocation(FVector(0.f, 0.f, -HalfHeight - 10.f));
	Figure->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	auto Make = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Made = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Made->SetupAttachment(Solid);
		Made->SetStaticMesh(Cylinder.Object);
		Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Made->SetCastShadow(false);
		// The mark stays where it was put while the guardian moves.
		Made->SetAbsolute(true, true, true);
		Made->SetVisibility(false);
		return Made;
	};
	Edge = Make(TEXT("Edge"));
	Fill = Make(TEXT("Fill"));
}

void AShardboundGuardian::BeginPlay()
{
	Super::BeginPlay();
	Home = GetActorLocation();
	HomeFacing = GetActorRotation();

	const auto Clip = [](const TCHAR* Name)
	{
		return LoadObject<UAnimSequence>(nullptr, *FString::Printf(TEXT("%sAnimations/%s.%s"), GUARDIAN_HOME, Name, Name), nullptr, LOAD_NoWarn);
	};
	Idle = Clip(TEXT("A_Guardian_Idle"));
	Walk = Clip(TEXT("A_Guardian_Walk"));
	Slam = Clip(TEXT("A_Guardian_Slam"));
	Figure->SetSkeletalMesh(LoadObject<USkeletalMesh>(nullptr, GUARDIAN_HOME TEXT("SK_Guardian.SK_Guardian")));
	if (Idle)
	{
		// The guardian was exported in metres. Its mesh keeps the factor of 100 on the root bone,
		// but the imported clips do not, so give it back while they play.
		Figure->SetRelativeScale3D(FVector(100.0));
	}

	UMaterialInterface* Plain = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	const TPair<UStaticMeshComponent*, FLinearColor> Colours[] = { { Edge, FLinearColor(0.25f, 0.02f, 0.01f) }, { Fill, FLinearColor(1.f, 0.22f, 0.02f) } };
	for (const TPair<UStaticMeshComponent*, FLinearColor>& Entry : Colours)
	{
		UMaterialInstanceDynamic* Colour = UMaterialInstanceDynamic::Create(Plain, this);
		Colour->SetVectorParameterValue(TEXT("Color"), Entry.Value);
		Entry.Key->SetMaterial(0, Colour);
	}
	Restore();
}

void AShardboundGuardian::Restore()
{
	State = EState::Waiting;
	Health = MaxHealth;
	FlashLeft = 0.f;
	SetActorLocationAndRotation(Home, HomeFacing);
	Figure->SetRelativeLocation(FVector(0.f, 0.f, -HalfHeight - 10.f));
	Solid->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Edge->SetVisibility(false);
	Fill->SetVisibility(false);
	Play(Idle, true, 1.f);
}

AShardboundCharacter* AShardboundGuardian::Hero() const
{
	return Cast<AShardboundCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
}

bool AShardboundGuardian::IsMarked(const FVector& Point) const
{
	return State == EState::Windup && FVector::Dist2D(Point, Mark) <= SlamRadius;
}

void AShardboundGuardian::Show(UStaticMeshComponent* Shown, float Radius, float Height)
{
	// The engine's cylinder is 100 across.
	Shown->SetWorldLocation(FVector(Mark.X, Mark.Y, Height));
	Shown->SetWorldScale3D(FVector(Radius / 50.f, Radius / 50.f, 0.02f));
	Shown->SetVisibility(true);
}

void AShardboundGuardian::Play(UAnimSequence* Animation, bool bLoop, float Rate)
{
	if (!Animation)
	{
		return;
	}
	if (Current != Animation || !bLoop)
	{
		Current = Animation;
		Figure->PlayAnimation(Animation, bLoop);
	}
	Figure->SetPlayRate(Rate);
}

void AShardboundGuardian::Head(const FVector& Target, float DeltaTime)
{
	FVector Way = Target - GetActorLocation();
	Way.Z = 0.0;
	SetActorRotation(Way.Rotation());
	// No path finding: it walks straight and stops at walls.
	AddActorWorldOffset(Way.GetSafeNormal() * FMath::Min(Way.Size(), Pace * DeltaTime), true);
	Play(Walk, true, 1.f);
}

void AShardboundGuardian::Hurt(float Damage)
{
	if (State == EState::Fallen)
	{
		return;
	}
	Health = FMath::Max(0.f, Health - Damage);
	if (State == EState::Waiting || State == EState::Returning)
	{
		State = EState::Chasing;
	}
	if (Health <= 0.f)
	{
		State = EState::Fallen;
		Timer = 0.f;
		Edge->SetVisibility(false);
		Fill->SetVisibility(false);
		Solid->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Figure->SetPlayRate(0.f);
	}
}

void AShardboundGuardian::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	AShardboundCharacter* Target = Hero();
	if (!Target)
	{
		return;
	}
	Timer += DeltaTime;

	// The burst stays lit for a moment after it lands.
	if (FlashLeft > 0.f && (FlashLeft -= DeltaTime) <= 0.f)
	{
		Fill->SetVisibility(false);
		Edge->SetVisibility(false);
	}

	const float Distance = FVector::Dist2D(Target->GetActorLocation(), GetActorLocation());
	if (State == EState::Fallen)
	{
		// It crumbles into the ground, and later stands up again.
		Figure->SetRelativeLocation(FVector(0.f, 0.f, -HalfHeight - 10.f - FMath::Min(Timer * 120.f, 240.f)));
		if (Timer >= RiseSeconds)
		{
			Restore();
		}
		return;
	}
	const bool bLost = !Target->IsAlive() || FVector::Dist2D(Target->GetActorLocation(), Home) > Leash;
	if (State != EState::Waiting && State != EState::Returning && bLost)
	{
		State = EState::Returning;
		Edge->SetVisibility(false);
		Fill->SetVisibility(false);
	}

	switch (State)
	{
	case EState::Waiting:
		if (Target->IsAlive() && Distance <= Sight)
		{
			State = EState::Chasing;
		}
		break;
	case EState::Returning:
		if (FVector::Dist2D(GetActorLocation(), Home) < 20.f)
		{
			Restore();
		}
		else
		{
			Head(Home, DeltaTime);
		}
		break;
	case EState::Chasing:
		if (Distance > Reach)
		{
			Head(Target->GetActorLocation(), DeltaTime);
		}
		else
		{
			State = EState::Windup;
			Timer = 0.f;
			FlashLeft = 0.f;
			Mark = Target->GetActorLocation();
			FVector Way = Mark - GetActorLocation();
			Way.Z = 0.0;
			SetActorRotation(Way.Rotation());
			// The fists land two thirds of the way through the clip; time that to the end of the warning.
			Play(Slam, false, Slam ? Slam->GetPlayLength() * 2.f / 3.f / WindupSeconds : 1.f);
			Show(Edge, SlamRadius, 8.f);
			Show(Fill, 1.f, 10.f);
		}
		break;
	case EState::Windup:
		if (Timer < WindupSeconds)
		{
			Show(Fill, SlamRadius * Timer / WindupSeconds, 10.f);
			break;
		}
		if (IsMarked(Target->GetActorLocation()))
		{
			Target->TakeHit(SlamDamage);
		}
		Show(Fill, SlamRadius, 12.f);
		FlashLeft = 0.15f;
		State = EState::Recovering;
		Timer = 0.f;
		Figure->SetPlayRate(1.f);
		break;
	case EState::Recovering:
		if (Timer >= RecoverSeconds)
		{
			State = EState::Chasing;
			Play(Idle, true, 1.f);
		}
		break;
	default:
		break;
	}
}
