#include "ShardboundHUD.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "ShardboundCharacter.h"
#include "ShardboundGuardian.h"
#include "ShardboundSound.h"
#include "ShardboundPlayerController.h"

void AShardboundHUD::DrawHUD()
{
	Super::DrawHUD();

	if (!Canvas)
	{
		return;
	}
	const float X = Canvas->ClipX * 0.5f;
	const float Y = Canvas->ClipY * 0.5f;
	for (const FVector2D& Way : { FVector2D(1, 0), FVector2D(-1, 0), FVector2D(0, 1), FVector2D(0, -1) })
	{
		DrawLine(X + Way.X * 5.f, Y + Way.Y * 5.f, X + Way.X * 13.f, Y + Way.Y * 13.f, FLinearColor::White, 2.f);
	}

	const AShardboundCharacter* Hero = Cast<AShardboundCharacter>(GetOwningPawn());
	if (!Hero)
	{
		return;
	}
	const auto Bar = [this, X](float Top, float Width, float Fraction, const FLinearColor& Colour, const TCHAR* Name)
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.6f), X - Width * 0.5f - 2.f, Top - 2.f, Width + 4.f, 18.f);
		DrawRect(Colour, X - Width * 0.5f, Top, Width * Fraction, 14.f);
		DrawText(Name, FLinearColor::White, X - Width * 0.5f, Top - 22.f, GEngine->GetMediumFont());
	};
	const auto Say = [this, X](const TCHAR* Words, float Top, const FLinearColor& Colour)
	{
		float Width = 0.f;
		float Height = 0.f;
		GetTextSize(Words, Width, Height, GEngine->GetLargeFont(), 2.f);
		DrawText(Words, Colour, X - Width * 0.5f, Top, GEngine->GetLargeFont(), 2.f);
	};

	Bar(Canvas->ClipY - 48.f, 320.f, Hero->GetHealth() / Hero->GetMaxHealth(), FLinearColor(0.1f, 0.75f, 0.65f), Hero->GetKit().Name);
	const AShardboundPlayerController* Player = Cast<AShardboundPlayerController>(PlayerOwner);
	if (Player && Player->IsInSettings())
	{
		const UShardboundSettings* Settings = GetDefault<UShardboundSettings>();
		const float Top = Canvas->ClipY * 0.25f;
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.7f), X - 330.f, Top - 16.f, 660.f, 270.f);
		Say(TEXT("SOUND AND SHAKE"), Top, FLinearColor::White);
		const FLinearColor Choice(1.f, 0.85f, 0.4f);
		Say(*FString::Printf(TEXT("Music %d%%    (1 / 2)"), FMath::RoundToInt(Settings->MusicVolume * 100.f)), Top + 55.f, Choice);
		Say(*FString::Printf(TEXT("Effects %d%%    (3 / 4)"), FMath::RoundToInt(Settings->EffectsVolume * 100.f)), Top + 100.f, Choice);
		Say(*FString::Printf(TEXT("Screen shake %s    (5)"), Settings->bShake ? TEXT("on") : TEXT("off")), Top + 145.f, Choice);
		Say(TEXT("Escape to return"), Top + 200.f, FLinearColor(1.f, 1.f, 1.f, 0.7f));
	}
	else if (Player && Player->IsChoosing())
	{
		DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.65f), X - 330.f, Canvas->ClipY * 0.28f - 16.f, 660.f, 150.f);
		Say(TEXT("CHOOSE YOUR HERO"), Canvas->ClipY * 0.28f, FLinearColor::White);
		Say(TEXT("1  Mira, the Lancer        2  Cael, the Blade"), Canvas->ClipY * 0.28f + 60.f, FLinearColor(1.f, 0.85f, 0.4f));
	}
	else
	{
		DrawText(TEXT("Tab: change hero    Esc: sound and shake"), FLinearColor(1.f, 1.f, 1.f, 0.6f), 16.f, Canvas->ClipY - 30.f, GEngine->GetSmallFont());
	}
	for (TActorIterator<AShardboundGuardian> It(GetWorld()); It; ++It)
	{
		if (It->IsEngaged())
		{
			Bar(46.f, 520.f, It->GetHealth() / AShardboundGuardian::MaxHealth, FLinearColor(0.85f, 0.25f, 0.1f), TEXT("Stone guardian"));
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
	if (!Hero->IsAlive())
	{
		Say(TEXT("YOU FALL"), Canvas->ClipY * 0.35f, FLinearColor(1.f, 0.25f, 0.2f));
	}
}
