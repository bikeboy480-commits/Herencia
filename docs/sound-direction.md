# Sound direction

Source: Matt's Sound Direction Brief (2026-12-04), built from his listening library. This is the reference for all Herencia music and sound effects. Spoiler-free: it describes sound only.

Status: direction approved as a brief. Matt decided (2026-12-05) that final music is full, high-resolution music made with Suno instead of SNES-style sound; the SFX stay retro. Instruments, moods, tempos, keys and the hard no's below still apply to music; the retro treatment in section 3 now applies to SFX only. Until Suno tracks are imported, the game plays generated placeholders (see "Engine implementation" and "Final music from Suno" below).

Reference tracks describe mood and arrangement only. Nothing may be sampled, copied or closely imitated from them.

## 1. Taste summary

- **Genres:** indie folk, Americana, alt-country and bluegrass; baroque and chamber pop; 80s new wave, synthpop and jangle pop; quirky literate art pop; non-English pop (easy crossing of languages); a little disco and groove.
- **Instruments:** fingerpicked and strummed acoustic guitar; bluegrass strings and group harmonies; brass and accordion as color, not bombast; chamber-style strings; analog-style synths and handclaps.
- **Tempos:** median about 114 BPM, most between 95 and 125. Ballads 60 to 85. Fast songs are rare and short. Songs average 3.7 minutes.
- **Moods:** bittersweet and sincere, warm, a little wry, never melodramatic; sad words over bright arrangements. Mid valence, mid energy, mostly major keys.
- **Avoid:** aggression, hype, epic bombast, showing off (full list in section 6).

## 2. Overall sonic identity

A handmade inheritance: an SNES-era sampled palette built from Mexican folk instruments, played with the intimate, bittersweet warmth of indie folk. Roughly 60% Mexican tradition, 40% retro-game craft.

- Son jarocho strum and requinto leads are the backbone. Bolero for tender moments. Cumbia for towns and shops.
- Pulse-wave counter-melodies and chip percussion supply the retro structure.
- Mariachi trumpets and norteño accordion sparingly, as seasoning.
- **Recurring father's theme:** a short 4 to 5 note motif, introduced on solo harmonica or requinto in the title, then reworked in every cue.
- **Musical inheritance:** early areas lean generic and chippy; later areas open up with richer Mexican instrumentation as the player's understanding grows.
- **No sung lyrics in gameplay loops**, since words compete with the Spanish text on screen. Sung Spanish only for the title and ending.

## 3. Production style

Original brief: hybrid SNES-style sampled acoustic instruments with sparing chip color. Since 2026-12-05 this retro treatment applies to SFX and placeholders only; final music is full-fidelity (see "Final music from Suno").

- **Core palette:** nylon and steel guitar, jarana, requinto, harp, accordion, upright or guitarrón-style bass, güiro, shaker, cajón, zapateado foot stomps, marimba, trumpet duo, small violin section.
- **Retro treatment:** low-pass around 14 kHz, 32 kHz sample feel, short SNES-style echo or small-room reverb, slightly crunchy 16-bit edge.
- **Chip accents:** NES pulse (25% duty) for encounter counter-melodies, triangle for town bass, Game Boy-style wave channel for warmth in the night theme. Optional YM2612-style FM for victory brass stabs.
- **Tools (suggested):** Furnace Tracker or FamiTracker for chip layers; a DAW for sampled instruments (Plogue chipsynth or Dexed for plugin chips).
- **Authenticity:** consider having a Mexican musician record or review the jarana, requinto and bolero parts.
- **Delivery:** loops 60 to 120 s, A/B sections, loop point on a bar line, no fade-outs. Stingers 3 to 8 s. OGG Vorbis about 160 kbps, keep stems for layering.

## 4. Music cues

Keys fit the guitar chord set G, C, D, A, E, Am, Em, Dm, so ideas can be sketched on guitar or C harmonica.

