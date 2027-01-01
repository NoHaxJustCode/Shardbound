#include "ShardboundOpeningMedia.h"

#include "Engine/Canvas.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "IMediaEventSink.h"
#include "MediaPlayer.h"
#include "MediaSoundComponent.h"
#include "MediaTexture.h"
#include "Misc/Paths.h"
#include "UObject/StrongObjectPtr.h"

namespace ShardboundOpeningMedia
{
	namespace
	{
		constexpr float OpenTimeout = 5.f;
		constexpr float StalledTimeout = 5.f;

		const TCHAR* ClipFilename(EClip Clip)
		{
			switch (Clip)
			{
				case EClip::Prologue: return TEXT("opening-animatic.mp4");
				case EClip::Mira: return TEXT("hero-mira.mp4");
				case EClip::Cael: return TEXT("hero-cael.mp4");
				default: return nullptr;
			}
		}
	}

	struct FPlayback
	{
		const TCHAR* Filename = TEXT("unknown");
		TStrongObjectPtr<UMediaPlayer> Player;
		TStrongObjectPtr<UMediaTexture> Texture;
		TStrongObjectPtr<UMediaSoundComponent> Sound;
		FDelegateHandle EventHandle;
		float OpeningSeconds = 0.f;
		float StalledSeconds = 0.f;
		FTimespan LastTime = FTimespan::Zero();
		bool bEnded = false;
		bool bFailed = false;
		bool bStarted = false;
		bool bHadFrame = false;
		bool bSubmittedFrame = false;

		~FPlayback()
		{
			// MediaPlayer broadcasts native events on the game thread. Remove first
			// so Close cannot re-enter this object. Explicit Stop before EndPlay.
			if (Player.IsValid())
			{
				Player->OnMediaEvent().Remove(EventHandle);
				Player->Close();
			}
			if (Sound.IsValid())
			{
				Sound->Deactivate();
				Sound->SetMediaPlayer(nullptr);
				Sound->DestroyComponent();
			}
			if (Texture.IsValid())
			{
				Texture->SetMediaPlayer(nullptr);
			}
		}
	};

	FState::FState() = default;
	FState::~FState() = default;
	FState::FState(FState&& Other) noexcept
		: Playback(MoveTemp(Other.Playback)), Status(Other.Status)
	{
		Other.Status = EStatus::Fallback;
	}
	FState& FState::operator=(FState&& Other) noexcept
	{
		if (this != &Other)
		{
			Playback = MoveTemp(Other.Playback);
			Status = Other.Status;
			Other.Status = EStatus::Fallback;
		}
		return *this;
	}

	namespace
	{
		EStatus Terminal(FState& State, EStatus Status)
		{
			if (State.Playback)
			{
				UE_LOG(LogTemp, Display, TEXT("OPENING MEDIA %s %s"), State.Playback->Filename,
					Status == EStatus::Finished ? TEXT("FINISHED") : TEXT("FALLBACK"));
			}
			State.Playback.Reset();
			State.Status = Status;
			return Status;
		}
	}

