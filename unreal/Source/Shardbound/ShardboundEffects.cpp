#include "ShardboundEffects.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "ProceduralMeshComponent.h"

void FSketch::Face(const FVector& A, const FVector& B, const FVector& C, const FColor& Colour)
{
	for (const FVector& Point : { A, B, C })
	{
		Corners.Add(Points.Add(Point));
		Colours.Add(Colour);
	}
}

void FSketch::Quad(const FVector& A, const FVector& B, const FVector& C, const FVector& D, const FColor& Colour)
{
	Face(A, B, C, Colour);
	Face(A, C, D, Colour);
	Face(A, C, B, Colour);
	Face(A, D, C, Colour);
}

void FSketch::Ribbon(const TArray<FVector>& Path, const TArray<float>& Width, const FVector& Normal, const FColor& Colour, float Ink)
{
	TArray<FVector> Side;
	for (int32 I = 0; I < Path.Num(); ++I)
	{
		const FVector Along = Path[FMath::Min(I + 1, Path.Num() - 1)] - Path[FMath::Max(I - 1, 0)];
		Side.Add(FVector::CrossProduct(Normal, Along).GetSafeNormal());
	}
	for (int32 I = 0; I + 1 < Path.Num(); ++I)
	{
		const FVector A = Path[I], B = Path[I + 1];
		const FVector WideA = Side[I] * Width[I] * 0.5f, WideB = Side[I + 1] * Width[I + 1] * 0.5f;
		Quad(A - WideA, B - WideB, B + WideB, A + WideA, Colour);
		for (const float Way : { -1.f, 1.f })
		{
			Quad(A + WideA * Way, B + WideB * Way, B + WideB * Way + Side[I + 1] * Way * Ink, A + WideA * Way + Side[I] * Way * Ink, ShardboundFx::Ink);
		}
	}
}

void FSketch::Arc(const FVector& Centre, const FVector& U, const FVector& V, float Radius, float Width, float From, float To, const FColor& Colour, bool bTaper, float Ink)
{
	const int32 Steps = FMath::Max(3, FMath::CeilToInt(FMath::Abs(To - From) / 10.f));
	TArray<FVector> Path;
	TArray<float> Widths;
	for (int32 I = 0; I <= Steps; ++I)
	{
		const float Part = float(I) / Steps;
		const float Angle = FMath::DegreesToRadians(FMath::Lerp(From, To, Part));
		Path.Add(Centre + (U * FMath::Cos(Angle) + V * FMath::Sin(Angle)) * Radius);
		Widths.Add(bTaper ? FMath::Max(1.f, Width * FMath::Sin(PI * Part)) : Width);
	}
	Ribbon(Path, Widths, FVector::CrossProduct(U, V), Colour, Ink);
}

void FSketch::Gem(const FVector& Base, const FVector& Tip, float Radius, const FColor& Lit, const FColor& Dark, float Ink)
{
	const FVector Axis = (Tip - Base).GetSafeNormal();
	FVector Right, Up;
	Axis.FindBestAxisVectors(Right, Up);
	const FVector Waist = FMath::Lerp(Base, Tip, 0.35f);
	const FVector Corner[] = { Base, Tip, Waist + Right * Radius, Waist + Up * Radius, Waist - Right * Radius, Waist - Up * Radius };
	const FVector Middle = (Base + Tip) * 0.5f;
	// The hull is the same shape a little bigger, turned inside out, so only its far side shows: the ink line.
	for (int32 Hull = 0; Hull < 2; ++Hull)
	{
		for (int32 End = 0; End < 2; ++End)
		{
			for (int32 I = 0; I < 4; ++I)
			{
				FVector A = Corner[End], B = Corner[2 + I], C = Corner[2 + (I + 1) % 4];
				const FVector Out = (A + B + C) / 3.0 - Waist;
				if (FVector::DotProduct(FVector::CrossProduct(C - A, B - A), Out) < 0.0)
				{
					Swap(B, C);
				}
				if (Hull == 0)
				{
					Face(A, B, C, (I + End) % 2 == 0 ? Lit : Dark);
				}
				else
				{
					const auto Grown = [&Middle, Ink](const FVector& P) { return P + (P - Middle).GetSafeNormal() * Ink; };
					Face(Grown(A), Grown(C), Grown(B), ShardboundFx::Ink);
				}
			}
		}
	}
}

