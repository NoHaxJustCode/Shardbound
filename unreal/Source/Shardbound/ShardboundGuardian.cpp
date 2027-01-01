#include "ShardboundGuardian.h"

#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "ShardboundPlayerController.h"
#include "ShardboundOpeningFlow.h"
#include "ShardboundOpeningTraining.h"
#include "ShardboundOpeningArrival.h"
#include "Engine/SkeletalMesh.h"
#include "Kismet/GameplayStatics.h"
#include "ShardboundCharacter.h"
#include "ShardboundEffects.h"
#include "ShardboundGear.h"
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
	Health = GetMaxHealth();
	SlowLeft = 0.f;
	SetActorLocationAndRotation(Home, HomeFacing);
	Figure->SetRelativeLocation(FVector(0.f, 0.f, -HalfHeight - 10.f));
	Solid->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Play(Idle, true, 1.f);
}

int32 AShardboundGuardian::GetTier() const
{
	const AShardboundCharacter* Target = Hero();
	return Target ? Target->GetGear()->Tier() : 0;
}

float AShardboundGuardian::GetMaxHealth() const
{
	return MaxHealth * ShardboundLoot::TierHealth(GetTier());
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
	AddActorWorldOffset(Way.GetSafeNormal() * FMath::Min(Way.Size(), Pace * (SlowLeft > 0.f ? 0.6f : 1.f) * DeltaTime), true);
	Play(Walk, true, 1.f);
}

bool AShardboundGuardian::CanReceiveHit() const
{
	if (State == EState::Fallen)
	{
		return false;
	}
	if (const AShardboundPlayerController* Player = Cast<AShardboundPlayerController>(GetWorld()->GetFirstPlayerController()); Player && Player->IsOpeningPreview())
	{
		using namespace ShardboundOpening;
		const FFlow& Flow = Player->GetOpeningFlow();
		return Flow.GetBeat() == EBeat::Attack || Flow.GetBeat() == EBeat::Ability ||
			(Flow.GetBeat() == EBeat::Trial && Flow.IsTrialActive());
	}
	return true;
}

void AShardboundGuardian::Hurt(float Damage, bool bBasic)
{
	if (AShardboundPlayerController* Player = Cast<AShardboundPlayerController>(GetWorld()->GetFirstPlayerController()); Player && Player->IsOpeningPreview())
	{
		using namespace ShardboundOpening;
		const EBeat Beat = Player->GetOpeningFlow().GetBeat();
		if (!FMath::IsFinite(Damage) || Damage <= 0.f || !CanReceiveHit())
		{
			return;
		}
		// The inert target is not killed. This is reached only from validated gameplay damage paths.
		if (Beat == EBeat::Attack || Beat == EBeat::Ability)
		{
			if (Beat == EBeat::Attack && bBasic)
			{
				Player->SubmitOpeningEvent(EEvent::TrainingHit, TEXT("dummy"));
			}
			else if (Beat == EBeat::Ability && !bBasic)
			{
				Player->SubmitOpeningEvent(EEvent::AbilityResolved, TEXT("dummy"));
			}
			return;
		}
	}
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
			Victor->GetGear()->OnGuardianFallen(GetActorLocation());
		}
	}
}

void AShardboundGuardian::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (const AShardboundPlayerController* Player = Cast<AShardboundPlayerController>(GetWorld()->GetFirstPlayerController()); Player && Player->IsOpeningPreview())
	{
		if (Player->GetOpeningFlow().GetBeat() != ShardboundOpening::EBeat::Trial
			|| !Player->GetOpeningFlow().IsTrialActive() || State == EState::Fallen)
		{
			return; // no autonomous aggro or later respawn in the opening
		}
	}
	AShardboundCharacter* Target = Hero();
	if (!Target)
	{
		return;
	}
	Timer += DeltaTime;
	SlowLeft = FMath::Max(0.f, SlowLeft - DeltaTime);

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
			// The hero and their gear may not have existed when it first stood up.
			if (Health >= MaxHealth)
			{
				Health = GetMaxHealth();
			}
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
			Target->TakeHit(SlamDamage * ShardboundLoot::TierDamage(GetTier()));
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

