#include "ShardboundOpeningPresentation.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Animation/SkeletalMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInterface.h"
#include "ShardboundCharacter.h"
#include "ShardboundHUD.h"
#include "ShardboundHudScale.h"
#include "ShardboundKeyBindings.h"
#include "ShardboundOpeningFlow.h"
#include "ShardboundOpeningArrival.h"
#include "ShardboundPlayerController.h"

namespace ShardboundOpeningPresentation
{
	namespace
	{
		using ShardboundOpening::EBeat;
		using ShardboundOpening::EEvent;

		const FLinearColor Ink(0.025f, 0.04f, 0.06f, 0.94f);
		const FLinearColor Pearl(0.96f, 0.97f, 1.f);
		const FLinearColor Mist(0.77f, 0.84f, 0.9f);
		const FLinearColor Gold(1.f, 0.84f, 0.48f);
		const FLinearColor Teal(0.35f, 0.9f, 0.86f);
		const FLinearColor Amber(1.f, 0.75f, 0.32f);

		// DRAFT caption timing and non-spoiler text; no VO, new lore, or recording is implied.
		constexpr float CardSeconds = 8.f;
		struct FShot
		{
			FVector Camera;
			FVector Focus;
			const TCHAR* Heading;
			const TCHAR* LineOne;
			const TCHAR* LineTwo;
		};
		const FShot Prologue[] = {
			{ FVector(-1200, -1250, 850), FVector(650, 100, 180), TEXT("The Sundering"),
				TEXT("Centuries ago, a catastrophe divided the world."),
				TEXT("What came before is remembered in very different ways.") },
			{ FVector(-650, 1200, 650), FVector(1100, 100, 180), TEXT("Five factions"),
				TEXT("Five factions carry five accounts of that day."),
				TEXT("Each has its own story of what was lost.") },
			{ FVector(500, -50, 500), FVector(1850, 500, 180), TEXT("The gateways"),
				TEXT("Now, gateways that once lay silent are stirring."),
				TEXT("Questions follow every new opening.") },
			{ FVector(-400, -850, 360), FVector(1100, 100, 150), TEXT("Your journey"),
				TEXT("You inherit one account of the past."),
				TEXT("What you make of it is your story to discover.") },
		};

		int32 ActiveShot(float Seconds)
		{
			return FMath::Clamp(FMath::FloorToInt(Seconds / CardSeconds), 0, UE_ARRAY_COUNT(Prologue) - 1);
		}

		FString Key(FName Action)
		{
			const FKey Bound = GetDefault<UShardboundKeyBindings>()->KeyFor(Action);
			return Bound.IsValid() ? Bound.GetDisplayName(false).ToString() : FString(TEXT("Unbound"));
		}

		void Centre(AShardboundHUD& HUD, const FString& Words, float X, float Y, float MaxWidth,
			UFont* Font, float Scale, const FLinearColor& Colour)
		{
			if (!Font || MaxWidth <= 0.f)
			{
				return;
			}
			float Width = 0.f, Height = 0.f;
			HUD.GetTextSize(Words, Width, Height, Font, Scale);
			if (Width > MaxWidth)
			{
				Scale *= MaxWidth / Width;
				Width = MaxWidth;
			}
			HUD.DrawText(Words, Colour, X - Width * 0.5f, Y, Font, Scale);
		}

		void Left(AShardboundHUD& HUD, const FString& Words, float X, float Y, float MaxWidth,
			UFont* Font, float Scale, const FLinearColor& Colour)
		{
			if (!Font || MaxWidth <= 0.f)
			{
				return;
			}
			float Width = 0.f, Height = 0.f;
			HUD.GetTextSize(Words, Width, Height, Font, Scale);
			if (Width > MaxWidth)
			{
				Scale *= MaxWidth / Width;
			}
			HUD.DrawText(Words, Colour, X, Y, Font, Scale);
		}

