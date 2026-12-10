# Sound direction

Source: Matt's Sound Direction Brief (2026-12-04), redrafted 2026-12-10 (D-053) from Matt's Spotify saves since December 2022 and his verdicts on a Spanish-language listening list ([docs/music/listening-list.md](music/listening-list.md), data in [docs/music/taste-matrix.csv](music/taste-matrix.csv)). This is the reference for all Herencia music and sound effects. Spoiler-free: it describes sound only.

Status: approved by Matt (2026-12-10). Production music is still deferred until the story is mostly complete (Matt, 2026-12-05). Everything in the game today is a generated placeholder (see "Engine implementation" below).

Reference tracks describe mood and arrangement only. Nothing may be sampled, copied or closely imitated from them.

## 1. Taste summary

From 158 tracks Matt saved between December 2022 and November 2026, plus the tracks he added by hand.

- **Genres:** led by Americana, alt-country, bluegrass and newgrass, folk and indie folk. Second tier: art pop and indie pop, synthpop and new wave, a little disco and French house. Non-English pop crosses languages easily (French above all).
- **Recurring artists:** Anna Bates, John Prine, Sierra Ferrell, Waxahatchee, Houndmouth, Angie McMahon, Mon Rovîa, Rubblebucket, AURORA, Perfume Genius.
- **Spanish-language touchstones (Matt's own):** Natalia Lafourcade "Hasta la Raíz", Ana Tijoux "1977", Rosalía "La Perla" and "Berghain" (*LUX*).
- **Numbers:** median 116 BPM (middle half 100 to 136), mid energy (0.60), mid valence (0.55), 75% major keys, acousticness 0.25. Produced records with acoustic hearts, not raw field recordings. Almost all vocal, so instrumental loops must carry the melody a singer would.
- **Moods:** bittersweet and sincere, warm, a little wry; sad words over bright arrangements.

## 2. Overall sonic identity

**Matt's music, with a Mexican accent.** The core is his own taste: warm indie folk and Americana songcraft, art-pop curiosity, bittersweet sincerity. Mexican and Latin American music gives it an authentic accent the way Natalia Lafourcade, Lila Downs or Silvana Estrada do it: tradition played intimately by modern songwriters, never as costume. There is no fixed ratio.

What the listening tests showed (keeps against cuts):

- **In:** son jarocho strings (jarana, requinto, harp) played intimately; cumbia with an indie lightness (Los Ángeles Azules with Lafourcade, Bomba Estéreo); warm, close bolero (Lafourcade, Chavela Vargas); singer-songwriter Spanish (Drexler, Café Tacvba, Carla Morrison, Devendra Banhart); dusty desert road songs (Lhasa de Sela); psych-soul tone (Chicano Batman); Latin hip-hop and ska groove for energy (Tijoux, Los Fabulosos Cadillacs); chamber-orchestral art pop (Rosalía's *LUX*).
- **Out:** accordion-led norteño and Tex-Mex, traditional mariachi revival, virtuoso guitar showpieces, big dramatic ranchera.

**Story arc.** The music changes as the story does. Early areas sit closest to Matt's home sound: indie folk and Americana with only a hint of Mexican color. As the player's understanding grows, the Mexican accent deepens: son jarocho strings, cumbia rhythm, bolero harmony and Spanish phrasing take more of the arrangement. The late game may open into the chamber-orchestral scale of *LUX* (intimate strings and choir, still no bombast). How this maps onto acts waits for the plot.

**Lyrics:** no sung lyrics in gameplay loops, since words compete with the Spanish text on screen. Sung Spanish only for the title and ending.

**Recurring theme:** deferred. A motif will be designed later (Matt, 2026-12-10).

## 3. Production style

Full-fidelity recorded or generated music, not SNES-style (Matt, 2026-12-05; D-021 and its import tool are in PR 20, not yet merged). Sound effects keep their warm retro feel (section 5).

- **Core palette:** nylon and steel acoustic guitar, jarana, requinto, harp, upright bass, banjo and fiddle color from bluegrass, light percussion (güiro, shaker, cajón, zapateado stomps), marimba, Rhodes and analog synth warmth, small string section, wordless choir for late-game scale.
- **Seasoning only:** accordion, trumpet. A phrase, not a lead.
- **Mix:** warm, close, a little room; nothing glossy or loudness-maximized.
- **Authenticity:** consider having a Mexican musician review the jarana, requinto and bolero parts.
- **Delivery:** loops 60 to 120 s, A/B sections, loop point on a bar line, no fade-outs. Stingers 3 to 8 s. OGG Vorbis about 160 kbps, keep stems for layering (they also allow the story-arc layering above).

## 4. Music cues

BPMs and keys carry over from the first brief; leads and references follow the listening tests. Arc stage is where in the story the cue first matters; every cue can deepen with the arc.

| Cue ID | Cue | BPM | Key / chords | Lead instruments | Mood | Reference tracks (mood only) | Loop |
|---|---|---|---|---|---|---|---|
| `mus.title` | Title and menu | 76 | C major from A minor (Am-C-G-Em) | Fingerpicked nylon guitar, soft requinto line, light strings | Nostalgic, tender, hopeful | "Hasta la Raíz" (Natalia Lafourcade), "Te guardo" (Silvana Estrada) | About 90 s; menu is a quieter stripped reprise |
| `mus.village` | Village and town | 100 | G major | Light cumbia pulse, jarana strum, nylon guitar, güiro, round bass | Cheerful, lived-in, a little nostalgic | "Nunca Es Suficiente" (Los Ángeles Azules ft. Natalia Lafourcade), "Mi Tierra Veracruzana" (Natalia Lafourcade), "La Iguana" (Lila Downs) | 32 bars (77 s) |
| `mus.overworld` | Overworld travel | 112 | D major, Mixolydian feel with a C chord | Strummed acoustic and jarana, twangy electric, warm organ, dusty percussion | Open road, forward motion, wistful | "El Desierto" (Lhasa de Sela), the sound of Chicano Batman ("Itotiani"), "Poder Vivir" (The Mavericks), "Heavy Foot" (Mon Rovîa) | 48 bars (100 s) |
| `mus.shop` | Shop | 96 | C major | Marimba or nylon guitar, light percussion, plucky bass, a touch of synth | Relaxed, wry, a little haggling energy | "Limón y Sal" (Julieta Venegas), "Soy Yo" (Bomba Estéreo), "Normal" (Ximena Sariñana), "Lightenup" (Parcels) | 24 bars (60 s) |
| `mus.conversation` | Conversation | 84 | E minor drifting to G (Em-C-G-D) | Soft nylon guitar, sparse requinto that never competes with the text | Curious, gentle | "Todo Se Transforma" (Jorge Drexler), "Eres" (Café Tacvba), "Quédate Luna" (Devendra Banhart), "Disfruto" (Carla Morrison) | 32 bars (90 s) |
| `mus.encounter` | Creature encounter | 152 | E minor (Em-D-C-Am) | Driving groove bass and drums, fast jarana strum, zapateado stomps, short horn stabs | Playful urgency, not scary | "1977" (Ana Tijoux), "Matador" (Los Fabulosos Cadillacs) | 32 bars (50 s) |
| `mus.victory` | Victory | 126 | G major | Bright strummed guitar, synth sparkle, short horn figure | Triumphant but warm | "Otra Era" (Javiera Mena), "Me Voy" (Julieta Venegas) | Stinger 4 to 6 s, plus a 20 s results jingle |
| `mus.failure` | Failure and retry | 70 | D minor to A minor | Short descending requinto sigh, muted guitar | Gentle "try again", not punishing | "Lo Que Construimos" (Natalia Lafourcade) | Stinger 3 to 4 s, then straight back to retry |
| `mus.night` | Calm night and rest | 68 | C major | Slow bolero rhythm, fingerpicked nylon, soft requinto in sixths, faint crickets | Tender, safe, a little aching | "Tú Sí Sabes Quererme" (Natalia Lafourcade), "La Llorona" (Chavela Vargas), "Billy" (Anna Bates) | 32 bars (110 s) |

Open: where *LUX* ("La Perla", "Berghain") belongs (late-game cues or a future scene).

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

Matt may edit.

- Aggression and menace: no metal, screamed vocals, distorted guitar walls or grimdark tone.
- EDM and trap: no drops, wobble bass, riser-and-impact sequences or trap hi-hat rolls.
- Epic orchestral bombast: no trailer drums, huge brass swells or heroic choirs. Intimate strings and wordless choir are fine (the *LUX* line).
- Mexican costume: no "fiesta" clichés, constant maracas, sombrero tropes or tradition played as a joke.
- Accordion-led norteño or Tex-Mex as a cue's main sound; traditional mariachi revival; big dramatic ranchera.
- Virtuoso showpieces: music that shows off instead of sitting under the game.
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
- **Placeholders:** `tools/audio/generate_placeholders.py` synthesizes every file in `game/assets/audio/placeholder/` from code (additive and FM synthesis, filtered noise, chip waveforms), following the first brief (2026-12-04). No samples, no recordings. The placeholders share an original stand-in motif (scale degrees 5, 8, 7, 6, 3; not a design, the recurring theme is deferred) used in the title, village, overworld, shop, conversation, encounter, night and victory cues. Placeholder loops are 16 bars (25 to 56 s), shorter than the 60 to 120 s target for final music.
- **Testing village:** village music, shop music in the shop conversation, conversation music for the other characters, encounter music for the creatures with a victory or failure stinger on the outcome, footsteps (grass uses dirt, the path uses stone), cursor, confirm, close, typing, correct, unclear and wrong replies, coins. M and N step music and SFX volume, J steps through every music cue (F-keys clash with editor shortcuts).
- **Later:** content-pack music references (areas and dialogues naming cues) once maps have a schema; AudioStreamInteractive or synchronized stems when final music has stems; title, night and overworld cues get wired when those scenes exist.
