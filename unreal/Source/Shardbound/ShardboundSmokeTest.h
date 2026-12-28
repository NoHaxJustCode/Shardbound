#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShardboundSmokeTest.generated.h"

/**
 * Started with -SmokeTest: presses the real keys through the player controller, checks what the hero does,
 * takes screenshots and quits. Results are logged with the prefix SMOKE.
 */
UCLASS()
class AShardboundSmokeTest : public AActor
{
	GENERATED_BODY()

public:
	AShardboundSmokeTest();

	virtual void Tick(float DeltaTime) override;

private:
	int32 Step = 0;
	int32 Tries = 0;
	float Wait = 8.f;
	int32 Failures = 0;
	FVector Start = FVector::ZeroVector;

	void Send(const FKey& Key, bool bDown);
	void Look(const FKey& Axis, float Delta);
	void Check(const TCHAR* Name, bool bPassed);
};