		void Panel(AShardboundHUD& HUD, float X, float Y, float Width, float Height, float Scale, const FLinearColor& Accent)
		{
			HUD.DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.4f), X + 3.f * Scale, Y + 4.f * Scale, Width, Height);
			HUD.DrawRect(Ink, X, Y, Width, Height);
			HUD.DrawRect(FLinearColor(0.22f, 0.3f, 0.39f, 0.30f), X, Y, Width, 30.f * Scale);
			HUD.DrawRect(Accent, X, Y, Width, 2.f * Scale);
		}

		void SpawnPreview(AShardboundPlayerController& Player, FState& State, int32 HeroIndex)
		{
			const FHeroKit& Kit = AShardboundCharacter::Kit(HeroIndex);
			const FString Home = FString::Printf(TEXT("/Game/Shardbound/Characters/%s/"), Kit.Name);
			const FString MeshName = FString::Printf(TEXT("SK_%s"), Kit.Name);
			USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr,
				*FString::Printf(TEXT("%s%s.%s"), *Home, *MeshName, *MeshName), nullptr, LOAD_NoWarn | LOAD_Quiet);
			if (!Mesh)
			{
				return; // Choice UI is always available even before imported assets.
			}

			FActorSpawnParameters Params;
			Params.Owner = &Player;
			Params.ObjectFlags |= RF_Transient;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			// Neutral temporary showcase: no gameplay characters, collision, identity, or party state.
			ASkeletalMeshActor* Preview = Player.GetWorld()->SpawnActor<ASkeletalMeshActor>(
				FVector(260.0, HeroIndex == 0 ? -145.0 : 145.0, 0.0), FRotator(0.f, 180.f, 0.f), Params);
			if (!Preview)
			{
				return;
			}
			State.Previews.Add(Preview);
			Preview->SetActorEnableCollision(false);
			USkeletalMeshComponent* Figure = Preview->GetSkeletalMeshComponent();
			Figure->SetSkeletalMesh(Mesh);
			Figure->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			UMaterialInterface* Outline = LoadObject<UMaterialInterface>(nullptr,
				TEXT("/Game/Shardbound/Characters/Mira/Materials/M_Mira_Line.M_Mira_Line"), nullptr, LOAD_NoWarn | LOAD_Quiet);
			Figure->SetOverlayMaterial(Outline);
			Figure->SetRenderCustomDepth(true);
			Figure->SetCustomDepthStencilValue(1);
			const FString Idle = FString::Printf(TEXT("A_%s_Idle"), Kit.Name);
			if (UAnimSequence* Animation = LoadObject<UAnimSequence>(nullptr,
				*FString::Printf(TEXT("%sAnimations/%s.%s"), *Home, *Idle, *Idle), nullptr, LOAD_NoWarn | LOAD_Quiet))
			{
				Figure->PlayAnimation(Animation, true);
			}

			const FString WeaponName = FString::Printf(TEXT("SM_%s_%s"), Kit.Name, Kit.Weapon);
			if (UStaticMesh* Weapon = LoadObject<UStaticMesh>(nullptr,
				*FString::Printf(TEXT("%s%s.%s"), *Home, *WeaponName, *WeaponName), nullptr, LOAD_NoWarn | LOAD_Quiet))
			{
				UStaticMeshComponent* Held = NewObject<UStaticMeshComponent>(Preview);
				Held->SetStaticMesh(Weapon);
				Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Held->SetupAttachment(Figure, TEXT("weapon_r"));
				Held->SetOverlayMaterial(Outline);
				Held->SetRenderCustomDepth(true);
				Held->SetCustomDepthStencilValue(1);
				Held->RegisterComponent();
			}
		}

		void BeginCamera(AShardboundPlayerController& Player, FState& State, EBeat Beat)
		{
			if (State.bCameraAttempted || !Player.GetWorld())
			{
				return;
			}
			State.bCameraAttempted = true;
			FActorSpawnParameters Params;
			Params.Owner = &Player;
			Params.ObjectFlags |= RF_Transient;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			const FVector Position = Beat == EBeat::Prologue ? Prologue[0].Camera : FVector(-420, 0, 125);
			const FVector Focus = Beat == EBeat::Prologue ? Prologue[0].Focus : FVector(260, 0, 115);
			ACameraActor* Camera = Player.GetWorld()->SpawnActor<ACameraActor>(Position, (Focus - Position).Rotation(), Params);
			if (!Camera)
			{
				return; // Still show readable captions and explicit choices on the existing pawn view.
			}
			// Fill the window like the gameplay camera. A camera actor keeps 16:9 by default, and the
			// bars that adds at other shapes push the ink outline pass out of line with the picture.
			Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
			Camera->GetCameraComponent()->SetFieldOfView(Beat == EBeat::Prologue ? 68.f : 48.f);
			State.Camera = Camera;
			State.PreviousView = Player.GetViewTarget();
			if (APawn* Pawn = Player.GetPawn())
			{
				State.HiddenPawn = Pawn;
				State.bPawnWasHidden = Pawn->IsHidden();
				Pawn->SetActorHiddenInGame(true);
			}
			if (Beat == EBeat::Select)
			{
				SpawnPreview(Player, State, 0);
				SpawnPreview(Player, State, 1);
			}
			Player.SetViewTarget(Camera);
		}

		void Objective(AShardboundHUD& HUD, UCanvas& Canvas, const AShardboundPlayerController& Player)
		{
			const ShardboundOpening::FFlow& Flow = Player.GetOpeningFlow();
			FString Heading;
			FString First;
			FString Second;
			FString Third;
			const FString Interact = Key(TEXT("Attack"));
			switch (Flow.GetBeat())
			{
			case EBeat::Village:
				Heading = TEXT("Explore the tutorial village");
				First = FString::Printf(TEXT("Move: %s / %s / %s / %s"),
					*Key(TEXT("MoveForward")), *Key(TEXT("MoveLeft")), *Key(TEXT("MoveBack")), *Key(TEXT("MoveRight")));
				Second = TEXT("Look with the mouse. Reach the training marker.");
				Third = FString::Printf(TEXT("%s near the marker: interact"), *Interact);
				break;
			case EBeat::Attack:
				Heading = TEXT("Practice your weapon");
				First = FString::Printf(TEXT("%s: land an attack on the training dummy"), *Interact);
				Second = TEXT("Aim at it and move into weapon range.");
				break;
			case EBeat::Ability:
				Heading = TEXT("Practice an ability");
				First = FString::Printf(TEXT("Try ability %s / %s / %s / %s"),
					*Key(TEXT("Ability1")), *Key(TEXT("Ability2")), *Key(TEXT("Ability3")), *Key(TEXT("Ability4")));
				Second = TEXT("Land a damaging ability on the dummy.");
				Third = TEXT("Watch your cooldowns before trying again.");
				break;
			case EBeat::Dodge:
				Heading = TEXT("Practice dodging");
				First = FString::Printf(TEXT("%s near the marker: start the warning"), *Interact);
				Second = FString::Printf(TEXT("%s: dodge out of the marked area"), *Key(TEXT("Dodge")));
				Third = TEXT("Use the dodge when the harmless warning appears.");
				break;
			case EBeat::Trial:
				if (Flow.NeedsRetry())
				{
					Heading = TEXT("Try the training fight again");
					First = FString::Printf(TEXT("%s: retry from the safe marker"), *Interact);
					Second = TEXT("Your tutorial progress is kept.");
				}
				else if (!Flow.IsTrialActive())
				{
					Heading = TEXT("Start the training trial");
					First = FString::Printf(TEXT("%s near the trial marker: begin"), *Interact);
					Second = TEXT("Combine weapon attacks, abilities and dodges.");
				}
				else
				{
					Heading = TEXT("Defeat the training guardian");
					First = TEXT("Watch the warning, dodge, then counterattack.");
					Second = TEXT("Use your abilities when they are ready.");
				}
				break;
			case EBeat::Complete:
				Heading = TEXT("First story area");
				First = TEXT("Explore the arrival street and plaza.");
				Second = TEXT("Tutorial complete. Story content is still in development.");
				break;
			case EBeat::Depart:
				Heading = TEXT("Leave the training village");
				First = TEXT("Follow the exit marker.");
				Second = FString::Printf(TEXT("%s near the exit: continue"), *Interact);
				Third = TEXT("Your chosen hero continues the journey.");
				break;
			default:
				return;
			}
			const float Scale = ShardboundHudScale::Viewport(Canvas.ClipX, Canvas.ClipY);
			const float Width = FMath::Min(465.f * Scale, Canvas.ClipX * 0.48f);
			const float Height = (Third.IsEmpty() ? 86.f : 110.f) * Scale;
			const float X = 22.f * Scale;
			// Clear the existing guardian bar and keep the crosshair/cooldown strip unobstructed.
			const float Y = 108.f * Scale;
			Panel(HUD, X, Y, Width, Height, Scale, Teal);
			const float LabelX = X + 12.f * Scale, Available = Width - 24.f * Scale;
			Left(HUD, Heading, LabelX, Y + 6.f * Scale, Available, GEngine->GetMediumFont(), Scale, Pearl);
			Left(HUD, First, LabelX, Y + 33.f * Scale, Available, GEngine->GetMediumFont(), 0.88f * Scale, Mist);
			Left(HUD, Second, LabelX, Y + 55.f * Scale, Available, GEngine->GetMediumFont(), 0.88f * Scale, Mist);
			if (!Third.IsEmpty())
			{
				Left(HUD, Third, LabelX, Y + 77.f * Scale, Available, GEngine->GetMediumFont(), 0.88f * Scale, Mist);
			}
		}
	}

	void Reset(AShardboundPlayerController& Player)
	{
		FState& State = Player.GetOpeningPresentation();
		if (AActor* Pawn = State.HiddenPawn.Get())
		{
			Pawn->SetActorHiddenInGame(State.bPawnWasHidden);
		}
		if (State.Camera.IsValid())
		{
			if (AActor* Previous = State.PreviousView.Get())
			{
				Player.SetViewTarget(Previous);
			}
			else if (Player.GetPawn())
			{
				Player.SetViewTarget(Player.GetPawn());
			}
			State.Camera->Destroy();
		}
		for (const TWeakObjectPtr<AActor>& Preview : State.Previews)
		{
			if (Preview.IsValid())
			{
				Preview->Destroy();
			}
		}
		ShardboundOpeningMedia::Stop(State.Media);
		State = FState{};
	}

	void StartReveal(AShardboundPlayerController& Player, int32 HeroIndex)
    {
        FState& State = Player.GetOpeningPresentation();
        State.Stage = static_cast<int32>(EBeat::Village);
        State.bRevealActive = ShardboundOpeningMedia::Start(State.Media, Player,
            HeroIndex == 0 ? ShardboundOpeningMedia::EClip::Mira : ShardboundOpeningMedia::EClip::Cael);
    }

    void Pause(AShardboundPlayerController& Player)
    {
        ShardboundOpeningMedia::Tick(Player.GetOpeningPresentation().Media, 0.f, true);
    }

    void Tick(AShardboundPlayerController& Player, float DeltaTime)
	{
		if (!Player.IsOpeningPreview())
		{
			return;
		}
		const EBeat Beat = Player.GetOpeningFlow().GetBeat();
		FState& State = Player.GetOpeningPresentation();
		if (State.Stage != static_cast<int32>(Beat))
		{
			Reset(Player);
			State.Stage = static_cast<int32>(Beat);
		}
        using ShardboundOpeningMedia::EStatus;
        if (State.bRevealActive)
        {
            State.MediaSeconds += FMath::Max(0.f, DeltaTime);
            const EStatus Status = ShardboundOpeningMedia::Tick(State.Media, DeltaTime, false);
            if (Status == EStatus::Finished || Status == EStatus::Fallback || State.MediaSeconds >= 20.f ||
                Player.WasInputKeyJustPressed(EKeys::Enter))
            {
                ShardboundOpeningMedia::Stop(State.Media);
                State.bRevealActive = false;
            }
            return;
        }
        if (Beat != EBeat::Prologue && Beat != EBeat::Select)
		{
			return;
		}
		BeginCamera(Player, State, Beat);
        if (Beat == EBeat::Prologue)
        {
            if (!State.bMediaAttempted)
            {
                State.bMediaAttempted = true;
                ShardboundOpeningMedia::Start(State.Media, Player, ShardboundOpeningMedia::EClip::Prologue);
            }
            State.MediaSeconds += FMath::Max(0.f, DeltaTime);
            const EStatus Status = ShardboundOpeningMedia::Tick(State.Media, DeltaTime, false);
            if (Status == EStatus::Finished)
            {
                Player.SubmitOpeningEvent(EEvent::PrologueFinished, ShardboundOpening::Id::Prologue());
                Reset(Player);
                return;
            }
            if (Status != EStatus::Fallback && State.MediaSeconds < 90.f) { return; }
            ShardboundOpeningMedia::Stop(State.Media);
        }
        State.Seconds += FMath::Max(0.f, DeltaTime);
		if (ACameraActor* Camera = State.Camera.Get())
		{
			if (Beat == EBeat::Prologue)
			{
				const FShot& Shot = Prologue[ActiveShot(State.Seconds)];
				const FVector Position = FMath::VInterpTo(Camera->GetActorLocation(), Shot.Camera, DeltaTime, 0.85f);
				const FRotator Look = (Shot.Focus - Position).Rotation();
				const FRotator Rotation = FMath::RInterpTo(Camera->GetActorRotation(), Look, DeltaTime, 1.f);
				Camera->SetActorLocationAndRotation(Position, Rotation);
			}
			else
			{
				// Slow, small movement in the neutral selection tableau; no forced choice or countdown.
				const FVector Position(-420.0, FMath::Sin(State.Seconds * 0.23f) * 35.0, 125.0);
				Camera->SetActorLocationAndRotation(Position, (FVector(260, 0, 115) - Position).Rotation());
			}
		}
		if (Beat == EBeat::Prologue && State.Seconds >= CardSeconds * UE_ARRAY_COUNT(Prologue))
		{
			Player.SubmitOpeningEvent(EEvent::PrologueFinished, FName(TEXT("prologue")));
		}
	}

	bool Draw(AShardboundHUD& HUD, UCanvas& Canvas, const AShardboundPlayerController& Player)
	{
		if (!Player.IsOpeningPreview() || Player.IsInSettings() || !GEngine)
		{
			return false;
		}
		const EBeat Beat = Player.GetOpeningFlow().GetBeat();
		const float W = Canvas.ClipX, H = Canvas.ClipY;
		if (W <= 0.f || H <= 0.f)
		{
			return false;
		}
		const float S = ShardboundHudScale::Viewport(W, H);
        const FState& State = Player.GetOpeningPresentation();
        if (State.bRevealActive || (Beat == EBeat::Prologue &&
            ShardboundOpeningMedia::GetStatus(State.Media) != ShardboundOpeningMedia::EStatus::Fallback))
        {
            if (!ShardboundOpeningMedia::Draw(State.Media, Canvas, FVector2D::ZeroVector, FVector2D(W, H)))
            {
                HUD.DrawRect(Ink, 0.f, 0.f, W, H);
                Centre(HUD, TEXT("Preparing cinematic..."), W * 0.5f, H * 0.45f, W - 40.f * S,
                    GEngine->GetMediumFont(), 1.2f * S, Pearl);
            }
            HUD.DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.85f), 0.f, H - 34.f * S, W, 34.f * S);
            Centre(HUD, TEXT("Enter: skip     Escape: pause / settings"), W * 0.5f, H - 28.f * S,
                W - 32.f * S, GEngine->GetMediumFont(), 0.95f * S, Mist);
            return true;
        }
        if (Beat == EBeat::Prologue)
        {
            const FShot& Shot = Prologue[ActiveShot(Player.GetOpeningPresentation().Seconds)];
			// Protect readable captions from bright backgrounds, preserving the live town shot.
			HUD.DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.85f), 0.f, 0.f, W, 75.f * S);
			Centre(HUD, Shot.Heading, W * 0.5f, 16.f * S, W - 40.f * S, GEngine->GetLargeFont(), 1.2f * S, Gold);
			const float Top = H - 170.f * S;
			HUD.DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.92f), 0.f, Top, W, H - Top);
			Centre(HUD, Shot.LineOne, W * 0.5f, Top + 20.f * S, W - 48.f * S, GEngine->GetMediumFont(), 1.2f * S, Pearl);
			Centre(HUD, Shot.LineTwo, W * 0.5f, Top + 54.f * S, W - 48.f * S, GEngine->GetMediumFont(), 1.2f * S, Pearl);
			Centre(HUD, TEXT("Enter: skip prologue     Escape: pause / settings"), W * 0.5f,
				Top + 116.f * S, W - 32.f * S, GEngine->GetMediumFont(), 0.95f * S, Mist);
			return true;
		}
		if (Beat == EBeat::Select)
		{
			HUD.DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.88f), 0.f, 0.f, W, 115.f * S);
			Centre(HUD, TEXT("Choose your protagonist"), W * 0.5f, 14.f * S, W - 40.f * S, GEngine->GetLargeFont(), 1.5f * S, Pearl);
			Centre(HUD, TEXT("Your choice determines your identity for this preview."), W * 0.5f,
				65.f * S, W - 40.f * S, GEngine->GetMediumFont(), 1.f * S, Mist);
			const float Gap = 20.f * S;
			const float CardW = FMath::Min(W * 0.44f, 500.f * S), CardH = 150.f * S;
			const float LeftX = (W - CardW * 2.f - Gap) * 0.5f;
			const float Top = H - CardH - 32.f * S;
			for (int32 I = 0; I < 2; ++I)
			{
				const float X = LeftX + I * (CardW + Gap), CX = X + CardW * 0.5f;
				const FLinearColor Colour = I == 0 ? Teal : Amber;
				Panel(HUD, X, Top, CardW, CardH, S, Colour);
				Centre(HUD, I == 0 ? TEXT("Mira") : TEXT("Cael"), CX, Top + 12.f * S,
					CardW - 24.f * S, GEngine->GetLargeFont(), 1.25f * S, Pearl);
				Centre(HUD, I == 0 ? TEXT("Lancer | longer reach") : TEXT("Blade | close-range attacks"), CX,
					Top + 57.f * S, CardW - 24.f * S, GEngine->GetMediumFont(), 1.f * S, Mist);
				Centre(HUD, I == 0 ? TEXT("Press 1 to choose Mira") : TEXT("Press 2 to choose Cael"), CX,
					Top + 105.f * S, CardW - 24.f * S, GEngine->GetMediumFont(), 1.f * S, Colour);
			}
			return true;
		}
		Objective(HUD, Canvas, Player);
		return false;
	}
}
