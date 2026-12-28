# Voiced cutscenes: findings and plan

Snapshot 2026-12-28. PROPOSED unless marked. Nothing here is built. The owner asked for voiced cutscenes (D039).

## Voice options

Terms can change: read the model card or licence before shipping.

| Option | Cost and licence | Emotion | How natural (published evidence, nobody has listened here) |
|---|---|---|---|
| [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) (**recommended**) | Free, Apache-2.0 | Directed with written instructions; designs new voices from a description | No independent listening score found. Praise in blogs is not measured data |
| [Kokoro 82M](https://huggingface.co/hexgrad/Kokoro-82M) | Free, Apache-2.0 | No emotion control, fixed voices | Does well in public blind votes for its size ([comparison](https://aivideosensei.com/compare/kokoro-vs-chatterbox-vs-xtts)) |
| Chatterbox | Free, MIT | One "exaggeration" setting | Preferred over ElevenLabs by 63.75% in a test its own maker commissioned. Reported unmaintained since August 2026 ([source](https://demodokos.com/blog/free-local-tts-qwen3-chatterbox-kokoro)) |
| ElevenLabs | Paid. Free tier has no commercial licence; paid from about $5 to $6 a month (secondary sources disagree) ([source](https://dupple.com/learn/is-elevenlabs-free)) | Strong | Not assessed here. Needs the owner's yes for signing up and paying |

Do not use F5-TTS weights or XTTS-v2: both are non-commercial. Do not imitate a real person's voice. Voice actors remain the best-sounding paid route and were not priced.

## Audition

Four takes made with `tools/voices/audition.py` (voice descriptions are in the script). They are in the project's shared files under `voice-samples/`, not in git. Wording was not checked by ear.

- Mira (mira-1, mira-2): "She asked me to come with her and I said in a minute..."
- Cael (cael-1, cael-2): "I wrote down the time..." (line A5)

Owner's verdict (CONFIRMED, 2026-12-28 19:14 UTC):

- **Cael: cael-1 is chosen.** Reference clip: `art-source/voices/cael-reference.wav`.
- **Mira: mira-1 and mira-2 rejected**, "a little too kid ish". Three adult takes followed (mira-3, mira-4, mira-5; `tools/voices/audition_mira_adult.py`), lower and steadier. Waiting for a pick.

After a pick: keep one short clip of the chosen take as that character's reference, so later lines stay the same voice. VoiceDesign makes a new voice on each call, so generate the other lines with Qwen3-TTS Base (voice cloning from that synthetic clip). This step is untried.

## Cutscene plan (Unreal)

The script is [../story/first-day.md](../story/first-day.md). Every line has a fixed ID (W1, K2 ...).

1. One Level Sequence (Sequencer) per acted moment: camera cuts, character movement, face, music cue.
2. One data table row per line: ID, speaker, subtitle text, audio asset. Voice files are named by ID, so a re-recorded line drops in without touching the sequence.
3. A small cutscene player: locks input, shows subtitles in the glass style, pauses, and skips. Skip must apply the same end state as watching (positions, flags, items).
4. Choices end one sequence and start the next; the choice is saved.
5. Faces and lips: choose after the character art is settled. MetaHuman's audio-driven animation is one candidate but its realistic look may clash with the anime target. Unverified.
6. Stand-in figures on the final skeleton, swapped later without re-timing.

## Next steps

1. Owner picks a Mira take (Cael is settled); then cast Wren (provisional, not approved), Marta and Tamsin.
2. Once the Unreal project compiles: build the cutscene player and section 1 (the attic) as the first test.
3. Generate all first-day lines, check each against the script by transcription, and mix levels.