void AShardboundGuardian::EnsureOpeningStandIn()
{
	if (bOpeningStandIn || Figure->GetSkeletalMeshAsset())
	{
		return;
	}
	if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		UStaticMeshComponent* StandIn = NewObject<UStaticMeshComponent>(this, TEXT("OpeningStandIn"));
		StandIn->SetupAttachment(Solid);
		StandIn->SetStaticMesh(Mesh);
		StandIn->SetRelativeScale3D(FVector(2.0, 2.0, 3.4));
		StandIn->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		AddInstanceComponent(StandIn);
		StandIn->RegisterComponent();
		bOpeningStandIn = true;
	}
}

void AShardboundGuardian::UpdateOpening(AShardboundPlayerController& Player)
{
	using namespace ShardboundOpening;
	using namespace ShardboundOpeningTraining;
	AShardboundCharacter* Target = Player.GetPawn<AShardboundCharacter>();
	if (!Target)
	{
		return;
	}
	const EBeat Beat = Player.GetOpeningFlow().GetBeat();
	const int32 Stage = static_cast<int32>(Beat);
	if (OpeningStage != Stage)
	{
		OpeningStage = Stage;
		bVillageCrossed = false;
		PracticeStarted = -1.0;
		bPracticeEvaded = false;
		const bool bShow = Beat == EBeat::Attack || Beat == EBeat::Ability || Beat == EBeat::Trial;
		if (bShow)
		{
			EnsureOpeningStandIn();
			Restore();
		}
		SetActorHiddenInGame(!bShow);
		SetActorEnableCollision(bShow);

		FVector Objective;
		if (GetObjectiveLocation(Player, Objective))
		{
			Objective.Z = 8.f;
			const TWeakObjectPtr<AShardboundGuardian> Self(this);
			const TWeakObjectPtr<AShardboundPlayerController> OpeningPlayer(&Player);
			const bool bTargetMarker = Beat == EBeat::Attack || Beat == EBeat::Ability;
			// A non-colliding ring and short beacon; one effect per beat, discarded on transition.
			AShardboundEffect::Play(GetWorld(), 86400.f, [Self, OpeningPlayer, Beat, Objective, bTargetMarker](float Age, const FVector&, FSketch& Sketch)
			{
				if (!Self.IsValid() || !OpeningPlayer.IsValid() || !OpeningPlayer->IsOpeningPreview() || OpeningPlayer->GetOpeningFlow().GetBeat() != Beat
					|| (Beat == EBeat::Trial && OpeningPlayer->GetOpeningFlow().IsTrialActive()))
				{
					return false;
				}
				const float Radius = bTargetMarker ? 130.f : 105.f;
				Sketch.Arc(Objective, FVector::ForwardVector, FVector::RightVector, Radius, 12.f, 0.f, 360.f, ShardboundFx::Gold);
				if (!bTargetMarker)
				{
					const FVector Base = Objective + FVector(0., 0., 120. + 12. * FMath::Sin(Age * 2.f));
					Sketch.Gem(Base, Base + FVector(0., 0., 80.), 25.f, ShardboundFx::Gold, ShardboundFx::DeepAmber);
				}
				return true;
			});
		}
	}
	if (Beat == EBeat::Village && !bVillageCrossed && FVector::Dist2D(Target->GetActorLocation(), VillageMarker) <= CrossingDistance)
	{
		bVillageCrossed |= Player.SubmitOpeningEvent(EEvent::MarkerReached, TEXT("village_marker"));
	}
	else if (Beat == EBeat::Dodge && PracticeStarted >= 0.0)
	{
		const double Now = GetWorld()->GetTimeSeconds();
		const double DodgedAt = Target->GetLastDodgeTime();
		const bool bOutside = FVector::Dist2D(Target->GetActorLocation(), PracticeMark) > PracticeRadius;
		if (DodgedAt >= PracticeStarted && DodgedAt <= PracticeStarted + PracticeWindup
			&& Now - DodgedAt <= DodgeExitWindow
			&& FVector::Dist2D(Target->GetLastDodgeStart(), PracticeMark) <= PracticeRadius
			&& bOutside)
		{
			bPracticeEvaded = true;
		}
		if (Now >= PracticeStarted + PracticeWindup)
		{
			const bool bSuccess = bPracticeEvaded && bOutside;
			PracticeStarted = -1.0;
			bPracticeEvaded = false;
			ShardboundFx::Shockwave(GetWorld(), PracticeMark, PracticeRadius, bSuccess ? ShardboundFx::Teal : ShardboundFx::Gold, 0.3f);
			if (bSuccess)
			{
				Player.SubmitOpeningEvent(EEvent::DodgeResolved, TEXT("practice_hazard"));
			}
		}
	}
	else if (Beat == EBeat::Trial && Player.GetOpeningFlow().IsTrialActive())
	{
		if (!Target->IsAlive())
		{
			Player.SubmitOpeningEvent(EEvent::TrialFailed, TEXT("training_opponent"));
		}
		else if (IsFallen())
		{
			Player.SubmitOpeningEvent(EEvent::TrialDefeated, TEXT("training_opponent"));
		}
	}
}

