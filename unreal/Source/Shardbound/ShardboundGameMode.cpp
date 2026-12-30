#include "ShardboundGameMode.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
#include "Materials/MaterialInterface.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Components/SkyAtmosphereComponent.h"
#include "ShardboundCharacter.h"
#include "ShardboundHUD.h"
#include "ShardboundPlayerController.h"
#include "ShardboundSmokeTest.h"
#include "ShardboundTown.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

AShardboundGameMode::AShardboundGameMode()
{
	DefaultPawnClass = AShardboundCharacter::StaticClass();
	PlayerControllerClass = AShardboundPlayerController::StaticClass();
	HUDClass = AShardboundHUD::StaticClass();
}

void AShardboundGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);

	// A floor whose top is at height zero, and a few pillars so that movement is visible.
	// With the town, the floor is only there to stand on: the paving and the hills' ground are what show.
	Block(FVector(0.0, 0.0, -50.0), FVector(600.0, 600.0, 1.0))->SetActorHiddenInGame(AShardboundTown::IsAvailable());
	// Without the imported town, a few pillars show that the hero moves.
	for (int32 X = -1; X <= 1 && !AShardboundTown::IsAvailable(); ++X)
	{
		for (int32 Y = -1; Y <= 1; ++Y)
		{
			if (X != 0 || Y != 0)
			{
				Block(FVector(X * 900.0, Y * 900.0, 150.0), FVector(1.5, 1.5, 3.0));
			}
		}
	}

	// Warm sun with a sharp edge to its shadows, cool light from the sky: the drawn look's two tones.
	ADirectionalLight* Sun = GetWorld()->SpawnActor<ADirectionalLight>(FVector::ZeroVector, SunAngle);
	UDirectionalLightComponent* SunLight = CastChecked<UDirectionalLightComponent>(Sun->GetLightComponent());
	SunLight->SetMobility(EComponentMobility::Movable);
	SunLight->SetIntensity(4.5f);
	SunLight->SetLightColor(FLinearColor(1.f, 0.87f, 0.66f));
	SunLight->SetLightSourceAngle(0.3f);
	SunLight->SetAtmosphereSunLight(true);
	// The one that lights water and fog; without this the engine prints a warning on screen.
	SunLight->SetForwardShadingPriority(1);

	// A sky, now that the camera can look up.
	GetWorld()->SpawnActor<ASkyAtmosphere>();

	// A dim blue second light without shadows, so that the shaded sides are cool and not black.
	ADirectionalLight* Fill = GetWorld()->SpawnActor<ADirectionalLight>(FVector::ZeroVector, FRotator(-12.f, 240.f, 0.f));
	Fill->GetLightComponent()->SetMobility(EComponentMobility::Movable);
	Fill->GetLightComponent()->SetIntensity(6.f);
	Fill->GetLightComponent()->SetLightColor(FLinearColor(0.5f, 0.66f, 1.f));
	Fill->GetLightComponent()->SetCastShadows(false);

	// And one the other way, for walls that face the start but stand in another building's shadow.
	ADirectionalLight* Bounce = GetWorld()->SpawnActor<ADirectionalLight>(FVector::ZeroVector, FRotator(-10.f, 20.f, 0.f));
	Bounce->GetLightComponent()->SetMobility(EComponentMobility::Movable);
	Bounce->GetLightComponent()->SetIntensity(2.5f);
	Bounce->GetLightComponent()->SetLightColor(FLinearColor(0.7f, 0.75f, 0.95f));
	Bounce->GetLightComponent()->SetCastShadows(false);

	ASkyLight* Sky = GetWorld()->SpawnActor<ASkyLight>(FVector(0.0, 0.0, 500.0), FRotator::ZeroRotator);
	Sky->GetLightComponent()->SetMobility(EComponentMobility::Movable);
	Sky->GetLightComponent()->SetLightColor(FLinearColor(0.75f, 0.85f, 1.f));
	Sky->GetLightComponent()->SetIntensity(1.8f);
	// Light bouncing up off the town, so that walls in shade stay readable.
	Sky->GetLightComponent()->bLowerHemisphereIsBlack = false;
	Sky->GetLightComponent()->LowerHemisphereColor = FLinearColor(0.45f, 0.4f, 0.34f);
	Sky->GetLightComponent()->RecaptureSky();

	// Steady exposure and no motion blur, so that the painted colours stay as drawn, plus the ink outlines.
	APostProcessVolume* Look = GetWorld()->SpawnActor<APostProcessVolume>();
	Look->bUnbound = true;
	FPostProcessSettings& Settings = Look->Settings;
	Settings.bOverride_AutoExposureMinBrightness = true;
	Settings.AutoExposureMinBrightness = 1.f;
	Settings.bOverride_AutoExposureMaxBrightness = true;
	Settings.AutoExposureMaxBrightness = 1.f;
	Settings.bOverride_AutoExposureBias = true;
	Settings.AutoExposureBias = 0.5f;
	Settings.bOverride_MotionBlurAmount = true;
	Settings.MotionBlurAmount = 0.f;
	Settings.bOverride_BloomIntensity = true;
	Settings.BloomIntensity = 0.2f;
	if (UMaterialInterface* Ink = LoadObject<UMaterialInterface>(
		nullptr, TEXT("/Game/Shardbound/Environment/Town/M_InkOutline.M_InkOutline"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		Settings.AddBlendable(Ink, 1.f);
	}
}

void AShardboundGameMode::StartPlay()
{
	Super::StartPlay();

	if (AShardboundTown::IsAvailable())
	{
		GetWorld()->SpawnActor<AShardboundTown>();
	}

	if (FParse::Param(FCommandLine::Get(), TEXT("SmokeTest")) || FParse::Param(FCommandLine::Get(), TEXT("OpeningSmokeTest")))
	{
		GetWorld()->SpawnActor<AShardboundSmokeTest>();
	}
}

APawn* AShardboundGameMode::SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer, const FTransform& SpawnTransform)
{
	// The empty map has no player start, so lift the hero clear of the floor.
	FTransform Raised = SpawnTransform;
	Raised.SetLocation(FVector(0.0, 0.0, 120.0));
	return Super::SpawnDefaultPawnAtTransform_Implementation(NewPlayer, Raised);
}

AActor* AShardboundGameMode::Block(const FVector& Location, const FVector& Scale)
{
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	AStaticMeshActor* Actor = GetWorld()->SpawnActor<AStaticMeshActor>(Location, FRotator::ZeroRotator);
	Actor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
	Actor->GetStaticMeshComponent()->SetStaticMesh(Cube);
	Actor->SetActorScale3D(Scale);
	return Actor;
}