| Cue ID | Cue | BPM | Key / chords | Lead instruments | Mood | Reference tracks (mood only) | Loop |
|---|---|---|---|---|---|---|---|
| `mus.title` | Title and menu | 76 | C major from A minor (Am-C-G-Em) | Solo harmonica or requinto over fingerpicked nylon, soft string pad | Nostalgic, tender, hopeful | "Hasta la Raíz" (Natalia Lafourcade), "The Night We Met" (Lord Huron) | About 90 s; menu is a quieter stripped reprise |
| `mus.village` | Village and town | 100 | G major | Cumbia pulse, accordion-style reed, nylon guitar, güiro, bouncy triangle bass | Cheerful, lived-in, a little nostalgic | "Santa Fe" (Beirut), "Sunflower" (Vampire Weekend) | 32 bars (77 s) |
| `mus.overworld` | Overworld travel | 112 | D major, Mixolydian feel with a C chord | Jarana strum, pulse-wave counter-melody, norteño accordion hints, bajo sexto-style bass | Open road, forward motion, wistful | "Jamestown Ferry" (Charley Crockett), "Heavy Foot" (Mon Rovîa), mood of "Sleeping on the Blacktop" (Colter Wall) | 48 bars (100 s) |
| `mus.shop` | Shop | 96 | C major | Marimba or nylon guitar, light güiro, plucky bass | Relaxed, wry, a little haggling energy | "Lightenup" (Parcels), "Mushaboom" (Feist) | 24 bars (60 s) |
| `mus.conversation` | Conversation | 84 | E minor drifting to G (Em-C-G-D) | Soft nylon guitar, sparse requinto that never competes with the text; optional strings and harmonica layer for memories of the father | Curious, gentle | "Never-Ending Summer" (Wes Reeve), "Steamboat" (Adrianne Lenker) | 32 bars (90 s) |
| `mus.encounter` | Creature encounter | 152 | E minor (Em-D-C-Am) | Pulse-wave arpeggios, zapateado stomps, fast jarana strum, short trumpet stabs | Playful urgency, not scary | "Gold Lion" (Yeah Yeah Yeahs), "Play Destroy" (Poppy and Grimes) | 32 bars (50 s) |
| `mus.victory` | Victory | 126 | G major | Trumpet duo, accordion, bright strummed guitar, chip sparkle | Triumphant but warm | "This Is the Day" (The The), "Carried Away" (Passion Pit) | Stinger 4 to 6 s, plus a 20 s results jingle |
| `mus.failure` | Failure and retry | 70 | D minor to A minor | Short descending requinto sigh, muted guitar thud, optional soft choral "oh" | Gentle "try again", not punishing | "Fire" (Waxahatchee), "Chicago - Live" (The Staves) | Stinger 3 to 4 s, then straight back to retry |
| `mus.night` | Calm night and rest | 68 | C major | Slow bolero rhythm, fingerpicked nylon, soft requinto in sixths, faint crickets, optional harmonica | Tender, safe, a little aching | "Billy" (Anna Bates), "Noam" (Maya Isacowitz) | 32 bars (110 s) |

## 5. Sound effects feel

Warm and soft with a little 16-bit crunch, short, and quiet enough for thousands of repeats.

| Cue ID | Sound | Feel |
|---|---|---|
| `sfx.step.dirt`, `sfx.step.stone` | Footsteps | Soft wooden taps, 2 to 3 pitch-varied variants, slightly different on dirt and stone, low-passed, never clicky |
| `sfx.ui.cursor` | Menu cursor | Bright, short plucked-string or marimba tick, under 80 ms |
| `sfx.ui.confirm` | Menu confirm | Warm rising two-note jarana pluck |
| `sfx.type.key`, `sfx.type.accent` | Typing letters | Soft, slightly crunchy key ticks pitched to a pentatonic scale, so a typed word makes a tiny melody; accented letters (á, é, ñ) get a gentle bell; very quiet |
| `sfx.answer.correct` | Correct answer | Bright, warm upward guitar strum with a bell on top |
| `sfx.answer.wrong` | Wrong answer | Soft low "bonk" or muted string thud, no buzzer, so retrying feels safe |
| `sfx.hit` | Hits | Crunchy noise-channel snap with a woodblock thwack, short and punchy but not harsh |
| `sfx.coin` | Coins | Bright two-note triangle or small-bell "ching", metallic but not shrill |
| `sfx.door` | Door | Short wooden creak and latch, warm and low-passed |

Engine additions (not in the brief, same feel): `sfx.ui.cancel` (falling two-note pluck when a conversation closes), `sfx.answer.unclear` (soft two-note "hm?" when a reply is uncertain, never a penalty), `sfx.encounter.start` (short rising pulse arpeggio and stomp).

## 6. Hard no's

Inferred from gaps in the library; Matt may edit.