bool AShardboundGuardian::InteractOpening(AShardboundPlayerController& Player)
{
	using namespace ShardboundOpening;
	using namespace ShardboundOpeningTraining;
	AShardboundCharacter* Target = Player.GetPawn<AShardboundCharacter>();
	if (!Target || !Player.IsOpeningPreview())
	{
		return false;
	}
	const FFlow& Flow = Player.GetOpeningFlow();
	const EBeat Beat = Flow.GetBeat();
	const FVector At = Target->GetActorLocation();
	const auto Near = [&At](const FVector& Location, float Distance) { return FVector::Dist2D(At, Location) <= Distance; };
	if (Beat == EBeat::Village && Near(VillageMarker, InteractionDistance))
	{
		if (!bVillageCrossed && Near(VillageMarker, CrossingDistance))
		{
			bVillageCrossed |= Player.SubmitOpeningEvent(EEvent::MarkerReached, TEXT("village_marker"));
		}
		Player.SubmitOpeningEvent(EEvent::InteractionCompleted, TEXT("village_interaction"));
		return true;
	}
	if (Beat == EBeat::Dodge && Near(VillageMarker, InteractionDistance))
	{
		if (PracticeStarted < 0.0 && Target->IsDodgeReady())
		{
			PracticeMark = FVector(At.X, At.Y, 8.0);
			PracticeStarted = GetWorld()->GetTimeSeconds();
			bPracticeEvaded = false;
			ShardboundSound::Play(this, "circle_warning");
			const TWeakObjectPtr<AShardboundGuardian> Self(this);
			const double Started = PracticeStarted;
			const FVector Centre = PracticeMark;
			AShardboundEffect::Play(GetWorld(), PracticeWindup, [Self, Started, Centre](float Age, const FVector&, FSketch& Sketch)
			{
				if (!Self.IsValid() || Self->PracticeStarted != Started)
				{
					return false;
				}
				const float Part = FMath::Clamp(Age / PracticeWindup, 0.f, 1.f);
				Sketch.Arc(Centre, FVector::ForwardVector, FVector::RightVector, PracticeRadius, 14.f, 0.f, 360.f, ShardboundFx::Red);
				Sketch.Arc(Centre, FVector::ForwardVector, FVector::RightVector, FMath::Max(8.f, PracticeRadius * Part), 10.f, 0.f, 360.f, ShardboundFx::Flame);
				return true;
			});
		}
		return true;
	}
	if (Beat == EBeat::Trial && Flow.NeedsRetry())
	{
		if (Player.SubmitOpeningEvent(EEvent::Retry, TEXT("training_opponent")))
		{
			Target->ResetOpeningCheckpoint(TrialMarker + FVector(0., 0., 120.));
			Restore();
			// Recreate the start marker after retry even though the beat remains Trial.
			OpeningStage = INDEX_NONE;
		}
		return true;
	}
	if (Beat == EBeat::Trial && !Flow.IsTrialActive() && Near(TrialMarker, TrialInteractionDistance))
	{
		// Clear practice strikes, projectiles, delayed abilities and cooldowns. The already chosen
		// hero starts at the same safe checkpoint on every explicit attempt.
		Target->ResetOpeningCheckpoint(TrialMarker + FVector(0., 0., 120.));
		Restore();
		Player.SubmitOpeningEvent(EEvent::TrialStarted, TEXT("training_opponent"));
		return true;
	}
	if (Beat == EBeat::Depart && Near(DepartureMarker, InteractionDistance))
	{
		if (ShardboundOpeningArrival::Enter(Player))
		{
			Player.SubmitOpeningEvent(EEvent::DestinationEntered, TEXT("destination"));
		}
		return true; // Stay at Depart if scene creation/teleport failed.
	}
	return false;
}
