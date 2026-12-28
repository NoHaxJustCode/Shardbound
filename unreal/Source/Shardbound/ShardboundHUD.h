#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "ShardboundHUD.generated.h"

/** The crosshair that attacks and abilities aim through. */
UCLASS()
class AShardboundHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;
};
