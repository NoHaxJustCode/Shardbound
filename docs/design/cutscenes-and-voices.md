# Voiced cutscenes: findings and plan

Snapshot 2026-12-28. PROPOSED unless marked. Nothing here is built. The owner asked for voiced cutscenes (D039).

**Update (D045, 2026-12-29):** Opening cinematic production now starts with a short narrator-led world-lore video, followed by a cinematic hero choice and the tutorial village. Earlier first-day cutscene timing remains deferred draft material, not an onboarding requirement. See [opening slice](../production/unreal-opening-slice.md) for current media, subtitle, skip/fallback and QA deliverables. Narrator voice and exact narration are not yet approved.

## Voice options

Terms can change: read the model card or licence before shipping.

| Option | Cost and licence | Emotion | How natural (published evidence, nobody has listened here) |
|---|---|---|---|
| [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) (**recommended**) | Free, Apache-2.0 | Directed with written instructions; designs new voices from a description | No independent listening score found. Praise in blogs is not measured data |
| [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M) | Free, Apache-2.0 | No emotion control, fixed voices | Does well in public blind votes for its size ([comparison](https://aivideosensei.com/compare/kokoro-vs-chatterbox-vs-xtts)) |
| Chatterbox | Free, MIT | One "exaggeration" setting | Preferred over ElevenLabs by 63.75% in a test its own maker commissioned. Reported unmaintained since August 2026 ([source](https://demodokos.com/blog/free-local-tts-qwen3-chatterbox-kokoro)) |
| ElevenLabs | Paid. Free tier has no commercial licence; paid from about $5 to $6 a month (secondary sources disagree) ([source](https://dupple.com/learn/is-elevenlabs-free)) | Strong | Not assessed here. Needs the owner's yes for signing up and paying |

Do not use F5-TTS weights or XTTS-v2: both are non-commercial. Do not imitate a real person's voice. Voice actors remain the best-sounding paid route and were not priced.

## Chosen voices (CONFIRMED by the owner, 2026-12-28)

| Character | Take | Reference clip | Seed |
|---|---|---|---|
| Mira | mira-5 ("5 is good") | `art-source/voices/mira-reference.wav` | 11 |
| Cael | cael-1 | `art-source/voices/cael-reference.wav` | 7 |

Both are Qwen3-TTS VoiceDesign voices, so no real person is imitated. `tools/voices/voices.py` holds the exact text, instructions, seeds and model revisions; `tools/voices/requirements.txt` holds the package versions.

- `python tools/voices/voices.py design` remakes both reference clips. Checked on 2026-12-28: byte-identical to the committed files on the same machine. Other hardware or versions may differ, so **the committed clips are the source of truth**.
- `python tools/voices/voices.py say mira "A new line." out.wav` makes every later line by cloning the reference clip with Qwen3-TTS Base. Never use VoiceDesign for new lines: it makes a different voice.
- One new line was made per character. Median pitch stayed close to the reference (Mira 186 Hz against 184, Cael 93 against 99). Nobody has listened to check that they sound like the same person or act the line well; cloning has no written acting direction.

Rejected: mira-1 and mira-2 ("a little too kid ish"). Also not chosen: cael-2, mira-3, mira-4.

## Cutscene plan (Unreal)

The script is [../story/first-day.md](../story/first-day.md). Every line has a fixed ID (W1, K2 ...).

1. One Level Sequence (Sequencer) per acted moment: camera cuts, character movement, face, music cue.
2. One data table row per line: ID, speaker, subtitle text, audio asset. Voice files are named by ID, so a re-recorded line drops in without touching the sequence.
3. A small cutscene player: locks input, shows subtitles in the glass style, pauses, and skips. Skip must apply the same end state as watching (positions, flags, items).
4. Choices end one sequence and start the next; the choice is saved.
5. Faces and lips: choose after the character art is settled. MetaHuman's audio-driven animation is one candidate but its realistic look may clash with the anime target. Unverified.
6. Stand-in figures on the final skeleton, swapped later without re-timing.

## Next steps

1. Owner checks the cloned sample lines; then cast Wren (provisional, not approved), Marta and Tamsin.
2. Once the Unreal project compiles: build the cutscene player and section 1 (the attic) as the first test.
3. Generate all first-day lines, check each against the script by transcription, and mix levels.
