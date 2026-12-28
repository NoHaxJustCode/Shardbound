#include "ShardboundHUD.h"

#include "Engine/Canvas.h"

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
}
