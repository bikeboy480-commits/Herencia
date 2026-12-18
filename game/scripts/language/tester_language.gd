## Tester English switch (D-050). Test builds only: lets a playtester who does not read
## Spanish yet see English for every menu label, engine notice and content line, so they can
## check behaviour. Never in shipped builds: `available()` is false outside debug builds, and
## the switch is off by default.
##
## Content text comes from each pack's `strings/en.json` (ContentRegistry.text). Engine UI text
## comes from EN below, keyed by the Spanish stand-in label (D-018 will replace both with a UI
## strings table). Anything without English shows MISSING before the Spanish, so a missing gloss
## is visible in play instead of silently staying Spanish.
##
## Typed input is unaffected: the player still types Spanish and matching is unchanged.
##
## Player menu language (D-051, all builds): EN is also the player-facing English UI table.
## Menus start in English (beginner onramp, HQ issue 9 comment 7597489454); the player may
## switch them to Spanish in the pause menu (`menus_spanish`). That setting covers engine
## labels only, never content: dialogue shows its authored locale (D-047).
class_name TesterLanguage
extends RefCounted

const MISSING := "[no EN] "

## Engine UI stand-ins (Spanish) -> English. tools/check_tester_language.py (CI) checks that
## every literal passed to ui() in game/ has an entry here.
const EN := {
	# Dialogue panel
	"Escribe en español...": "Type in Spanish...",
	"Decir": "Say",
	"Salir": "Leave",
	"Elegir": "Choose",
	"Pistas: sí": "Hints: on",
	"Pistas: no": "Hints: off",
	"Pista: ": "Hint: ",
	"E: seguir": "E: continue",
	"↑↓: elegir   E: aceptar": "Up/Down: choose   E: accept",
	"   F1: ocultar pistas": "   F1: hide hints",
	"   F1: pistas": "   F1: hints",
	"Enter: decir": "Enter: say",
	"   Esc: salir": "   Esc: leave",
	"Toca para seguir": "Tap to continue",
	"Toca una respuesta y tócala otra vez para decirla": "Tap a reply, then tap it again to say it",
	"Toca el campo para escribir": "Tap the field to type",
	"Inglés: sí": "English: on",
	"Inglés: no": "English: off",
	"   F2: inglés": "   F2: English",
	"Oír": "Hear",
	"Lento": "Slow",
	"Escribir": "Type",
	"   F3: oír  F4: lento": "   F3: hear  F4: slow",
	"   F5 (mantén): hablar": "   F5 (hold): speak",
	"Mantén el micro y habla": "Hold the mic and speak",
	"Mantén el micro y di una respuesta, o tócala": "Hold the mic and say a reply, or tap it",
	". Di una de las respuestas.": ". Say one of the replies.",
	"Te escucho... suelta para enviar": "I'm listening... let go to send",
	"Entendiendo...": "Understanding...",
	"Te oí: ": "I heard: ",
	"No te oí bien. Inténtalo otra vez.": "I didn't catch that. Try again.",
	"Sin conexión con el servicio de voz.": "Can't reach the voice service.",
	"La clave de Deepgram no funciona.": "The Deepgram key doesn't work.",
	"Permite el micrófono y vuelve a mantener el botón.": "Allow the microphone and hold the button again.",
	"Pega tu clave de Deepgram y pulsa Decir": "Paste your Deepgram key and press Say",
	"Clave guardada. Mantén el micro para hablar.": "Key saved. Hold the mic to speak.",
	"Esa clave no parece válida.": "That key doesn't look right.",
	# Encounters
	"Observar": "Observe",
	"Escuchar": "Listen",
	"Preguntar": "Ask",
	"Hablar": "Talk",
	"Persuadir": "Persuade",
	"Calmar": "Calm",
	"Aclarar": "Clarify",
	"Defender": "Defend",
	"Usar objeto": "Use item",
	"Retirarse": "Withdraw",
	"Tensión": "Tension",
	"Entendimiento": "Understanding",
	"Lucidez": "Lucidity",
	"¿Qué haces?": "What do you do?",
	"Di algo en español.": "Say something in Spanish.",
	"No notas nada nuevo.": "You notice nothing new.",
	"No pasa nada.": "Nothing happens.",
	"Te alejas con calma.": "You calmly step away.",
	"La tensión es demasiada. Te alejas.": "The tension is too much. You step away.",
	"El encuentro termina.": "The encounter ends.",
	"Despiertas.": "You wake up.",
	# Field Guide
	"Guía de campo": "Field Guide",
	"Cerrar": "Close",
	"Aún no hay entradas.": "No entries yet.",
	"Relato original": "Original account",
	"Lo que encontré": "What I found",
	"Lo que ahora pienso": "What I think now",
	"Hábitat": "Habitat",
	"Aspecto": "Appearance",
	"Comportamiento": "Behavior",
	"Dieta": "Diet",
	"Cómo acercarse": "How to approach",
	"Ecología": "Ecology",
	"Otro": "Other",
	"Fauna": "Fauna",
	"Flora": "Flora",
	"Hongos": "Fungi",
	"Lugar": "Place",
	" (en duda y apoyado)": " (disputed and supported)",
	" (en duda)": " (disputed)",
	" (apoyado)": " (supported)",
	" (contradice el relato)": " (contradicts the account)",
	" (apoya el relato)": " (supports the account)",
	"  (%d por descubrir)": "  (%d to discover)",
	"Ilustraciones: %d": "Illustrations: %d",
	# Readable view
	"E / toca: continuar": "E / tap: continue",
	# Pause menu and world
	"Menú": "Menu",
	"sí": "on",
	"no": "off",
	"Pistas: %s": "Hints: %s",
	"Letra grande: %s": "Large text: %s",
	"Autocorrección del teclado: %s": "Keyboard autocorrect: %s",
	"Música: %d%%": "Music: %d%%",
	"Efectos: %d%%": "Sound effects: %d%%",
	"Controles táctiles: %s": "Touch controls: %s",
	"Datos de prueba: %s": "Test data: %s",
	" (%d con novedades)": " (%d with news)",
	"Guardar partida": "Save game",
	"Cargar partida": "Load game",
	"Cargar partida (vacío)": "Load game (empty)",
	"Reiniciar el pueblo": "Reset the village",
	"Volver": "Back",
	"Autoguardado": "Autosave",
	"Ranura %s": "Slot %s",
	" (vacía)": " (empty)",
	"Partida guardada": "Game saved",
	"No se pudo guardar": "Could not save",
	"Partida cargada": "Game loaded",
	"No se pudo cargar": "Could not load",
	"Acércate para hablar": "Move closer to talk",
	"Acércate para mirar": "Move closer to look",
}

## The switch. Read through active(); set from UiSettings "tester_english".
static var english := false
## Player setting (D-051): engine labels in Spanish instead of the default English.
static var menus_spanish := false
## Tests only: behave like a release export (the tester switch is neither offered nor honoured).
static var simulate_release := false


## True in test (debug) builds only. Release exports never offer or honour the switch.
static func available() -> bool:
	return OS.is_debug_build() and not simulate_release


static func active() -> bool:
	return english and available()


## Engine UI text. English by default (D-051) and always while the tester switch is on; the
## Spanish stand-in when the player chose Spanish menus. A label without English is marked
## only for testers; players get the Spanish rather than a marker.
static func ui(es: String) -> String:
	if active():
		return str(EN[es]) if EN.has(es) else MISSING + es
	if menus_spanish:
		return es
	return str(EN.get(es, es))


## Pause menu label for the player's menu language row, written in the language it shows.
static func menu_language_label() -> String:
	return "Menús: español" if menus_spanish else "Menus: English"


## Pause menu label for the switch itself. Always English: it is for testers who need it.
static func menu_label() -> String:
	return "Tester English: %s" % ("on" if english else "off")