- Aggression and menace: no metal, screamed vocals, distorted guitar walls or grimdark tone.
- EDM and trap: no drops, wobble bass, riser-and-impact sequences or trap hi-hat rolls.
- Epic orchestral bombast: no trailer drums, huge brass swells or heroic choirs.
- Mariachi cartoon tropes: no constant maracas or "fiesta" clichés. Tradition should feel real and intimate.
- Harsh chip leads: no long, shrill square-wave leads.
- Overproduced radio pop: nothing polished, autotuned or generic.
- Lyrics in gameplay loops, especially English.
- Tiny loops: no 8-bar loops repeating dozens of times.
- Ambient drone pads as the main texture; ironic or meme-style musical jokes.
- Harsh error sounds: no buzzers or alarm tones for wrong answers.

## Engine implementation

Decision record: DECISIONS.md D-020.

- **Cue table:** `game/config/audio.json`. Every sound is addressed by a stable cue ID (`mus.*`, `sfx.*`); code never names a file. Replacing a placeholder with final audio means changing the `stream` path (or dropping a new file at the same path), nothing else.
- **Contexts:** `contexts.areas` maps an area ID to its music, `contexts.dialogues` gives a dialogue its own music (the shop), `conversation` and `encounter` are the defaults, `victory` and `failure` are stingers chosen by `victory_when` against an encounter outcome's `result`.
- **AudioDirector** (`game/scripts/audio/audio_director.gd`): crossfades music (`crossfade_s`), resumes a looped cue where it left off within `resume_window_s`, ducks music under stingers, plays SFX on a voice pool with per-cue pitch jitter, maps ground surfaces to footstep cues and typed letters to pentatonic pitches.
- **Buses:** Master, Music, SFX (`game/default_bus_layout.tres`). Volumes are saved to `user://settings.cfg`.
- **Placeholders:** `tools/audio/generate_placeholders.py` synthesizes every file in `game/assets/audio/placeholder/` from code (additive and FM synthesis, filtered noise, chip waveforms), following sections 2 to 5. No samples, no recordings. The motif is an original placeholder (scale degrees 5, 8, 7, 6, 3) used in the title, village, overworld, shop, conversation, encounter, night and victory cues. Placeholder loops are 16 bars (25 to 56 s), shorter than the 60 to 120 s target for final music.
- **Testing village:** village music, shop music in the shop conversation, conversation music for the other characters, encounter music for the creatures with a victory or failure stinger on the outcome, footsteps (grass uses dirt, the path uses stone), cursor, confirm, close, typing, correct, unclear and wrong replies, coins. M and N step music and SFX volume, J steps through every music cue (F-keys clash with editor shortcuts).
- **Later:** content-pack music references (areas and dialogues naming cues) once maps have a schema; AudioStreamInteractive or synchronized stems when final music has stems; title, night and overworld cues get wired when those scenes exist.

## Final music from Suno

Decision record: DECISIONS.md D-021.

- **Prompts:** one ready-to-paste Suno style prompt per `mus.*` cue, with target lengths, in Matt's prompt sheet (a Claude doc: https://claude.ai/artifact/V4DnmUaeUNHzWVwyRv7AR5). Instrumental only, no artist or song names in prompts.
- **Import:** `python tools/audio/import_music.py mus.village=<file> ...`, or drop files named `mus.<cue>.<ext>` into `game/assets/audio/incoming/` (git-ignored) and run it with no arguments. It trims silence, finds a loop of whole 4-bar phrases (at least 16 bars) inside the cue's target length where the music repeats best, makes the seam continuous with a 60 ms equal-power crossfade (no fade-out), cuts stingers to 3 to 8 s ending on the quietest moment, levels to -16 LUFS with a soft ceiling near -1 dBFS, writes OGG Vorbis (q6, 44.1 kHz stereo) to `game/assets/audio/music/`, and updates the cue's `stream` and exact `bpm` in `game/config/audio.json`. `--dry-run` reports without writing. Needs numpy and ffmpeg.
- **Placeholders** stay in `game/assets/audio/placeholder/`; pointing a cue back at its placeholder undoes an import.
- **Rights:** Suno's paid plans generally grant ownership and commercial use of songs made while subscribed; free-plan songs are non-commercial. Since September 2026 downloads are capped per month by plan. Matt should check his plan's current terms before release (Suno help: https://help.suno.com/en/articles/2416769, https://help.suno.com/en/articles/13614785).
- **Recurring theme:** Suno cannot guarantee one motif across separate songs. Options: reuse the title cue through Suno's Cover or Persona features, or have a composer add it later.