	bool Start(FState& State, APlayerController& Owner, EClip Clip)
	{
		Stop(State);
		const TCHAR* Filename = ClipFilename(Clip);
		if (!Filename || !Owner.GetWorld())
		{
			return false;
		}

		// The fixed, loose Non-UFS Movies files are optional and local only.
		const FString Path = FPaths::ConvertRelativePathToFull(
			FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Movies"), Filename));
		if (!IFileManager::Get().FileExists(*Path))
		{
			UE_LOG(LogTemp, Display, TEXT("OPENING MEDIA %s MISSING"), Filename);
			return false;
		}

		State.Playback = MakeUnique<FPlayback>();
		FPlayback& Playback = *State.Playback;
		Playback.Filename = Filename;
		Playback.Player.Reset(NewObject<UMediaPlayer>());
		Playback.Texture.Reset(NewObject<UMediaTexture>());
		// Transient outer prevents the strong-reference owner from rooting the controller.
		Playback.Sound.Reset(NewObject<UMediaSoundComponent>());
		Playback.Player->PlayOnOpen = false;
		Playback.Player->NativeAudioOut = false;
		Playback.Player->SetLooping(false);
		Playback.Texture->NewStyleOutput = true;
		Playback.Texture->AutoClear = true;
		Playback.Texture->SetMediaPlayer(Playback.Player.Get());
		Playback.Texture->UpdateResource();
		Playback.Sound->SetAutoActivate(false);
		Playback.Sound->bAllowSpatialization = false;
		Playback.Sound->SetMediaPlayer(Playback.Player.Get());
		Playback.Sound->RegisterComponentWithWorld(Owner.GetWorld());

		Playback.EventHandle = Playback.Player->OnMediaEvent().AddLambda([&Playback](EMediaEvent Event)
		{
			if (Event == EMediaEvent::PlaybackEndReached)
			{
				Playback.bEnded = true;
			}
			else if (Event == EMediaEvent::MediaOpenFailed)
			{
				Playback.bFailed = true;
			}
		});

		State.Status = EStatus::Opening;
		if (!Playback.Player->OpenFile(Path))
		{
			Terminal(State, EStatus::Fallback);
			return false;
		}
		return true;
	}

	EStatus Tick(FState& State, float DeltaSeconds, bool bPaused)
	{
		if (!State.Playback)
		{
			return State.Status;
		}

		FPlayback& Playback = *State.Playback;
		UMediaPlayer& Player = *Playback.Player;
		// Explicit end notification is the only normal completion signal;
		// a decoder that stalls or closes unexpectedly resumes camera fallback.
		if (Playback.bFailed || Player.HasError())
		{
			return Terminal(State, EStatus::Fallback);
		}
		if (Playback.bEnded)
		{
			return Terminal(State, Playback.bHadFrame && Playback.bSubmittedFrame ? EStatus::Finished : EStatus::Fallback);
		}

		if (bPaused)
		{
			if (State.Status == EStatus::Playing)
			{
				if (!Player.Pause())
				{
					return Terminal(State, EStatus::Fallback);
				}
				Playback.Sound->Deactivate();
			}
			State.Status = EStatus::Paused;
			return State.Status;
		}

		const float Step = FMath::Max(0.f, DeltaSeconds);
		if (!Playback.bStarted)
		{
			State.Status = EStatus::Opening;
			if (!Player.IsReady())
			{
				Playback.OpeningSeconds += Step;
				return Playback.OpeningSeconds >= OpenTimeout
					? Terminal(State, EStatus::Fallback) : State.Status;
			}
			Player.SetLooping(false);
			if (!Player.Play())
			{
				return Terminal(State, EStatus::Fallback);
			}
			Playback.Sound->Activate();
			Playback.bStarted = true;
			State.Status = EStatus::Playing;
		}
		else if (State.Status == EStatus::Paused)
		{
			if (!Player.Play())
			{
				return Terminal(State, EStatus::Fallback);
			}
			Playback.Sound->Activate();
			State.Status = EStatus::Playing;
		}

		const FTimespan Time = Player.GetTime();
		// A moving media clock without a decoded video image is also a stall.
		const bool bFrameReady = Playback.Texture->GetWidth() > 2 && Playback.Texture->GetHeight() > 2 && Time > FTimespan::Zero();
		Playback.bHadFrame |= bFrameReady;
		if (bFrameReady && Time > Playback.LastTime)
		{
			Playback.LastTime = Time;
			Playback.StalledSeconds = 0.f;
		}
		else
		{
			Playback.StalledSeconds += Step;
		}
		if (Player.IsClosed() || Playback.StalledSeconds >= StalledTimeout)
		{
			return Terminal(State, EStatus::Fallback);
		}
		return State.Status;
	}

	bool Draw(const FState& State, UCanvas& Canvas, const FVector2D& Position, const FVector2D& Size)
	{
		if (!State.Playback || !State.Playback->bStarted ||
			(State.Status != EStatus::Playing && State.Status != EStatus::Paused) ||
			Size.X <= 0 || Size.Y <= 0)
		{
			return false;
		}
		UMediaTexture& Texture = *State.Playback->Texture;
		const int32 Width = Texture.GetWidth();
		const int32 Height = Texture.GetHeight();
		if (Width <= 2 || Height <= 2 || !Texture.GetResource())
		{
			return false;
		}
		// Keep the whole image visible (including authored captions), never crop.
		const float ImageAspect = static_cast<float>(Width) / Height;
		FVector2D Fit = Size;
		if (Size.X / Size.Y > ImageAspect)
		{
			Fit.X = Size.Y * ImageAspect;
		}
		else
		{
			Fit.Y = Size.X / ImageAspect;
		}
		Canvas.K2_DrawTexture(nullptr, Position, Size, FVector2D::ZeroVector,
			FVector2D::UnitVector, FLinearColor::Black, BLEND_Opaque);
		Canvas.K2_DrawTexture(&Texture, Position + (Size - Fit) * 0.5f, Fit,
			FVector2D::ZeroVector, FVector2D::UnitVector, FLinearColor::White, BLEND_Opaque);
		if (State.Playback->bHadFrame && !State.Playback->bSubmittedFrame)
		{
			State.Playback->bSubmittedFrame = true;
			// A real media-clock advance and a non-placeholder texture submitted
			// to Canvas are distinct from the fallback; visual/audio quality is manual.
			UE_LOG(LogTemp, Display, TEXT("OPENING MEDIA %s FRAME %dx%d"), State.Playback->Filename, Width, Height);
		}
		return true;
	}

	void Stop(FState& State)
	{
		if (State.Playback)
		{
			UE_LOG(LogTemp, Display, TEXT("OPENING MEDIA %s STOPPED"), State.Playback->Filename);
		}
		State.Playback.Reset();
		State.Status = EStatus::Fallback;
	}

	EStatus GetStatus(const FState& State)
	{
		return State.Status;
	}
}
