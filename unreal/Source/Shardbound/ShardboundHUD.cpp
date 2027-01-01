#include "ShardboundHUD.h"

#include "Engine/Canvas.h"
#include "ShardboundActionHUD.h"
#include "ShardboundHudScale.h"
#include "ShardboundKeyBindings.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "ShardboundCharacter.h"
#include "ShardboundGuardian.h"
#include "ShardboundSound.h"
#include "ShardboundGear.h"
#include "ShardboundGearUI.h"
#include "ShardboundPlayerController.h"
#include "ShardboundOpeningPresentation.h"

void AShardboundHUD::DrawHUD()
{
	Super::DrawHUD();

	if (!Canvas || !GEngine)
	{
		return;
	}
	const float UI = ShardboundHudScale::Viewport(Canvas->ClipX, Canvas->ClipY);
	if (UI <= 0.f)
	{
		return;
	}
	const AShardboundPlayerController* Player = Cast<AShardboundPlayerController>(PlayerOwner);
	if (Player && Player->IsOpeningPreview() && !Player->IsInSettings())
	{
		using ShardboundOpening::EBeat;
		const EBeat Beat = Player->GetOpeningFlow().GetBeat();
		if (Beat == EBeat::Prologue || Beat == EBeat::Select || Player->GetOpeningPresentation().bRevealActive)
		{
			ShardboundOpeningPresentation::Draw(*this, *Canvas, *Player);
			return;
		}
	}
	const AShardboundCharacter* Wearer = Cast<AShardboundCharacter>(GetOwningPawn());
	if (Player && Wearer && Player->GetBag().bOpen)
	{
		ShardboundGearUI::Draw(*this, *Canvas, *Wearer->GetGear(), Player->GetBag());
		ShardboundGearUI::DrawNews(*this, *Canvas, *Wearer->GetGear());
		return;
	}
	const float X = Canvas->ClipX * 0.5f;
	const float Y = Canvas->ClipY * 0.5f;
	for (const FVector2D& Way : { FVector2D(1, 0), FVector2D(-1, 0), FVector2D(0, 1), FVector2D(0, -1) })
	{
		DrawLine(X + Way.X * 5.f * UI, Y + Way.Y * 5.f * UI, X + Way.X * 13.f * UI, Y + Way.Y * 13.f * UI, FLinearColor::White, 2.f * UI);
	}

	const AShardboundCharacter* Hero = Cast<AShardboundCharacter>(GetOwningPawn());
	if (!Hero)
	{
		return;
	}
	const auto Bar = [this, X, UI](float Top, float WidthUnits, float Fraction, const FLinearColor& Colour, const TCHAR* Name)
	{
		const float Width = WidthUnits * UI;
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.6f), X - Width * 0.5f - 2.f * UI, Top - 2.f * UI, Width + 4.f * UI, 18.f * UI);
		DrawRect(Colour, X - Width * 0.5f, Top, Width * FMath::Clamp(Fraction, 0.f, 1.f), 14.f * UI);
		float TextWidth = 0.f, TextHeight = 0.f;
		GetTextSize(Name, TextWidth, TextHeight, GEngine->GetMediumFont(), UI);
		DrawText(Name, FLinearColor::White, X - Width * 0.5f, Top - 22.f * UI, GEngine->GetMediumFont(),
			ShardboundHudScale::FitText(UI, TextWidth, Width));
	};
	const auto Say = [this, X, UI](const TCHAR* Words, float Top, const FLinearColor& Colour, float WidthUnits = 0.f)
	{
		float Width = 0.f, Height = 0.f;
		const float PreferredScale = 2.f * UI;
		const float Available = WidthUnits > 0.f ? WidthUnits * UI : Canvas->ClipX - 48.f * UI;
		GetTextSize(Words, Width, Height, GEngine->GetLargeFont(), PreferredScale);
		const float TextScale = ShardboundHudScale::FitText(PreferredScale, Width, Available);
		DrawText(Words, Colour, X - Width * TextScale / PreferredScale * 0.5f, Top, GEngine->GetLargeFont(), TextScale);
	};

	Bar(Canvas->ClipY - 48.f * UI, 320.f, Hero->GetHealth() / Hero->GetMaxHealth(), FLinearColor(0.1f, 0.75f, 0.65f), Hero->GetKit().Name);
	if (Hero->GetShield() > 0.f)
	{
		const FString Shield = FString::Printf(TEXT("SHIELD +%d"), FMath::CeilToInt(Hero->GetShield()));
		float Width = 0.f;
		float Height = 0.f;
		GetTextSize(Shield, Width, Height, GEngine->GetSmallFont(), UI);
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.65f), X + 156.f * UI - Width, Canvas->ClipY - 72.f * UI, Width + 8.f * UI, Height + 4.f * UI);
		DrawText(Shield, FLinearColor(1.f, 0.8f, 0.4f), X + 160.f * UI - Width, Canvas->ClipY - 70.f * UI, GEngine->GetSmallFont(), UI);
	}
	if (Player && Player->IsInSettings())
	{
		const UShardboundSettings* Settings = GetDefault<UShardboundSettings>();
		const float Top = Canvas->ClipY * 0.25f;
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.7f), X - 330.f * UI, Top - 16.f * UI, 660.f * UI, 270.f * UI);
		Say(TEXT("SOUND AND SHAKE"), Top, FLinearColor::White, 630.f);
		const FLinearColor Choice(1.f, 0.85f, 0.4f);
		Say(*FString::Printf(TEXT("Music %d%%    (1 / 2)"), FMath::RoundToInt(Settings->MusicVolume * 100.f)), Top + 55.f * UI, Choice, 630.f);
		Say(*FString::Printf(TEXT("Effects %d%%    (3 / 4)"), FMath::RoundToInt(Settings->EffectsVolume * 100.f)), Top + 100.f * UI, Choice, 630.f);
		Say(*FString::Printf(TEXT("Screen shake %s    (5)"), Settings->bShake ? TEXT("on") : TEXT("off")), Top + 145.f * UI, Choice, 630.f);
		Say(TEXT("Escape to return"), Top + 200.f * UI, FLinearColor(1.f, 1.f, 1.f, 0.7f), 630.f);
	}
	else if (Player && Player->IsChoosing())
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.65f), X - 330.f * UI, Canvas->ClipY * 0.28f - 16.f * UI, 660.f * UI, 150.f * UI);
		Say(TEXT("CHOOSE YOUR HERO"), Canvas->ClipY * 0.28f, FLinearColor::White, 630.f);
		Say(TEXT("1  Mira, the Lancer        2  Cael, the Blade"), Canvas->ClipY * 0.28f + 60.f * UI, FLinearColor(1.f, 0.85f, 0.4f), 630.f);
	}
	else
	{
		using namespace ShardboundActionHUD;
		const FLayout Strip = Layout(Canvas->ClipX, Canvas->ClipY);
		const UShardboundKeyBindings* Keys = GetDefault<UShardboundKeyBindings>();
		const float Scale = Strip.Scale;
		// Text is constrained to its card, including long remapped mouse/keyboard names.
		const auto CentreText = [this](const FString& Text, float Centre, float Top, float AvailableWidth,
			UFont* Font, float TextScale, const FLinearColor& Colour)
		{
			float Width = 0.f;
			float Height = 0.f;
			GetTextSize(Text, Width, Height, Font, TextScale);
			if (Width > AvailableWidth && Width > 0.f)
			{
				TextScale *= AvailableWidth / Width;
				Width = AvailableWidth;
			}
			DrawText(Text, Colour, Centre - Width * 0.5f, Top, Font, TextScale);
		};

		for (int32 Slot = 0; Slot < Count; ++Slot)
		{
			const bool bDodge = Slot == Count - 1;
			const FName Action = bDodge ? FName(TEXT("Dodge")) : FName(*FString::Printf(TEXT("Ability%d"), Slot + 1));
			const EState Status = State(Hero->IsAlive(), bDodge ? Hero->IsDodgeReady() : Hero->IsAbilityReady(Slot));
			const float Remaining = Status == EState::Recharging
				? (bDodge ? Hero->GetDodgeCooldownRemaining() : Hero->GetAbilityCooldownRemaining(Slot)) : 0.f;
			const bool bReady = Status == EState::Ready;
			const FLinearColor Accent = bReady ? (Hero->GetHeroIndex() == 0 ? FLinearColor(0.35f, 0.9f, 0.86f) : FLinearColor(1.f, 0.75f, 0.32f))
				: Status == EState::Down ? FLinearColor(0.92f, 0.56f, 0.55f) : FLinearColor(0.84f, 0.87f, 0.92f);
			const float Left = Strip.CardLeft(Slot);
			const float Top = Strip.Top;
			const float Width = Strip.CardWidth;
			const float Height = Strip.CardHeight;
			const float Centre = Left + Width * 0.5f;
			// Layered translucent panels with a highlight rim; contrast does not depend on the town background.
			DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.35f), Left + 2.f * Scale, Top + 3.f * Scale, Width, Height);
			DrawRect(FLinearColor(0.035f, 0.055f, 0.085f, bReady ? 0.86f : 0.94f), Left, Top, Width, Height);
			DrawRect(FLinearColor(0.22f, 0.3f, 0.39f, 0.3f), Left, Top, Width, 24.f * Scale);
			DrawRect(FLinearColor(Accent.R, Accent.G, Accent.B, bReady ? 0.85f : 0.35f), Left, Top, Width, 2.f * Scale);
			DrawRect(FLinearColor(0.75f, 0.86f, 0.95f, 0.18f), Left, Top + Height - Scale, Width, Scale);
			const FKey Bound = Keys->KeyFor(Action);
			const FString Key = Bound.IsValid() ? Bound.GetDisplayName(false).ToString() : FString(TEXT("Unbound"));
			CentreText(Key, Centre, Top + 4.f * Scale, Width - 12.f * Scale, GEngine->GetMediumFont(), Scale, FLinearColor::White);
			CentreText(ActionName(Hero->GetHeroIndex(), Slot), Centre, Top + 27.f * Scale, Width - 8.f * Scale,
				GEngine->GetMediumFont(), Scale, FLinearColor(0.95f, 0.97f, 1.f));
			CentreText(CooldownStatusText(Status, Remaining), Centre, Top + 50.f * Scale, Width - 12.f * Scale,
				GEngine->GetMediumFont(), Scale, Accent);
		}
		const FString Hint = Keys->KeyFor(TEXT("Attack")).GetDisplayName(false).ToString() +
			(Player && Player->IsOpeningPreview() ? TEXT(": attack / interact    Esc: settings") : TEXT(": attack    I: gear    Tab: change hero    Esc: settings"));
		// A dark backing, because the pale cobbles swallow small light text.
		float HintWidth = 0.f;
		float HintHeight = 0.f;
		GetTextSize(Hint, HintWidth, HintHeight, GEngine->GetSmallFont(), UI);
		const float HintAvailable = Canvas->ClipX - 32.f * UI;
		const float HintScale = ShardboundHudScale::FitText(UI, HintWidth, HintAvailable);
		HintWidth *= HintScale / UI;
		HintHeight *= HintScale / UI;
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.65f), X - HintWidth * 0.5f - 8.f * UI, Canvas->ClipY - 27.f * UI,
			HintWidth + 16.f * UI, HintHeight + 4.f * UI);
		CentreText(Hint, X, Canvas->ClipY - 25.f * UI, HintAvailable, GEngine->GetSmallFont(), UI,
			FLinearColor(1.f, 1.f, 1.f, 0.75f));
	}
	for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
	{
		if (It->IsEngaged())
		{
			Bar(46.f * UI, 520.f, It->GetHealth() / It->GetMaxHealth(), FLinearColor(0.85f, 0.25f, 0.1f),
				It->GetTier() > 0 ? *FString::Printf(TEXT("Stone guardian, level %d"), It->GetTier()) : TEXT("Stone guardian"));
		}
		if (It->IsMarked(Hero->GetActorLocation()))
		{
			Say(TEXT("MOVE OUT"), Canvas->ClipY * 0.68f, FLinearColor(1.f, 0.35f, 0.1f));
		}
		if (It->IsFallen())
		{
			Say(TEXT("THE GUARDIAN FALLS"), Canvas->ClipY * 0.25f, FLinearColor(1.f, 0.85f, 0.4f));
		}
	}
	ShardboundGearUI::DrawNews(*this, *Canvas, *Hero->GetGear());
	if (!Hero->IsAlive())
	{
		Say(TEXT("YOU FALL"), Canvas->ClipY * 0.35f, FLinearColor(1.f, 0.25f, 0.2f));
	}
	if (Player && Player->IsOpeningPreview() && !Player->IsInSettings())
	{
		ShardboundOpeningPresentation::Draw(*this, *Canvas, *Player);
	}
}