void FSketch::Star(const FVector& Centre, const FVector& Eye, float Radius, int32 Spikes, float Turn, const FColor& Colour, const FColor& Heart)
{
	const FVector Toward = (Eye - Centre).GetSafeNormal();
	FVector Right = FVector::CrossProduct(FVector::UpVector, Toward).GetSafeNormal();
	const FVector Up = FVector::CrossProduct(Toward, Right);
	const auto Layer = [&](float Size, float Lift, const FColor& Paint)
	{
		const FVector Middle = Centre + Toward * Lift;
		const int32 Count = Spikes * 2;
		const auto Point = [&](int32 I)
		{
			const float Angle = Turn + PI * I / Spikes;
			// Long and short spikes by turns, so that it looks drawn rather than stamped.
			const float Reach = I % 2 ? Size * 0.36f : Size * ((I / 2) % 2 ? 0.7f : 1.f);
			return Middle + (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * Reach;
		};
		for (int32 I = 0; I < Count; ++I)
		{
			Quad(Middle, Point(I), Point((I + 1) % Count), Middle, Paint);
		}
	};
	Layer(Radius * 1.18f, 0.f, ShardboundFx::Ink);
	Layer(Radius, 1.f, Colour);
	Layer(Radius * 0.55f, 2.f, Heart);
}

AShardboundEffect::AShardboundEffect()
{
	PrimaryActorTick.bCanEverTick = true;
	// After the animation has moved the weapon.
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	Mesh = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Mesh"));
	Mesh->SetUsingAbsoluteLocation(true);
	Mesh->SetUsingAbsoluteRotation(true);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	// The town's ink pass leaves it alone; it has its own lines.
	Mesh->SetRenderCustomDepth(true);
	Mesh->SetCustomDepthStencilValue(1);
	RootComponent = Mesh;
}

void AShardboundEffect::Play(UWorld* World, float Seconds, FDraw Draw)
{
	AShardboundEffect* Effect = World->SpawnActor<AShardboundEffect>();
	Effect->Seconds = Seconds;
	Effect->Draw = MoveTemp(Draw);
	Effect->Mesh->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Shardbound/Effects/Materials/M_FX.M_FX"), nullptr, LOAD_NoWarn | LOAD_Quiet));
}

void AShardboundEffect::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	if (Age >= Seconds)
	{
		Destroy();
		return;
	}
	Redraw();
}

void AShardboundEffect::Redraw()
{
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	FSketch Sketch;
	if (!Draw || !Draw(Age, Camera ? Camera->GetCameraLocation() : FVector::ZeroVector, Sketch))
	{
		Destroy();
		return;
	}
	Mesh->CreateMeshSection(0, Sketch.Points, Sketch.Corners, TArray<FVector>(), TArray<FVector2D>(), Sketch.Colours, TArray<FProcMeshTangent>(), false);
}

namespace ShardboundFx
{
	const FColor Ink(21, 19, 26), White(250, 246, 232), Teal(52, 204, 190), DeepTeal(22, 128, 130), Ice(176, 236, 240),
		Amber(240, 150, 40), Gold(255, 208, 96), DeepAmber(180, 88, 24), Stone(150, 146, 140), DarkStone(92, 88, 90),
		Dust(214, 202, 176), Red(214, 44, 34), DarkRed(122, 24, 28), Flame(255, 128, 40);

