#include "ShardboundGuardian.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "ShardboundCharacter.h"
#include "ShardboundEffects.h"
#include "ShardboundSound.h"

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

	Restore();
}

void AShardboundGuardian::Restore()
{
	State = EState::Waiting;
	Health = MaxHealth;
	SetActorLocationAndRotation(Home, HomeFacing);
	Figure->SetRelativeLocation(FVector(0.f, 0.f, -HalfHeight - 10.f));
	Solid->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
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

void AShardboundGuardian::Warn()
{
	// Red means danger: a rim exactly on the edge of what will be hit, and a fill that reaches it as the blow lands.
	TWeakObjectPtr<AShardboundGuardian> Self(this);
	const int32 This = ++Attack;
	const FVector Centre(Mark.X, Mark.Y, 0.0);
	AShardboundEffect::Play(GetWorld(), WindupSeconds, [Self, This, Centre](float Age, const FVector&, FSketch& Sketch)
	{
		if (!Self.IsValid() || Self->Attack != This || Self->State != EState::Windup)
		{
			return false;
		}
		const float Part = FMath::Min(1.f, Age / WindupSeconds);
		const FVector U = FVector::ForwardVector, V = FVector::RightVector;
		Sketch.Arc(Centre + FVector(0.0, 0.0, 8.0), U, V, SlamRadius - 8.f, 16.f, 0.f, 360.f, ShardboundFx::Red);
		Sketch.Arc(Centre + FVector(0.0, 0.0, 7.0), U, V, (SlamRadius - 16.f) * Part, 9.f, 0.f, 360.f, ShardboundFx::Flame);
		// Teeth round the rim, pointing in, more urgent as the time runs out.
		for (int32 I = 0; I < 16; ++I)
		{
			const float Angle = 2.f * PI * I / 16.f;
			const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0.0), Side(-Way.Y, Way.X, 0.0);
			const FVector Root = Centre + Way * (SlamRadius - 14.f) + FVector(0.0, 0.0, 8.5);
			const FVector Tip = Root - Way * (18.f + 45.f * Part);
			Sketch.Quad(Root + Side * 17.f, Tip, Tip, Root - Side * 17.f, ShardboundFx::DarkRed);
		}
		return true;
	});
	ShardboundFx::Cracks(GetWorld(), Centre, SlamRadius * 0.85f, ShardboundFx::DarkRed, WindupSeconds, 0.05f);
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
		Solid->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Figure->SetPlayRate(0.f);
		ShardboundSound::Play(this, "enemy_down");
		ShardboundSound::Play(this, "victory");
		AShardboundMusic::Duck(this);
		if (AShardboundCharacter* Victor = Hero())
		{
			Victor->Shake(12.f);
		}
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
					Mark = Target->GetActorLocation();
			FVector Way = Mark - GetActorLocation();
			Way.Z = 0.0;
			SetActorRotation(Way.Rotation());
			// The fists land two thirds of the way through the clip; time that to the end of the warning.
			Play(Slam, false, Slam ? Slam->GetPlayLength() * 2.f / 3.f / WindupSeconds : 1.f);
			Warn();
			ShardboundSound::Play(this, "circle_warning");
		}
		break;
	case EState::Windup:
		if (Timer < WindupSeconds)
		{
			break;
		}
		if (IsMarked(Target->GetActorLocation()))
		{
			Target->TakeHit(SlamDamage);
		}
		{
			const FVector Centre(Mark.X, Mark.Y, 0.0);
			ShardboundSound::Play(this, "slam");
			// Felt most where it lands, and a little from farther off.
			Target->Shake(FVector::Dist2D(Target->GetActorLocation(), Centre) < SlamRadius * 2.f ? 12.f : 5.f);
			ShardboundFx::Impact(GetWorld(), Centre + FVector(0.0, 0.0, 60.0), ShardboundFx::Flame, 130.f);
			ShardboundFx::Shockwave(GetWorld(), Centre, SlamRadius + 60.f, ShardboundFx::Flame, 0.3f);
			ShardboundFx::Debris(GetWorld(), Centre, SlamRadius, 14, ShardboundFx::Stone, ShardboundFx::DarkStone, 24.f);
			ShardboundFx::Cracks(GetWorld(), Centre, SlamRadius, ShardboundFx::DarkRed, 0.05f, 0.9f);
		}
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
