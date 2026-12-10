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


## True in test (debug) builds only. Release exports never offer or honour the switch.
static func available() -> bool:
	return OS.is_debug_build()


static func active() -> bool:
	return english and available()


## Engine UI text: `es` as is, or its English while the switch is on.
static func ui(es: String) -> String:
	if not active():
		return es
	return str(EN[es]) if EN.has(es) else MISSING + es


## Pause menu label for the switch itself. Always English: it is for testers who need it.
static func menu_label() -> String:
	return "Tester English: %s" % ("on" if english else "off")