	void Impact(UWorld* World, const FVector& At, const FColor& Colour, float Size)
	{
		AShardboundEffect::Play(World, 0.2f, [=](float Age, const FVector& Eye, FSketch& Sketch)
		{
			// Snaps open, then thins away, as a drawn burst does.
			const float Open = Age < 0.05f ? 0.6f + Age * 8.f : 1.f - (Age - 0.05f) / 0.17f;
			Sketch.Star(At + (Eye - At).GetSafeNormal() * 30.f, Eye, Size * Open, 7, Age * 2.f, Colour, White);
			return true;
		});
	}

	void Debris(UWorld* World, const FVector& At, float Reach, int32 Count, const FColor& Lit, const FColor& Dark, float Size)
	{
		AShardboundEffect::Play(World, 0.7f, [=](float Age, const FVector&, FSketch& Sketch)
		{
			FRandomStream Chance(Count * 31 + int32(At.X));
			for (int32 I = 0; I < Count; ++I)
			{
				const float Angle = 2.f * PI * (I + Chance.FRand()) / Count;
				const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0.0);
				const float Far = Reach * Chance.FRandRange(0.4f, 1.f) * FMath::Sqrt(FMath::Min(1.f, Age / 0.45f));
				const float High = FMath::Max(0.f, Chance.FRandRange(220.f, 460.f) * Age - 800.f * Age * Age);
				const float Big = Size * Chance.FRandRange(0.6f, 1.3f) * FMath::Clamp((0.7f - Age) / 0.25f, 0.f, 1.f);
				const FVector Spot = At + Way * Far + FVector(0.0, 0.0, High + Big * 0.5f);
				const FVector Turn = FRotator(Age * 500.f + I * 70.f, I * 50.f, 0.f).Vector() * Big;
				Sketch.Gem(Spot - Turn, Spot + Turn, Big * 0.8f, Lit, Dark);
			}
			return true;
		});
	}

	void Shockwave(UWorld* World, const FVector& At, float Radius, const FColor& Colour, float Seconds)
	{
		AShardboundEffect::Play(World, Seconds, [=](float Age, const FVector&, FSketch& Sketch)
		{
			const float Part = Age / Seconds;
			const float Out = FMath::Sqrt(Part);
			Sketch.Arc(At + FVector(0.0, 0.0, 14.0), FVector::ForwardVector, FVector::RightVector, Radius * Out, 34.f * (1.f - Part) + 2.f, 0.f, 360.f, Colour);
			return true;
		});
	}

	void Cracks(UWorld* World, const FVector& At, float Radius, const FColor& Colour, float Grow, float Stay)
	{
		AShardboundEffect::Play(World, Grow + Stay, [=](float Age, const FVector&, FSketch& Sketch)
		{
			FRandomStream Chance(int32(At.X + At.Y * 3.0));
			const float Reach = Radius * FMath::Min(1.f, Age / Grow);
			const float Thin = FMath::Clamp((Grow + Stay - Age) / 0.3f, 0.f, 1.f);
			for (int32 Line = 0; Line < 9; ++Line)
			{
				float Angle = 2.f * PI * (Line + Chance.FRand() * 0.6f) / 9.f;
				TArray<FVector> Path = { At + FVector(0.0, 0.0, 11.0) };
				TArray<float> Width = { 15.f * Thin };
				for (int32 Kink = 1; Kink <= 5; ++Kink)
				{
					Angle += Chance.FRandRange(-0.45f, 0.45f);
					const float Far = FMath::Min(Reach, Radius * Kink / 5.f);
					Path.Add(At + FVector(FMath::Cos(Angle) * Far, FMath::Sin(Angle) * Far, 11.0));
					Width.Add(FMath::Max(1.f, 15.f * (1.f - Kink / 5.5f) * Thin));
				}
				Sketch.Ribbon(Path, Width, FVector::UpVector, Colour, 2.5f * Thin);
			}
			return true;
		});
	}
}
