#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShardboundEffects.generated.h"

class UProceduralMeshComponent;

/** Flat-coloured shapes with ink edges, collected for one frame of a drawn effect. Positions are in the world. */
struct FSketch
{
	TArray<FVector> Points;
	TArray<int32> Corners;
	TArray<FColor> Colours;

	/** Seen from the side from which C, B, A run anticlockwise. */
	void Face(const FVector& A, const FVector& B, const FVector& C, const FColor& Colour);
	/** A flat four-sided piece, seen from both sides. */
	void Quad(const FVector& A, const FVector& B, const FVector& C, const FVector& D, const FColor& Colour);
	/** A ribbon through the points, as wide as Width says at each, lying in the plane square to Normal, inked on both edges. */
	void Ribbon(const TArray<FVector>& Path, const TArray<float>& Width, const FVector& Normal, const FColor& Colour, float Ink = 3.f);
	/** Part of a ring around Centre in the plane of U and V, in degrees. Taper narrows both ends to points. */
	void Arc(const FVector& Centre, const FVector& U, const FVector& V, float Radius, float Width, float From, float To, const FColor& Colour, bool bTaper = false, float Ink = 3.f);
	/** A closed convex lump with an ink outline, such as a crystal or a stone. */
	void Gem(const FVector& Base, const FVector& Tip, float Radius, const FColor& Lit, const FColor& Dark, float Ink = 2.5f);
	/** A spiky burst facing the eye. */
	void Star(const FVector& Centre, const FVector& Eye, float Radius, int32 Points, float Turn, const FColor& Colour, const FColor& Heart);
};

/** Draws one effect: every frame it asks for the shapes at this moment, and goes when its time is up. */
UCLASS()
class AShardboundEffect : public AActor
{
	GENERATED_BODY()

public:
	/** Age runs in seconds; return false to end early. */
	using FDraw = TFunction<bool(float Age, const FVector& Eye, FSketch& Sketch)>;

	static void Play(UWorld* World, float Seconds, FDraw Draw);

	AShardboundEffect();
	virtual void Tick(float DeltaTime) override;

private:
	UPROPERTY()
	TObjectPtr<UProceduralMeshComponent> Mesh;

	FDraw Draw;
	float Age = 0.f;
	float Seconds = 1.f;

	void Redraw();
};

/** The effects themselves. They show what happens and never decide it. */
namespace ShardboundFx
{
	extern const FColor Ink, White, Teal, DeepTeal, Ice, Amber, Gold, DeepAmber, Stone, DarkStone, Dust, Red, DarkRed, Flame;

	/** A burst where a blow lands. */
	void Impact(UWorld* World, const FVector& At, const FColor& Colour, float Size);
	/** Stones or ice thrown out from a point on the ground. */
	void Debris(UWorld* World, const FVector& At, float Reach, int32 Count, const FColor& Lit, const FColor& Dark, float Size);
	/** A ring that runs out along the ground. */
	void Shockwave(UWorld* World, const FVector& At, float Radius, const FColor& Colour, float Seconds);
	/** Cracks that run outward over Grow seconds and stay a moment. */
	void Cracks(UWorld* World, const FVector& At, float Radius, const FColor& Colour, float Grow, float Stay);
}
