# Talking to people on painted sections (D-069)

A crowd person on a painted section can be talked to when their routines entry names a
`dialogue`. The conversation uses the same engine as the tile-map village: `DialogueRunner` for
the graph and `DialoguePanel` for the screen, so dialogue content written for the village works
here unchanged.

## Data

In a `routines` crowd (`schemas/routines.schema.json`), on the person:

```json
{"id": "barista", "sprite": "vgb.spr.mujer_1", "character": "vgb.chr.test_barista",
 "dialogue": "vgb.dlg.test_barista", "speed": 0, "start": [110, 146], "routine": {...}}
```

- `dialogue`: the dialogue to play. A person without one is background only.
- `character`: the speaker; their `name` string is shown on the panel.
- `start` is the person's feet. A shopkeeper stands behind the counter, with the counter as a
  solid in the painted data, so the player cannot walk round it.

## In the game

- Range: the player's feet within 44 px of the person's feet (`PaintedTalk.RANGE`), or the person's `reach` (24-96 px) when a deep counter needs more: the grocery tendero uses 88 across the long front-to-back counter. Behind a
  counter, the counter's depth must be under that: the café bar puts the barista's feet 24 px
  from a customer at the bar front.
- E, Enter or Space (or the talk button on a phone, which lights up in range) starts the
  conversation. A person in range comes before a sign in reach.
- The camera frames both people above the panel (it may leave the room's edge in small rooms).
  Rooms are drawn at 2x, so when the two frames are too tall together the empty rows above their heads
  may leave the screen, and when that is not enough the view steps back to 1x for the talk. A talk opens
  from every spot where the button lights.
  Both turn to face each other; the person's routine pauses and their facing is restored after.
- A talkable person notices the player at 64 px (or 16 px past their `reach`): they stop, turn and say
  their `greet` line (a text key, optional, shown over their head, at most every 30 s). A walker waits
  6 s for the player to talk, then goes on; someone standing turns back when the player leaves (D-080).
  Background people do none of this, so a greeting tells the player who will talk.
- Esc (or the panel's leave button) ends it.

## Dialogue help (same as the village)

| Help | Keyboard | Phone | Notes |
|---|---|---|---|
| Typed reply matched to intents | type, Enter | panel input | `on_unclear` / `on_unmatched` lead where the dialogue says |
| Hints on input nodes | F1 | hint button | Off by default, saved as the `hints` setting |
| English meaning (D-052) | F2 | English button | Off by default, saved as `english_help`; shows the pack's `en` text for the line, prompt, options and hints |
| Choose from a list instead of typing | Tab | list button | When the input node has a `menu` choice node |

Typed answers are reported to the learner model only where the scene has one; painted sections
do not save progress yet (no save system there).

## Not yet on painted sections

- Encounter, stage and full-screen view nodes: the conversation ends there with a warning.
- Saving (flags set by effects are lost when the scene changes) and autosave on area change.

## Test content

`vgb.dlg.test_barista` (test_only) on `vgb.chr.test_barista`, the barista of the portal café
(`vgb.crowd.cafe`, person `barista`). Uses the test village intents `pdp.int.request_item`
(items: pan, agua), `greet`, `thanks`, `refuse`, `repeat`; a tier 1 hint; a two-option list.
Tests: `game/tests/test_painted_talk.gd`. Screenshots: `tools/godot/capture_talk.gd`.

## Listening and speaking (Deepgram)

- **Voices.** A line or prompt is voiced when its pack holds
  `assets/audio/voice/<locale>/<key>.ogg` (lower case, `-` and `.` as `_`), e.g.
  `content/village_greybox/assets/audio/voice/es_mx/vgb_str_cafe_01_01.ogg`. Each new line plays
  once; a choice or input that repeats the line stays quiet. "Oír" / F3 replays, "Lento" / F4
  plays the recorded slow take in `<locale>/slow/<key>.ogg` (provider `speed` 0.85, a real slower
  reading); a line without one falls back to 0.8 speed with the pitch kept (Voice bus pitch
  shift, sounds processed). Audio is fetched as 24 kHz PCM, resampled once (soxr) to 44.1 kHz,
  the game's output rate, and encoded once (Vorbis q8). Two earlier mistakes made it sound
  digital: mp3 48 kb/s re-encoded to Vorbis 45 kb/s, and 24 kHz files resampled in-game by
  Godot's cubic interpolator (no anti-imaging filter: ~39 dB more hiss above 12.5 kHz). Player reply options are not
  voiced. Make files with `python tools/voice/make_voice_lines.py <dialogue id>` (voice per
  character in `tools/voice/voices.json`: ElevenLabs `elevenlabs:<voice id>` for the cast, Matt
  2026-12-18, or a Deepgram Aura-2 model; cloud sessions authenticate through
  the environment's network secret for api.deepgram.com, elsewhere set `DEEPGRAM_API_KEY`).
  Validator `E_VOICE_KEY`: a voice file must name a string key of that locale.
- **Talk or type.** On touch, walking up to a person shows two buttons, "Hablar" (also signs)
  and "Escribir". Hablar replies by voice: input prompts show a big hold-to-talk mic above the
  panel's right end and the keyboard stays closed. Escribir opens the keyboard as before. A footer
  button ("Escribir" / "Hablar") switches mid-conversation. Reply lists (choice views) show the
  mic too: the heard words pick the closest option (case, accents and punctuation ignored;
  PaintedTalk.pick_option), or ask to say one of the replies; tapping still works. Desktop: E talks, the field is always
  there, and F5 is held to speak.
- **Spoken replies.** Holding the mic (or F5) records; letting go stops after a 0.25 s tail and
  sends it to Deepgram Nova-3 (Spanish). The words heard go to the same matcher as typing and
  are shown as "Te oí: ...". Confidence under 0.55, or nothing heard, routes to `on_unclear`
  (never a penalty). Nothing is stored; the recording is sent and dropped.
- **Android mic.** On Android, speech is recorded with Android's own MediaRecorder (AndroidMic,
  via JavaClassWrapper + AndroidRuntime), pinned to the built-in mic, AAC .m4a sent as audio/mp4.
  Godot's mic stream could pull Bluetooth earbuds into call mode (phone-quality game audio, and
  a "play" that started Spotify when the mic closed; Matt plays with earbuds). Falls back to the
  Godot mic stream if the Android recorder fails.
- **Audio claim (Android).** Autoload AndroidAudioClaim takes audio focus (other music pauses)
  and holds an active "playing" MediaSession so earbud play/pause buttons reach the game and are
  ignored instead of starting Spotify. Released in the background, claimed again on resume.
- **Key.** The first mic hold without a key turns the field into a key prompt; the pasted key is
  kept in `user://voice.cfg` on that device only. Android needs the RECORD_AUDIO and INTERNET
  permissions (export presets) and `audio/driver/enable_input`.
