/* Bildschema – sidebar panel for Home Assistant (plain web component, no build step). */

const VERSION = "0.0.186";

/* ---------------------------------------------------------------- i18n
 * Swedish is the source language. T(swedishText, ...args) returns English
 * unless Home Assistant's language is Swedish. {0}, {1} … are filled from args. */
let LANG = "en";
const EN = {
  "Rutiner": "Routines",
  "Kalender": "Calendar",
  "Kalendern": "The calendar",
  "Uppläsningstjänsten": "The text-to-speech service",
  "Skärmen \"{0}\"": "The screen \"{0}\"",
  "Rutinen utan tid \"{0}\"": "The untimed routine \"{0}\"",
  "Rutinen \"{0}\"": "The routine \"{0}\"",
  "Rutinerna eller inställningarna använder {0} som inte finns här (kalendrar, tv-apparater, högtalare …).": "The routines or settings use {0} that aren't here (calendars, TVs, speakers …).",
  "en sak": "one thing",
  "{0} saker": "{0} things",
  "Välj ersättare": "Choose replacements",
  "Tv eller högtalare": "TV or speaker",
  "Lampa": "Lamp",
  "Uppläsningstjänst": "Text-to-speech service",
  "– låt stå kvar –": "– leave as it is –",
  "Saknas här": "Missing here",
  "Rutinerna eller inställningarna använder kalendrar, tv-apparater eller högtalare som inte finns här – t.ex. efter en säkerhetskopia från en annan dator. Välj vad som ska användas i stället.": "The routines or settings use calendars, TVs or speakers that aren't here – e.g. after a backup from another computer. Choose what to use instead.",
  "Byt": "Replace",
  "Ta bort dem som är valda för \"Ta bort\" ur rutinerna och inställningarna?": "Remove the ones set to \"Remove\" from the routines and settings?",
  "Bytt.": "Replaced.",
  "Visning": "Display",
  "Ny rutin": "New routine",
  "Inga rutiner ännu.": "No routines yet.",
  "Namn": "Name",
  "Moment": "Steps",
  "Rubrik": "Title",
  "Minuter": "Minutes",
  "+ Lägg till moment": "+ Add step",
  "Totalt {0}": "Total {0}",
  "Spara": "Save",
  "Ångra ändringar": "Undo changes",
  "Ta bort rutin": "Delete routine",
  "Ta bort rutinen \"{0}\"?": "Delete the routine \"{0}\"?",
  "Sparat.": "Saved.",
  "Osparade ändringar": "Unsaved changes",
  "Flytta upp": "Move up",
  "Flytta ner": "Move down",
  "Ta bort": "Remove",
  "Välj bild": "Choose picture",
  "Ingen bild": "No picture",
  "Ladda upp bilder": "Upload pictures",
  "Laddar upp …": "Uploading …",
  "Ta bort bilden från biblioteket? Den tas också bort från alla moment.": "Delete the picture from the library? It is also removed from every step.",
  "Inga bilder ännu – ladda upp några.": "No pictures yet – upload some.",
  "Stäng": "Close",
  "Förhandsvisning": "Preview",
  "Rutinen startar när en händelse i kalendern som heter <b>{0}</b> börjar.": "The routine starts when an event in the calendar called <b>{0}</b> begins.",
  "Rutinen måste ha ett namn.": "The routine needs a name.",
  "– ingen –": "– none –",
  "Inga kalendrar hittades. Lägg till t.ex. Google Kalender under Inställningar → Enheter och tjänster.": "No calendars found. Add e.g. Google Calendar under Settings → Devices & services.",
  "Händelser med samma namn som en rutin visar den rutinen. Rutinen startar när händelsen börjar och momentens längd bestämmer när den slutar. Heldagshändelser används inte.": "Events with the same name as a routine show that routine. The routine starts when the event begins and the steps' lengths decide when it ends. All-day events are not used.",
  "heldag – används inte": "all day – not used",
  "ingen rutin heter så": "no routine has this name",
  "Lägg in i kalendern": "Add to the calendar",
  "Starttid": "Start time",
  "Händelsen är inlagd.": "The event has been added.",
  "Webbservern är igång.": "The web server is running.",
  "Webbservern är inte igång.": "The web server is not running.",
  "Öppna": "Open",
  "Kopiera adress": "Copy address",
  "Kopierat.": "Copied.",
  "Webbserver": "Web server",
  "Port": "Port",
  "Certifikatfil": "Certificate file",
  "Nyckelfil": "Key file",
  "Kräv åtkomstnyckel i adressen": "Require an access key in the address",
  "Utan nyckel kan alla i nätverket som når porten se sidan.": "Without a key, anyone on the network who can reach the port can see the page.",
  "Ny nyckel": "New key",
  "Skapa en ny nyckel? Skärmar med den gamla adressen slutar fungera.": "Make a new key? Displays with the old address stop working.",
  "Utseende": "Appearance",
  "Ångra": "Undo",
  "Julslinga på slottet": "Christmas lights on the castle",
  "Tomteluva på hajen": "Santa hat on the shark",
  "Utan klocka": "Without the clock",
  "Ny tavla": "New board",
  "Vilken sorts tavla?": "Which kind of board?",
  "Akvariets inställningar": "Aquarium settings",
  "Ny plats": "New place",
  "Frysen": "The freezer",
  "{0} fiskar": "{0} fish",
  "{0} fisk": "{0} fish",
  "tom": "empty",
  "i frysen sedan {0}": "frozen since {0}",
  "Återuppliva": "Revive",
  "Avfrosta frysen": "Defrost the freezer",
  "Frysen är tom.": "The freezer is empty.",
  "Avfrosta frysen? De {0} fiskarna i den försvinner för gott.": "Defrost the freezer? The {0} fish in it are gone for good.",
  "Lägg i frysen": "Put in the freezer",
  "Behåll alltid": "Always keep",
  "Behålls alltid (läggs aldrig i frysen av sig själv)": "Always kept (never put in the freezer by itself)",
  "Högst så många fiskar i akvariet (fler: den äldsta läggs i frysen)": "At most this many fish in the aquarium (more: the oldest goes into the freezer)",
  "Slår på …": "Turning on …",
  "Senast": "Last",
  "Återställer …": "Putting back …",
  "Stänger av …": "Turning off …",
  "Arbetar …": "Working …",
  "Ljudsynk": "Sound sync",
  "Hur sent varje mottagare spelar ett ljud. Ljuden startas så mycket tidigare, så att de hörs samtidigt överallt. Tryck på Testa och ändra tills klicken hörs som ett.": "How late each receiver plays a sound. Sounds are started that much earlier, so they are heard at the same time everywhere. Press Test and adjust until the clicks sound as one.",
  "med i testet": "in the test",
  "Testa – klick överallt samtidigt": "Test – a click everywhere at once",
  "Testet spelar på alla skärmars sidor som är öppna och på de högtalare som är med i testet. Spara inställningarna när det låter rätt.": "The test plays on every screen's page that is open and on the speakers in the test. Save the settings when it sounds right.",
  "Ljud spelas direkt när man trycker på dem (ingen spela-knapp)": "Sounds play as soon as they are tapped (no play button)",
  "Admin-fjärrkontroll": "Remote control admin",
  "Får visa och stänga rutiner och tavlor och spela ljud i Fjärrkontrollen, som en administratör – men inte ändra något i panelen.": "May show and close routines and boards and play sounds in the remote control, like an administrator – but not change anything in the panel.",
  "OK": "OK",
  "alla": "all",
  "Skärmarna där tavlan visas enligt kalendern och med \"Visa nu\".": "The screens the board is shown on by the calendar and with \"Show now\".",
  "Moment {0} av {1}": "Step {0} of {1}",
  "Egen inställning": "Own setting",
  "Klocka och rubrik": "Clock and title",
  "Klocka och rubrik med rutiner och tavlor (förval – kan ändras per rutin och tavla)": "Clock and title with routines and boards (default – can be changed per routine and board)",
  "Klockan": "Clock",
  "Rubriken": "Title",
  "Som förvalet": "As the default",
  "för den här sortens tavla": "for this kind of board",
  "ovanpå": "on top",
  "Uppe i mitten": "Top centre",
  "Uppe till vänster": "Top left",
  "Uppe till höger": "Top right",
  "Nere till vänster": "Bottom left",
  "Nere till höger": "Bottom right",
  "Egen plats (resten krymper)": "Own space (the rest gets smaller)",
  "Ovanpå": "On top",
  "Tema": "Theme",
  "Mörkt": "Dark",
  "Ljust": "Light",
  "Visa sekunder på klockan": "Show seconds on the clock",
  "Tona ner avklarade moment": "Dim finished steps",
  "Suddig bakgrund av bilden runt bilderna (\"glas\")": "Blurred background of the picture around the pictures (\"glass\")",
  "Rörliga bilder rör sig även i raden (annars bara i den stora rutan)": "Moving pictures also move in the row (otherwise only in the big box)",
  "Visa momentets totala tid längst ner (t.ex. \"/ 20:00\")": "Show the step's total time at the bottom (e.g. \"/ 20:00\")",
  "Visa rutinen så här många minuter efter att den är klar": "Show the routine this many minutes after it is done",
  "Spara inställningar": "Save settings",
  "Allt är sparat": "Everything is saved",
  "Just nu": "Right now",
  "Startad för hand: <b>{0}</b>": "Started by hand: <b>{0}</b>",
  "Stoppa": "Stop",
  "Ingen rutin är startad för hand. Kalendern styr.": "No routine is started by hand. The calendar is in control.",
  "Bilden kunde inte läsas.": "The picture could not be read.",
  "Förra veckan": "Previous week",
  "Nästa vecka": "Next week",
  "Idag": "Today",
  "v.": "wk",
  "Skapa en rutin med moment först.": "Make a routine with steps first.",
  "Kalendern går inte att lägga in händelser i från Home Assistant. För Google Kalender: ge integrationen läs- och skrivbehörighet.": "Events can't be added to this calendar from Home Assistant. For Google Calendar: give the integration read and write access.",
  "Slutar": "Ends",
  "Upprepa": "Repeat",
  "Upprepas inte": "Does not repeat",
  "Varje dag": "Every day",
  "Lägg in": "Add",
  "Avbryt": "Cancel",
  "I kalendern slutar händelsen {0}, men skärmen följer rutinens längd.": "In the calendar the event ends at {0}, but the display follows the routine's length.",
  "Ta bort denna": "Delete this one",
  "Ta bort denna och kommande": "Delete this and following",
  "Borttagen.": "Deleted.",
  "Varje vardag (mån–fre)": "Every weekday (Mon–Fri)",
  "Varje vecka på {0}": "Every week on {0}",
  "Varannan vecka på {0}": "Every other week on {0}",
  "Varje månad den {0}": "Every month on the {0}",
  "Anpassad …": "Custom …",
  "Var": "Every",
  "dag": "day",
  "dag ": "day(s)",
  "vecka ": "week(s)",
  "månad ": "month(s)",
  "vecka": "week",
  "månad": "month",
  "år": "year",
  "aldrig": "never",
  "ett visst datum": "on a date",
  "efter antal gånger": "after a number of times",
  "varje {0}": "every {0}",
  "varannan {0}": "every other {0}",
  "var {0}:e {1}": "every {0} {1}s",
  "på {0}": "on {0}",
  "den {0}": "on the {0}",
  "{0} gånger": "{0} times",
  "till {0}": "until {0}",
  "Ljud": "Sound",
  "Av": "Off",
  "Uppläsning": "Read aloud",
  "När ett moment börjar": "When a step starts",
  "Innan ett moment slutar": "Before a step ends",
  "När ett moment slutar": "When a step ends",
  "När rutinen är klar": "When the routine is done",
  "sek före": "s before",
  "Lyssna här": "Listen here",
  "Provspela på högtalarna": "Test on the speakers",
  "Skickat till högtalarna.": "Sent to the speakers.",
  "Spela upp på": "Play on",
  "Skärmarnas sidor (webbläsaren)": "The screens' pages (browser)",
  "Inga högtalare hittades i Home Assistant.": "No speakers found in Home Assistant.",
  "utrop": "announce",
  "Musik som spelas pausas och fortsätter efter ljudet.": "Music that is playing pauses and resumes after the sound.",
  "Volym för utrop (0–100, tomt = oförändrad)": "Announcement volume (0–100, empty = unchanged)",
  "Volymen gäller högtalare med utrop, t.ex. Sonos och Music Assistant.": "The volume applies to speakers with announce, e.g. Sonos and Music Assistant.",
  "I uppläsningar kan du använda <code>{moment}</code>, <code>{nasta}</code>, <code>{sekunder}</code> och <code>{rutin}</code>.": "In read-aloud texts you can use <code>{step}</code>, <code>{next}</code>, <code>{seconds}</code> and <code>{routine}</code>.",
  "Välj en uppläsningstjänst under Inställningar (⚙) → Ljud för uppläsning på högtalare.": "Choose a text-to-speech engine under Display → Sound to read aloud on speakers.",
  "Uppläsningstjänst (TTS) för högtalare": "Text-to-speech engine for speakers",
  "På skärmarnas sidor läser webbläsaren själv upp texten. Webbläsare spelar bara ljud efter att någon tryckt på skärmen en gång. I kioskläge (t.ex. Chromium på Raspberry Pi) kan du starta med --autoplay-policy=no-user-gesture-required.": "On the screens' pages the browser reads the text aloud itself. Browsers only play sound after someone has tapped the screen once. In kiosk mode (e.g. Chromium on a Raspberry Pi) you can start with --autoplay-policy=no-user-gesture-required.",
  "Ljudfiler": "Sound files",
  "inbyggt": "built in",
  "AirPlay 2: använd Music Assistant (öppen källkod) eller Apple TV-integrationen för HomePod. Sonos fungerar direkt. Music Assistant hanterar även Chromecast, Snapcast och Squeezebox.": "AirPlay 2: use Music Assistant (open source) or the Apple TV integration for HomePod. Sonos works directly. Music Assistant also handles Chromecast, Snapcast and Squeezebox.",
  "Ta bort ljudet? Rutiner som använder det får \"Pling\" i stället.": "Delete the sound? Routines using it get \"Ding\" instead.",
  "Filen kunde inte läsas.": "The file could not be read.",
  "Nu är det dags för {moment}": "Time for {step}",
  "{sekunder} sekunder kvar av {moment}": "{seconds} seconds left of {step}",
  "{moment} är klart": "{step} is done",
  "Bra jobbat! {rutin} är klar.": "Well done! {routine} is finished.",
  "Svart skärm när ingen rutin visas": "Black screen when no routine is shown",
  "– välj –": "– choose –",
  "MAC-adress för Wake-on-LAN (valfritt)": "MAC address for Wake-on-LAN (optional)",
  "Slå på \"Quick Start+\" och \"Slå på via Wi-Fi\" (eller \"Mobil-tv på\") i tv:ns inställningar så att den kan väckas.": "Turn on \"Quick Start+\" and \"Turn on via Wi-Fi\" (or \"Mobile TV On\") in the TV's settings so it can be woken.",
  "Adress (t.ex. 192.168.1.50)": "Address (e.g. 192.168.1.50)",
  "Användarnamn": "User name",
  "SSH-port": "SSH port",
  "Inloggning": "Sign-in",
  "SSH-nyckel (rekommenderas)": "SSH key (recommended)",
  "Lösenord": "Password",
  "Kör det här en gång på Raspberry Pi:n (som samma användare) så att Home Assistant får logga in:": "Run this once on the Raspberry Pi (as the same user) so Home Assistant may sign in:",
  "Kopiera": "Copy",
  "Väck skärmen (och släck den vid avstängning)": "Wake the screen (and blank it when turning off)",
  "Slå på/stäng av tv:n via HDMI-CEC": "Turn the TV on/off with HDMI-CEC",
  "Raspberry Pi OS med skrivbord och Chromium. För HDMI-CEC behövs paketet cec-utils.": "Raspberry Pi OS with desktop and Chromium. HDMI-CEC needs the cec-utils package.",
  "Aktiv": "Active",
  "Starta": "Start",
  "minuter före rutinen": "minutes before the routine",
  "Visa rutinen innan start": "Show the routine before it starts",
  "minuter före": "minutes before",
  "\"Visa rutinen innan start\": skärmen visar rutinen med nedräkning så länge före start (och startas tidigt nog för det). Annars visar den som när ingen rutin pågår fram till start.": "\"Show the routine before it starts\": the screen shows the routine with a countdown that long before it starts (and is turned on early enough). Otherwise it shows what it shows without a routine until the start.",
  "Stäng av när rutinen är klar (efter visningstiden)": "Turn off when the routine is done (after the display time)",
  "Testa anslutning": "Test connection",
  "Slå på och visa sidan": "Turn on and show the page",
  "Stäng av": "Turn off",
  "Ta bort skärmen?": "Remove the screen?",
  "Klart.": "Done.",
  "Från Home Assistant": "From Home Assistant",
  "Inställningar": "Settings",
  "Hela sidan": "The whole page",
  "Bara tidslinjen (utan klocka och stor ruta)": "Only the timeline (no clock or big box)",
  "Bara aktuellt moment (stora rutan med info)": "Only the current step (the big box with info)",
  "Skärmar": "Screens",
  "Förval för rutiner": "Default for routines",
  "inga skärmar inställda": "no screens set up",
  "som förvalet": "as the default",
  "inga": "none",
  "Inga skärmar är inställda. Lägg till en LG-tv eller Raspberry Pi under Inställningar (⚙).": "No screens are set up. Add an LG TV or Raspberry Pi under Settings (⚙).",
  "Skärmarna som slås på och visar sidan när rutinen snart börjar.": "The screens that are turned on and show the page when the routine is about to start.",
  "Som förvalet i inställningarna": "As the default in the settings",
  "Visa": "Show",
  "Tv 16:9 (1080p)": "TV 16:9 (1080p)",
  "Tv 16:9 (720p)": "TV 16:9 (720p)",
  "Skärm 16:10": "Screen 16:10",
  "Mobil liggande": "Phone, landscape",
  "Stående surfplatta": "Tablet, portrait",
  "skärmarnas sidor": "the screens' pages",
  "{0} högtalare": "{0} speakers",
  "av": "off",
  "Visa alla mediaspelare (även tv, telefoner, Jellyfin …)": "Show all media players (also TVs, phones, Jellyfin …)",
  "Ansluter till Home Assistant igen …": "Reconnecting to Home Assistant …",
  "Försök nu": "Try now",
  "Anslutningen till Home Assistant bröts": "The connection to Home Assistant was lost",
  "Bildutsnitt": "Picture framing",
  "Starta om Home Assistant för att slutföra uppdateringen.": "Restart Home Assistant to finish the update.",
  "Bildschema {0} är installerat.": "Bildschema {0} is installed.",
  "Spara dina ändringar och ladda om sidan för att få den nya versionen.": "Save your changes and reload the page to get the new version.",
  "Ladda om nu": "Reload now",
  "Panelen är version {0} men Home Assistant kör fortfarande {1}. Det går inte att spara säkert förrän efter omstarten.": "The panel is version {0} but Home Assistant still runs {1}. Saving is not safe until after the restart.",
  "Rörlig bild: den rör sig bara när momentet är aktivt. Övrig tid visas den här bildrutan:": "Moving picture: it only moves while the step is active. The rest of the time this frame is shown:",
  "Bildruta {0} av {1}": "Frame {0} of {1}",
  "Bildutsnitt för \"{0}\"": "Picture framing for \"{0}\"",
  "I raden": "In the row",
  "Stora bilden längst ner": "The big picture at the bottom",
  "Hela bilden": "Whole picture",
  "Återställ": "Reset",
  "Tillbaka": "Back",
  "Media": "Media",
  "Hämtar bilden …": "Fetching the picture …",
  "Inga bilder här.": "No pictures here.",
  "Bilden kopieras in i Bildschema (förminskad), så att skärmarnas sidor kan visa den utan inloggning.": "The picture is copied into Bildschema (shrunk), so the screens' pages can show it without a login.",
  "– byt inte –": "– don't switch –",
  "Vänta lite – förra åtgärden pågår fortfarande.": "Wait a moment – the previous action is still running.",
  "Sparar …": "Saving …",
  "Sparat {0}": "Saved {0}",
  "Inställningarna är sparade.": "The settings are saved.",
  "Arbetar … det kan ta upp till en minut.": "Working … this can take up to a minute.",
  "Som rutinen": "As the routine",
  "Ladda upp ett eget ljudklipp": "Upload your own sound clip",
  "Gäller alla moment. Tryck på högtalaren vid ett moment för att välja annat för just det momentet.": "Applies to all steps. Tap the speaker next to a step to choose something else for just that step.",
  "Ljud för \"{0}\"": "Sound for \"{0}\"",
  "moment {0}": "step {0}",
  "Egna högtalare för det här momentet": "Own speakers for this step",
  "Klar": "Done",
  "Allt som rutinen": "All as the routine",
  "Ljud för det här momentet": "Sound for this step",
  "Uppladdat: {0}": "Uploaded: {0}",
  "Ladda upp": "Upload",
  "Ladda upp ljudklipp": "Upload sound clips",
  "Även på natten": "At night too",
  "Tv:n går tillbaka till appen den visade efteråt. En tv som redan var på lämnas på.": "Afterwards the TV goes back to the app it showed. A TV that was already on is left on.",
  "Volymen noteras innan och ställs tillbaka efteråt, och tv:n går tillbaka till appen den visade. En tv som redan var på lämnas på.": "The volume is noted before and put back afterwards, and the TV goes back to the app it showed. A TV that was already on is left on.",
  "Ingången noteras innan tv:n byter och ställs tillbaka efteråt. En tv som redan var på lämnas på.": "The input is noted before the TV switches and put back afterwards. A TV that was already on is left on.",
  "Volymen kan inte ställas in exakt med den här integrationen{0}.": "The volume cannot be set exactly with this integration{0}.",
  "inaktiv": "inactive",
  "Fäll ihop": "Fold",
  "Lägg till skärm …": "Add screen …",
  "Tv-apparater i Home Assistant": "TVs in Home Assistant",
  "Annat": "Other",
  "Inga fler tv-apparater hittades. Lägg till tv:n i Home Assistant först (LG webOS TV, Android TV Remote/Android Debug Bridge eller Samsung Smart TV).": "No more TVs found. Add the TV to Home Assistant first (LG webOS TV, Android TV Remote/Android Debug Bridge or Samsung Smart TV).",
  "Tv": "TV",
  "Som det ser ut just nu": "As it looks right now",
  "på": "on",
  "Visar tavlan här utan att skärmarna påverkas.": "Shows the board here without affecting the screens.",
  "senaste knapp: {0}": "last key: {0}",
  "Sidan på skärmen hördes senast av för {0} min sedan.": "The page on the screen was last heard from {0} min ago.",
  "helskärm ✓": "full screen ✓",
  "inte helskärm – webbläsarens list tar ca {0} px": "not full screen – the browser's bar takes about {0} px",
  "fyller skärmen": "fills the screen",
  "OK har inte tagits emot av sidan": "the page has not received OK",
  "helskärm begärd": "full screen asked for",
  "webbläsaren nekade helskärm": "the browser refused full screen",
  "webbläsaren saknar helskärm": "the browser has no full screen",
  "ljud på": "sound on",
  "ljud blockerat tills OK/tryck": "sound blocked until OK/tap",
  "ljud: inget spelat än": "sound: nothing played yet",
  "Sidan på skärmen just nu": "The page on the screen now",
  "Visa nu på": "Show now on",
  "Visa nu": "Show now",
  "Visas nu på {0}": "Showing now on {0}",
  "Sluta visa": "Stop showing",
  "Stoppa den här gången": "Stop this time",
  "Pågår enligt kalendern: <b>{0}</b>": "Running from the calendar: <b>{0}</b>",
  "Visas nu.": "Showing now.",
  "Visas inte längre.": "No longer shown.",
  "Klicka i kalendern för att lägga in {0} och välj hur länge den ska visas.": "Click in the calendar to add {0} and choose how long it is shown.",
  "Skapa en tavla till vänster.": "Create a board on the left.",
  "Namnet används också i kalendern: en händelse som heter likadant visar tavlan.": "The name is used in the calendar too: an event with the same name shows the board.",
  "Ta bort tavla": "Delete board",
  "Ge tavlan ett namn först.": "Give the board a name first.",
  "visar en tavla": "shows a board",
  "Sluttid": "End time",
  "Visar tavlan {0}": "Shows the board {0}",
  "Töm fältet": "Clear the field",
  "Tusentalsavgränsare": "Thousands separator",
  "Tavlor": "Boards",
  "Bara tidslinjen": "Timeline only",
  "Bara aktuellt moment": "Current step only",
  "Highscore": "High score",
  "Checklista": "Checklist",
  "Fotovisare": "Photo frame",
  "Kopiera adressen:": "Copy the address:",
  "Datorns egen skärm (HDMI). På: sidan visas och tv:n slås på via HDMI-CEC. Av: bildutgången stängs av (äldre skärmar går i viloläge) och tv:n ställs i viloläge via HDMI-CEC.": "The computer's own screen (HDMI). On: the page is shown and the TV is turned on with HDMI-CEC. Off: the video output is turned off (older screens go to sleep) and the TV is put in standby with HDMI-CEC.",
  "Den här datorn": "This computer",
  "Ljud på datorns egen skärm": "Sound on the computer's own screen",
  "HDMI (skärmen eller tv:n)": "HDMI (the screen or TV)",
  "Hörlursutgången (3,5 mm)": "The headphone socket (3.5 mm)",
  "Uppdaterar … sidan laddas om när det är klart (några minuter).": "Updating … the page loads again when it is done (a few minutes).",
  "Version {0} finns.": "Version {0} is available.",
  "Uppdatera nu": "Update now",
  "Du har den senaste versionen.": "You have the newest version.",
  "Sök efter uppdatering": "Look for updates",
  "Starta om datorn": "Restart the computer",
  "Stäng av datorn": "Turn off the computer",
  "Starta om datorn? Bildschema är borta en eller ett par minuter.": "Restart the computer? Bildschema is away for a minute or two.",
  "Stäng av datorn? Den startar inte igen förrän strömmen kopplas ur och in igen.": "Turn off the computer? It doesn't start again until the power is unplugged and plugged in again.",
  "Datorn stängs av.": "The computer is turning off.",
  "Datorn startar om …": "The computer is restarting …",
  "Visa Bildschema på datorns egen skärm (HDMI)": "Show Bildschema on the computer's own screen (HDMI)",
  "Sidan visas i helskärm på skärmen eller tv:n som sitter i datorn, och styrs under Skärmar som \"HDMI ut\". När den startar visas en QR-kod till inloggningen i två minuter.": "The page is shown full screen on the screen or TV connected to the computer, and is controlled under Screens as \"HDMI out\". When it starts, a QR code to the login page is shown for two minutes.",
  "HDMI ut (den här datorns skärm)": "HDMI out (this computer's screen)",
  "HDMI ut": "HDMI out",
  "Fjärråtkomst (Tailscale)": "Remote access (Tailscale)",
  "Nå Bildschema hemifrån via ditt eget Tailscale-nätverk. Inget öppnas mot internet.": "Reach Bildschema away from home through your own Tailscale network. Nothing is opened to the internet.",
  "Installerar … (en minut eller två)": "Installing … (a minute or two)",
  "Installera Tailscale": "Install Tailscale",
  "Ansluten som {0}": "Connected as {0}",
  "Adressen fungerar på enheter som är inloggade i samma Tailscale-nätverk.": "The address works on devices logged in to the same Tailscale network.",
  "Koppla från": "Disconnect",
  "Logga in i ditt Tailscale-konto och godkänn den här datorn:": "Log in to your Tailscale account and approve this computer:",
  "Väntar på inloggningen …": "Waiting for the login …",
  "Anslut": "Connect",
  "Tv-apparater": "TVs",
  "Inga fler tv-apparater. Lägg till tv:n under Inställningar → Enheter först.": "No more TVs. Add the TV under Settings → Devices first.",
  "Inga högtalare ännu. Lägg till dem under Inställningar → Enheter.": "No speakers yet. Add them under Settings → Devices.",
  "Enheter": "Devices",
  "inte parkopplad": "not paired",
  "MAC-adress (för att väcka)": "MAC address (to wake it)",
  "Parkoppla med PIN": "Pair with PIN",
  "Parkoppla": "Pair",
  "Testa": "Test",
  "Klart!": "Done!",
  "Skriv in koden som visas på {0}:": "Enter the code shown on {0}:",
  "Godkänn anslutningen på {0} (svara med fjärrkontrollen) …": "Allow the connection on {0} (answer with the remote) …",
  "Skicka": "Send",
  "Tv-apparater och högtalare som Bildschema styr. Tillagda enheter kan sedan väljas som skärmar och högtalare, som i Home Assistant.": "TVs and speakers that Bildschema controls. Added devices can then be chosen as screens and speakers, as in Home Assistant.",
  "AirPlay-programmet saknas på datorn – kör sudo bildschema update.": "The AirPlay program is missing on the computer – run sudo bildschema update.",
  "Inga enheter ännu.": "No devices yet.",
  "Söker …": "Searching …",
  "Sök i hemnätverket": "Search the home network",
  "Lägg till tv med adress": "Add a TV by address",
  "Inget nytt hittades. Tv:n måste vara påslagen och i samma nätverk.": "Nothing new was found. The TV has to be on and in the same network.",
  "Typ": "Type",
  "Adress (IP)": "Address (IP)",
  "Enheten är tillagd.": "The device is added.",
  "Enheten är parkopplad.": "The device is paired.",
  "Avstängd eller utom räckhåll": "Off or out of reach",
  "Ta bort \"{0}\" från Bildschema?": "Remove \"{0}\" from Bildschema?",
  "Inga kalendrar ännu. Lägg till en under Inställningar → Kalendrar.": "No calendars yet. Add one under Settings → Calendars.",
  "Kalendrar": "Calendars",
  "Ta bort konto": "Remove account",
  "bara läsning": "read only",
  "Öppna adressen nedan på mobilen eller datorn, logga in med ditt Google-konto och skriv in koden:": "Open the address below on your phone or computer, sign in with your Google account and enter the code:",
  "Väntar på att du godkänner …": "Waiting for you to approve …",
  "Google kräver ett eget projekt i Google Cloud Console med Google Calendar API påslaget och inloggningsuppgifter av typen \"TVs and Limited Input devices\". Se README för steg för steg.": "Google needs a project of your own in Google Cloud Console with the Google Calendar API turned on and credentials of the type \"TVs and Limited Input devices\". See the README for step by step.",
  "Fortsätt": "Continue",
  "Tjänst": "Service",
  "Annan CalDAV-server": "Other CalDAV server",
  "Serverns adress": "Server address",
  "För iCloud: användarnamnet är din Apple-ID-adress, och lösenordet ett appspecifikt lösenord som du skapar på account.apple.com → Inloggning och säkerhet.": "For iCloud: the user name is your Apple ID address, and the password an app-specific password you create at account.apple.com → Sign-In and Security.",
  "För Fastmail: skapa ett applösenord med åtkomst till kalendrar (CalDAV) under Inställningar → Integritet och säkerhet.": "For Fastmail: create an app password with access to calendars (CalDAV) under Settings → Privacy & Security.",
  "Letar efter kalendrar …": "Looking for calendars …",
  "Lägg till": "Add",
  "Kalendrar som är ibockade syns i kalendern och kan väljas för att styra skärmarna.": "Ticked calendars show in the calendar and can be chosen to control the screens.",
  "Inga kalendrar ännu.": "No calendars yet.",
  "Fyll i Client ID och Client secret.": "Fill in Client ID and Client secret.",
  "Google-kontot är tillagt.": "The Google account is added.",
  "Fyll i alla fält.": "Fill in all fields.",
  "Kalendrarna är tillagda.": "The calendars are added.",
  "Ta bort kontot \"{0}\" och dess kalendrar från Bildschema? Själva kalendrarna påverkas inte.": "Remove the account \"{0}\" and its calendars from Bildschema? The calendars themselves are not affected.",
  "Säkerhetskopian är skyddad med lösenord. Ange lösenordet:": "The backup is protected with a password. Enter the password:",
  "Språket gäller Bildschema. Tidszon och tangentbordslayout ändras för hela datorn.": "The language is Bildschema's. Time zone and keyboard layout are changed for the whole computer.",
  "Tangentbordslayout": "Keyboard layout",
  "Tidszon": "Time zone",
  "Språk": "Language",
  "Datorn": "The computer",
  "Logga ut": "Log out",
  "Fjärrkontroll": "Remote control",
  "Fjärrkontroll – användare": "Remote control – users",
  "Nytt lösenord (tomt = oförändrat)": "New password (empty = unchanged)",
  "Behörighet": "Permission",
  "Användare": "User",
  "Administratör": "Administrator",
  "Spara användare": "Save user",
  "Ny användare": "New user",
  "Inga användare ännu.": "No users yet.",
  "Ändra": "Edit",
  "Användaren är sparad.": "The user is saved.",
  "Ta bort användaren \"{0}\"?": "Delete the user \"{0}\"?",
  "Fjärrkontrollen är en webbsida där man bockar av rutiner utan tid och checklistor, på vilken enhet som helst i hemnätverket. Man loggar in med ett av kontona nedan (de är Bildschemas egna, inte Home Assistants). Här i Home Assistant finns samma sak under fliken Fjärrkontroll.": "The remote control is a web page for ticking off untimed routines and checklists, on any device in the home network. You log in with one of the accounts below (Bildschema's own, not Home Assistant's). Here in Home Assistant the same thing is in the Remote control tab.",
  "Inloggningen gäller 90 dagar på varje enhet.": "A login lasts 90 days on each device.",
  "Säkerhetskopia": "Backup",
  "Ladda ner säkerhetskopia": "Download backup",
  "Återställ från fil …": "Restore from file …",
  "Ångra senaste återställning": "Undo the last restore",
  "Innan en återställning sparas en kopia av hur allt såg ut. Den senaste är från {0}.": "Before a restore, a copy of how everything was is saved. The latest is from {0}.",
  "Gör säkerhetskopia …": "Making the backup …",
  "Säkerhetskopian är nedladdad ({0} MB).": "The backup is downloaded ({0} MB).",
  "Säkerhetskopian misslyckades: {0}": "The backup failed: {0}",
  "Ångra den senaste återställningen? Allt i Bildschema går tillbaka till hur det var innan den.": "Undo the last restore? Everything in Bildschema goes back to how it was before it.",
  "Återställer … Bildschema startar om, det tar en stund.": "Restoring … Bildschema restarts, this takes a moment.",
  "Återställt. Sidan laddas om …": "Restored. Reloading the page …",
  "Återställningen misslyckades: {0}": "The restore failed: {0}",
  "Rutiner utan tid": "Untimed routines",
  "Ta bort rutinen utan tid \"{0}\"?": "Delete the untimed routine \"{0}\"?",
  "Ny rutin utan tid": "New untimed routine",
  "Ta bort rutin utan tid": "Delete untimed routine",
  "Avbockning": "Ticking off",
  "{0} moment": "{0} steps",
  "Rutinen utan tid visas när en händelse i kalendern som heter <b>{0}</b> börjar, och ligger kvar tills händelsen slutar.": "The untimed routine is shown when an event in the calendar called <b>{0}</b> begins, and stays until the event ends.",
  "Sök lampa …": "Search lamp …",
  "Så här ser soluppgången ut": "What the sunrise looks like",
  "Ljusstyrka i början": "Brightness at the start",
  "Ljusstyrka till slut": "Brightness at the end",
  "Vitt i början": "White at the start",
  "Vitt till slut": "White at the end",
  "Väckningsljus": "Wake-up light",
  "Välj minst en lampa.": "Choose at least one lamp.",
  "Soluppgång på 30 sekunder, sedan återställs lamporna.": "A 30-second sunrise, then the lamps go back as they were.",
  "Lampor": "Lamps",
  "Inga lampor hittades i Home Assistant.": "No lamps were found in Home Assistant.",
  "Fullt ljus": "Full light",
  "till": "to",
  "varmast": "warmest",
  "Färglampor börjar i rött och går via orange till samma vita ljus": "Colour lamps start red and go via orange to the same white light",
  "Ljus": "Light",
  "På skärmen": "On the screen",
  "Visa båda": "Show both",
  "Visa båda (standard)": "Show both (default)",
  "Visa alla moment (övre delen)": "Show all steps (upper part)",
  "Visa enbart pågående moment (nedre delen)": "Show only the current step (lower part)",
  "80-tal: regnbågsrand": "80s: rainbow stripes",
  "80-tal: text-tv": "80s: teletext",
  "90-tal: Windows 95": "90s: Windows 95",
  "90-tal: Windows 98 mörk": "90s: Windows 98 dark",
  "90-tal: pastellklotter": "90s: pastel scribbles",
  "90-tal: pastellklotter mörkt": "90s: pastel scribbles, dark",
  "Tema på den här skärmen": "Theme on this screen",
  "Som under Utseende": "As under Appearance",
  "Ändra tid": "Change the time",
  "Datum": "Date",
  "Flytta denna": "Move this one",
  "Flytta denna och kommande": "Move this and following",
  "Flytta": "Move",
  "Flyttad.": "Moved.",
  "Google lägger till kalenderns standardaviseringar (t.ex. 10 minuter innan) på nya händelser – Home Assistant kan inte välja bort dem. Vill du inte ha några: öppna Google Kalender → Inställningar → välj kalendern under \"Inställningar för mina kalendrar\" → ta bort aviseringarna under \"Händelseaviseringar\".": "Google adds the calendar's default notifications (e.g. 10 minutes before) to new events – Home Assistant can't leave them out. If you don't want any: open Google Calendar → Settings → choose the calendar under \"Settings for my calendars\" → remove the notifications under \"Event notifications\".",
  "Normal (som förut)": "Normal (as before)",
  "Större": "Larger",
  "Stor": "Large",
  "Störst": "Largest",
  "väckningsljus": "wake-up light",
  "dimning": "dimming",
  "Soluppgången pågår under": "The sunrise lasts",
  "Släck lamporna efter under": "Turn the lamps off afterwards, fading over",
  "Lampor med bara vitt går från varmaste vitt; lampor utan färg ändrar bara ljusstyrkan. Utan \"Släck lamporna\" lyser de kvar när rutinen är klar; med den släcks de när rutinen slutar eller stoppas. Släcker någon lampan under tiden får den vara släckt.": "White-only lamps go from their warmest white; lamps without colour only change brightness. Without \"Turn the lamps off\" they stay on when the routine is done; with it they go off when the routine ends or is stopped. If someone turns a lamp off meanwhile, it stays off.",
  "När momentet": "When the step",
  "börjar": "begins",
  "slutar": "ends",
  "före": "before",
  "efter": "after",
  "rutinens start": "the routine starts",
  "ljusstyrka under": "brightness over",
  "Bara lampor som är tända då dimmas; släckta lampor tänds inte. 0 % = släck.": "Only lamps that are on then are dimmed; lamps that are off are not turned on. 0 % = off.",
  "Dimma ner lampor vid ett moment": "Dim lamps at a step",
  "minuter": "minutes",
  "Prova (30 s)": "Try it (30 s)",
  "Webbsida": "Web page",
  "Akvarium": "Aquarium",
  "Stimfisk": "Schooling fish",
  "Skalär": "Angelfish",
  "Guppy": "Guppy",
  "Diskus": "Discus",
  "Svärdbärare": "Swordtail",
  "Ål": "Eel",
  "Mal": "Catfish",
  "Enfärgad": "Plain",
  "Ränder": "Stripes",
  "Längsrand": "Long stripe",
  "Prickar": "Dots",
  "Fläckar": "Spots",
  "Toning": "Gradient",
  "Tigerränder": "Tiger stripes",
  "Kantade fenor": "Edged fins",
  "Fiskar": "Fish",
  "Fisk": "Fish",
  "Storlek (%)": "Size (%)",
  "Antal": "Number",
  "Senaste fel på sidan": "Last error on the page",
  "– utan detaljer, alltså inte i Bildschemas egna filer (troligen tv:ns webbläsare); sidan laddas inte om för det": "– without details, so not in Bildschema's own files (probably the tv's browser); the page is not reloaded for it",
  "Kroppens färg": "Body colour",
  "Mönstrets färg": "Pattern colour",
  "Fenornas färg": "Fin colour",
  "Annan färg …": "Other colour …",
  "Ålen och malen": "The eel and the catfish",
  "Ålens fart": "The eel's speed",
  "Malens fart": "The catfish's speed",
  "Långsam": "Slow",
  "Snabb": "Fast",
  "Alger på rutan (malen putsar)": "Algae on the glass (the catfish cleans it)",
  "Inga": "None",
  "Lite": "A little",
  "Mycket": "A lot",
  "Slumpa utseendet": "Random looks",
  "+ Lägg till fisk": "+ Add a fish",
  "Ta bort fisken {0}?": "Remove the fish {0}?",
  "väntar – släpps i när akvariet visas": "waiting – dropped in when the aquarium is shown",
  "Slumpa nytt akvarium": "New random aquarium",
  "Nytt utseende på akvariet (växter, stenar, keps, sko, slott)? Fiskarna är kvar.": "A new look for the aquarium (plants, stones, cap, shoe, castle)? The fish stay.",
  "Belysning": "Light",
  "Av: mörkare färger och enklare ritning – mindre jobb för datorn.": "Off: darker colours and simpler drawing – less work for the computer.",
  "Matning var … minut i snitt (0 = aldrig)": "Feeding every … minutes on average (0 = never)",
  "Jakt": "Chasing",
  "Aldrig": "Never",
  "Ibland": "Sometimes",
  "Ofta": "Often",
  "Filter (pump)": "Filter (pump)",
  "Röd text på filtret": "Red text on the filter",
  "Datum (11DEC)": "Date (11DEC)",
  "Klocka": "Clock",
  "Egen text": "Own text",
  "Egen text (högst 6 tecken)": "Own text (at most 6 characters)",
  "Vänster": "Left",
  "Höger": "Right",
  "Ingen": "None",
  "Växter": "Plants",
  "Få": "Few",
  "Normalt": "Normal",
  "Många": "Many",
  "Vattnets färgton": "Colour of the water",
  "Växer till full storlek på … veckor": "Grows to full size in … weeks",
  "Högst så många fiskar syns samtidigt": "At most this many fish at a time",
  "De andra gömmer sig (i kepsen, skon, slottet eller utom synhåll) och turas om.": "The others hide (in the cap, the shoe, the castle or out of sight) and take turns.",
  "Kvalitet": "Quality",
  "Automatisk": "Automatic",
  "Enklare (tv, Raspberry Pi)": "Simpler (TV, Raspberry Pi)",
  "Högsta": "Highest",
  "Keps": "Cap",
  "Gymnastiksko": "Trainer",
  "Sandslott": "Sand castle",
  "Kanelbulle": "Cinnamon bun",
  "Dykare (och haj)": "Diver (and shark)",
  "Kräfta": "Crayfish",
  "Koraller": "Corals",
  "Stenar": "Stones",
  "Varje vecka med 👑 Full pott! på en Läxor-tavla kommer en ny fisk av en ny sort (högst en i veckan). Den släpps i 20 sekunder efter att akvariet börjat visas. Fiskar och växter börjar små och växer. Ingen fisk dör.": "Every week with 👑 Full house! on a homework board a new fish of a new kind comes (at most one a week). It is dropped in 20 seconds after the aquarium starts being shown. Fish and plants start small and grow. No fish dies.",
  "Webbadress": "Web address",
  "Förstoring (%)": "Zoom (%)",
  "Ladda om var … minut (0 = aldrig)": "Reload every … minutes (0 = never)",
  "Sidan fyller hela skärmen. Vissa webbplatser (t.ex. Google och YouTube:s vanliga sidor) tillåter inte att de visas inuti en annan sida och blir då tomma – använd i så fall en inbäddningsadress om webbplatsen har en. Sidor i Home Assistant kräver inloggning och fungerar sällan.": "The page fills the whole screen. Some websites (e.g. Google's and YouTube's normal pages) don't allow being shown inside another page and stay empty – use an embed address if the site has one. Pages in Home Assistant need a sign-in and rarely work.",
  "Enhet (t.ex. p, min, böcker)": "Unit (e.g. pts, min, books)",
  "Ordning": "Order",
  "Högst poäng först": "Highest first",
  "Lägst först (t.ex. tider)": "Lowest first (e.g. times)",
  "Visa antal": "Show how many",
  "Poäng": "Scores",
  "Person": "Person",
  "Poäng kan också ges från automationer: tjänsten bildschema.add_points med tavlans namn, namnet och antal poäng.": "Points can also be given from automations: the bildschema.add_points service with the board's name, the name and the points.",
  "T.ex. Häng av jackan": "E.g. Hang up your coat",
  "Punkt": "Item",
  "Läxor": "Homework",
  "Ämne, t.ex. Matte": "Subject, e.g. Maths",
  "Ämne": "Subject",
  "Delar": "Parts",
  "Ifyllt {0} av {1}": "{0} of {1} filled in",
  "kl": "at",
  "Nollställ nu": "Reset now",
  "Pokaler: {0}": "Trophies: {0}",
  "Ta bort ämnet {0} (även dess pokaler)?": "Remove the subject {0} (and its trophies)?",
  "Töm {0} nu? Ingen pokal ges.": "Empty {0} now? No trophy is given.",
  "raden": "the row",
  "Full pott! {0}": "Full house! {0}",
  "Bocka av genom att trycka på skärmen (pekskärm)": "Tick off by tapping the screen (touch screen)",
  "– aldrig på tv-apparater": "– never on TVs",
  "Delad skärm": "Split screen",
  "Ångra ändringarna sedan du sparade senast?": "Undo the changes since you last saved?",
  "När den börjar": "When it starts",
  "När allt är avbockat": "When everything is ticked off",
  "När tavlan börjar visas": "When the board starts being shown",
  "När ett ämne blir fullt": "When a subject is full",
  "Nu är det dags för {rutin}": "Time for {rutin}",
  "{moment} är klart!": "{moment} is done!",
  "I uppläsningar kan du använda <code>{rutin}</code> (namnet) och <code>{moment}</code> (ämnet).": "In read-outs you can use <code>{rutin}</code> (the name) and <code>{moment}</code> (the subject).",
  "I uppläsningar kan du använda <code>{rutin}</code> (namnet).": "In read-outs you can use <code>{rutin}</code> (the name).",
  "Fjärrkontroll – vad som visas": "Remote control – what is shown",
  "Alltid i Fjärrkontrollen": "Always in the Remote control",
  "Inga checklistor eller läxtavlor ännu.": "No checklists or homework boards yet.",
  "Annars visar Fjärrkontrollen bara det som visas på en skärm just nu (rutiner utan tid som pågår, checklistor och läxor som visas).": "Otherwise the Remote control only shows what is on a screen right now (untimed routines that are on, checklists and homework being shown).",
  "Textstorlek": "Text size",
  "På skärmarna": "On the screens",
  "Tavlor fyller redan skärmen: större text där gör att listan rullar sakta om den inte får plats. Fotovisare och webbsidor har egna inställningar.": "Boards already fill the screen: larger text there makes the list scroll slowly if it doesn't fit. Photo frames and web pages have settings of their own.",
  "Storlek": "Size",
  "rutin utan tid": "untimed routine",
  "hela skärmen": "the whole screen",
  "ensam": "on its own",
  "delad": "split",
  "Bredd": "Width",
  "Höjd": "Height",
  "Bredd ensam": "Width on its own",
  "Höjd ensam": "Height on its own",
  "Bredd i delad skärm": "Width in a split screen",
  "Höjd i delad skärm": "Height in a split screen",
  "100 % = hela skärmen (som förut). Mindre blir centrerat. Gäller inte på mobiler och andra små skärmar.": "100 % = the whole screen (as before). Smaller is centred. Not on phones and other small screens.",
  "Egen storlek till vänster": "Own size on the left",
  "Egen storlek till höger": "Own size on the right",
  "Som inställt för det som visas där (i delad skärm)": "As set for what is shown there (in a split screen)",
  "Vänster (överst på en stående skärm)": "Left (top on an upright screen)",
  "Höger (underst)": "Right (bottom)",
  "Fördelning": "Split",
  "Bara en rutin åt gången kan visas – välj en rutin utan tid eller tavla på andra sidan.": "Only one routine at a time can be shown – choose an untimed routine or a board for the other side.",
  "En rutin (med eller utan tid) syns här när den pågår (annars klockan). Skärmen delas också av sig själv när två saker ska visas samtidigt – det går att stänga av per skärm under Inställningar → Skärmar.": "A routine or untimed routine shows here while it runs (else the clock). The screen is also split by itself when two things are to be shown at the same time – this can be turned off per screen under Settings → Screens.",
  "Dela skärmen när två saker ska visas samtidigt": "Split the screen when two things are to be shown at the same time",
  "(t.ex. en rutin och en rutin utan tid – den som började först till vänster)": "(e.g. a routine and an untimed routine – the one that started first on the left)",
  "Får styras från Fjärrkontrollen av": "May be used from the Remote control by",
  "Fjärrkontrollens webbsida": "the remote control web page",
  "Det finns inga konton som inte är administratörer.": "There are no accounts that aren't administrators.",
  "Administratörer får alltid styra.": "Administrators always may.",
  "Bocka av genom att trycka på skärmen (pekskärmar), här, i Fjärrkontrollen eller från automationer med tjänsten bildschema.check_item.": "Tick off by tapping the screen (touch screens), here, in the Remote control or from automations with the service bildschema.check_item.",
  "Delarna fylls i och tas bort med + och − i Fjärrkontrollen. På vald veckodag och tid töms raden – var den full får ämnet en pokal (🏆, sedan x2, x3 …). Nollställ nu ger ingen pokal. Blir alla ämnen fulla samtidigt ges direkt en 👑 Full pott! – nästa först efter att något ämne tömts.": "Parts are filled in and removed with + and − in the Remote control. On the chosen weekday and time the row is emptied – if it was full, the subject gets a trophy (🏆, then x2, x3 …). Reset now gives no trophy. When every subject is full at the same time, a 👑 Full house! is given at once – the next one only after a subject has been emptied.",
  "Bocka ur alla nu": "Untick all now",
  "Nollställs": "Resets",
  "varje dag kl": "every day at",
  "bara för hand": "only by hand",
  "– ingen mapp –": "– no folder –",
  "Bilder från en mapp i Media": "Pictures from a folder in Media",
  "Sekunder per bild": "Seconds per picture",
  "Även undermappar": "Subfolders too",
  "Långsam zoom och panorering (Ken Burns)": "Slow zoom and pan (Ken Burns)",
  "Blanda ordningen": "Shuffle",
  "Uppladdade bilder": "Uploaded pictures",
  "Bilderna i mappen förminskas automatiskt för skärmen. Nya bilder i mappen kommer med inom några minuter.": "Pictures in the folder are shrunk for the screen automatically. New pictures in the folder are included within a few minutes.",
  "Ta bort tavlan?": "Delete the board?",
  "Släck tavlorna på natten": "Turn the boards off at night",
  "Laddar upp {0} av {1} …": "Uploading {0} of {1} …",
  "Samma som innan rutinen": "Same as before the routine",
  "Ingång efter rutinen": "Input after the routine",
  "Tv (integrationen LG webOS TV)": "TV (LG webOS TV integration)",
  "Tv (Android Debug Bridge eller Android TV Remote)": "TV (Android Debug Bridge or Android TV Remote)",
  "Tv (integrationen Samsung Smart TV)": "TV (Samsung Smart TV integration)",
  "Fungerar med Android TV, Google TV och Fire TV (även Sony, Philips, TCL m.fl.). Tv:n behöver en webbläsare som öppnar webblänkar, t.ex. TV Bro eller Chrome (Fire TV har Silk). Integrationen Android Debug Bridge rekommenderas: med den kan volymen ställas in och webbläsaren stängas. Android TV Remote kan inte ställa en exakt volym.": "Works with Android TV, Google TV and Fire TV (also Sony, Philips, TCL etc.). The TV needs a web browser that opens web links, e.g. TV Bro or Chrome (Fire TV has Silk). The Android Debug Bridge integration is recommended: with it the volume can be set and the browser closed. Android TV Remote cannot set an exact volume.",
  "Home Assistant kan starta tv:ns webbläsare men inte ge den en adress. Ställ därför in webbläsarens startsida på tv:n en gång (Internet → Inställningar → Startsida → Annan) till adressen nedan.": "Home Assistant can start the TV's web browser but cannot give it an address. So set the browser's start page on the TV once (Internet → Settings → Homepage → Other) to the address below.",
  "Tryck OK på tv:n när sidan har öppnats (ger helskärm utan webbläsarens list och slår på ljudet i webbläsaren)": "Press OK on the TV once the page has opened (full screen without the browser's bar, and turns on sound in the browser)",
  "Ställ in volymen under rutinen": "Set the volume during the routine",
  "Ingång och volym noteras innan tv:n byter och ställs tillbaka efteråt, och webbläsaren stängs. En tv som redan var på lämnas på.": "Input and volume are noted before the TV switches and put back afterwards, and the browser is closed. A TV that was already on is left on.",
  " (använd Android Debug Bridge i stället)": " (use Android Debug Bridge instead)",
  "Stäng av när rutinen är klar (om tv:n var avstängd innan)": "Turn off when the routine is over (if the TV was off before)",
  "startar en rutin": "starts a routine",
  "övriga händelser": "other events",
  "Visa vecka {0}": "Show week {0}",
  "Från {0} – visas bara, styr inte skärmarna": "From {0} \u2013 only shown, does not drive the screens",
  "Styr skärmarna": "Drives the screens",
  "Visa även": "Also show",
  "Förra månaden": "Previous month",
  "Nästa månad": "Next month",
  "Vecka": "Week",
  "Månad": "Month",
  "Klicka på en dag för att lägga in {0}.": "Click a day to add {0}.",
  "Klicka i kalendern för att lägga in {0} – du ser direkt när den slutar.": "Click in the calendar to add {0} – you see right away when it ends.",
  "+{0} till": "+{0} more",
  "Kunde inte läsa: {0}": "Could not read: {0}",
  "HTTP (för tv, Raspberry Pi, surfplattor m.m.)": "HTTP (for TV, Raspberry Pi, tablets etc.)",
  "HTTPS-port": "HTTPS port",
  "Läser in …": "Loading …",
  "Kontroll": "Check",
  "DuckDNS-appen är igång": "The DuckDNS app is running",
  "Status: {0}": "Status: {0}",
  "Öppna appen": "Open the app",
  "{0} pekar på Home Assistant ({1})": "{0} points at Home Assistant ({1})",
  "Pekar just nu på {0}. Ändringar hos DuckDNS kan ta några minuter.": "Points at {0} right now. Changes at DuckDNS can take a few minutes.",
  "Namnet går inte att slå upp just nu (DuckDNS nere, eller nyss skapat).": "The name cannot be looked up right now (DuckDNS down, or just created).",
  "Certifikat från Let's Encrypt": "Certificate from Let's Encrypt",
  "Gäller till {0}. Förnyas automatiskt av DuckDNS-appen, och Bildschema läser in det nya själv.": "Valid until {0}. Renewed automatically by the DuckDNS app, and Bildschema loads the new one by itself.",
  "Finns inte ännu.": "Not there yet.",
  "HTTPS är igång på port {0}": "HTTPS is running on port {0}",
  "Den här webbläsaren når https-adressen": "This browser reaches the https address",
  "Testa igen": "Test again",
  "Fungerar bara när du är hemma. Är allt annat grönt spärrar routern troligen namn som pekar på lokala adresser (\"DNS rebind-skydd\"): lägg till {0} som undantag i routern, eller lägg in en lokal DNS-post {0} → {1}.": "Only works when you are at home. If everything else is green, the router probably blocks names that point at local addresses (\"DNS rebind protection\"): add {0} as an exception in the router, or add a local DNS entry {0} → {1}.",
  "Om DuckDNS ligger nere": "If DuckDNS is down",
  "Vad syns utåt? Bara att namnet finns och att det pekar på en lokal adress ({0}) som ingen utanför ditt nät kan nå.": "What is visible from outside? Only that the name exists and that it points at a local address ({0}) that nobody outside your network can reach.",
  "Kontrollerar namn och token hos DuckDNS": "Checking the name and token with DuckDNS",
  "Pekar namnet på Home Assistants lokala adress ({0})": "Pointing the name at Home Assistant's local address ({0})",
  "Installerar DuckDNS-appen": "Installing the DuckDNS app",
  "Ställer in DuckDNS-appen": "Configuring the DuckDNS app",
  "Startar DuckDNS-appen": "Starting the DuckDNS app",
  "Hämtar certifikat från Let's Encrypt (tar oftast 1–3 minuter)": "Fetching a certificate from Let's Encrypt (usually takes 1–3 minutes)",
  "Startar HTTPS på port {0}": "Starting HTTPS on port {0}",
  "Ställer in …": "Setting up …",
  "Inställningen stoppade": "The setup stopped",
  "Öppna DuckDNS-appens logg": "Open the DuckDNS app's log",
  "Den automatiska inställningen kräver Home Assistant OS (eller Supervised), där appar finns. Har du en annan installation: skaffa ett certifikat för ett namn som pekar på HA:s lokala adress, lägg filerna där HA når dem och fyll i sökvägarna under Webbserver → HTTPS.": "The automatic setup needs Home Assistant OS (or Supervised), where apps are available. With another installation: get a certificate for a name that points at HA's local address, put the files where HA can read them and fill in the paths under Web server → HTTPS.",
  "Ställ in på nytt": "Set up again",
  "Så här gör du (tar ett par minuter)": "How to do it (takes a couple of minutes)",
  "Öppna DuckDNS och logga in, t.ex. med ditt Google- eller GitHub-konto.": "Open DuckDNS and sign in, e.g. with your Google or GitHub account.",
  "Hitta på ett namn, skriv det i rutan under \"domains\" och tryck \"add domain\". Bry dig inte om adressen som står där – Bildschema ändrar den.": "Make up a name, type it in the box under \"domains\" and press \"add domain\". Never mind the address shown there – Bildschema changes it.",
  "Namnet": "The name",
  "t.ex. familjen-andersson": "e.g. the-smiths-home",
  "Kopiera din token – den långa raden vid \"token\" överst på sidan – och klistra in här.": "Copy your token – the long line at \"token\" at the top of the page – and paste it here.",
  "Jag godkänner Let's Encrypts <a href=\"https://letsencrypt.org/repository/\" target=\"_blank\" rel=\"noreferrer\">villkor</a> (gratis certifikat).": "I accept Let's Encrypt's <a href=\"https://letsencrypt.org/repository/\" target=\"_blank\" rel=\"noreferrer\">terms</a> (free certificates).",
  "Ersätt nuvarande inställningar i DuckDNS-appen ({0}). Det som använder dem i dag slutar fungera.": "Replace the current settings in the DuckDNS app ({0}). Whatever uses them today stops working.",
  "Tryck på knappen. Bildschema installerar och ställer in DuckDNS-appen, hämtar certifikatet och startar HTTPS.": "Press the button. Bildschema installs and configures the DuckDNS app, fetches the certificate and starts HTTPS.",
  "Ställ in allt automatiskt": "Set it all up automatically",
  "Byt namn eller ställ in på nytt": "Change the name or set up again",
  "Då kan bara https-sidorna påverkas. Gardera dig genom att lägga in en lokal DNS-post i routern: {0} → {1}. Ge också Home Assistant en fast adress i routern (DHCP-reservation). Ändras adressen ändå uppdaterar Bildschema DuckDNS själv.": "Then only the https pages can be affected. Guard against it with a local DNS entry in the router: {0} → {1}. Also give Home Assistant a fixed address in the router (DHCP reservation). If the address changes anyway, Bildschema updates DuckDNS by itself.",
  "En sida som öppnas i valfri webbläsare (surfplatta, mobil, tv). Inget slås på eller av – öppna adressen och tryck en gång för helskärm.": "A page opened in any browser (tablet, phone, TV). Nothing is turned on or off – open the address and tap once for full screen.",
  "Ersätta rutiner, tavlor, inställningar, bilder och ljud med innehållet i \"{0}\"? Konton, inloggningar och nycklar som finns här behålls, och nya i filen läggs till. Det som finns nu sparas först, så att du kan ångra.": "Replace routines, boards, settings, pictures and sounds with the contents of \"{0}\"? Accounts, logins and keys that are here are kept, and new ones in the file are added. What is here now is saved first, so you can undo.",
  "Fyll i ett lösenord.": "Fill in a password.",
  "HTTPS med DuckDNS (för https-sidor)": "HTTPS with DuckDNS (for https pages)",
  "Https-sida (för inbäddning, t.ex. i DAKboard)": "Https page (for embedding, e.g. in DAKboard)",
  "Inbäddade sidor": "Embedded pages",
  "Inkludera användarkonton och inloggningar": "Include user accounts and logins",
  "Klart. Adresserna finns under Skärmar → din https-sida (lägg till en med \"+ Lägg till skärm\" om den saknas).": "Done. The addresses are under Screens → your https page (add one with \"+ Add screen\" if it is missing).",
  "Lägg till adress …": "Add address …",
  "Lägg till en skärm under ⚙ Inställningar → Skärmar först.": "Add a screen under ⚙ Settings → Screens first.",
  "Lösenorden är inte lika.": "The passwords are not the same.",
  "På https-sidor visas bara webbsidor som börjar med https://.": "On https pages only web pages starting with https:// are shown.",
  "Påslagen": "On",
  "Rutiner (med och utan tid), tavlor (med poäng och avbockningar), inställningar, uppladdade bilder och ljudklipp i en zip-fil.": "Routines (timed and untimed), boards (with scores and ticks), settings, uploaded pictures and sound clips in a zip file.",
  "Samma lösenord igen": "The same password again",
  "Samma sida över https, för tjänster som bara bäddar in sidor med https (t.ex. DAKboard: lägg till ett block av typen \"Website\" och klistra in adressen). Kräver HTTPS under Webbserver eller HTTPS med DuckDNS. Sidan laddar om sig själv vid behov.": "The same page over https, for services that only embed pages with https (e.g. DAKboard: add a block of the type \"Website\" and paste the address). Needs HTTPS under Web server or HTTPS with DuckDNS. The page reloads itself when needed.",
  "Skärmarna som visar en rutin om inget annat är valt under rutinen (Rutiner → Skärmar).": "The screens that show a routine unless something else is chosen in the routine (Routines → Screens).",
  "Skärmarnas sidor har en egen webbserver och kräver ingen inloggning i Home Assistant. Använd Home Assistant-datorns adress i ditt lokala nätverk (inte Nabu Casa-adressen). Adresserna finns under Skärmar.": "The screens' pages have a web server of their own and need no Home Assistant login. Use the Home Assistant computer's address on your local network (not the Nabu Casa address). The addresses are under Screens.",
  "Skärmen blir svart (eller genomskinlig på en sida med genomskinlig bakgrund). Rutiner visas ändå, och en skärm kan undantas med \"Även på natten\" under Skärmar.": "The screen goes black (or see-through on a page with a transparent background). Routines are still shown, and a screen can be excepted with \"Also at night\" under Screens.",
  "Skärmen hålls på medan tavlan visas (på natten släcks den, om inte \"Även på natten\" är ikryssat).": "The screen is kept on while the board is shown (at night it is put out, unless \"Also at night\" is ticked).",
  "Sparat": "Saved",
  "Tavla när inget annat visas": "Board when nothing else is shown",
  "Utan dem är filen inte krypterad. Vid återställning behålls kontona, inloggningarna och nycklarna som finns här.": "Without them the file is not encrypted. On restore the accounts, logins and keys that are here are kept.",
  "Varje skärm har en egen sida. Tv-apparater och Raspberry Pi slås på och öppnar sidan när något ska visas; webbsidor och https-sidor öppnar du själv. Glöm inte att spara inställningarna.": "Every screen has a page of its own. TVs and Raspberry Pis are turned on and open the page when something is to be shown; web pages and https pages you open yourself. Don't forget to save the settings.",
  "Visar exakt det som skärmens sida visar just nu (även när tv:n är avstängd) – rutin, tavla, delad skärm eller svart. Välj en rutin eller tavla för att prova den här utan att skärmarna påverkas.": "Shows exactly what the screen's page shows right now (also when the TV is off) – routine, board, split screen or black. Choose a routine or board to try it here without the screens being affected.",
  "Visas tills du slutar visa den eller en rutin börjar på skärmen. En skärm som är avstängd slås på.": "Shown until you stop showing it or a routine begins on the screen. A screen that is off is turned on.",
  "Vissa tjänster (t.ex. DAKboard) bäddar bara in sidor med https. Här ordnar Bildschema det åt dig med ett gratis namn från DuckDNS som pekar på Home Assistant i ditt hemnät. Inga portar öppnas och ingenting går att nå från internet. Tv:n, Raspberry Pi:n och allt annat fortsätter använda vanlig http som förut – bara https-sidorna berörs.": "Some services (e.g. DAKboard) only embed pages with https. Here Bildschema arranges that for you with a free name from DuckDNS pointing at Home Assistant on your home network. No ports are opened and nothing can be reached from the internet. The TV, the Raspberry Pi and everything else keep using plain http as before – only the https pages are affected.",
  "Webbsida (öppnas i valfri webbläsare)": "Web page (opened in any browser)",
  "Öppna skärmens sida": "Open the screen's page",
  "Https-sida": "Https page",
  "Bara i sidled": "Only sideways",
  "Bara upp/ner": "Only up/down",
  "Centrera": "Centre",
  "Fyller rutan": "Fills the box",
  "Håll in en knapp (eller tangent) medan du drar. Centrera tillsammans med ↕ eller ↔ centrerar bara åt det hållet. Gäller rutan du senast rörde.": "Hold a button (or key) while you drag. Centre together with ↕ or ↔ centres only that way. Applies to the box you touched last.",
  "Inzoomad": "Zoomed in",
  "Klicka eller dra i bilden för att välja vilken del som ska synas, och ändra storleken med reglaget (eller nyp/zooma i bilden). Proportionerna gäller en liggande 1080p-skärm.": "Click or drag in the picture to choose which part shows, and change the size with the slider (or pinch/zoom in the picture). The proportions are those of a landscape 1080p screen.",
  "Mellan hela bilden och fylld ruta": "Between the whole picture and a filled box",
  "Mindre": "Smaller",
  "Mindre än hela bilden": "Smaller than the whole picture",
  "mellanslag": "space",
  "Spara tavlan först.": "Save the board first.",
  "Pågår enligt kalendern": "Running by the calendar",
  "Så här visas tavlan på {0} (tv 16:9), med ändringarna som inte är sparade än. Det som ändras med egna knappar (t.ex. fiskar och pokaler) syns när du sparat.": "This is how the board is shown on {0} (16:9 TV), including changes not saved yet. What is changed with buttons of its own (e.g. fish and trophies) shows once you save.",
  "Så här visas rutinen på {0} (tv 16:9), med ändringarna som inte är sparade än. Peka på ett moment – här eller i listan ovan – för att se det som pågående.": "This is how the routine is shown on {0} (16:9 TV), including changes not saved yet. Point at a step – here or in the list above – to see it as the current one.",
  "skärmen": "the screen",
  "Tavlans skärmar": "The board's screens",
  "Rutinens skärmar": "The routine's screens",
  "Alla skärmar": "All screens",
  "Startar rutinen nu. En skärm som är avstängd slås på.": "Starts the routine now. A screen that is off is turned on.",
  "Den sparade versionen laddades ner (osparade ändringar ingår inte).": "The saved version was downloaded (unsaved changes are not in it).",
  "Ersätta akvariet (fiskar, utseende och inställningar) med det i \"{0}\"? Det sparas när du trycker Spara.": "Replace the aquarium (fish, look and settings) with the one in \"{0}\"? It is saved when you press Save.",
  "Filen är ingen säkerhetskopia av ett akvarium.": "The file is not a backup of an aquarium.",
  "Ladda ner": "Download",
  "Säkerhetskopia av akvariet:": "Backup of the aquarium:",
};
function T(sv, ...args) {
  const s = LANG === "sv" ? sv : (EN[sv] ?? sv);
  return s.replace(/\{(\d)\}/g, (_, i) => args[i]);
}
const CUE_KINDS = ["start", "warn", "stop", "done"];
const STEP_KINDS = ["start", "warn", "stop"];
/** Sounds for events: an untimed routine (start, done) and boards (start; checklist done; homework a subject full,
    Full pott!). */
const EV_DEFAULT_SOUND = { start: "builtin:pling", done: "builtin:klart", row: "builtin:dubbelpling" };
const EV_DEFAULT_TEXT = { start: "Nu är det dags för {rutin}", done: "Bra jobbat! {rutin} är klar.", row: "{moment} är klart!" };
const evKinds = (b) => (b.type === "checklist" ? ["start", "done"] : b.type === "progress" ? ["start", "row", "done"] : ["start"]);
function cleanEvSound(snd, kinds) {
  if (!snd) return null;
  const cues = Object.fromEntries(kinds.map((k) => { const c = snd.cues?.[k] || { mode: "off" };
    return [k, { mode: c.mode === "inherit" ? "off" : c.mode || "off", sound: c.sound || null, text: c.text || "" }]; }));
  if (!Object.values(cues).some((c) => c.mode !== "off") && !(snd.players || []).length && !snd.browser) return null;
  return { players: snd.players || [], browser: !!snd.browser, volume: snd.volume ?? null, cues };
}
const CUE_LABEL = { start: "När ett moment börjar", warn: "Innan ett moment slutar", stop: "När ett moment slutar", done: "När rutinen är klar" };
const DEFAULT_SOUND = { start: "builtin:pling", warn: "builtin:dubbelpling", stop: "builtin:tick", done: "builtin:klart" };
const DEFAULT_TEXT = { start: "Nu är det dags för {moment}", warn: "{sekunder} sekunder kvar av {moment}", stop: "{moment} är klart", done: "Bra jobbat! {rutin} är klar." };
/** Where the picture sits inside its box on the display page (1080p): "whole picture" leaves
    a margin, and in the big box also room for the time at the bottom; "fill" uses the whole box. */
function previewInset(where, v) {
  if ((v || {}).fit === "cover") return "top:0;left:0;right:0;bottom:0;";
  return where === "big" ? "top:5%;left:5%;right:5%;bottom:15%;" : "top:6%;left:6%;right:6%;bottom:6%;";
}

/** New pictures start centred and filling the box (cropped, proportions kept) – or whole, see defaultView. */
const DEFAULT_VIEW = { fit: "cover", x: 50, y: 50, zoom: 1 };
const WHOLE_VIEW = { fit: "contain", x: 50, y: 50, zoom: 1 };
function setStepImage(step, id) {
  if (step.image !== id && id) {
    step.view = { row: { ...DEFAULT_VIEW }, big: { ...DEFAULT_VIEW } };
    step.still = 0;
  }
  step.image = id;
}
/** The default for a box: filling it, unless most of the picture would be cut away – then the whole picture.
    ratio = the box's width / height, ir = the picture's. */
function defaultView(ratio, ir) {
  const kept = Math.min(ratio / ir, ir / ratio);
  return { ...(kept >= 0.5 ? DEFAULT_VIEW : WHOLE_VIEW) };
}
/** The framing differs from the default (shown by a blue ⛶). */
function ownView(step) {
  // (whole picture or filling the box are both defaults – which one depends on the picture's shape)
  const diff = (v) => v && (v.x !== 50 || v.y !== 50 || Number(v.zoom) !== 1);
  return !!(step.still || diff(step.view?.row) || diff(step.view?.big));
}
/** Where the picture sits on the display page, in parts of the box: whole picture = a margin (in the big box also
    room for the time at the bottom), fill = the whole box. Same as previewInset. */
const INSET = { row: [0.06, 0.06, 0.06, 0.06], big: [0.05, 0.05, 0.05, 0.15] };  // left, top, right, bottom
/** One size for the slider: how big the picture is compared with "whole picture" (1). `fill` = the size where it
    covers the whole box (ratio = the box's width / height, ir = the picture's). Below 1 the picture is smaller
    (the glass fills round it), above `fill` it is cropped more. Stored as before: fit "contain" + zoom, and from
    `fill` on fit "cover" + zoom (so it keeps filling the box when the box changes shape). */
function fillSize(where, ratio, ir) {
  const [l, t, r, b] = INSET[where], iw = (1 - l - r) * ratio, ih = 1 - t - b;  // the inset in box heights
  const s = Math.min(iw / ir, ih);  // the whole picture's size in the inset
  return Math.max(ratio / (ir * s), 1 / s);
}
function viewSize(v, fill) { return v.fit === "cover" ? fill * (Number(v.zoom) || 1) : Number(v.zoom) || 1; }
function sizeToView(v, k, fill) {
  if (k >= fill * 0.985) { v.fit = "cover"; v.zoom = Math.round(k / fill * 100) / 100; if (v.zoom < 1.02) v.zoom = 1; }
  else { v.fit = "contain"; v.zoom = Math.round(k * 100) / 100; if (Math.abs(v.zoom - 1) < 0.02) v.zoom = 1; }
}
const SIZE_MIN = 0.5;

/** Picture as a background. Moving pictures show their still frame and move only while the
    pointer is over them (the CSS swaps --still for --anim on hover). */
function bgCss(img) {
  if (!img) return "";
  if (img.still_url) return `--still:url('${esc(img.still_url)}');--anim:url('${esc(img.url)}');`;
  return `background-image:url('${esc(img.url)}');`;
}
const animCls = (img) => (img?.still_url ? "anim" : "");

/** Same picture framing as on the display page. */
function viewCss(v) {
  v = v || {};
  const x = v.x ?? 50, y = v.y ?? 50, z = v.zoom || 1, fit = v.fit === "cover" ? "cover" : "contain";
  return `background-size:${fit};background-position:${x}% ${y}%;background-repeat:no-repeat;` +
    (z !== 1 ? `transform:scale(${z});transform-origin:${x}% ${y}%;` : "");
}
/** Compare versions like 0.0.25: >0 if a is newer than b. */
function newer(a, b) {
  const pa = String(a).split(".").map(Number), pb = String(b).split(".").map(Number);
  for (let i = 0; i < Math.max(pa.length, pb.length); i++) {
    const d = (pa[i] || 0) - (pb[i] || 0);
    if (d) return d;
  }
  return 0;
}

/** A readable text for any error (HA's websocket errors are objects, not text). */
function errText(err) {
  if (!err) return "";
  if (typeof err === "string") return err;
  if (err.code === 3 || err === 3) return T("Anslutningen till Home Assistant bröts");
  const msg = err.message || err.body?.message || err.error?.message || err.error;
  if (typeof msg === "string" && msg) return msg;
  if (err.code) return String(err.code);
  try { return JSON.stringify(err); } catch (_e) { return String(err); }
}
/** Screen formats for the preview: key, label, size in CSS pixels. */
const PREVIEW_SIZES = [["tv", "Tv 16:9 (1080p)", [1920, 1080]], ["tv720", "Tv 16:9 (720p)", [1280, 720]], ["wide", "Skärm 16:10", [1920, 1200]],
  ["phone", "Mobil liggande", [844, 390]], ["portrait", "Stående surfplatta", [800, 1280]]];

/** Media players that are speakers (or browsers) – everything else is hidden from the speaker lists. */
const SPEAKER_PLATFORMS = ["sonos", "music_assistant", "mass", "cast", "apple_tv", "squeezebox", "snapcast", "dlna_dmr", "linkplay",
  "bluesound", "heos", "yamaha_musiccast", "bose", "soundtouch", "openhome", "volumio", "mpd", "forked_daapd", "owntone", "frontier_silicon",
  "russound_rio", "russound_rnet", "nad", "monoprice", "blackbird", "denonavr", "onkyo", "anthemav", "arcam_fmj", "songpal", "browser_mod",
  "esphome", "slimproto", "sendspin", "airplay", "wiim", "harman_kardon_avr", "marantz", "pioneer", "yamaha", "lyngdorf"];
const NOT_SPEAKERS = ["mobile_app", "jellyfin", "plex", "emby", "kodi", "spotify", "androidtv", "androidtv_remote", "webostv", "samsungtv",
  "roku", "braviatv", "philips_js", "vizio", "panasonic_viera", "tautulli", "steam_online", "xbox", "playstation", "ps4", "universal",
  "template", "media_extractor", "fully_kiosk", "lg_thinq", "directv", "dish", "tivo", "ytube_music_player"];
const isImage = (c) => c.media_class === "image" || String(c.media_content_type || "").startsWith("image/");
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const uid = () => Math.random().toString(16).slice(2, 14);
const clone = (o) => JSON.parse(JSON.stringify(o));

function dur(min) {
  min = Number(min) || 0;
  if (min < 1) return `${Math.round(min * 60)} s`;
  const h = Math.floor(min / 60), m = Math.round(min % 60);
  if (!h) return `${m} min`;
  return m ? `${h} h ${m} min` : `${h} h`;
}

/** Shrinks a picture so it fits in maxSide pixels and returns a data URL. */
async function shrink(file, maxSide = 1024) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = url; });
    const scale = Math.min(1, maxSide / Math.max(img.naturalWidth, img.naturalHeight));
    const w = Math.max(1, Math.round(img.naturalWidth * scale)), h = Math.max(1, Math.round(img.naturalHeight * scale));
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    c.getContext("2d").drawImage(img, 0, 0, w, h);
    let data = c.toDataURL("image/webp", 0.85);
    if (!data.startsWith("data:image/webp")) {
      // Safari can't make WebP: JPEG for a picture without see-through parts (a PNG of a photo is several MB),
      // PNG only when something is transparent.
      let clear = false;
      try {
        const px = c.getContext("2d").getImageData(0, 0, w, h).data;
        for (let i = 3; i < px.length; i += 4) if (px[i] < 255) { clear = true; break; }
      } catch (_e) { clear = true; }
      data = clear ? c.toDataURL("image/png") : c.toDataURL("image/jpeg", 0.88);
    }
    return data;
  } finally { URL.revokeObjectURL(url); }
}

const CSS = `
:host { display: block; height: 100%; background: var(--primary-background-color); color: var(--primary-text-color);
  font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
* { box-sizing: border-box; }
.top { display: flex; align-items: center; gap: 8px; height: 56px; padding: 0 12px; background: var(--app-header-background-color, var(--primary-color));
  color: var(--app-header-text-color, #fff); }
.tabs { display: flex; gap: 2px; overflow-x: auto; }
.tabs button { background: none; border: 0; color: inherit; opacity: .75; font: inherit; font-size: 15px; padding: 16px 14px; cursor: pointer;
  border-bottom: 3px solid transparent; white-space: nowrap; }
.tabs button.on { opacity: 1; border-bottom-color: currentColor; }
.collapse { display: flex; align-items: baseline; gap: 8px; width: 100%; margin-top: 20px; padding: 10px 4px; background: none; border: 0;
  border-top: 1px solid var(--divider-color); color: inherit; font: inherit; font-size: 16px; cursor: pointer; text-align: left; }
.collapse .muted { font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; min-width: 0; }
.chev { display: inline-block; width: 1em; }
.pvbox { margin-top: 14px; }
.pvwrap { position: relative; margin: 0 auto; overflow: hidden; border-radius: 10px; background: #000; }
.pvwrap iframe { position: absolute; top: 0; border: 0; transform-origin: 0 0; pointer-events: none; }
.cog { background: none; border: 0; color: inherit; font-size: 24px; cursor: pointer; padding: 6px 10px; border-radius: 50%; opacity: .85; }
.cog.on, .cog:hover { opacity: 1; background: rgba(255,255,255,.15); }
.sethead { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.sethead h2 { margin: 0; font-weight: 500; }
main { padding: 16px; max-width: 1200px; margin: 0 auto; }
.card { background: var(--card-background-color, #fff); border-radius: var(--ha-card-border-radius, 12px);
  box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.15)); border: 1px solid var(--divider-color, transparent); padding: 16px; margin-bottom: 16px; }
.card h2 { font-size: 18px; font-weight: 500; margin: 0 0 12px; }
.muted { color: var(--secondary-text-color); font-size: 14px; }
.cols { display: grid; grid-template-columns: 240px 1fr; gap: 16px; align-items: start; }
:host([narrow]) .cols { grid-template-columns: 1fr; }
.list button.item { display: block; width: 100%; text-align: left; padding: 10px 12px; border: 0; background: none; color: inherit;
  font: inherit; border-radius: 8px; cursor: pointer; }
.list button.item.on { background: color-mix(in srgb, var(--primary-color) 16%, transparent); font-weight: 600; }
.list button.item small { display: block; color: var(--secondary-text-color); font-weight: 400; }
.list .sublabel.lh { text-transform: uppercase; letter-spacing: .04em; font-size: 12px; margin: 0 0 4px 4px; }
.shownow .showing { margin-top: 8px; padding: 6px 10px; border-radius: 8px; background: color-mix(in srgb, var(--success-color, #2e7d32) 12%, transparent); }
.shownow .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--success-color, #2e7d32); display: inline-block; }
.help { margin: 0 0 10px; padding-left: 1.2em; } .help li { margin: 6px 0; }
.sclrow { display: flex; align-items: center; gap: 10px; margin: 4px 0; max-width: 460px; }
.sclrow .scllab { flex: 0 0 11em; } .sclrow input[type=range] { flex: 1; } .sclrow .sclval { flex: 0 0 3.5em; text-align: right; }
.tstab { border-collapse: collapse; margin: 4px 0; } .tstab td, .tstab th { padding: 3px 10px 3px 0; text-align: left; font-weight: 400; }
.tstab th { font-size: 13px; color: var(--secondary-text-color); }
.pgrow { padding: 10px 0 4px; border-bottom: 1px solid var(--divider-color, #e0e0e0); }
.pgrow .row { gap: 10px; flex-wrap: wrap; align-items: center; margin-bottom: 6px; }
.fishlist { display: flex; flex-direction: column; gap: 8px; margin: 6px 0; }
.aqitem { display: inline-flex; align-items: center; gap: 2px; } .aqitem .check { margin-top: 0; margin-bottom: 0; }
.fishrow { display: flex; gap: 10px; align-items: flex-start; padding: 6px; border: 1px solid var(--divider-color); border-radius: 10px; }
.fishpic { width: 120px; height: 64px; flex: 0 0 120px; border-radius: 8px; background: linear-gradient(#2d7fa0, #17465c); }
.fishf { flex: 1; min-width: 0; }
.fishcol { width: 34px; height: 30px; border-radius: 6px; border: 2px solid var(--divider-color); cursor: pointer; padding: 0; }
.fishcol.on { border-color: var(--primary-color); box-shadow: 0 0 0 2px var(--primary-color); }
.fishpal { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 8px 0 4px; padding: 8px; border: 1px solid var(--divider-color); border-radius: 10px; }
.fishpal .sw { width: 30px; height: 30px; border-radius: 50%; border: 2px solid rgba(128,128,128,.5); cursor: pointer; padding: 0; }
.fishpal .sw.on { border: 3px solid var(--primary-color); }
.fishpal label.btn { position: relative; margin-left: 4px; }
.fishf input[type=color] { width: 36px; height: 30px; padding: 0; border: 1px solid var(--divider-color); border-radius: 6px; background: none; }
.btn { display: inline-block; text-decoration: none; line-height: 1.3; user-select: none; font: inherit; font-size: 14px; padding: 8px 14px; border-radius: 8px; border: 1px solid var(--divider-color); cursor: pointer;
  background: var(--card-background-color); color: var(--primary-text-color); }
.btn.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
.btn.danger { color: var(--error-color, #c62828); }
.btn:disabled { opacity: .45; cursor: default; }
.btn:hover:not(:disabled) { filter: brightness(0.96); }
button.icon { border: 0; background: none; color: inherit; cursor: pointer; padding: 6px; border-radius: 6px; font-size: 16px; line-height: 1; }
button.icon:hover { background: color-mix(in srgb, var(--primary-text-color) 10%, transparent); }
button.icon:disabled { opacity: .25; cursor: default; }
input, select { font: inherit; font-size: 15px; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--divider-color);
  background: var(--card-background-color); color: var(--primary-text-color); min-width: 0; }
label.field { display: flex; flex-direction: column; gap: 4px; font-size: 13px; color: var(--secondary-text-color); margin-bottom: 12px; }
label.check { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px; align-items: center; }
.steps { display: flex; flex-direction: column; gap: 6px; }
.step { display: grid; grid-template-columns: 56px minmax(120px, min(var(--tw, 100%), 100%)) 90px auto auto; justify-content: start; gap: 8px; align-items: center; }
.ag .step, .step.ag { grid-template-columns: 56px minmax(120px, min(var(--tw, 100%), 100%)) 0 auto auto; }
.sun { display: inline-flex; align-items: center; opacity: .5; } .sun.on { opacity: 1; } .sun input { margin: 0 0 0 4px; }
.sun .icon { font-size: 18px; padding: 6px 4px; }
.ltlist { max-height: 220px; overflow: auto; border: 1px solid var(--divider-color); border-radius: 8px; padding: 4px 10px; margin: 4px 0 12px; }
.ltrow { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin: 6px 0; }
.ltrow input[type=number] { width: 80px; }
.ltpick { display: block; margin: 4px 0 14px; }
.ltfilter { width: 100%; box-sizing: border-box; margin-top: 4px; }
.agcard { display: block; margin: 0 0 12px; }
.sunbar { height: 22px; border-radius: 11px; border: 1px solid var(--divider-color); margin: 4px 0 14px; }
.lgrid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 20px; margin-bottom: 10px; }
:host([mobile]) .lgrid { grid-template-columns: 1fr; }
.lshead { display: flex; justify-content: space-between; font-size: 13px; color: var(--secondary-text-color); margin-bottom: 4px; }
.lshead b { color: var(--primary-text-color); font-weight: 600; }
.lrange { -webkit-appearance: none; appearance: none; width: 100%; height: 28px; border-radius: 14px; margin: 0; padding: 0; outline: none;
  border: 1px solid var(--divider-color); background: var(--secondary-background-color, #e0e0e0); cursor: pointer; }
.lrange.bri { background: linear-gradient(90deg, #2b2b2b, #fff3d6); }
.lrange::-webkit-slider-thumb { -webkit-appearance: none; width: 12px; height: 34px; border-radius: 6px; background: #fff; border: 2px solid var(--primary-color);
  box-shadow: 0 1px 4px rgba(0,0,0,.4); }
.lrange::-moz-range-thumb { width: 10px; height: 32px; border-radius: 6px; background: #fff; border: 2px solid var(--primary-color); box-shadow: 0 1px 4px rgba(0,0,0,.4); }
.lrange::-moz-range-track { background: transparent; }
.lrange:focus-visible { box-shadow: 0 0 0 2px var(--primary-color); }
.thumb { width: 56px; height: 56px; border-radius: 8px; border: 1px dashed var(--divider-color); background: center / contain no-repeat;
  cursor: pointer; display: flex; align-items: center; justify-content: center; color: var(--secondary-text-color); font-size: 22px; }
.thumb.has { border-style: solid; }
.thumb { position: relative; overflow: hidden; }
.thumb .vimg { position: absolute; inset: 3px; background-position: center; background-size: contain; background-repeat: no-repeat; }
.thumb:hover .vimg.anim { background-image: var(--anim); }
.ckrow select { width: auto; min-width: 0; margin: 0; }
.dirty { color: var(--warning-color, #f57c00); font-size: 14px; }
.modal { position: fixed; inset: 0; background: rgba(0,0,0,.5); display: flex; align-items: center; justify-content: center; z-index: 30;
  padding: max(16px, env(safe-area-inset-top)) max(16px, env(safe-area-inset-right)) max(16px, env(safe-area-inset-bottom)) max(16px, env(safe-area-inset-left)); }
/* Fits the visible screen (dvh: without the phone browser's bars) and scrolls inside, not the page behind. */
.modal .card { width: min(760px, 100%); max-height: 90vh; max-height: calc(100dvh - 32px - env(safe-area-inset-top) - env(safe-area-inset-bottom));
  overflow: auto; overscroll-behavior: contain; -webkit-overflow-scrolling: touch; margin: 0; box-sizing: border-box; }
:host([mobile]) .modal { padding: max(8px, env(safe-area-inset-top)) 8px max(8px, env(safe-area-inset-bottom)); }
:host([mobile]) .modal .card { max-height: calc(100dvh - 16px - env(safe-area-inset-top) - env(safe-area-inset-bottom)); padding: 14px; }
.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(110px, 1fr)); gap: 10px; margin: 12px 0; }
.tile { position: relative; border: 2px solid var(--divider-color); border-radius: 10px; height: 110px; background: center / contain no-repeat;
  background-origin: content-box; padding: 6px; cursor: pointer; }
.tile.on { border-color: var(--primary-color); }
.warnbox { border-left: 4px solid var(--warning-color, #f57c00); }
.stillbox { margin-top: 18px; padding-top: 12px; border-top: 1px solid var(--divider-color); }
.vblocks { display: flex; gap: 24px; flex-wrap: wrap; align-items: flex-start; justify-content: center; }
.vblock { display: flex; flex-direction: column; align-items: center; }
.vprev { position: relative; overflow: hidden; border-radius: 10px; border: 2px solid var(--divider-color); background: #1c232b; cursor: crosshair; touch-action: none; max-width: 100%; }
.vimg { position: absolute; pointer-events: none; }
.vsize { display: flex; align-items: center; gap: 8px; margin-top: 8px; width: 100%; max-width: 420px; }
.vsize input[type=range] { flex: 1; }
.vsizel { font-size: 12px; margin-top: 2px; }
.vkeys { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 14px; }
.vkeys .btn { touch-action: none; user-select: none; -webkit-user-select: none; }
.vkeys .btn.on { background: var(--primary-color); color: #fff; border-color: var(--primary-color); }
/* The glass is made blurred by Bildschema (the same picture as on the display page): only shown here. */
.vglass { position: absolute; left: -3%; top: -3%; width: 106%; height: 106%; background-size: 100% 100%; background-repeat: no-repeat; pointer-events: none; }
.vdur { position: absolute; left: 0; right: 0; bottom: 0; height: 9%; min-height: 14px; display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 12px; color: #f3f5f7; background: rgba(28, 35, 43, 0.75); pointer-events: none; }
.vdot { position: absolute; width: 14px; height: 14px; margin: -7px 0 0 -7px; border-radius: 50%; border: 2px solid #fff; background: var(--primary-color); box-shadow: 0 0 0 1px #000; pointer-events: none; }
.crop.on { color: var(--primary-color); }
.anim { background-image: var(--still); }
.thumb.anim:hover, .tile.anim:hover, .vprev:hover .vimg.anim { background-image: var(--anim); }
.tile.folder { display: flex; align-items: center; justify-content: center; font-size: 40px; }
.tile .del { position: absolute; top: 2px; right: 2px; background: var(--card-background-color); border-radius: 50%; }
.tile .name { position: absolute; left: 4px; right: 4px; bottom: 2px; font-size: 11px; text-align: center; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  background: color-mix(in srgb, var(--card-background-color) 80%, transparent); }
.badge { font-size: 12px; padding: 2px 8px; border-radius: 10px; white-space: nowrap; }
.badge.ok { background: color-mix(in srgb, var(--success-color, #43a047) 20%, transparent); }
.badge.no { background: color-mix(in srgb, var(--secondary-text-color) 15%, transparent); color: var(--secondary-text-color); }
.url { font-family: monospace; font-size: 15px; padding: 10px; border-radius: 8px; background: color-mix(in srgb, var(--primary-text-color) 6%, transparent);
  word-break: break-all; }
.err { color: var(--error-color, #c62828); }
.checklist { list-style: none; padding: 0; margin: 8px 0; }
.bdrow { margin: 4px 0; flex-wrap: nowrap; gap: 6px; }
/* High score row: name | −1 | score (wide, with an "empty" button) | +1 | ✕; on a phone the name gets its own line. */
.hsrow { display: grid; grid-template-columns: minmax(120px, 1fr) auto minmax(190px, 230px) auto auto; gap: 6px; align-items: center; margin: 6px 0; }
.hsscore { position: relative; display: flex; }
.hsscore input { width: 100%; min-width: 0; padding-right: 36px; font-variant-numeric: tabular-nums; font-size: 16px; }
.hsscore input { -moz-appearance: textfield; appearance: textfield; }
.hsscore input::-webkit-outer-spin-button, .hsscore input::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }
.hsscore .icon { position: absolute; right: 2px; top: 50%; transform: translateY(-50%); }
:host([mobile]) .hsrow { grid-template-columns: auto 1fr auto auto; padding-bottom: 6px; border-bottom: 1px solid var(--divider-color); }
:host([mobile]) .hsrow .hsname { grid-column: 1 / -1; }
.bdpics { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.bdpic { position: relative; width: 96px; height: 64px; border-radius: 6px; background: #000 center / cover no-repeat; }
.bdpic .icon { position: absolute; top: 2px; right: 2px; background: rgba(0,0,0,.55); color: #fff; }
.bdup { height: 64px; display: inline-flex; align-items: center; }
.dbtn { border: 1px solid var(--divider-color); background: none; color: var(--secondary-text-color); font: inherit; font-size: 13px; width: 28px; height: 28px;
  border-radius: 50%; padding: 0; margin-right: 2px; cursor: pointer; }
.dbtn.on { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
.pllist { border: 1px solid var(--divider-color); border-radius: 10px; }
.plrow { padding: 6px 10px; border-top: 1px solid var(--divider-color); }
.plrow:first-child { border-top: 0; }
.plhead { display: flex; align-items: center; gap: 10px; }
.pllabel { flex: 1; font-weight: 600; font-size: 14px; }
.plhead select { font-size: 14px; padding: 4px 6px; }
.plbody { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 14px; margin: 2px 0 2px; font-size: 14px; }
.plbody .check { margin: 0; }
.plsep { width: 1px; height: 16px; background: var(--divider-color); }
.scr.folded { padding: 0; }
.scrhead { display: flex; align-items: center; gap: 10px; width: 100%; padding: 10px 12px; border: 0; background: none; color: inherit; font: inherit; cursor: pointer; text-align: left; }
.scrhead .chev { color: var(--secondary-text-color); }
.addscr { font: inherit; padding: 8px 10px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: inherit; }
.volrow { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 8px; }
.volrow input[type=range] { flex: 1; min-width: 160px; max-width: 320px; }
.volrow output { min-width: 2.5em; font-variant-numeric: tabular-nums; }
.checklist li { display: flex; gap: 10px; padding: 6px 0; border-bottom: 1px solid var(--divider-color, rgba(127,127,127,.2)); }
.checklist li:last-child { border-bottom: 0; }
.checklist .ic { width: 1.4em; flex: none; text-align: center; font-weight: 700; }
.checklist .ic.ok { color: var(--success-color, #2e7d32); } .checklist .ic.err { color: var(--error-color, #c62828); } .checklist .ic.run { color: var(--primary-color); } .checklist .ic.pending { color: var(--secondary-text-color); }
.checklist .sub { font-size: 13px; color: var(--secondary-text-color); }
.guide { margin: 6px 0 0 0; padding-left: 1.3em; } .guide li { margin: 6px 0; }
.hint { padding: 10px 12px; border-radius: 8px; background: color-mix(in srgb, var(--primary-color) 9%, transparent); font-size: 14px; margin-top: 10px; }
.ok { color: var(--success-color, #2e7d32); }
#toasts { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); z-index: 40; display: flex; flex-direction: column; gap: 8px; align-items: center; }
.toast { background: #323232; color: #fff; padding: 10px 18px; border-radius: 8px; font-size: 14px; box-shadow: 0 2px 8px rgba(0,0,0,.3); max-width: 90vw; }
.toast.bad { background: #b71c1c; }
.saved { color: var(--success-color, #2e7d32); font-size: 14px; }
.unsaved { color: var(--warning-color, #e65100); font-size: 14px; font-weight: 600; }
.savebar { position: sticky; bottom: 0; z-index: 5; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; margin: 16px -16px 0; padding: 10px 16px;
  background: var(--primary-background-color); border-top: 1px solid var(--divider-color); }
:host([mobile]) .savebar { bottom: calc(56px + env(safe-area-inset-bottom)); margin: 12px -10px 0; padding: 10px; }
.calbar { margin-bottom: 4px; }
.wkname { font-weight: 500; }
label.inl { display: flex; align-items: center; gap: 6px; font-size: 14px; }
.wk { margin-top: 12px; overflow: auto; max-height: 68vh; position: relative; }
.dhrow, .adrow, .wkbody { display: grid; grid-template-columns: 48px repeat(7, minmax(84px, 1fr)); min-width: 640px; }
.dhrow, .adrow { background: var(--card-background-color); }
.wkhead { position: sticky; top: 0; z-index: 4; background: var(--card-background-color); min-width: 640px; }
/* the hour column stays put when a narrow screen scrolls sideways */
.dhrow .hl, .adrow .hl, .wkbody .hl { position: sticky; left: 0; z-index: 3; background: var(--card-background-color); }
.dh { text-align: center; padding: 6px 2px; font-size: 13px; border-bottom: 1px solid var(--divider-color); }
.dh.today { color: var(--primary-color); }
.dh b { font-size: 16px; }
.adrow .ad { border-left: 1px solid var(--divider-color); padding: 2px; min-height: 24px; border-bottom: 1px solid var(--divider-color); }
.adrow .cev { position: static; margin-bottom: 2px; }
.wkbody { position: relative; padding-top: 8px; }
.hr:first-child { transform: none; }
.hr { position: absolute; right: 6px; font-size: 11px; color: var(--secondary-text-color); transform: translateY(-6px); }
.day { position: relative; border-left: 1px solid var(--divider-color); cursor: copy;
  background-image: repeating-linear-gradient(to bottom, var(--divider-color) 0 1px, transparent 1px var(--hour)); }
.cev { position: absolute; border-radius: 6px; padding: 2px 5px; font-size: 12px; line-height: 1.3; z-index: 1; overflow: hidden; cursor: pointer;
  background: color-mix(in srgb, var(--primary-color) 22%, var(--card-background-color)); border-left: 3px solid var(--primary-color); }
.cev.no { background: color-mix(in srgb, var(--secondary-text-color) 14%, var(--card-background-color)); border-left-color: var(--secondary-text-color);
  color: var(--secondary-text-color); }
.ghost { display: none; position: absolute; left: 2px; right: 2px; border-radius: 6px; border: 2px dashed var(--primary-color); pointer-events: none;
  background: color-mix(in srgb, var(--primary-color) 10%, transparent); font-size: 12px; font-weight: 600; padding: 2px 4px; overflow: hidden; }
.ghost.on { display: block; }
.nowline { position: absolute; left: 0; right: 0; height: 2px; background: var(--error-color, #e53935); pointer-events: none; }
.daypick { margin: -2px 0 12px; gap: 4px 10px; } .daypick label { display: flex; align-items: center; gap: 3px; font-size: 14px; }
.endbox { padding: 4px 8px 12px; } #dend { font-size: 20px; font-weight: 600; }
.scr { border: 1px solid var(--divider-color); border-radius: 10px; padding: 12px; margin-bottom: 12px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0 12px; margin-top: 10px; }
:host([narrow]) .grid2 { grid-template-columns: 1fr; }
.url.small { font-size: 12px; }
label.check.inl2 { margin: 0 12px 6px 0; }
.spk { opacity: .5; display: inline-flex; } .spk.on { opacity: 1; color: var(--primary-color); }
.spk svg { width: 20px; height: 20px; display: block; }
.cues { display: flex; flex-direction: column; gap: 10px; }
.cue { padding: 8px 10px; border: 1px solid var(--divider-color); border-radius: 10px; }
.cuelabel { font-size: 14px; font-weight: 500; margin-bottom: 6px; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.sndgrid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 14px; }
:host([narrow]) .sndgrid { grid-template-columns: 1fr; }
.sublabel { font-size: 13px; color: var(--secondary-text-color); margin: 4px 0 6px; }
.players { max-height: 200px; overflow: auto; border: 1px solid var(--divider-color); border-radius: 8px; padding: 6px 10px; }
.players label.check { margin-bottom: 6px; }
.btn.small { padding: 5px 10px; font-size: 13px; }
.soundlist .snd { border-bottom: 1px solid var(--divider-color); padding: 2px 0; flex-wrap: nowrap; }
code { font-size: 13px; padding: 1px 4px; border-radius: 4px; background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); }
footer { text-align: center; padding: 8px 0 24px; }
/* calendar beside the editor on very wide screens */
main.wide { max-width: none; }
/* Beside the calendar: the list keeps its width, the editor gets 44 % and the calendar 56 % of the rest – the same
   for every routine and board (a step row that wants more scrolls in the editor). (256 = the list + its gap, 272 =
   that + this gap) */
.merged { display: grid; grid-template-columns: calc(256px + (100% - 272px) * 0.44) 1fr; gap: 16px; align-items: start; }
.merged > div, .merged .cols > div { min-width: 0; }
.merged .cols > div > .card { overflow-x: auto; }
.merged .step { grid-template-columns: 56px minmax(120px, var(--tw, 30ch)) 90px auto auto; }
.merged .ag .step, .merged .step.ag { grid-template-columns: 56px minmax(120px, var(--tw, 30ch)) 0 auto auto; }
.merged .dhrow, .merged .adrow, .merged .wkbody, .merged .wkhead { min-width: 0; grid-template-columns: 44px repeat(7, minmax(0, 1fr)); }
.merged .calcard { position: sticky; top: 8px; }
.merged .wk { max-height: calc(100vh - 260px); }
.cev.x { background: color-mix(in srgb, var(--c) 20%, var(--card-background-color)); border-left-color: var(--c); }
.cev.sel { box-shadow: 0 0 0 2px var(--primary-color); z-index: 2; }
.day.today { background-color: color-mix(in srgb, var(--primary-color) 5%, transparent); }
.seg { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 8px; overflow: hidden; }
.seg button { border: 0; background: none; color: inherit; font: inherit; font-size: 14px; padding: 6px 12px; cursor: pointer; }
.seg button.on { background: color-mix(in srgb, var(--primary-color) 18%, transparent); color: var(--primary-color); font-weight: 600; }
.calhead { display: flex; flex-wrap: wrap; gap: 12px 32px; align-items: flex-start; margin-bottom: 10px; }
.xcals { display: flex; flex-direction: column; gap: 2px; font-size: 14px; min-width: 180px; }
.xcal { display: flex; align-items: center; gap: 8px; cursor: pointer; color: var(--secondary-text-color); padding: 2px 0; }
.xcal.on { color: var(--primary-text-color); }
.legend { display: flex; gap: 14px; flex-wrap: wrap; margin-top: 6px; font-size: 13px; color: var(--secondary-text-color); }
.legend span { display: inline-flex; align-items: center; gap: 6px; }
.lg { width: 22px; height: 6px; border-radius: 3px; display: inline-block; }
.lg.yes { background: var(--primary-color); } .lg.bd { background: #00897b; }
.cev.bd, .mcev.bd { background: color-mix(in srgb, #00897b 22%, var(--card-background-color)); border-left-color: #00897b; } .lg.no { background: var(--secondary-text-color); opacity: .6; }
.xcal i { width: 22px; height: 6px; border-radius: 3px; flex: none; margin-left: auto; }
/* month view */
.mon { margin-top: 12px; overflow: auto; }
.mgrid { display: grid; grid-template-columns: 30px repeat(7, minmax(0, 1fr)); border-top: 1px solid var(--divider-color); border-left: 1px solid var(--divider-color); }
.mh { text-align: center; font-size: 13px; padding: 6px 2px; color: var(--secondary-text-color); border-right: 1px solid var(--divider-color); border-bottom: 1px solid var(--divider-color); }
.mday { min-height: 104px; padding: 3px; border-right: 1px solid var(--divider-color); border-bottom: 1px solid var(--divider-color); cursor: copy; min-width: 0; }
.mday.out { background: color-mix(in srgb, var(--primary-text-color) 3%, transparent); }
.mday.out .mnum { opacity: .45; }
.mnum { font-size: 13px; padding: 1px 4px; display: inline-block; border-radius: 10px; margin-bottom: 2px; }
.mday.today .mnum { background: var(--primary-color); color: var(--text-primary-color, #fff); font-weight: 600; }
.mcev { position: static; display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-bottom: 2px; padding: 1px 4px; border-radius: 4px; font-size: 12px; cursor: pointer;
  background: color-mix(in srgb, var(--primary-color) 22%, var(--card-background-color)); border-left: 3px solid var(--primary-color); }
.mcev.no { background: color-mix(in srgb, var(--secondary-text-color) 14%, var(--card-background-color)); border-left-color: var(--secondary-text-color); color: var(--secondary-text-color); }
.mcev.x { background: color-mix(in srgb, var(--c) 20%, var(--card-background-color)); border-left-color: var(--c); }
.mcev.sel { box-shadow: inset 0 0 0 1px var(--primary-color); }
.mwn { border: 0; border-right: 1px solid var(--divider-color); border-bottom: 1px solid var(--divider-color); background: color-mix(in srgb, var(--primary-text-color) 3%, transparent);
  color: var(--secondary-text-color); font: inherit; font-size: 12px; padding: 4px 0 0; cursor: pointer; align-self: stretch; }
button.mwn { display: flex; justify-content: center; align-items: flex-start; }
button.mwn:hover { color: var(--primary-color); }
:host([mobile]) .mgrid { grid-template-columns: 22px repeat(7, minmax(0, 1fr)); }
:host([mobile]) .mwn { font-size: 10px; }
.mmore { border: 0; background: none; color: var(--primary-color); font: inherit; font-size: 12px; padding: 0 4px; cursor: pointer; }
/* tabs: icons only at the bottom on phones */
.tabs ha-icon { display: none; }
:host([mobile]) .tabs { position: fixed; left: 0; right: 0; bottom: 0; z-index: 15; justify-content: space-around; gap: 0; padding: 0 0 env(safe-area-inset-bottom);
  background: var(--card-background-color, #fff); border-top: 1px solid var(--divider-color); overflow: hidden; }
:host([mobile]) .tabs button { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 8px 2px 6px; font-size: 11px;
  color: var(--secondary-text-color); opacity: 1; border-bottom: none; border-top: 3px solid transparent; min-width: 0; }
:host([mobile]) .tabs ha-icon { display: block; --mdc-icon-size: 22px; }
:host([mobile]) .tabs button.on { color: var(--primary-color); border-top-color: var(--primary-color); }
:host([mobile]) main { padding: 12px 10px 90px; }
:host([mobile]) #toasts { bottom: 84px; }
:host([mobile]) .mday { min-height: 70px; padding: 2px; }
:host([mobile]) .mcev { font-size: 10px; padding: 0 2px; border-left-width: 2px; }
:host([mobile]) .mcev b { display: none; }
:host([mobile]) .step { grid-template-columns: 56px auto 1fr 64px; gap: 4px 8px; padding-bottom: 6px; border-bottom: 1px solid var(--divider-color); }
:host([mobile]) .step > :nth-child(1) { grid-row: 1 / span 2; }
:host([mobile]) .step > :nth-child(2) { grid-column: 2 / span 3; }
:host([mobile]) .step > :nth-child(3) { grid-column: 4; grid-row: 2; }
:host([mobile]) .step > :nth-child(4) { grid-column: 2; grid-row: 2; }
:host([mobile]) .step > :nth-child(5) { grid-column: 3; grid-row: 2; justify-self: end; }
:host([mobile]) .step.muted { display: none; }
:host([mobile]) .cols { grid-template-columns: minmax(0, 1fr); }
:host([mobile]) .card { padding: 12px; }
footer a { color: inherit; }
`;

class BildschemaPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "routines";
    this._data = null;
    this._routines = [];
    this._dirty = false;
    this._sel = null;
    this._picker = null; // { step: index }
    this._cal = null;
    this._calErr = null;
    // The calendar always opens on today; the kind of view and the extra calendars are remembered.
    this._prefs = loadPrefs();
    this._week = mondayOf(new Date());
    this._month = monthOf(new Date());
    this._scrollToday = true;
    this._calRoutine = null;
    this._rep = { mode: "none", interval: 2, freq: "WEEKLY", days: [], end: "never", until: "", count: 10 };
    this._draft = null;
    this._openEv = null;
    this._pv = { routine: "", position: 0, playing: false, size: "tv" };
    this._settings = null;
    this._busy = false;
    this.shadowRoot.addEventListener("click", (e) => this._click(e));
    this.shadowRoot.addEventListener("input", (e) => { this._input(e); this._setStatusLater(); });
    this.shadowRoot.addEventListener("change", (e) => { this._change(e); this._setStatusLater(); });
    this.shadowRoot.addEventListener("pointermove", (e) => { if (this._drag) { this._viewPointer(e); return; } if (e.pointerType === "mouse") this._hover(e); });
    for (const ev of ["pointerdown", "pointerup", "pointercancel"]) this.shadowRoot.addEventListener(ev, (e) => { if (this._viewModal != null) this._viewPointer(e); });
    this.shadowRoot.addEventListener("pointermove", (e) => { if (this._pinch) this._viewPointer(e); });
    this.shadowRoot.addEventListener("mouseover", (e) => this._pvHover(e));
    this.shadowRoot.addEventListener("pointermove", (e) => { if (e.target.id === "pvwrap") this._pvHover(e); });
    this.shadowRoot.addEventListener("focusin", (e) => this._pvHover(e));
    this.shadowRoot.addEventListener("wheel", (e) => this._viewWheel(e), { passive: false });
    window.addEventListener("keydown", (e) => this._viewKey(e));
    this.shadowRoot.addEventListener("pointerleave", () => this._hover({ target: null }), true);
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    const lang = (hass.language || hass.locale?.language || "en").toLowerCase().startsWith("sv") ? "sv" : "en";
    if (lang !== LANG) { LANG = lang; if (!first) this._render(); }
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.hass = hass;
    for (const el of Object.values(this._ltPickers || {})) el.hass = hass;
    if (this._agCard) this._agCard.hass = hass;
    // Fetch again when HA's connection is back (e.g. after the tab was in the background).
    if (hass.connection && hass.connection !== this._conn) {
      this._conn = hass.connection;
      hass.connection.addEventListener?.("ready", () => this._load());
    }
    if (first) this._load();
  }
  set narrow(v) { this._narrow = v; this.toggleAttribute("narrow", !!v); const m = this.shadowRoot.querySelector("ha-menu-button"); if (m) m.narrow = v; }
  set panel(_v) {}

  async _ws(type, extra = {}) { return this._hass.callWS({ type: `bildschema/${type}`, ...extra }); }

  /** HA administrators see everything; other HA users only the remote control. */
  get _admin() { return !!this._hass?.user?.is_admin; }

  /** True in the standalone version: its page hands the panel a small stand-in for "hass" with standalone: true
   *  (same commands, its own websocket). Things only Home Assistant has – wake-up light, DuckDNS, text-to-speech,
   *  the sidebar – are then left out. */
  get _standalone() { return !!this._hass?.standalone; }

  async _load() {
    if (!this._admin) { this._tab = "remote"; this._render(); return; }
    if (this._loading || !this._hass) return;
    this._loading = true;
    clearTimeout(this._retryTimer);
    try {
      const data = await this._ws("get");
      // Unsaved edits are kept when data is fetched again after a reconnect.
      this._apply(data, !this._data || !this._dirty);
      this._loadError = null; this._retries = 0;
      if (this._autoReload()) return;
      this._reopenSettings();
    } catch (err) {
      // Usually HA paused the connection while the browser tab was in the background and is
      // reconnecting: try again quietly (1, 2, 4 … s, at most every 30 s) instead of giving up.
      this._loadError = errText(err);
      this._retries = (this._retries || 0) + 1;
      this._retryTimer = setTimeout(() => this._load(), Math.min(30000, 1000 * 2 ** (this._retries - 1)));
    } finally {
      this._loading = false;
    }
    this._render();
  }

  /** After an update and restart, HA runs a newer version than this (old) panel: reload the page
      by itself, unless there are unsaved changes. Never more than once per version (no loops). */
  _autoReload() {
    const server = this._data?.version;
    if (!server || newer(server, VERSION) <= 0) return false;
    let done = "";
    try { done = sessionStorage.getItem("bildschema_reloaded") || ""; } catch (_e) { /* private mode */ }
    if (this._dirty || done === server) return false;
    // Not while you are on another page in HA: wait until the panel is opened again.
    if (!this.isConnected || document.visibilityState === "hidden") { this._reloadPending = true; return false; }
    try { sessionStorage.setItem("bildschema_reloaded", server); } catch (_e) { /* ignore */ }
    location.reload();
    return true;
  }

  /** Phone: tabs at the bottom. Wide screen: the calendar sits beside the routine editor. */
  _sizeCheck() {
    const w = this.clientWidth || window.innerWidth;
    // The calendar beside the routine when both fit: the editor 44 % and the calendar 56 % of what the list leaves.
    const wide = (w - 272) * 0.44 >= EDITOR_PX && (w - 272) * 0.56 >= CAL_PX;
    const mobile = w < 700;
    if (mobile === this._mobile && wide === this._wide) return;
    const wasWide = this._wide;
    this._mobile = mobile; this._wide = wide;
    this.toggleAttribute("mobile", mobile);
    if (wide && this._tab === "calendar") this._tab = "routines";
    if (wide !== wasWide) this._scrollToday = true;
    if (this._data) this._render();
  }

  connectedCallback() {
    if (!this._ro && typeof ResizeObserver !== "undefined") { this._ro = new ResizeObserver(() => this._sizeCheck()); }
    this._ro?.observe(this);
    this._sizeCheck();
    if (!this._onMsg) {
      this._onMsg = (ev) => {
        if (ev.data?.type !== "bildschema-ready") return;
        // A new frame (the panel drew again): the last answer at once, then a fresh one.
        const fr = this.shadowRoot.getElementById("pvframe");
        if (this._pvLast?.key === this._pvKey() && fr?.contentWindow === ev.source) fr.contentWindow.postMessage({ type: "bildschema-state", state: this._pvLast.state }, location.origin);
        this._pvSend();
      };
      this._onResize = () => this._pvLayout();
    }
    if (this._reloadPending && this._autoReload()) return;
    window.addEventListener("message", this._onMsg);
    window.addEventListener("resize", this._onResize);
    if (this._tab === "preview" && !this._settingsOpen && this._data) this._startPreview();
    if (!this._onVisible) {
      this._onVisible = () => {
        if (document.visibilityState !== "visible") return;
        if (this._reloadPending && this._autoReload()) return;
        if (this._loadError || !this._data) this._load();
      };
    }
    document.addEventListener("visibilitychange", this._onVisible);
    if (this._hass && (this._loadError || !this._data)) this._load();
  }

  disconnectedCallback() {
    lockScroll(this, false);
    window.removeEventListener("message", this._onMsg);
    window.removeEventListener("resize", this._onResize);
    this._ro?.disconnect();
    this._stopPreview();
    clearTimeout(this._tlsTimer);
    clearInterval(this._bdPoll);
    document.removeEventListener("visibilitychange", this._onVisible);
  }

  _apply(data, routinesToo) {
    this._data = data;
    if (routinesToo) {
      this._routines = clone(data.routines);
      this._dirty = false;
      if (!this._routines.find((r) => r.id === this._sel)) this._sel = this._routines[0]?.id ?? null;
    }
    // Fields you have changed but not saved yet stay as you left them (other fields follow the server).
    const mine = this._settings, before = this._prevSettings;
    this._settings = clone(data.settings);
    if (mine && before && !this._screensSaved) {
      for (const k of Object.keys(mine)) if (JSON.stringify(mine[k]) !== JSON.stringify(before[k])) this._settings[k] = mine[k];
    }
    this._prevSettings = clone(data.settings);
    this._screensSaved = false;
  }

  /** The page is redrawn often; toasts live in their own layer so a redraw doesn't remove them. */
  _layers() {
    if (!this._appEl) {
      this.shadowRoot.innerHTML = `<style>${CSS}</style><div id="app"></div><div id="toasts"></div>`;
      this._appEl = this.shadowRoot.getElementById("app");
      this._toastEl = this.shadowRoot.getElementById("toasts");
    }
  }

  _toast(text, err = false) {
    this._layers();
    const t = document.createElement("div");
    t.className = "toast" + (err ? " bad" : "");
    t.textContent = text;
    this._toastEl.appendChild(t);
    setTimeout(() => t.remove(), err ? 7000 : 3000);
  }

  async _do(fn) {
    if (this._busy) { this._toast(T("Vänta lite – förra åtgärden pågår fortfarande.")); return; }
    this._busy = true;
    try { return await fn(); } catch (err) { this._toast(errText(err), true); } finally { this._busy = false; }
  }

  _img(id) { return this._data?.images.find((i) => i.id === id); }
  get _routine() { return this._routines.find((r) => r.id === this._sel); }

  // ------------------------------------------------------------ render
  _render() {
    if (!this._hass) return;
    this._layers();
    const root = this._appEl;
    const wkScroll = this._wkScroll();
    const tabs = [["routines", T("Rutiner"), T("Rutiner"), "mdi:format-list-checks"], ["calendar", T("Kalender"), T("Kalender"), "mdi:calendar-month"],
      ["preview", T("Förhandsvisning"), T("Visning"), "mdi:monitor"], ["remote", T("Fjärrkontroll"), T("Fjärrkontroll"), "mdi:remote"]]
      .filter(([k]) => !(k === "calendar" && this._wide)).filter(([k]) => this._admin || k === "remote");
    let body = "";
    if (this._tab === "remote" && !this._settingsOpen) body = `<div class="card"><div id="remotebox"></div></div>`;
    else if (!this._data && this._loadError) {
      body = `<div class="card"><h2>${esc(T("Ansluter till Home Assistant igen …"))}</h2>
        <p class="muted">${esc(this._loadError)}</p>
        <div class="actions"><button class="btn primary" data-act="retryload">${esc(T("Försök nu"))}</button></div></div>`;
    } else if (!this._data) body = `<div class="card muted">…</div>`;
    else if (this._settingsOpen) body = this._renderSettings();
    else body = this._missingNote() + (this._tab === "routines" ? (this._wide ? `<div class="merged"><div>${this._renderRoutines()}</div><div>${this._renderCalendar()}</div></div>` : this._renderRoutines())
      : this._tab === "calendar" ? this._renderCalendar() : this._renderPreview());
    // After an update the panel file is new at once, but HA runs the old code until it is restarted.
    if (this._data && this._data.version && this._data.version !== VERSION) {
      body = (newer(this._data.version, VERSION) > 0
        ? `<div class="card warnbox"><b>${esc(T("Bildschema {0} är installerat.", this._data.version))}</b>
            <div class="row" style="margin-top:6px"><span class="muted" style="flex:1">${esc(T("Spara dina ändringar och ladda om sidan för att få den nya versionen."))}</span>
            <button class="btn primary" data-act="reloadpage">${esc(T("Ladda om nu"))}</button></div></div>`
        : `<div class="card warnbox"><b>${esc(T("Starta om Home Assistant för att slutföra uppdateringen."))}</b>
            <div class="muted">${esc(T("Panelen är version {0} men Home Assistant kör fortfarande {1}. Det går inte att spara säkert förrän efter omstarten.", VERSION, this._data.version))}</div></div>`) + body;
    }
    const keep = this._focusKey();
    root.innerHTML = `<div class="top">${this._standalone ? "" : "<ha-menu-button></ha-menu-button>"}
        <nav class="tabs">${tabs.map(([k, l, short, icon]) => `<button data-act="tab" data-tab="${k}" class="${this._tab === k && !this._settingsOpen ? "on" : ""}"><ha-icon icon="${icon}"></ha-icon><span>${esc(this._mobile ? short : l)}</span></button>`).join("")}</nav>
        <span style="flex:1"></span>
        ${this._admin ? `<button class="cog ${this._settingsOpen ? "on" : ""}" data-act="settings" title="${esc(T("Inställningar"))}">⚙</button>` : ""}
        ${this._standalone && this._hass.logout ? `<button class="cog" data-act="logout" style="font-size:14px;width:auto;padding:0 8px">${esc(T("Logga ut"))}</button>` : ""}</div>
      <main class="${this._wide && this._tab === "routines" && !this._settingsOpen ? "wide" : ""}">${body}
        <footer class="muted">Bildschema ${VERSION} · <a href="https://servand.se" target="_blank" rel="noreferrer">SERVAND.se</a></footer>
      </main>
      ${this._picker ? this._renderPicker() : ""}${this._stepModal != null && this._tab === "routines" ? this._renderStepSound() : ""}${this._viewModal != null && this._tab === "routines" ? this._renderView() : ""}${this._calVisible() ? this._renderCalModal() : ""}`;
    const menu = root.querySelector("ha-menu-button");
    if (menu) { menu.hass = this._hass; menu.narrow = this._narrow; }
    if ((this._tab === "preview" || this._boardOpen()) && !this._settingsOpen) requestAnimationFrame(() => this._pvLayout());
    if (this._tab === "routines" && !this._settingsOpen) requestAnimationFrame(() => this._paintGlass());
    this._afterCal(wkScroll);
    this._refocus(keep);
    lockScroll(this, !!this.shadowRoot.querySelector(".modal"));
    if (this._boardOpen() || this._routineOpen()) { requestAnimationFrame(() => this._pvLayout()); if (this._routineOpen() && !this._pvTimer) this._startPreview(); }  // (the editors' own preview)
    if (this._isOpen("light") && this._tab === "routines") this._mountLightPickers();
    this._mountRemote();
    this._mountAgendaCard();
    if (this._kind === "board") this._drawFish();
  }

  /** A field you are typing in keeps focus (and the phone keyboard stays up) if the page is redrawn. */
  _focusKey() {
    const a = this.shadowRoot.activeElement;
    if (!a || !/^(INPUT|TEXTAREA)$/.test(a.tagName) || ["checkbox", "radio", "file", "range", "button"].includes(a.type)) return null;
    const attrs = [...a.attributes].filter((x) => x.name === "id" || x.name.startsWith("data-")).map((x) => `[${x.name}="${x.value.replace(/["\\]/g, "\\$&")}"]`).join("");
    if (!attrs) return null;
    let sel = null;
    try { sel = [a.selectionStart, a.selectionEnd]; } catch (_e) { /* number fields */ }
    return { q: `${a.tagName.toLowerCase()}${attrs}`, sel };
  }

  _refocus(keep) {
    if (!keep) return;
    const el = this.shadowRoot.querySelector(keep.q);
    if (!el || el === this.shadowRoot.activeElement) return;
    el.focus({ preventScroll: true });
    try { if (keep.sel && keep.sel[0] != null) el.setSelectionRange(keep.sel[0], keep.sel[1]); } catch (_e) { /* number fields */ }
  }

  _renderRoutines() {
    const item = (r) => {
      const total = r.steps.reduce((a, s) => a + (Number(s.minutes) || 0), 0);
      return `<button class="item ${r.id === this._sel && this._kind !== "board" ? "on" : ""}" data-act="select" data-id="${r.id}">${esc(r.name || "…")}<small>${r.agenda ? esc(T("{0} moment", r.steps.length)) : `${r.steps.length} · ${esc(dur(total))}`}</small></button>`;
    };
    const list = this._routines.filter((r) => !r.agenda).map(item).join("");
    const agendas = this._routines.filter((r) => r.agenda).map(item).join("");
    const r = this._kind === "board" ? null : this._routine;
    const ag = !!r?.agenda;
    let editor = `<div class="card muted">${esc(T("Inga rutiner ännu."))}</div>`;
    if (r) {
      const steps = r.steps.map((s, i) => {
        const img = this._img(s.image);
        return `<div class="step" data-i="${i}">
          <div class="thumb ${img ? "has" : ""}" data-act="pick" data-i="${i}" title="${esc(T("Välj bild"))}">${img
            ? `${this._glassFor(img, s.still)}<div class="vimg ${animCls(img)}" style="${this._stepBg(img, s.still)}"></div>` : "🖼"}</div>
          <input data-f="title" data-i="${i}" value="${esc(s.title)}" placeholder="${esc(T("Rubrik"))}">
          ${ag ? "<span></span>" : `<input data-f="minutes" data-i="${i}" type="number" min="0.5" step="0.5" value="${esc(s.minutes)}" title="${esc(T("Minuter"))}">`}
          <div class="row" style="flex-wrap:nowrap;gap:2px">
            <button class="icon crop ${ownView(s) ? "on" : ""}" data-act="stepview" data-i="${i}" title="${esc(T("Bildutsnitt"))}" ${img ? "" : "disabled"}>⛶</button>
            ${ag ? "" : `<button class="icon spk ${this._hasOwnSound(s) ? "on" : ""}" data-act="stepsound" data-i="${i}" title="${esc(T("Ljud för det här momentet"))}">${speakerSvg()}</button>
            `}</div>
          <div class="row" style="flex-wrap:nowrap">
            <button class="icon" data-act="up" data-i="${i}" title="${esc(T("Flytta upp"))}" ${i === 0 ? "disabled" : ""}>▲</button>
            <button class="icon" data-act="down" data-i="${i}" title="${esc(T("Flytta ner"))}" ${i === r.steps.length - 1 ? "disabled" : ""}>▼</button>
            <button class="icon" data-act="remove" data-i="${i}" title="${esc(T("Ta bort"))}">✕</button>
          </div></div>`;
      }).join("");
      editor = `${this._showRowHtml("routine", r)}<div class="card">
        <label class="field">${esc(T("Namn"))}<input data-f="name" value="${esc(r.name)}"></label>
        <div class="muted" id="hintname" style="margin:-4px 0 14px">${ag
          ? T("Rutinen utan tid visas när en händelse i kalendern som heter <b>{0}</b> börjar, och ligger kvar tills händelsen slutar.", esc(r.name))
          : T("Rutinen startar när en händelse i kalendern som heter <b>{0}</b> börjar.", esc(r.name))}</div>
        ${ag ? `<h2>${esc(T("Avbockning"))}</h2><div id="agcard" class="agcard"></div>` : ""}
        <h2>${esc(T("Moment"))}</h2>
        <div class="step muted ${ag ? "ag" : ""}" style="font-size:12px;--tw:${titleWidth(r)}"><span></span><span>${esc(T("Rubrik"))}</span><span>${ag ? "" : esc(T("Minuter"))}</span><span></span><span></span></div>
        <div class="steps ${ag ? "ag" : ""}" style="--tw:${titleWidth(r)}">${steps}</div>
        <div class="actions" style="margin-top:8px"><button class="btn" data-act="addstep">${esc(T("+ Lägg till moment"))}</button>
          ${ag ? "" : `<span class="muted" id="total">${esc(T("Totalt {0}", dur(this._total(r))))}</span>`}</div>
        <h2 style="margin-top:20px">${esc(T("Förhandsvisning"))}</h2>
        <p class="muted" style="margin-top:0">${esc(T("Så här visas rutinen på {0} (tv 16:9), med ändringarna som inte är sparade än. Peka på ett moment – här eller i listan ovan – för att se det som pågående.", this._pvTarget()?.[1] || T("skärmen")))}</p>
        ${this._pvSliderHtml()}
        ${this._pvFrameHtml()}
        ${this._routineViewHtml(r)}
        ${ag ? this._eventSoundHtml(r, ["start", "done"], { start: "När den börjar", done: "När allt är avbockat" }) : this._soundHtml(r)}
        ${this._showOnHtml(r)}
        ${ag || this._standalone ? "" : this._lightHtml(r)}
        ${scaleRows(r, "", this._isOpen("size"))}
        <div class="actions">
          <button class="btn primary" data-act="save" ${this._dirty ? "" : "disabled"}>${esc(T("Spara"))}</button>
          <button class="btn" data-act="revert" ${this._dirty ? "" : "disabled"}>${esc(T("Ångra ändringar"))}</button>
          <span style="flex:1"></span>
          <button class="btn danger" data-act="delroutine">${esc(T(ag ? "Ta bort rutin utan tid" : "Ta bort rutin"))}</button>
        </div>
        ${this._dirty ? `<div class="dirty" style="margin-top:8px">● ${esc(T("Osparade ändringar"))}</div>` : ""}
      </div>`;
    }
    if (this._kind === "board") editor = this._boardPane();
    const icon = BOARD_ICONS;
    const boards = this._bdData().boards.map((b) => `<button class="item ${this._kind === "board" && b.id === this._bdSel ? "on" : ""}" data-act="bdsel" data-id="${b.id}">${icon[b.type]} ${esc(b.title || T(BOARD_NAMES[b.type]))}<small>${esc(T(BOARD_NAMES[b.type]))}</small></button>`).join("");
    return `<div class="cols">
      <div class="card list"><div class="sublabel lh">${esc(T("Rutiner"))}</div>${list}<div class="actions"><button class="btn" data-act="newroutine">+ ${esc(T("Ny rutin"))}</button></div>
        <div class="sublabel lh" style="margin-top:18px">${esc(T("Rutiner utan tid"))}</div>${agendas}<div class="actions"><button class="btn" data-act="newagenda">+ ${esc(T("Ny rutin utan tid"))}</button></div>
        <div class="sublabel lh" style="margin-top:18px">${esc(T("Tavlor"))}</div>${boards}
        <div class="actions"><button class="btn" data-act="bdnew">+ ${esc(T("Ny tavla"))}</button></div></div>
      <div>${editor}</div></div>`;
  }

  _total(r) { return r.steps.reduce((a, s) => a + (Number(s.minutes) || 0), 0); }

  /** The editor's preview (a routine or a board): the display page itself, as on a 16:9 TV. */
  _pvFrameHtml() {
    return `<div class="pvbox" id="pvbox"><div class="pvwrap" id="pvwrap"><iframe id="pvframe" title="preview" src="/bildschema_static/display.html?v=${VERSION}#preview&lang=${LANG}" scrolling="no"></iframe></div></div>`;
  }

  /** The routine being edited, as sent to the preview (not saved). */
  _routineOpen() { return !this._settingsOpen && this._tab === "routines" && this._kind !== "board" && !!this._routine; }

  /** The pointer over a step (in the list of steps, or over the preview's row): the preview shows it as current. */
  _pvHover(e) {
    if (!this._routineOpen()) return;
    const r = this._routine;
    let i = null;
    const row = e.target.closest?.(".steps .step[data-i]");
    if (row) i = Number(row.dataset.i);
    else if (e.target.id === "pvwrap" || e.target.id === "pvframe") {
      if (this._routineDisplay(r) === "now") return;
      // Where on the page (1920 px wide, 2 rem = 21.6 px margins) – the steps' widths as on the page.
      const fr = this.shadowRoot.getElementById("pvframe"), rect = fr.getBoundingClientRect();
      const f = ((e.clientX - rect.left) / (rect.width || 1) * 1920 - 21.6) / (1920 - 43.2);
      const shown = r.steps.map((s, n) => [n, r.agenda ? 1 : Number(s.minutes) || 0]).filter(([, w]) => w > 0);
      const total = shown.reduce((a2, [, w]) => a2 + w, 0) || 1;
      let acc = 0;
      for (const [n, w] of shown) { acc += w / total; i = n; if (f < acc) break; }
    }
    if (i == null) return;
    const v = this._pvStepPos(r, i);
    if (v === this._pvCtx().st.position) return;
    this._pvSetPos(v);
    this._pvSendSoon();
  }

  /** The routine the preview plays (the one being edited, or the one chosen in the preview tab) and where it is:
      `st.position` = seconds for a timed routine, 0–1000 across the steps for an untimed one. */
  _pvCtx() {
    if (this._routineOpen()) {
      const r = this._routine;
      if (this._edPv?.r !== r) this._edPv = { r, position: 0, playing: false };
      return { r, st: this._edPv };
    }
    const r = this._tab === "preview" && !this._settingsOpen && this._data.routines.find((x) => x.id === this._pv.routine);
    return r ? { r, st: this._pv } : { r: null, st: {} };
  }
  _pvMax(r) { return r.agenda ? 1000 : Math.round(this._total(r) * 60); }
  /** An untimed routine: the step at a place on the slider (two steps: the second from the middle). */
  _pvStepAt(r, v) { return Math.max(0, Math.min(r.steps.length - 1, Math.floor(v * r.steps.length / 1000))); }
  /** Where step i is on the slider: just after it begins (timed), the middle of its part (untimed). */
  _pvStepPos(r, i) {
    if (r.agenda) return Math.round((i + 0.5) * 1000 / Math.max(1, r.steps.length));
    return Number(r.steps[i]?.minutes) > 0 ? r.steps.slice(0, i).reduce((a, s) => a + (Number(s.minutes) || 0), 0) * 60 + 1 : 0;
  }
  _pvLabel(r, v) {
    if (r.agenda) return r.steps.length ? T("Moment {0} av {1}", this._pvStepAt(r, v) + 1, r.steps.length) : "";
    const mmss = (sec) => `${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, "0")}`, max = this._pvMax(r);
    return `${mmss(Math.min(v, max))} / ${mmss(max)}`;
  }
  /** The slider (▶ for timed routines) – the preview tab and the routine editors. */
  _pvSliderHtml() {
    const { r, st } = this._pvCtx();
    if (!r) return "";
    const max = this._pvMax(r), v = Math.min(st.position || 0, max);
    return `<div class="row" style="margin-top:12px">
        ${r.agenda ? "" : `<button class="btn small" data-act="pvplay">${st.playing ? "⏸" : "▶"}</button>`}
        <input type="range" min="0" max="${max}" step="1" value="${v}" data-pv="position" style="flex:1;min-width:180px">
        <span class="muted" id="pvtime" style="font-variant-numeric:tabular-nums">${esc(this._pvLabel(r, v))}</span>
      </div>`;
  }
  /** A new place (slider, pointer, playing): stored and shown on the slider. */
  _pvSetPos(v, playing = false) {
    const { r, st } = this._pvCtx();
    if (!r) return;
    st.position = v; st.playing = playing;
    const sl = this.shadowRoot.querySelector('[data-pv="position"]'), tl = this.shadowRoot.getElementById("pvtime");
    const b = this.shadowRoot.querySelector('[data-act="pvplay"]');
    if (sl) sl.value = Math.min(v, this._pvMax(r));
    if (tl) tl.textContent = this._pvLabel(r, v);
    if (b) b.textContent = playing ? "⏸" : "▶";
  }

  /** What the preview shows (its last answer is reused only for the same). */
  _pvKey() { return [this._tab, this._kind, this._bdSel, this._routine?.id, this._pv.routine, this._pv.place].join("|"); }

  _pvSendSoon() { clearTimeout(this._pvSoonT); this._pvSoonT = setTimeout(() => this._pvSend(), 120); }

  // ------------------------------------------------------------ picture framing per step
  /** Width/height of a step's box in the row and of the big box, on a 1080p TV. */
  _ratios(r, i) {
    // Measured on the page at 1920×1080 (u = 1 rem = 10.8 px); the big box depends on the routine's Display.
    const u = 10.8, now = this._routineDisplay(r) === "now";
    if (r.agenda) {
      // An untimed routine: every step as wide as with all of them shown (padding 0.6 rem on both sides).
      const n = Math.max(1, r.steps.length);
      return { row: ((1920 - 4 * u) / n - 1.2 * u) / (28 * u), big: now ? 1.908 : 2.078 };
    }
    const steps = r.steps.filter((s) => Number(s.minutes) > 0);
    const total = steps.reduce((a, s) => a + Number(s.minutes), 0) || 1;
    const avail = 1920 - 4 * u - 1.2 * u * Math.max(0, steps.length - 1);
    const w = Math.max(8, (Number(r.steps[i].minutes) || 0) / total * avail);
    return { row: w / (28 * u), big: now ? 2.046 : 2.467 };
  }

  _renderView() {
    const r = this._routine, i = this._viewModal, step = r?.steps[i];
    const img = step && this._img(step.image);
    if (!img) return "";
    const ratios = this._ratios(r, i);
    // A moving picture: the row shows the chosen still frame (as on the display when the step is not
    // active), the big box always moves (as when the step is active).
    const moving = (img.frames || 1) > 1;
    const frameUrl = moving ? (this._frameUrls?.[`${img.id}:${Math.min(step.still || 0, img.frames - 1)}`] || img.still_url || img.url) : img.url;
    const srcFor = (where) => (where === "row" ? frameUrl : img.url);
    const block = (where, label) => {
      const v = { fit: "contain", x: 50, y: 50, zoom: 1, ...(step.view?.[where] || {}) };
      const ir = this._imgRatio(img), fill = ir ? fillSize(where, ratios[where], ir) : null;
      const kmax = Math.max(4, (fill || 1) * 3), k = fill ? viewSize(v, fill) : 1;
      // A logarithmic slider (the same step zooming out as in); marks at "whole picture" and "fills the box".
      const pos = (x) => Math.round(Math.log(x / SIZE_MIN) / Math.log(kmax / SIZE_MIN) * 1000);
      // On a phone the boxes are made to fit the window (and lower, so there is room to scroll beside them).
      const room = this._mobile ? Math.max(160, Math.min(window.innerWidth, this.clientWidth || window.innerWidth) - 60) : 560;
      const h = this._mobile ? 150 : 220, w = Math.round(Math.min(room, h * ratios[where]));
      return `<div class="vblock"><div class="sublabel">${esc(T(label))}</div>
        <div class="vprev" data-vt="${where}" style="width:${w}px;height:${Math.round(w / ratios[where])}px">
          ${this._data.settings.blur_bg !== false && v.fit !== "cover" && !img.transparent ? `<div class="vglass" data-img="${esc(img.id)}" data-frame="${where === "row" && moving ? Math.min(step.still || 0, img.frames - 1) : 0}"></div>` : ""}
          <div class="vimg" style="background-image:url('${esc(srcFor(where))}');${previewInset(where, v)}${viewCss(v)}"></div>
          <div class="vdur">${esc(dur(step.minutes))}</div>
          <div class="vdot" style="left:${v.x}%;top:${v.y}%"></div></div>
        <div class="vsize">${fill ? `<span title="${esc(T("Mindre"))}">−</span>
          <input type="range" min="0" max="1000" step="1" data-vsize="${where}" data-fill="${fill}" data-kmax="${kmax}" value="${pos(k)}" list="vmarks-${where}">
          <datalist id="vmarks-${where}"><option value="${pos(1)}" label="${esc(T("Hela bilden"))}"></option><option value="${pos(fill)}" label="${esc(T("Fyller rutan"))}"></option></datalist>
          <span title="${esc(T("Större"))}">+</span>` : `<span class="muted">…</span>`}
          <button class="btn small" data-act="viewreset" data-vt="${where}">${esc(T("Återställ"))}</button></div>
        ${fill ? `<div class="muted vsizel" data-vsizel="${where}">${esc(this._sizeLabel(k, fill))}</div>` : ""}</div>`;
    };
    return `<div class="modal" data-act="closeview"><div class="card" data-stop="1" style="width:min(820px,100%)">
      <h2>⛶ ${esc(T("Bildutsnitt för \"{0}\"", step.title || T("moment {0}", i + 1)))}</h2>
      <p class="muted" style="margin-top:0">${esc(T("Klicka eller dra i bilden för att välja vilken del som ska synas, och ändra storleken med reglaget (eller nyp/zooma i bilden). Proportionerna gäller en liggande 1080p-skärm."))}</p>
      <div class="vblocks">${block("row", "I raden")}${block("big", "Stora bilden längst ner")}</div>
      <div class="vkeys">
        <button class="btn small ${this._vMod === "y" ? "on" : ""}" data-vmod="y">↕ ${esc(T("Bara upp/ner"))} <span class="muted">(shift)</span></button>
        <button class="btn small ${this._vMod === "x" ? "on" : ""}" data-vmod="x">↔ ${esc(T("Bara i sidled"))} <span class="muted">(ctrl)</span></button>
        <button class="btn small" data-vcenter="1">⊕ ${esc(T("Centrera"))} <span class="muted">(${esc(T("mellanslag"))})</span></button>
        <div class="muted" style="flex-basis:100%">${esc(T("Håll in en knapp (eller tangent) medan du drar. Centrera tillsammans med ↕ eller ↔ centrerar bara åt det hållet. Gäller rutan du senast rörde."))}</div>
      </div>
      ${(img.frames || 1) > 1 ? `<div class="stillbox">
        <div class="sublabel">${esc(T("Rörlig bild: den rör sig bara när momentet är aktivt. Övrig tid visas den här bildrutan:"))}</div>
        <div class="row" style="align-items:center;gap:14px">
          <img id="stillprev" alt="" style="height:120px;max-width:240px;object-fit:contain;border-radius:8px;border:1px solid var(--divider-color);background:#1c232b">
          <div style="flex:1;min-width:200px">
            <input type="range" min="0" max="${img.frames - 1}" step="1" data-still="1" value="${Math.min(step.still || 0, img.frames - 1)}" style="width:100%">
            <div class="muted" id="stilllabel">${esc(T("Bildruta {0} av {1}", (Math.min(step.still || 0, img.frames - 1)) + 1, img.frames))}</div>
          </div></div></div>` : ""}
      <div class="actions"><button class="btn primary" data-act="closeview">${esc(T("Klar"))}</button>
        <button class="btn" data-act="viewundo" ${(this._vHist?.length || 0) < 2 ? "disabled" : ""}>↶ ${esc(T("Ångra"))} <span class="muted">(ctrl+Z)</span></button></div>
    </div></div>`;
  }

  /** Show the chosen still frame (fetched from HA, small) – debounced while dragging the slider. */
  /** After a drag in the framing: the step's ⛶ mark and the routine's preview behind the window. */
  _viewMarks() {
    const r = this._routine, s = r?.steps[this._viewModal];
    if (!s) return;
    this.shadowRoot.querySelector(`[data-act="stepview"][data-i="${this._viewModal}"]`)?.classList.toggle("on", ownView(s));
    this._pvSend();
  }

  _stillPreview() {
    const r = this._routine, step = r?.steps[this._viewModal];
    const img = step && this._img(step.image);
    if (!img || (img.frames || 1) < 2) return;
    clearTimeout(this._stillTimer);
    const frame = Math.min(step.still || 0, img.frames - 1);
    this._stillTimer = setTimeout(async () => {
      try {
        const res = await this._ws("frame", { image_id: img.id, frame });
        (this._frameUrls ||= {})[`${img.id}:${frame}`] = res.url;
        if ((this._routine?.steps[this._viewModal]?.still || 0) !== frame) return;
        const el = this.shadowRoot.getElementById("stillprev");
        if (el) el.src = res.url;
        // The row preview follows the chosen frame.
        const box = this.shadowRoot.querySelector('.vprev[data-vt="row"]');
        if (box) {
          const fg = box.querySelector(".vimg");
          if (fg) fg.style.backgroundImage = `url('${res.url}')`;
          const c = box.querySelector(".vglass");
          if (c && c.dataset.frame !== String(frame)) { c.dataset.frame = String(frame); this._paintGlass(); }
        }
      } catch (_e) { /* no preview */ }
    }, 120);
  }

  /** The same glass as on the display page, made by Bildschema for exactly this box (its shape, where the picture
   *  is in it, focus point, zoom) – kept here, so the same box asks only once. */
  _paintGlass() {
    const step = this._routine?.steps[this._viewModal];
    this._glass ||= {};
    const r2 = (n) => Math.round(n * 100) / 100;
    for (const c of this.shadowRoot.querySelectorAll(".vglass")) {
      const box = c.parentElement, fg = box.querySelector(".vimg");
      const bw = box.clientWidth, bh = box.clientHeight;
      if (!fg || !bw || !bh || !c.dataset.img) continue;
      const where = box.dataset.vt;
      const v = (where && step && step.view?.[where]) || {};
      const q = { ar: r2(bh / bw), ex: r2(fg.offsetLeft / bw), ey: r2(fg.offsetTop / bh), ew: r2(fg.offsetWidth / bw), eh: r2(fg.offsetHeight / bh),
        x: Math.round(v.x ?? 50), y: Math.round(v.y ?? 50), z: r2(v.zoom || 1),
        b: Math.round(Math.min(0.05, 5 / (bw * 1.06)) * 1000) / 1000, w: Math.max(16, Math.min(240, Math.round(bw / 80) * 8)) };
      const key = `${c.dataset.img}:${c.dataset.frame || 0}:${JSON.stringify(q)}`;
      c.dataset.key = key;
      const show = (url) => { if (c.dataset.key === key && url) c.style.backgroundImage = `url('${url}')`; };
      const hit = this._glass[key];
      if (typeof hit === "string") { show(hit); continue; }
      if (!hit) {
        this._glass[key] = this._ws("glass", { image_id: c.dataset.img, frame: Number(c.dataset.frame || 0), p: q })
          .then((res) => (this._glass[key] = res.url), () => { delete this._glass[key]; return ""; });
      }
      this._glass[key].then?.(show);
    }
  }

  /** Glass behind a step's thumbnail (the whole picture). */
  _glassFor(img, frame = 0) {
    if (!img || this._data.settings.blur_bg === false || img.transparent) return "";
    const fr = (img.frames || 1) > 1 ? Math.min(Number(frame) || 0, img.frames - 1) : 0;
    return `<div class="vglass" data-img="${esc(img.id)}" data-frame="${fr}"></div>`;
  }

  /** A step's picture as a background: a moving picture shows the step's chosen frame when still (as on the display
      page), and moves under the pointer. The frame is fetched once (the page is drawn again when it has come). */
  _stepBg(img, frame) {
    const fr = (img.frames || 1) > 1 ? Math.min(Number(frame) || 0, img.frames - 1) : 0;
    if (!fr || !img.still_url) return bgCss(img);
    const key = `${img.id}:${fr}`, c = (this._frameUrls ||= {});
    if (!c[key] && !(this._frameWant ||= new Set()).has(key)) {
      this._frameWant.add(key);
      this._ws("frame", { image_id: img.id, frame: fr }).then((res) => { c[key] = res.url; this._render(); }, () => {});
    }
    return c[key] ? `--still:url('${esc(c[key])}');--anim:url('${esc(img.url)}');` : bgCss(img);
  }

  _viewObj(where) {
    const step = this._routine.steps[this._viewModal];
    if (!step.view) step.view = {};
    if (!step.view[where]) step.view[where] = { fit: "contain", x: 50, y: 50, zoom: 1 };
    return step.view[where];
  }

  /** Update one preview without redrawing (so dragging stays smooth). */
  /** Undo in the framing window: the step's framing (both boxes) and still frame after each change. */
  _vSnap() {
    const s = this._routine?.steps[this._viewModal];
    if (!s) return null;
    const d = { fit: "contain", x: 50, y: 50, zoom: 1 };
    return { key: JSON.stringify([{ ...d, ...(s.view?.row || {}) }, { ...d, ...(s.view?.big || {}) }, s.still || 0]),
      view: s.view ? JSON.parse(JSON.stringify(s.view)) : null, still: s.still || 0 };
  }
  _vCommit() {
    clearTimeout(this._vCommitT);
    const snap = this._vSnap(), h = this._vHist;
    if (!snap || !h) return;
    if (h[h.length - 1]?.key !== snap.key) h.push(snap);
    const btn = this.shadowRoot.querySelector('[data-act="viewundo"]');
    if (btn) btn.disabled = h.length < 2;
  }
  _vCommitSoon() { clearTimeout(this._vCommitT); this._vCommitT = setTimeout(() => this._vCommit(), 350); }
  _vUndo() {
    this._vCommit();
    const h = this._vHist, s = this._routine?.steps[this._viewModal];
    if (!h || h.length < 2 || !s) return;
    h.pop();
    const back = h[h.length - 1];
    s.view = back.view ? JSON.parse(JSON.stringify(back.view)) : null;
    if (back.still) s.still = back.still; else delete s.still;
    this._dirty = true;
    this._render(); this._stillPreview(); this._paintGlass(); this._viewMarks();
  }

  _viewPaint(where) {
    this._vCommitSoon();
    const prev = this.shadowRoot.querySelector(`.vprev[data-vt="${where}"]`);
    if (!prev) return;
    const v = this._viewObj(where);
    const im = prev.querySelector(".vimg");
    const pic = this._img(this._routine.steps[this._viewModal].image);
    // Keep the picture already shown (the chosen still frame in the row, the moving picture in the big box).
    const bg = im.style.backgroundImage || `url('${pic.url}')`;
    im.setAttribute("style", `${previewInset(where, v)}${viewCss(v)}`);
    im.style.backgroundImage = bg;
    // The glass (fetched from the server for each framing) only when the picture has stopped moving – during a drag
    // or a pinch it would be fetched for every step and swapped in out of order (flicker).
    if (!this._drag && !this._pinch) { clearTimeout(this._glassT); this._glassT = setTimeout(() => this._paintGlass(), 150); }
    const dot = prev.querySelector(".vdot");
    dot.style.left = `${v.x}%`; dot.style.top = `${v.y}%`;
    this._dirty = true;
    for (const b of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) b.disabled = false;
  }

  /** Which way a drag may move the picture now: "y" (shift or the ↕ button held), "x" (ctrl or ↔), or both. */
  _vAxis(e) {
    if (e.shiftKey || this._vMod === "y") return "y";
    if (e.ctrlKey || e.metaKey || this._vMod === "x") return "x";
    return null;
  }

  _viewPointer(e) {
    // The hold buttons (↕ ↔): held while pressed (with a finger on the picture at the same time on a phone).
    const mod = e.target.closest?.("[data-vmod]");
    if (mod && e.type === "pointerdown") { this._vMod = mod.dataset.vmod; mod.classList.add("on"); mod.setPointerCapture?.(e.pointerId); this._vModPtr = e.pointerId; return; }
    if (this._vModPtr === e.pointerId && (e.type === "pointerup" || e.type === "pointercancel")) {
      this._vMod = null; this._vModPtr = null; this.shadowRoot.querySelectorAll("[data-vmod].on").forEach((b) => b.classList.remove("on")); return;
    }
    const prev = e.target.closest?.(".vprev");
    const pts = (this._vPts ||= new Map());
    if (e.type === "pointerdown" && prev) {
      pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
      this._vLast = prev.dataset.vt;
      if (pts.size === 2) { this._drag = null; this._pinch = { where: prev.dataset.vt, d: this._ptsDist(), k: this._vSize(prev.dataset.vt) }; }
      else { this._drag = prev.dataset.vt; prev.setPointerCapture?.(e.pointerId); }
    }
    if (e.type === "pointerup" || e.type === "pointercancel") {
      pts.delete(e.pointerId);
      // Only what changed is drawn again (a whole new page made the boxes jump on a phone).
      if (this._pinch && pts.size < 2) { this._pinch = null; this._paintGlass(); return; }
      if (this._drag) { this._drag = null; this._stillPreview(); this._paintGlass(); this._viewMarks(); }
      return;
    }
    if (pts.has(e.pointerId)) pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (this._pinch && pts.size === 2 && e.type === "pointermove") {  // two fingers: zoom
      const d = this._ptsDist();
      if (d > 10 && this._pinch.d > 10) this._vSetSize(this._pinch.where, this._pinch.k * d / this._pinch.d);
      return;
    }
    if (!this._drag) return;
    const box = this.shadowRoot.querySelector(`.vprev[data-vt="${this._drag}"]`).getBoundingClientRect();
    const v = this._viewObj(this._drag), axis = this._vAxis(e);
    if (axis !== "y") v.x = Math.round(Math.max(0, Math.min(100, (e.clientX - box.left) / box.width * 100)));
    if (axis !== "x") v.y = Math.round(Math.max(0, Math.min(100, (e.clientY - box.top) / box.height * 100)));
    this._viewPaint(this._drag);
  }

  _ptsDist() {
    const [a, b] = [...this._vPts.values()];
    return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
  }

  /** A new picture in a step: each box fills, unless most of the picture would be cut away there (then the whole
      picture). Only while the step still has the untouched default. */
  async _newImageView(step) {
    const img = step && this._img(step.image);
    if (!img) return;
    for (let n = 0; n < 50 && !this._imgRatio(img); n++) await new Promise((res) => setTimeout(res, 100));
    const ir = this._imgRatio(img), r = this._routine, i = r?.steps.indexOf(step);
    if (!ir || i == null || i < 0 || step.image !== img.id) return;
    const ratios = this._ratios(r, i);
    let changed = false;
    for (const where of ["row", "big"]) {
      const v = step.view?.[where];
      if (v && JSON.stringify(v) !== JSON.stringify(DEFAULT_VIEW)) continue;
      const nv = defaultView(ratios[where], ir);
      if (nv.fit !== "cover") { step.view = { ...(step.view || {}), [where]: nv }; changed = true; }
    }
    if (changed) { this._dirty = true; this._render(); }
  }

  /** The picture's width / height (fetched once per picture; the modal is drawn again when it is known). */
  _imgRatio(img) {
    const c = (this._imgRatios ||= {});
    if (c[img.id]) return c[img.id];
    if (c[img.id] === undefined) {
      c[img.id] = 0;
      const im = new Image();
      im.onload = () => { if (im.naturalWidth && im.naturalHeight) { c[img.id] = im.naturalWidth / im.naturalHeight; if (this._viewModal != null) this._render(); } };
      im.src = img.still_url || img.url;
    }
    return 0;
  }

  /** The slider's size for a box (1 = whole picture), and setting it. */
  _vInfo(where) {
    const step = this._routine.steps[this._viewModal], img = this._img(step.image), ir = img && this._imgRatio(img);
    return ir ? fillSize(where, this._ratios(this._routine, this._viewModal)[where], ir) : null;
  }
  _vSize(where) { const fill = this._vInfo(where); return fill ? viewSize(this._viewObj(where), fill) : 1; }
  _vSetSize(where, k) {
    const fill = this._vInfo(where);
    if (!fill) return;
    const kmax = Math.max(4, fill * 3);
    k = Math.max(SIZE_MIN, Math.min(kmax, k));
    sizeToView(this._viewObj(where), k, fill);
    const sl = this.shadowRoot.querySelector(`[data-vsize="${where}"]`);
    if (sl) sl.value = Math.round(Math.log(k / SIZE_MIN) / Math.log(kmax / SIZE_MIN) * 1000);
    const lb = this.shadowRoot.querySelector(`[data-vsizel="${where}"]`);
    if (lb) lb.textContent = this._sizeLabel(k, fill);
    this._viewPaint(where);
  }
  _sizeLabel(k, fill) {
    if (Math.abs(k - 1) < 0.02) return T("Hela bilden");
    if (k >= fill * 0.985 && k <= fill * 1.02) return T("Fyller rutan");
    return k < 1 ? T("Mindre än hela bilden") : k < fill ? T("Mellan hela bilden och fylld ruta") : T("Inzoomad");
  }

  /** Centre the picture in the box last touched: both ways, or only one (with ↕ = up/down, ↔ = sideways). */
  _vCenter(axis) {
    const where = this._vLast || "row";
    const v = this._viewObj(where);
    if (axis !== "x") v.y = 50;
    if (axis !== "y") v.x = 50;
    this._viewPaint(where);
    this._viewMarks();
  }

  /** Space (with shift/ctrl) centres; a touchpad pinch (wheel with ctrl) zooms. */
  _viewKey(e) {
    if (this._viewModal != null && (e.ctrlKey || e.metaKey) && !e.shiftKey && (e.key === "z" || e.key === "Z")) { e.preventDefault(); this._vUndo(); return; }
    if (this._viewModal == null || e.key !== " " || /INPUT|SELECT|TEXTAREA|BUTTON/.test(e.target?.tagName || "")) return;
    e.preventDefault();
    this._vCenter(e.shiftKey ? "y" : (e.ctrlKey || e.metaKey) ? "x" : null);
  }
  _viewWheel(e) {
    // A touchpad pinch comes as a wheel with ctrl (an ordinary wheel scrolls the page as usual).
    const prev = e.composedPath?.().find?.((x) => x.classList?.contains("vprev"));
    if (this._viewModal == null || !prev || !e.ctrlKey) return;
    e.preventDefault();  // (also keeps the page from scrolling)
    this._vLast = prev.dataset.vt;
    const k = this._vSize(prev.dataset.vt) * Math.exp(-e.deltaY * 0.01);
    this._vSetSize(prev.dataset.vt, k);
    clearTimeout(this._wheelT); this._wheelT = setTimeout(() => this._paintGlass(), 200);
  }

  _renderPicker() {
    const r = this._routine;
    const cur = r?.steps[this._picker.step]?.image;
    const tiles = this._data.images.filter((img) => !img.photo).map((img) => `
      <div class="tile ${img.id === cur ? "on" : ""} ${animCls(img)}" data-act="choose" data-id="${img.id}" style="${bgCss(img)}">
        <button class="icon del" data-act="delimg" data-id="${img.id}" title="${esc(T("Ta bort"))}">✕</button>
        ${img.name ? `<div class="name">${esc(img.name)}</div>` : ""}</div>`).join("");
    return `<div class="modal" data-act="closepicker"><div class="card" data-stop="1">
      <h2>${esc(T("Välj bild"))}</h2>
      <div class="row">
        <label class="btn primary">⤒ ${esc(this._uploading ? T("Laddar upp …") : T("Ladda upp bilder"))}
          <input type="file" accept="image/*" multiple data-f="upload" style="display:none"></label>
        <button class="btn ${this._picker.media ? "primary" : ""}" data-act="mediabrowse">${esc(T("Från Home Assistant"))}</button>
        <button class="btn" data-act="choose" data-id="">${esc(T("Ingen bild"))}</button>
        <span style="flex:1"></span><button class="btn" data-act="closepicker">${esc(T("Stäng"))}</button>
      </div>
      ${this._picker.media ? this._renderMedia()
        : tiles ? `<div class="gallery">${tiles}</div>` : `<p class="muted">${esc(T("Inga bilder ännu – ladda upp några."))}</p>`}
    </div></div>`;
  }

  // ------------------------------------------------------------ Home Assistant's media library
  _renderMedia() {
    const m = this._picker.media;
    if (m.error) return `<p class="err">${esc(m.error)}</p>`;
    if (!m.node) return `<p class="muted">…</p>`;
    const kids = (m.node.children || []).filter((c) => c.can_expand || isImage(c));
    const tiles = kids.map((c, i) => c.can_expand
      ? `<div class="tile folder" data-act="mediaopen" data-n="${i}"><span>📁</span><div class="name">${esc(c.title)}</div></div>`
      : `<div class="tile mimg" data-act="mediapick" data-n="${i}" data-mid="${esc(c.media_content_id)}" ${c.thumbnail ? `style="background-image:url('${esc(c.thumbnail)}')"` : ""}>
          <div class="name">${esc(c.title)}</div></div>`).join("");
    return `<div class="row" style="margin-top:12px">
        ${m.stack.length ? `<button class="btn small" data-act="mediaback">◀ ${esc(T("Tillbaka"))}</button>` : ""}
        <b>${esc(m.node.title || T("Media"))}</b>${m.importing ? `<span class="muted">${esc(T("Hämtar bilden …"))}</span>` : ""}</div>
      ${tiles ? `<div class="gallery">${tiles}</div>` : `<p class="muted">${esc(T("Inga bilder här."))}</p>`}
      <p class="muted">${esc(T("Bilden kopieras in i Bildschema (förminskad), så att skärmarnas sidor kan visa den utan inloggning."))}</p>`;
  }

  async _mediaOpen(id) {
    const m = this._picker.media;
    try {
      m.node = await this._hass.callWS(id ? { type: "media_source/browse_media", media_content_id: id } : { type: "media_source/browse_media" });
      m.error = null;
    } catch (err) {
      m.error = errText(err);
    }
    this._render();
    this._mediaThumbs();
  }

  /** Local pictures have no thumbnail; ask HA for a signed address for each one shown. */
  async _mediaThumbs() {
    const tiles = [...this.shadowRoot.querySelectorAll(".tile.mimg")].filter((t) => !t.style.backgroundImage).slice(0, 80);
    await Promise.all(tiles.map(async (t) => {
      try {
        const res = await this._hass.callWS({ type: "media_source/resolve_media", media_content_id: t.dataset.mid });
        t.style.backgroundImage = `url('${res.url}')`;
      } catch (_e) { /* no preview */ }
    }));
  }

  async _mediaPick(child) {
    const m = this._picker.media, step = this._picker.step;
    m.importing = true; this._render();
    try {
      const res = await this._ws("import_media", { media_content_id: child.media_content_id, name: (child.title || "").replace(/\.[^.]+$/, "") });
      this._apply(res, false);
      const r = this._routine;
      if (r?.steps[step]) { setStepImage(r.steps[step], res.image.id); this._newImageView(r.steps[step]); this._dirty = true; }
      this._picker = null;
    } catch (err) {
      m.importing = false;
      this._toast(errText(err), true);
    }
    this._render();
  }

  /** Address of the display page; view = "timeline" or "now" for the part pages, clear = no background. */
  _displayUrl(view = "") {
    const s = this._data.settings;
    if (s.http === false && s.https) return this._httpsUrl(view);
    const host = location.hostname;
    const q = [];
    // Standalone: the panel is on "/" too, so the display page always has the key in its address.
    if (s.require_key || this._standalone) q.push(`k=${encodeURIComponent(s.key)}`);
    if (view) q.push(`view=${view}`);
    return `http://${host.includes(":") ? `[${host}]` : host}:${s.port}/${q.length ? "?" + q.join("&") : ""}`;
  }

  /** HTTPS address (for https pages): the DuckDNS name when there is one. */
  _httpsUrl(view = "") {
    const s = this._data.settings;
    const host = s.tls_domain || location.hostname;
    const q = [];
    if (s.require_key) q.push(`k=${encodeURIComponent(s.key)}`);
    if (view) q.push(`view=${view}`);
    return `https://${host}:${s.https_port || 8125}/${q.length ? "?" + q.join("&") : ""}`;
  }

  // ------------------------------------------------------------ preview of the display page
  // ------------------------------------------------------------ boards (high score, checklist, photos)
  _bdData() {
    if (!this._bd) this._bd = clone(this._data.boards || { boards: [], night: { enabled: false, from: "22:00", to: "06:00" } });
    if (!this._bd.night) this._bd.night = { enabled: false, from: "22:00", to: "06:00" };
    return this._bd;
  }

  /** Where a board can be shown now: every screen ("screen:<id>", name, screen). */
  _bdTargets() {
    return (this._data.settings.screens || []).filter((sc) => sc.enabled !== false).map((sc) => [`screen:${sc.id}`, sc.name || T(SCREEN_NAMES[sc.type] || sc.type), sc]);
  }

  _isOpen(key) { return !!this._opened?.has(key); }

  /** A list the server decides (themes, screen types, board types); `fallback` until it has answered. */
  _list(name, fallback) { return this._data?.lists?.[name] || fallback; }
  _themes() { return this._list("themes", Object.keys(THEME_NAMES)).map((v) => [v, THEME_NAMES[v] || v]); }

  _boardOpen() { return !this._settingsOpen && this._tab === "routines" && this._kind === "board"; }
  _bdCur() { return this._bdData().boards.find((x) => x.id === this._bdSel) || null; }

  _boardPane() {
    const b = this._bdCur();
    if (!b) return `<div class="card muted">${esc(T("Skapa en tavla till vänster."))}</div>`;
    const status = this._bdStatusText();
    return `${this._showRowHtml("board", b)}${this._boardEditor(b, status)}
      <div class="card"><h2>${esc(T("Förhandsvisning"))}</h2>
        <p class="muted" style="margin-top:0">${esc(T("Så här visas tavlan på {0} (tv 16:9), med ändringarna som inte är sparade än. Det som ändras med egna knappar (t.ex. fiskar och pokaler) syns när du sparat.", this._pvTarget()?.[1] || T("skärmen")))}</p>
        ${this._pvFrameHtml()}</div>`;
  }

  /** "Show now" on one address or screen at a time; each place has its own, independent of the others. */
  /** "Show now on …" – the same for routines (timed and untimed) and boards: on its own screens (the default), one
      screen or every screen; "Stop showing" when it is shown by hand; for a routine that runs by the calendar also
      "Stop this time". */
  _showRowHtml(kind, x) {
    const targets = this._bdTargets(), ov = this._data.boards?.overrides || {};
    const opts = [["own", kind === "board" ? "Tavlans skärmar" : "Rutinens skärmar"], ...targets.map(([k, label]) => [k, label]), ["all", "Alla skärmar"]];
    if (!opts.some(([k]) => k === this._showOn)) this._showOn = "own";
    const names = Object.fromEntries(targets.map(([k, label]) => [k, label]));
    let on = [];
    if (kind === "board") on = Object.keys(ov).filter((k) => ov[k] === x.id).map((k) => names[k] || k);
    else for (const m of (this._data.manual || []).filter((mm) => mm.routine === x.id)) {
      on.push(...(m.screens || targets.map(([k]) => k.slice(7))).map((id) => names[`screen:${id}`] || id));
    }
    const scheduled = kind !== "board" && this._runsNow().some((r) => !r.manual && r.routine === x.id);
    return `<div class="card shownow">
      <div class="row"><b>${esc(T("Visa nu på"))}</b>
        <select data-showon="1" style="flex:1;min-width:180px">${opts.map(([k, l]) => `<option value="${esc(k)}" ${k === this._showOn ? "selected" : ""}>${esc(T(l))}</option>`).join("")}</select>
        <button class="btn primary" data-act="shownow" data-kind="${kind}" data-id="${esc(x.id)}">▶ ${esc(T("Visa nu"))}</button></div>
      ${on.length ? `<div class="row showing"><span class="dot"></span><span style="flex:1">${esc(T("Visas nu på {0}", [...new Set(on)].join(", ")))}</span>
        <button class="btn" data-act="showstop" data-kind="${kind}" data-id="${esc(x.id)}">■ ${esc(T("Sluta visa"))}</button></div>` : ""}
      ${scheduled ? `<div class="row showing"><span class="dot"></span><span style="flex:1">${esc(T("Pågår enligt kalendern"))}</span>
        <button class="btn" data-act="stopnow" data-rid="${esc(x.id)}">■ ${esc(T("Stoppa den här gången"))}</button></div>` : ""}
      <p class="muted" style="margin:6px 0 0">${esc(T(kind === "board" ? "Visas tills du slutar visa den eller en rutin börjar på skärmen. En skärm som är avstängd slås på." : "Startar rutinen nu. En skärm som är avstängd slås på."))}</p>
    </div>`;
  }

  /** "Show now" / "Stop showing" for a routine or a board (saved first): the server's "show" / "stop". */
  async _showNow(kind, id, stop) {
    const ids = (this._data.settings.screens || []).filter((sc) => sc.enabled !== false).map((sc) => sc.id);
    try {
      if (kind === "board") {
        if (!(this._data.boards?.boards || []).some((x) => x.id === id)) { this._toast(T("Spara tavlan först."), true); return; }
      } else if (this._dirty && !(await this._saveRoutines())) return;
      const ref = `${kind === "board" ? "b" : "r"}:${id}`;
      const screens = this._showOn === "all" ? ids : this._showOn === "own" ? null : [this._showOn.slice(7)];
      this._apply(await this._ws(stop ? "stop" : "show", stop ? { ref } : { ref, screens }), false);
      this._toast(stop ? T("Visas inte längre.") : T("Visas nu."));
      this._render();
    } catch (err) { this._toast(errText(err), true); }
  }

  _boardEditor(b, status = "") {
    const i = this._bd.boards.indexOf(b);
    const sideScale = (k) => {
      const v = b[k], own = !!(v && v.w);
      return `<div class="field"><label class="check" style="margin:0"><input type="checkbox" data-scown="${k}" data-b="${i}" ${own ? "checked" : ""}>${esc(T(k === "left_scale" ? "Egen storlek till vänster" : "Egen storlek till höger"))}</label>
        ${own ? scaleInputs(k, v, `data-b="${i}"`) : `<span class="muted">${esc(T("Som inställt för det som visas där (i delad skärm)"))}</span>`}</div>`;
    };
    const fld = (k, label, extra = "", val = b[k]) => `<label class="field">${esc(T(label))}<input data-bd="${k}" data-b="${i}" value="${esc(val ?? "")}" ${extra}></label>`;
    let body = "";
    if (b.type === "highscore") {
      const rows = (b.rows ||= []);
      body = `<div class="grid2">${fld("unit", "Enhet (t.ex. p, min, böcker)")}
          <label class="field">${esc(T("Ordning"))}<select data-bd="order" data-b="${i}">
            <option value="desc" ${b.order !== "asc" ? "selected" : ""}>${esc(T("Högst poäng först"))}</option>
            <option value="asc" ${b.order === "asc" ? "selected" : ""}>${esc(T("Lägst först (t.ex. tider)"))}</option></select></label>
          ${fld("top", "Visa antal", 'type="number" min="1" max="50"', b.top ?? 10)}
          <label class="field">${esc(T("Tusentalsavgränsare"))}<select data-bd="sep" data-b="${i}">
            ${[[".", "307.182.880"], ["\u202f", "307 182 880"], [",", "307,182,880"], ["", "307182880"]]
              .map(([v, l]) => `<option value="${esc(v)}" ${(b.sep ?? ".") === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label></div>
        <div class="sublabel" style="margin-top:10px">${esc(T("Poäng"))}</div>
        ${rows.map((r, k) => `<div class="hsrow"><input class="hsname" data-bd="rname" data-b="${i}" data-r="${k}" value="${esc(r.name)}" placeholder="${esc(T("Namn"))}">
            <button class="btn small" data-act="bdpts" data-b="${i}" data-r="${k}" data-d="-1">−1</button>
            <span class="hsscore"><input type="number" step="any" inputmode="decimal" data-bd="rscore" data-b="${i}" data-r="${k}" value="${esc(r.score ?? 0)}">
              <button class="icon" data-act="bdclear" data-b="${i}" data-r="${k}" title="${esc(T("Töm fältet"))}">⌫</button></span>
            <button class="btn small" data-act="bdpts" data-b="${i}" data-r="${k}" data-d="1">+1</button>
            <button class="icon" data-act="bddelrow" data-b="${i}" data-r="${k}" title="${esc(T("Ta bort"))}">✕</button></div>`).join("")}
        <div class="actions"><button class="btn" data-act="bdaddrow" data-b="${i}">+ ${esc(T("Person"))}</button></div>
        <p class="muted">${esc(T("Poäng kan också ges från automationer: tjänsten bildschema.add_points med tavlans namn, namnet och antal poäng."))}</p>`;
    } else if (b.type === "checklist") {
      const items = (b.items ||= []);
      body = `${items.map((it, k) => `<div class="row bdrow"><label class="check" style="margin:0" title="${esc(T("Klar"))}"><input type="checkbox" data-bd="idone" data-b="${i}" data-r="${k}" ${it.done ? "checked" : ""}></label>
            <input data-bd="itext" data-b="${i}" data-r="${k}" value="${esc(it.text)}" placeholder="${esc(T("T.ex. Häng av jackan"))}" style="flex:1">
            <button class="icon" data-act="bdmove" data-b="${i}" data-r="${k}" data-d="-1" ${k === 0 ? "disabled" : ""}>↑</button>
            <button class="icon" data-act="bdmove" data-b="${i}" data-r="${k}" data-d="1" ${k === items.length - 1 ? "disabled" : ""}>↓</button>
            <button class="icon" data-act="bddelrow" data-b="${i}" data-r="${k}" title="${esc(T("Ta bort"))}">✕</button></div>`).join("")}
        <div class="actions"><button class="btn" data-act="bdaddrow" data-b="${i}">+ ${esc(T("Punkt"))}</button>
          <button class="btn" data-act="bdreset" data-b="${i}">${esc(T("Bocka ur alla nu"))}</button></div>
        <div class="row" style="margin-top:10px">
          <label class="inl">${esc(T("Nollställs"))} <select data-bd="reset" data-b="${i}">
            <option value="daily" ${b.reset !== "manual" ? "selected" : ""}>${esc(T("varje dag kl"))}</option>
            <option value="manual" ${b.reset === "manual" ? "selected" : ""}>${esc(T("bara för hand"))}</option></select></label>
          ${b.reset !== "manual" ? `<input type="time" data-bd="reset_time" data-b="${i}" value="${esc(b.reset_time || "03:00")}">` : ""}</div>
        <label class="check"><input type="checkbox" data-bd="touch" data-b="${i}" ${b.touch !== false ? "checked" : ""}>${esc(T("Bocka av genom att trycka på skärmen (pekskärm)"))} <span class="muted">${esc(T("– aldrig på tv-apparater"))}</span></label>
        ${this._remoteUsersHtml(b.remote_users, `data-bd="remote_users" data-b="${i}"`)}
        <p class="muted">${esc(T("Bocka av genom att trycka på skärmen (pekskärmar), här, i Fjärrkontrollen eller från automationer med tjänsten bildschema.check_item."))}</p>`;
    } else if (b.type === "progress") {
      const rows = (b.rows ||= []);
      const loc = LANG === "sv" ? "sv-SE" : "en-GB";  // 2024-01-01 was a Monday
      const days = [T("aldrig"), ...[0, 1, 2, 3, 4, 5, 6].map((d) => new Date(2024, 0, 1 + d).toLocaleDateString(loc, { weekday: "long" }))];
      body = `${rows.map((r, k) => {
          const parts = Math.max(1, Number(r.parts) || 1), filled = Math.min(parts, Number(r.filled) || 0);
          return `<div class="pgrow">
            <div class="row bdrow"><input data-bd="pname" data-b="${i}" data-r="${k}" value="${esc(r.name || "")}" placeholder="${esc(T("Ämne, t.ex. Matte"))}" style="flex:1">
              <button class="icon" data-act="bdmove" data-b="${i}" data-r="${k}" data-d="-1" ${k === 0 ? "disabled" : ""}>↑</button>
              <button class="icon" data-act="bdmove" data-b="${i}" data-r="${k}" data-d="1" ${k === rows.length - 1 ? "disabled" : ""}>↓</button>
              <button class="icon" data-act="bddelrow" data-b="${i}" data-r="${k}" title="${esc(T("Ta bort"))}">✕</button></div>
            <div class="row bdrow">
              <label class="inl">${esc(T("Delar"))} <input type="number" min="1" max="50" data-bd="pparts" data-b="${i}" data-r="${k}" value="${esc(parts)}" style="width:4.5em"></label>
              <span class="muted">${esc(T("Ifyllt {0} av {1}", filled, parts))}</span>
              <label class="inl">${esc(T("Nollställs"))} <select data-bd="pday" data-b="${i}" data-r="${k}">
                ${days.map((l, d) => `<option value="${d - 1}" ${(r.reset_day ?? -1) === d - 1 ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>
              ${r.reset_day != null ? `<label class="inl">${esc(T("kl"))} <input type="time" data-bd="ptime" data-b="${i}" data-r="${k}" value="${esc(r.reset_time || "03:00")}"></label>` : ""}
              <button class="btn small" data-act="bdpg" data-op="reset" data-b="${i}" data-r="${k}" ${(r.name || "").trim() && filled ? "" : "disabled"}>${esc(T("Nollställ nu"))}</button></div>
            <div class="row bdrow"><span>🏆 ${esc(T("Pokaler: {0}", Number(r.trophies) || 0))}</span>
              <button class="btn small" data-act="bdpg" data-op="trophy_remove" data-b="${i}" data-r="${k}" ${(r.name || "").trim() && r.trophies ? "" : "disabled"}>−</button>
              <button class="btn small" data-act="bdpg" data-op="trophy_add" data-b="${i}" data-r="${k}" ${(r.name || "").trim() ? "" : "disabled"}>+</button></div></div>`;
        }).join("")}
        <div class="actions"><button class="btn" data-act="bdaddrow" data-b="${i}">+ ${esc(T("Ämne"))}</button></div>
        <div class="row bdrow" style="margin-top:10px"><span>👑 ${esc(T("Full pott! {0}", Number(b.pot) || 0))}</span>
          <button class="btn small" data-act="bdpg" data-op="pot_remove" data-b="${i}" ${b.pot ? "" : "disabled"}>−</button>
          <button class="btn small" data-act="bdpg" data-op="pot_add" data-b="${i}">+</button></div>
        ${this._remoteUsersHtml(b.remote_users, `data-bd="remote_users" data-b="${i}"`)}
        <p class="muted">${esc(T("Delarna fylls i och tas bort med + och − i Fjärrkontrollen. På vald veckodag och tid töms raden – var den full får ämnet en pokal (🏆, sedan x2, x3 …). Nollställ nu ger ingen pokal. Blir alla ämnen fulla samtidigt ges direkt en 👑 Full pott! – nästa först efter att något ämne tömts."))}</p>`;
    } else if (b.type === "split") {
      const opts = (cur) => [`<option value="">${esc(T("– välj –"))}</option>`,
        `<optgroup label="${esc(T("Rutiner"))}">${this._routines.filter((r) => !r.agenda).map((r) => `<option value="r:${esc(r.id)}" ${cur === `r:${r.id}` ? "selected" : ""}>${esc(r.name)}</option>`).join("")}</optgroup>`,
        `<optgroup label="${esc(T("Rutiner utan tid"))}">${this._routines.filter((r) => r.agenda).map((r) => `<option value="r:${esc(r.id)}" ${cur === `r:${r.id}` ? "selected" : ""}>${esc(r.name)}</option>`).join("")}</optgroup>`,
        `<optgroup label="${esc(T("Tavlor"))}">${this._bd.boards.filter((x) => x.type !== "split").map((x) => `<option value="b:${esc(x.id)}" ${cur === `b:${x.id}` ? "selected" : ""}>${esc(x.title || T(BOARD_NAMES[x.type]))}</option>`).join("")}</optgroup>`].join("");
      const routineIds = [b.left, b.right].filter((x) => (x || "").startsWith("r:")).map((x) => x.slice(2));
      body = `<div class="grid2">
          <label class="field">${esc(T("Vänster (överst på en stående skärm)"))}<select data-bd="left" data-b="${i}">${opts(b.left || "")}</select></label>
          <label class="field">${esc(T("Höger (underst)"))}<select data-bd="right" data-b="${i}">${opts(b.right || "")}</select></label>
          ${sideScale("left_scale")}${sideScale("right_scale")}
          <label class="field">${esc(T("Fördelning"))}<select data-bd="ratio" data-b="${i}">${[50, 60, 40, 70, 30].map((v) => `<option value="${v}" ${Number(b.ratio || 50) === v ? "selected" : ""}>${v} / ${100 - v}</option>`).join("")}</select></label></div>
        ${routineIds.length === 2 && this._routines.filter((r) => routineIds.includes(r.id) && !r.agenda).length === 2 ? `<p class="muted" style="color:var(--warning-color,#e65100)">${esc(T("Bara en rutin åt gången kan visas – välj en rutin utan tid eller tavla på andra sidan."))}</p>` : ""}
        <p class="muted">${esc(T("En rutin (med eller utan tid) syns här när den pågår (annars klockan). Skärmen delas också av sig själv när två saker ska visas samtidigt – det går att stänga av per skärm under Inställningar → Skärmar."))}</p>`;
    } else if (b.type === "aquarium") {
      const v = (k) => b[k] ?? AQ_DEFAULTS[k];
      const sel = (k, label, opts) => `<label class="field">${esc(T(label))}<select data-bd="${k}" data-b="${i}">${opts.map(([val, name]) => `<option value="${val}" ${String(v(k)) === String(val) ? "selected" : ""}>${esc(T(name))}</option>`).join("")}</select></label>`;
      const chk = (k, label) => `<label class="check"><input type="checkbox" data-bd="${k}" data-b="${i}" ${v(k) ? "checked" : ""}>${esc(T(label))}</label>`;
      const fish = (b.fish || []).map((f, k) => f.frozen ? "" : `<div class="fishrow">
          <canvas class="fishpic" width="120" height="64" data-fish="${k}"></canvas>
          <div class="fishf">
            <div class="row" style="gap:6px;flex-wrap:wrap">
              <button class="icon" data-act="bdfishrandom" data-b="${i}" data-r="${k}" title="${esc(T("Slumpa utseendet"))}">🎲</button>
              <input data-fish-k="name" data-r="${k}" value="${esc(f.name || "")}" placeholder="${esc(T("Fisk"))}" style="flex:0.5 1 0;min-width:90px">
              <select data-fish-k="kind" data-r="${k}">${FISH_KINDS.map(([id, name]) => `<option value="${id}" ${f.kind === id ? "selected" : ""}>${esc(T(name))}</option>`).join("")}</select>
              <select data-fish-k="pattern" data-r="${k}">${FISH_PATTERNS.map((name, p) => `<option value="${p}" ${Number(f.pattern) === p ? "selected" : ""}>${esc(T(name))}</option>`).join("")}</select></div>
            <div class="row" style="gap:6px;align-items:center;margin-top:4px">
              ${["c1", "c2", "c3"].map((c, ci) => `<button class="fishcol ${this._fishPal?.r === k && this._fishPal?.c === c ? "on" : ""}" data-act="bdfishcol" data-b="${i}" data-r="${k}" data-c="${c}"
                style="background:${esc(f[c] || "#888888")}" title="${esc(T(["Kroppens färg", "Mönstrets färg", "Fenornas färg"][ci]))}"></button>`).join("")}
              <label class="muted" style="font-size:13px">${esc(T("Storlek (%)"))} <input type="number" min="60" max="140" step="5" data-fish-k="size" data-r="${k}" value="${Math.round((Number(f.size) || 1) * 100)}" style="width:64px"></label>
              <label class="muted" style="font-size:13px">${esc(T("Antal"))} <input type="number" min="1" max="30" data-fish-k="count" data-r="${k}" value="${Number(f.count) || 1}" style="width:56px"></label>
              <span style="flex:1"></span>
              <button class="icon ${f.keep ? "on" : ""}" data-act="bdfishkeep" data-b="${i}" data-r="${k}" title="${esc(T(f.keep ? "Behålls alltid (läggs aldrig i frysen av sig själv)" : "Behåll alltid"))}">${f.keep ? "🔒" : "🔓"}</button>
              <button class="icon" data-act="bdfishfreeze" data-b="${i}" data-r="${k}" title="${esc(T("Lägg i frysen"))}">❄️</button>
              <button class="icon" data-act="bdfishdel" data-b="${i}" data-r="${k}" title="${esc(T("Ta bort"))}">✕</button></div>
            ${this._fishPal?.r === k ? `<div class="fishpal">${FISH_PALETTE.map((v) => `<button class="sw ${(f[this._fishPal.c] || "").toLowerCase() === v ? "on" : ""}" data-act="bdfishpick" data-b="${i}" data-r="${k}" data-v="${v}" style="background:${v}"></button>`).join("")}
              <label class="btn small">${esc(T("Annan färg …"))}<input type="color" data-fish-k="${this._fishPal.c}" data-r="${k}" value="${esc(f[this._fishPal.c] || "#888888")}" style="width:0;height:0;opacity:0;position:absolute"></label></div>` : ""}
            ${f.arrive === "pending" || (typeof f.arrive === "number" && f.arrive > Date.now()) ? `<div class="muted" style="font-size:13px">${esc(T("väntar – släpps i när akvariet visas"))}</div>` : ""}
          </div></div>`).join("");
      const swim = (b.fish || []).reduce((a, f) => a + (f.frozen ? 0 : Number(f.count) || 1), 0);
      const fishOpen = this._isOpen("aqfish"), setOpen = this._isOpen("aqset");
      // The things on the bottom: a 🎲 (a new place) in front of each one that is on.
      const item = (k, label) => `<span class="aqitem">${["castle", "cap", "shoe", "bun"].includes(k) && v(k) ? `<button class="icon" data-act="bdaqmove" data-b="${i}" data-item="${k}" title="${esc(T("Ny plats"))}">🎲</button>` : ""}${chk(k, label)}</span>`;
      body = `<p class="muted">${esc(T("Varje vecka med 👑 Full pott! på en Läxor-tavla kommer en ny fisk av en ny sort (högst en i veckan). Den släpps i 20 sekunder efter att akvariet börjat visas. Fiskar och växter börjar små och växer. Ingen fisk dör."))}</p>
        ${foldHead("aqfish", `🐟 ${T("Fiskar")}`, `${swim} / ${v("max_fish")}`, fishOpen)}
        ${fishOpen ? `<div class="fishlist">${fish}</div>
          <div class="actions" style="margin-top:6px"><button class="btn" data-act="bdfishadd" data-b="${i}">${esc(T("+ Lägg till fisk"))}</button></div>` : ""}
        ${this._freezerHtml(b, i)}
        ${foldHead("aqset", `⚙ ${T("Akvariets inställningar")}`, "", setOpen)}
        ${setOpen ? `<div class="row" style="flex-wrap:wrap;gap:4px 14px;align-items:center">${item("cap", "Keps")}${item("shoe", "Gymnastiksko")}${item("castle", "Sandslott")}${v("castle") ? item("xmas", "Julslinga på slottet") : ""}${item("bun", "Kanelbulle")}${item("diver", "Dykare (och haj)")}${v("diver") ? item("santa_hat", "Tomteluva på hajen") : ""}${item("corals", "Koraller")}${item("stones", "Stenar")}</div>
        <div class="actions" style="margin-top:6px"><button class="btn" data-act="bdaqnew" data-b="${i}">🎲 ${esc(T("Slumpa nytt akvarium"))}</button></div>
        <div class="grid2">
          ${sel("plants", "Växter", [["few", "Få"], ["normal", "Normalt"], ["many", "Många"]])}
          ${sel("pump", "Filter (pump)", [["left", "Vänster"], ["right", "Höger"], ["off", "Ingen"]])}
          ${sel("pump_text", "Röd text på filtret", [["date", "Datum (11DEC)"], ["clock", "Klocka"], ["custom", "Egen text"], ["none", "Ingen"]])}
          ${v("pump_text") === "custom" ? fld("pump_label", "Egen text (högst 6 tecken)", 'maxlength="6" style="text-transform:uppercase"', v("pump_label")) : ""}
          ${fld("feed", "Matning var … minut i snitt (0 = aldrig)", 'type="number" min="0" max="240"', v("feed"))}
          ${sel("chase", "Jakt", [["off", "Aldrig"], ["some", "Ibland"], ["often", "Ofta"]])}
          ${fld("grow_weeks", "Växer till full storlek på … veckor", 'type="number" min="0" max="12"', v("grow_weeks"))}
          ${fld("max_fish", "Högst så många fiskar i akvariet (fler: den äldsta läggs i frysen)", 'type="number" min="1" max="200"', v("max_fish"))}
          ${fld("max_visible", "Högst så många fiskar syns samtidigt", 'type="number" min="1" max="40"', v("max_visible"))}
          <label class="field">${esc(T("Vattnets färgton"))}<input type="range" min="150" max="240" data-bd="water" data-b="${i}" value="${v("water")}" style="accent-color:hsl(${v("water")},60%,40%)"></label>
          ${sel("quality", "Kvalitet", [["auto", "Automatisk"], ["low", "Enklare (tv, Raspberry Pi)"], ["high", "Högsta"]])}</div>
        <p class="muted" style="margin:2px 0">${esc(T("De andra gömmer sig (i kepsen, skon, slottet eller utom synhåll) och turas om."))}</p>
        <div class="sublabel" style="margin-top:12px">${esc(T("Ålen och malen"))}</div>
        <div class="grid2">
          ${sel("eel_speed", "Ålens fart", [["slow", "Långsam"], ["normal", "Normal"], ["fast", "Snabb"]])}
          ${sel("catfish_speed", "Malens fart", [["slow", "Långsam"], ["normal", "Normal"], ["fast", "Snabb"]])}
          ${sel("algae", "Alger på rutan (malen putsar)", [["off", "Inga"], ["little", "Lite"], ["normal", "Normalt"], ["much", "Mycket"]])}</div>
        ${chk("lamp", "Belysning")}<p class="muted" style="margin:2px 0 0 26px">${esc(T("Av: mörkare färger och enklare ritning – mindre jobb för datorn."))}</p>
        <div class="row" style="flex-wrap:wrap;gap:4px 8px;align-items:center;margin-top:12px"><span class="muted">${esc(T("Säkerhetskopia av akvariet:"))}</span>
          <button class="btn" data-act="bdaqdl" data-b="${i}">⬇ ${esc(T("Ladda ner"))}</button>
          <label class="btn">⬆ ${esc(T("Återställ från fil …"))}<input type="file" accept=".json,application/json" data-aqfile="${i}" style="display:none"></label></div>` : ""}`;
    } else if (b.type === "web") {
      const mixed = /^http:/i.test(b.url || "") && this._data.settings.https;
      body = `${fld("url", "Webbadress", 'type="url" inputmode="url" placeholder="https://…" autocapitalize="off" spellcheck="false"')}
        <div class="grid2">${fld("zoom", "Förstoring (%)", 'type="number" min="25" max="400" step="5"', b.zoom ?? 100)}
          ${fld("reload", "Ladda om var … minut (0 = aldrig)", 'type="number" min="0" max="1440"', b.reload ?? 0)}</div>
        <p class="muted">${esc(T("Sidan fyller hela skärmen. Vissa webbplatser (t.ex. Google och YouTube:s vanliga sidor) tillåter inte att de visas inuti en annan sida och blir då tomma – använd i så fall en inbäddningsadress om webbplatsen har en. Sidor i Home Assistant kräver inloggning och fungerar sällan."))}</p>
        ${mixed ? `<p class="muted" style="color:var(--warning-color,#e65100)">${esc(T("På https-sidor visas bara webbsidor som börjar med https://."))}</p>` : ""}`;
    } else {
      const imgs = (b.images ||= []);
      const pics = imgs.map((id, k) => {
        const im = this._data.images.find((x) => x.id === id);
        return im ? `<div class="bdpic" style="background-image:url('${esc(im.url)}')"><button class="icon" data-act="bddelpic" data-b="${i}" data-r="${k}" title="${esc(T("Ta bort"))}">✕</button></div>` : "";
      }).join("");
      const folders = this._mediaFolders;
      if (!folders && !this._mfLoading) this._loadFolders();
      const fopts = [`<option value="">${esc(T("– ingen mapp –"))}</option>`].concat((folders || []).concat(b.folder && !(folders || []).includes(b.folder) ? [b.folder] : [])
        .map((f) => `<option value="${esc(f)}" ${f === b.folder ? "selected" : ""}>${esc(f.replace(/^local\//, "Media/").replace(/\/$/, ""))}</option>`)).join("");
      body = `<div class="grid2">
          <label class="field">${esc(T("Bilder från en mapp i Media"))}<select data-bd="folder" data-b="${i}">${fopts}</select></label>
          ${fld("seconds", "Sekunder per bild", 'type="number" min="4" max="3600"', b.seconds ?? 12)}</div>
        <div class="row">
          <label class="check"><input type="checkbox" data-bd="subfolders" data-b="${i}" ${b.subfolders !== false ? "checked" : ""}>${esc(T("Även undermappar"))}</label>
          <label class="check"><input type="checkbox" data-bd="kenburns" data-b="${i}" ${b.kenburns !== false ? "checked" : ""}>${esc(T("Långsam zoom och panorering (Ken Burns)"))}</label>
          <label class="check"><input type="checkbox" data-bd="shuffle" data-b="${i}" ${b.shuffle ? "checked" : ""}>${esc(T("Blanda ordningen"))}</label></div>
        <div class="sublabel" style="margin-top:10px">${esc(T("Uppladdade bilder"))}</div>
        <div class="bdpics">${pics}<label class="btn bdup">+ ${esc(T("Ladda upp bilder"))}<input type="file" accept="image/*" multiple data-bdup="${i}" hidden></label></div>
        <p class="muted">${esc(T("Bilderna i mappen förminskas automatiskt för skärmen. Nya bilder i mappen kommer med inom några minuter."))}</p>`;
    }
    return `<div class="card">
      <label class="field">${esc(T("Namn"))}<input data-bd="title" data-b="${i}" value="${esc(b.title || "")}" placeholder="${esc(T(BOARD_NAMES[b.type]))}"></label>
      <div class="muted" style="margin:-4px 0 14px">${esc(T("Namnet används också i kalendern: en händelse som heter likadant visar tavlan."))}</div>
      ${body}
      ${b.type === "split" ? "" : this._eventSoundHtml(b, evKinds(b), { start: "När tavlan börjar visas", done: b.type === "progress" ? "Full pott!" : "När allt är avbockat", row: "När ett ämne blir fullt" })}
      ${this._showOnHtml(b, { i })}
      ${b.type === "split" ? "" : scaleRows(b, `data-b="${i}"`, this._isOpen("size"))}
      ${this._boardViewHtml(b, i)}
      <div class="actions" style="margin-top:14px">
        <button class="btn primary" data-act="bdsave" ${this._bdUnsaved && !this._bdSaving ? "" : "disabled"}>${esc(T("Spara"))}</button>
        <button class="btn" data-act="bdrevert" ${this._bdUnsaved ? "" : "disabled"}>${esc(T("Ångra ändringar"))}</button>
        <span class="${this._bdUnsaved ? "unsaved" : "muted"}" id="bdstatus">${esc(status)}</span><span style="flex:1"></span>
        <button class="btn danger" data-act="bddel" data-b="${i}">${esc(T("Ta bort tavla"))}</button></div></div>`;
  }

  /** Night (under Appearance): boards are put out – saved with "Save settings". */
  _nightHtml() {
    const n = this._bdData().night;
    return `<div class="row" style="margin-top:12px">
        <label class="check" style="margin:0"><input type="checkbox" data-nt="enabled" ${n.enabled ? "checked" : ""}>${esc(T("Släck tavlorna på natten"))}</label>
        ${n.enabled ? `<input type="time" data-nt="from" value="${esc(n.from)}"> – <input type="time" data-nt="to" value="${esc(n.to)}">` : ""}</div>
      <p class="muted" style="margin:4px 0 0">${esc(T("Skärmen blir svart (eller genomskinlig på en sida med genomskinlig bakgrund). Rutiner visas ändå, och en skärm kan undantas med \"Även på natten\" under Skärmar."))}</p>`;
  }

  async _loadFolders() {
    this._mfLoading = true;
    try { this._mediaFolders = (await this._ws("media_folders")).folders; } catch (_e) { this._mediaFolders = []; }
    if (this._boardOpen()) this._render();
  }

  /** A board was changed: everything is saved when "Save" is pressed (like routines) – only ticks (checklists, untimed
      routines) go at once. */
  _bdChanged(rerender) {
    this._bdDirty = true;
    this._bdUnsaved = true;
    this._pvSendSoon();
    if (rerender) this._render();
    else this._bdSetStatus();
  }

  async _bdSave() {
    const bd = this._bdData();
    this._bdSaving = true; this._bdSetStatus();
    try {
      let res = await this._ws("save_boards", { boards: bd.boards.map(cleanBoard), night: this._data.boards?.night || bd.night });
      this._data.boards = res;
      // What the boards' own commands do (aquarium, homework): sent now, in order.
      for (const b of bd.boards) {
        if (b.type === "aquarium") await this._aqSend(b);
        for (const op of b._pgOps || []) await this._ws("board_progress", { board: b.id, ...(op.row ? { row: op.row } : {}), action: op.action });
      }
      res = await this._ws("boards");
      this._data.boards = res;
      this._bdDirty = false; this._bdUnsaved = false;
      // The server's boards as they are now (new fish get their ids there).
      this._bd = { ...clone(res), night: bd.night };
      this._bdSavedAt = Date.now();
      this._render();
    } catch (err) { this._toast(errText(err), true); }
    this._bdSaving = false; this._bdSetStatus();
    this._pvSend();
  }

  /** The night (under Appearance) is saved with "Save settings". */
  async _nightSave() {
    if (!this._nightDirty) return;
    const res = await this._ws("save_boards", { night: this._bdData().night });
    this._data.boards = { ...(this._data.boards || {}), ...res, boards: this._data.boards?.boards || res.boards };
    this._nightDirty = false;
  }

  /** Ticks and scores also change on the displays and from automations: take those from the server. */
  _bdMergeTicks(res) {
    const bd = this._bdData();
    let changed = false;
    for (const b of bd.boards) {
      const sb = res.boards.find((x) => x.id === b.id);
      if (!sb) continue;
      if (b.type === "checklist") for (const it of b.items || []) {
        const si = (sb.items || []).find((x) => x.id === it.id);
        if (si && !!si.done !== !!it.done) { it.done = !!si.done; changed = true; }
      }
      if (b.type === "progress" && !b._pgOps?.length) for (const r of sb.rows || []) {
        const mine = (b.rows || []).find((x) => x.id === r.id);
        if (mine && (Number(mine.filled) !== r.filled || Number(mine.trophies) !== r.trophies)) { mine.filled = r.filled; mine.trophies = r.trophies; changed = true; }
      }
      if (b.type === "progress" && !b._pgOps?.length && Number(b.pot || 0) !== Number(sb.pot || 0)) { b.pot = sb.pot; changed = true; }
      // The aquarium's fish and layout are the server's (they also change with "Full pott!").
      if (b.type === "aquarium" && !this._bdUnsaved && JSON.stringify([b.fish, b.seed]) !== JSON.stringify([sb.fish, sb.seed])) { b.fish = clone(sb.fish || []); b.seed = sb.seed; b.planted = sb.planted; changed = true; }
      if (b.type === "highscore") for (const r of sb.rows || []) {
        const mine = (b.rows || []).find((x) => x.id === r.id);
        if (!mine) { (b.rows ||= []).push(clone(r)); changed = true; }
        else if (Number(mine.score) !== Number(r.score) && !this._bdDirty) { mine.score = r.score; changed = true; }
      }
    }
    return changed;
  }

  _bdSetStatus() {
    const el = this.shadowRoot.getElementById("bdstatus");
    if (el) el.textContent = this._bdStatusText();
    for (const b of this.shadowRoot.querySelectorAll('[data-act="bdsave"],[data-act="bdrevert"]')) b.disabled = !this._bdUnsaved || this._bdSaving;
  }

  _bdStatusText() {
    return this._bdSaving ? T("Sparar …") : this._bdUnsaved ? `● ${T("Osparade ändringar")}` : this._bdSavedAt ? `✓ ${T("Sparat")}` : "";
  }

  _bdStart() {
    clearInterval(this._bdPoll);
    this._bdPoll = setInterval(async () => {
      if (!this._boardOpen() || this._bdDirty) return;
      try {
        const res = await this._ws("boards");
        this._data.boards = res;
        const focus = this.shadowRoot.activeElement;
        const ovChanged = JSON.stringify(res.overrides || {}) !== JSON.stringify(this._ovSeen || {});
        this._ovSeen = res.overrides;
        if ((this._bdMergeTicks(res) || ovChanged) && !(focus && /INPUT|SELECT/.test(focus.tagName))) { this._render(); this._pvSend(); }
      } catch (_e) { /* next time */ }
    }, 5000);
    requestAnimationFrame(() => this._pvLayout());
  }

  /** Width/height in % (routines, agendas, boards; and a split screen's sides). */
  _scaleInput(t) {
    const [key] = t.dataset.scale.split(":"), box = t.closest(".scl");
    const out = t.parentNode.querySelector(".sclval");
    if (out) out.textContent = `${t.value} %`;
    const val = (d) => box.querySelector(`[data-scale="${key}:${d}"]`).value;
    if (val("w") === "" || val("h") === "") return;
    const v = { w: Number(val("w")), h: Number(val("h")) };
    if (t.dataset.b != null) {
      const b = this._bdData().boards[Number(t.dataset.b)];
      b[key] = v;
      this._bdChanged(false);
    } else if (this._routine) {
      this._routine[key] = v;
      this._dirty = true;
      for (const btn of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) btn.disabled = false;
    }
  }

  _bdInput(t, commit) {
    const bd = this._bdData();
    if (t.dataset.nt) {
      bd.night[t.dataset.nt] = t.type === "checkbox" ? t.checked : t.value;
      this._nightDirty = true;  // (saved with "Save settings")
      if (t.type === "checkbox") this._render();
      return;
    }
    const b = bd.boards[Number(t.dataset.b)], k = t.dataset.bd, r = Number(t.dataset.r);
    if (!b) return;
    if (k === "remote_users") { b.remote_users = this._remoteUsersFrom(b.remote_users, t); this._bdChanged(true); return; }
    if (k === "touch") { b.touch = t.checked; this._bdChanged(true); return; }
    if (k === "left" || k === "right") { b[k] = t.value; this._bdChanged(true); this._render(); return; }
    if (k === "rname" || k === "pname") b.rows[r].name = t.value;
    else if (k === "pparts") { const v = Math.round(Number(t.value)); if (!(v >= 1 && v <= 50)) return; b.rows[r].parts = v; b.rows[r].filled = Math.min(v, Number(b.rows[r].filled) || 0); }
    else if (k === "pday") { b.rows[r].reset_day = Number(t.value) < 0 ? null : Number(t.value); this._bdChanged(true); this._render(); return; }
    else if (k === "ptime") b.rows[r].reset_time = t.value || "03:00";
    else if (k === "rscore") { if (t.value === "" || Number.isNaN(Number(t.value))) return; b.rows[r].score = Number(t.value); }
    else if (k === "itext") b.items[r].text = t.value;
    else if (k === "idone") {
      b.items[r].done = t.checked;
      this._ws("board_check", { board: b.id, item: b.items[r].id, done: t.checked }).then(() => this._pvSend(), (err) => this._toast(errText(err), true));
      return;
    } else if (["subfolders", "kenburns", "shuffle", "clock", "cap", "shoe", "castle", "xmas", "bun", "diver", "santa_hat", "corals", "stones", "lamp"].includes(k)) b[k] = t.checked;
    else if (["feed", "grow_weeks", "max_visible", "max_fish", "water"].includes(k)) { if (t.value === "" || Number.isNaN(Number(t.value))) return; b[k] = Number(t.value); }
    else if (k === "top" || k === "seconds" || k === "zoom" || k === "ratio") b[k] = Number(t.value) || undefined;
    else if (k === "reload") b[k] = Math.max(0, Number(t.value) || 0);
    else b[k] = t.value;
    if (k === "title") { const it = this.shadowRoot.querySelector(`.item[data-id="${b.id}"]`); if (it?.firstChild) it.firstChild.textContent = `${BOARD_ICONS[b.type]} ${t.value || T(BOARD_NAMES[b.type])}`; this._refreshCal(); }
    this._bdChanged(commit && (t.tagName === "SELECT" || t.type === "checkbox"));
  }

  async _bdAction(act, el) {
    const bd = this._bdData();
    const b = bd.boards[Number(el.dataset.b)], r = Number(el.dataset.r);
    switch (act) {
      case "bdfishadd": this._aqDo(b, "add", null); return;
      case "bdfishcol": {  // the colour box under the fish: tap the same colour again to close it
        const same = this._fishPal?.r === r && this._fishPal?.c === el.dataset.c;
        this._fishPal = same ? null : { r, c: el.dataset.c }; this._render(); return;
      }
      case "bdfishpick": { const f = b.fish[r]; f[this._fishPal.c] = el.dataset.v; this._fishPal = null; this._render(); this._aqDo(b, "update", f); return; }
      case "bdfishdel": {
        const f = b.fish[r];
        if (!await this._ask(T("Ta bort fisken {0}?", f.name || T("Fisk")), T("Ta bort"))) return;
        this._aqDo(b, "remove", { id: f.id }); return;
      }
      case "bdfishkeep": { const f = b.fish[r]; f.keep = !f.keep; this._render(); this._aqDo(b, "update", f); return; }
      case "bdfishfreeze": this._aqDo(b, "freeze", b.fish[r]); return;
      case "bdfishrevive": this._aqDo(b, "revive", b.fish[r]); return;
      case "bdfishthaw": {
        const n = (b.fish || []).filter((f) => f.frozen).length;
        if (!await this._ask(T("Avfrosta frysen? De {0} fiskarna i den försvinner för gott.", n), T("Avfrosta frysen"))) return;
        for (const f of (b.fish || []).filter((x) => x.frozen)) await this._aqDo(b, "remove", { id: f.id });
        return;
      }
      case "bdfishrandom": { const f = b.fish[r]; Object.assign(f, randomFishLooks()); this._render(); this._aqDo(b, "update", f); return; }
      case "bdaqmove": this._aqDo(b, "move", null, el.dataset.item); return;
      case "bdaqdl": this._aqDownload(b); return;
      case "bdaqnew":
        if (!await this._ask(T("Nytt utseende på akvariet (växter, stenar, keps, sko, slott)? Fiskarna är kvar."))) return;
        this._aqDo(b, "new_tank", null); return;
      case "bdsave": this._bdSave(); return;
      case "bdrevert":
        if (!await this._ask(T("Ångra ändringarna sedan du sparade senast?"), T("Ångra ändringar"))) return;
        { const night = this._bd?.night; this._bd = null; this._bdDirty = false; this._bdUnsaved = false; if (night && this._nightDirty) this._bdData().night = night; }
        if (!this._bdData().boards.some((x) => x.id === this._bdSel)) this._bdSel = this._bdData().boards[0]?.id || null;
        this._render(); this._pvSend(); return;
      case "bdsel": this._bdSel = el.dataset.id; this._kind = "board"; this._render(); this._bdStart(); this._pvSend(); this._refreshCal(); return;
      case "bdnew": {
        // Which kind: a box to choose in (one button only – the small ones per kind looked like boards).
        const kinds = this._list("board_types", Object.keys(BOARD_NAMES)).filter((t) => t !== "aquarium" || !bd.boards.some((x) => x.type === "aquarium"));
        const type = await this._choose(T("Vilken sorts tavla?"), kinds.map((t) => [t, `${BOARD_ICONS[t]} ${T(BOARD_NAMES[t])}`]));
        if (!type) return;
        const nb = { id: uid(), type, title: "" };
        if (type === "highscore") Object.assign(nb, { unit: "p", order: "desc", top: 10, rows: [{ id: uid(), name: "", score: 0 }] });
        if (type === "checklist") Object.assign(nb, { items: [{ id: uid(), text: "", done: false }], reset: "daily", reset_time: "03:00", touch: true, remote_users: [] });
        if (type === "photos") Object.assign(nb, { images: [], folder: null, seconds: 12, kenburns: true, shuffle: false, subfolders: true });
        if (type === "web") Object.assign(nb, { url: "", zoom: 100, reload: 0, clock: false });
        if (type === "split") Object.assign(nb, { left: "", right: "", ratio: 50 });
        if (type === "aquarium") {
          Object.assign(nb, { title: T("Akvarium"), ...AQ_DEFAULTS, fish: [], _created: true });
          // The new tank's fish, shown here until Save (then they replace the ones the server starts a tank with).
          this._ws("fish_proposal", { tank: true }).then((res) => { nb.fish = [...(res.school || []).map((f) => ({ ...f, _new: true })), ...nb.fish]; this._render(); }, () => {});
        }
        if (type === "progress") Object.assign(nb, { title: T("Läxor"), remote_users: [], rows: [{ id: uid(), name: "", parts: 5, filled: 0, trophies: 0, reset_day: null, reset_time: "03:00" }] });
        bd.boards.push(nb); this._bdSel = nb.id; this._kind = "board";
        this._bdChanged(true); this._bdStart();
        requestAnimationFrame(() => this.shadowRoot.querySelector('[data-bd="title"]')?.focus());
        return;
      }
      case "bddel": {
        if (!await this._ask(T("Ta bort tavlan?"), T("Ta bort"))) return;
        // Removed on the server at once (Save sits in the board's own editor, which is gone with it); other unsaved
        // changes stay unsaved.
        const stored = this._data.boards?.boards || [];
        if (stored.some((x) => x.id === b.id)) {
          try {
            this._data.boards = await this._ws("save_boards", { boards: stored.filter((x) => x.id !== b.id).map(cleanBoard), night: this._data.boards?.night || bd.night });
          } catch (err) { this._toast(errText(err), true); return; }
        }
        bd.boards.splice(bd.boards.indexOf(b), 1);
        if (this._bdSel === b.id) this._bdSel = bd.boards[0]?.id || null;
        this._render(); this._pvSend(); return;
      }
      case "bdaddrow":
        if (b.type === "progress") {
          b.rows.push({ id: uid(), name: "", parts: 5, filled: 0, trophies: 0, reset_day: null, reset_time: "03:00" });
          this._bdChanged(true);
          requestAnimationFrame(() => { const all = this.shadowRoot.querySelectorAll('[data-bd="pname"]'); all[all.length - 1]?.focus(); });
          return;
        }
        if (b.type === "highscore") b.rows.push({ id: uid(), name: "", score: 0 });
        else b.items.push({ id: uid(), text: "", done: false });
        this._bdChanged(true);
        requestAnimationFrame(() => { const all = this.shadowRoot.querySelectorAll(`[data-bd="${b.type === "highscore" ? "rname" : "itext"}"]`); all[all.length - 1]?.focus(); });
        return;
      case "bddelrow":
        if (b.type === "progress" && (b.rows[r].name || "").trim() && !await this._ask(T("Ta bort ämnet {0} (även dess pokaler)?", b.rows[r].name), T("Ta bort"))) return;
        (b.type === "checklist" ? b.items : b.rows).splice(r, 1); this._bdChanged(true); return;
      case "bdpg": {
        // Emptied rows, trophies and "Full pott!" change here and are sent when Save is pressed.
        const op = el.dataset.op, row = op.startsWith("pot") ? null : b.rows[r];
        if (op === "reset" && !await this._ask(T("Töm {0} nu? Ingen pokal ges.", row.name || T("raden")))) return;
        if (op === "reset") row.filled = 0;
        else if (op === "trophy_add") row.trophies = (Number(row.trophies) || 0) + 1;
        else if (op === "trophy_remove") row.trophies = Math.max(0, (Number(row.trophies) || 0) - 1);
        else if (op === "pot_add") b.pot = (Number(b.pot) || 0) + 1;
        else if (op === "pot_remove") b.pot = Math.max(0, (Number(b.pot) || 0) - 1);
        (b._pgOps ||= []).push({ row: row?.id || null, action: op });
        this._bdChanged(true); return;
      }
      case "bdmove": { const d = Number(el.dataset.d), a = b.type === "progress" ? b.rows : b.items; [a[r], a[r + d]] = [a[r + d], a[r]]; this._bdChanged(true); return; }
      case "bdclear": {
        const inp = el.parentNode.querySelector("input");
        if (inp) { inp.value = ""; inp.focus(); }
        return;
      }
      case "bdpts": b.rows[r].score = Math.round((Number(b.rows[r].score) || 0) + Number(el.dataset.d)); this._bdChanged(true); return;
      case "bdreset":
        this._ws("board_reset", { board: b.id }).then((res) => { for (const it of b.items) it.done = false; this._data.boards = res; this._render(); this._pvSend(); }, (err) => this._toast(errText(err), true));
        return;
      case "bddelpic": {
        const id = b.images[r];
        b.images.splice(r, 1);
        this._bdChanged(true);
        // Photos uploaded for the photo frame live only there.
        const im = this._data.images.find((x) => x.id === id);
        if (im?.photo) this._ws("delete_image", { image_id: id }).then((d) => this._apply(d, false), () => {});
        return;
      }
    }
  }

  /** The freezer: fish out of the aquarium (by hand, or the oldest when there are too many). Revived ones are
   *  dropped in again (their age stood still); a full aquarium gets room for them (its maximum is raised). */
  _freezerHtml(b, i) {
    const frozen = (b.fish || []).map((f, k) => [f, k]).filter(([f]) => f.frozen);
    const open = this._isOpen("freezer");
    const head = foldHead("freezer", `❄️ ${T("Frysen")}`, frozen.length ? T(frozen.length === 1 ? "{0} fisk" : "{0} fiskar", frozen.length) : T("tom"), open);
    if (!open) return head;
    return head + `<div class="fishlist">${frozen.map(([f, k]) => `<div class="fishrow">
        <canvas class="fishpic" width="120" height="64" data-fish="${k}"></canvas>
        <div class="fishf"><div class="row" style="gap:6px;align-items:center"><b style="flex:1">${esc(f.name || T("Fisk"))}</b>
          <span class="muted" style="font-size:13px">${esc(T("i frysen sedan {0}", new Date(f.frozen).toLocaleDateString(LANG === "sv" ? "sv-SE" : undefined)))}</span>
          <button class="btn small" data-act="bdfishrevive" data-b="${i}" data-r="${k}">${esc(T("Återuppliva"))}</button>
          <button class="icon" data-act="bdfishdel" data-b="${i}" data-r="${k}" title="${esc(T("Ta bort"))}">✕</button></div></div></div>`).join("")}</div>
      ${frozen.length ? `<div class="actions"><button class="btn" data-act="bdfishthaw" data-b="${i}">${esc(T("Avfrosta frysen"))}</button></div>`
        : `<p class="muted">${esc(T("Frysen är tom."))}</p>`}`;
  }

  /** The aquarium's fish and layout change here and are sent when Save is pressed (see _aqSend). */
  async _aqDo(b, action, fish, item) {
    const swimming = () => (b.fish || []).reduce((a, f) => a + (f.frozen ? 0 : Number(f.count) || 1), 0);
    if (action === "add") {
      try {
        const res = await this._ws("fish_proposal", { taken: (b.fish || []).filter((f) => !f.frozen).map((f) => ({ kind: f.kind, name: f.name })) });
        const nf = { ...res.fish, _new: true };
        (b.fish ||= []).push(nf);
        // Too many: the oldest (not "keep", not the new one) into the freezer – as the server does.
        const limit = Number(b.max_fish ?? AQ_DEFAULTS.max_fish);
        for (const f of [...b.fish].sort((x, y) => (x.born || 0) - (y.born || 0))) {
          if (swimming() <= limit) break;
          if (!f.frozen && !f.keep && f !== nf) f.frozen = Date.now();
        }
      } catch (err) { this._toast(errText(err), true); return; }
    } else if (action === "freeze") {
      fish.frozen = Date.now();
    } else if (action === "revive") {
      delete fish.frozen; fish.arrive = "pending";
      b.max_fish = Math.max(Number(b.max_fish ?? AQ_DEFAULTS.max_fish), swimming());
    } else if (action === "remove") {
      const f = (b.fish || []).find((x) => x.id === fish.id);
      if (f && !f._new) (b._removed ||= []).push(f.id);
      b.fish = (b.fish || []).filter((x) => x.id !== fish.id);
    } else if (action === "move") {
      b.moves = { ...(b.moves || {}), [item]: (Number(b.moves?.[item]) || 0) + 1 };
    } else if (action === "new_tank") {
      b._newTank = true; b.moves = {};
    }
    this._bdChanged(action !== "update");
  }

  /** The aquarium as a file (as it is saved): its settings, fish (with their age), look and the things' places. */
  _aqDownload(b) {
    const sb = (this._data.boards?.boards || []).find((x) => x.id === b.id);
    if (!sb) { this._toast(T("Spara tavlan först."), true); return; }
    const { id, title, screens, sound, scale, scale_split, remote_users, last_week, ...aq } = sb;  // eslint-disable-line no-unused-vars
    const blob = new Blob([JSON.stringify({ bildschema_aquarium: 1, version: VERSION, saved: new Date().toISOString(), aquarium: aq }, null, 1)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = `akvarium-${new Date().toISOString().slice(0, 10)}.json`;
    this.shadowRoot.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    if (this._bdUnsaved) this._toast(T("Den sparade versionen laddades ner (osparade ändringar ingår inte)."));
  }

  /** An aquarium from a file: shown here at once, sent when Save is pressed (Undo changes forgets it). */
  async _aqRestore(b, file) {
    let data;
    try { data = JSON.parse(await file.text()); } catch (_e) { data = null; }
    const aq = data?.bildschema_aquarium ? data.aquarium : null;
    if (!aq || !Array.isArray(aq.fish)) { this._toast(T("Filen är ingen säkerhetskopia av ett akvarium."), true); return; }
    if (!await this._ask(T("Ersätta akvariet (fiskar, utseende och inställningar) med det i \"{0}\"? Det sparas när du trycker Spara.", file.name))) return;
    for (const [k, v] of Object.entries(aq)) if (k !== "type") b[k] = v;
    b.fish = aq.fish.map((f) => ({ ...f }));
    b._restore = { planted: aq.planted };
    b._removed = []; b._newTank = false;
    this._bdChanged(true);
  }

  /** On Save: the aquarium's changes as board_aquarium commands – what differs from the server's board. */
  async _aqSend(b) {
    const sb = (this._data.boards?.boards || []).find((x) => x.id === b.id);
    if (!sb || b.type !== "aquarium") return;
    if (b._restore) {  // from a file: all of it at once (with what was changed here after)
      await this._ws("board_aquarium_restore", { board: b.id, data: { fish: (b.fish || []).map(({ _new, ...f }) => f), seed: b.seed, moves: b.moves || {}, planted: b._restore.planted } });  // eslint-disable-line no-unused-vars
      return;
    }
    const send = (action, fish, item) => this._ws("board_aquarium", { board: b.id, action, item: item || null, fish: fish ? { id: fish.id, kind: fish.kind,
      pattern: Number(fish.pattern), c1: fish.c1, c2: fish.c2, c3: fish.c3, name: fish.name || "", size: Number(fish.size) || 1, count: Number(fish.count) || 1, keep: !!fish.keep } : null });
    const KEYS = ["kind", "pattern", "c1", "c2", "c3", "name", "size", "count", "keep"];
    // A new tank: the server started it with fish of its own – the ones shown here take their place.
    const removed = [...(b._removed || []), ...(b._created ? (sb.fish || []).map((f) => f.id) : [])];
    for (const id of removed) await send("remove", { id });
    for (const f of b.fish || []) {
      if (f._new) { await send("add", f); continue; }
      const old = (sb.fish || []).find((x) => x.id === f.id);
      if (old && KEYS.some((k) => String(old[k] ?? "") !== String(f[k] ?? ""))) await send("update", f);
    }
    // The freezer (after the new fish: the server may already have frozen the same ones).
    for (const f of b.fish || []) {
      const old = (sb.fish || []).find((x) => x.id === f.id);
      if (f.frozen && !old?.frozen) await send("freeze", f);
      else if (!f.frozen && old?.frozen) await send("revive", f);
    }
    if (b._newTank) await send("new_tank");
    for (const [item, n] of Object.entries(b.moves || {})) {
      for (let k = b._newTank ? 0 : Number(sb.moves?.[item]) || 0; k < n; k++) await send("move", null, item);
    }
  }

  _fishInput(t) {
    const b = this._bdCur(), f = b?.fish?.[Number(t.dataset.r)], k = t.dataset.fishK;
    if (!f) return;
    if (k === "size") { const v = Number(t.value); if (!(v >= 60 && v <= 140)) return; f.size = v / 100; }
    else if (k === "count") { const v = Math.round(Number(t.value)); if (!(v >= 1 && v <= 30)) return; f.count = v; }
    else if (k === "pattern") f.pattern = Number(t.value);
    else f[k] = t.value;
    this._drawFish();
    this._bdChanged(false);
  }

  /** The small pictures of the fish (aquarium.js draws them, loaded once). */
  _drawFish() {
    const cvs = this.shadowRoot.querySelectorAll("canvas.fishpic");
    if (!cvs.length) return;
    if (!window.BildschemaAquarium) {
      if (!this._aqLoading) {
        this._aqLoading = true;
        const sc = document.createElement("script");
        sc.src = `/bildschema_static/aquarium.js?v=${VERSION}`;
        sc.onload = () => this._drawFish();
        document.head.appendChild(sc);
      }
      return;
    }
    const b = this._bdCur();
    for (const cv of cvs) { const f = b?.fish?.[Number(cv.dataset.fish)]; if (f) window.BildschemaAquarium.drawFish(cv, f); }
  }

  async _bdUpload(t) {
    const b = this._bdData().boards[Number(t.dataset.bdup)];
    const files = [...(t.files || [])];
    t.value = "";
    if (!b || !files.length) return;
    let n = 0;
    for (const file of files) {
      this._toast(T("Laddar upp {0} av {1} …", ++n, files.length));
      const fd = new FormData();
      fd.append("file", file, file.name);
      try {
        const res = await this._hass.fetchWithAuth("/api/bildschema/upload_image?photo=1", { method: "POST", body: fd });
        const body = await res.json();
        if (!res.ok) throw new Error(body.message || res.statusText);
        (b.images ||= []).push(body.image.id);
      } catch (err) { this._toast(`${file.name}: ${errText(err)}`, true); }
    }
    this._apply(await this._ws("get"), false);
    this._bdChanged(true);
  }

  /** The preview's screens and their addresses: [value "id|view", label, screen, view]. */
  _pvTargets() {
    const VN = { timeline: "Bara tidslinjen", now: "Bara aktuellt moment" };
    const out = [];
    for (const [, label, sc] of this._bdTargets()) {
      out.push([`${sc.id}|`, label, sc, ""]);
      for (const v of (sc.views || []).filter((x) => VN[x])) out.push([`${sc.id}|${v}`, `${label} · ${T(VN[v])}`, sc, v]);
    }
    return out;
  }

  _pvTarget() {
    const targets = this._pvTargets();
    // The routine editor: the first of the routine's screens (its theme and text size).
    if (this._routineOpen()) {
      const r = this._routine, def = this._data.settings.default_screens;
      const ids = Array.isArray(r.screens) ? r.screens : def == null ? null : def;
      const own = ids && targets.find(([k, , sc, v]) => !v && ids.includes(sc.id));
      if (own) return own;
    }
    // Not chosen yet (or gone): the first screen.
    return targets.find(([k]) => k === this._pv.place) || targets[0] || null;
  }

  _renderPreview() {
    const pvBoard = String(this._pv.routine || "").startsWith("b:") ? this._bdData().boards.find((x) => `b:${x.id}` === this._pv.routine) : null;
    const target = this._pvTarget();
    if (target) this._pv.place = target[0];
    const r = this._data.routines.find((x) => x.id === this._pv.routine);
    const sizes = PREVIEW_SIZES.map(([k, label]) => `<option value="${k}" ${this._pv.size === k ? "selected" : ""}>${esc(T(label))}</option>`).join("");
    const opts = [`<option value="">${esc(T("Som det ser ut just nu"))}</option>`,
      `<optgroup label="${esc(T("Rutiner"))}">`, ...this._data.routines.filter((x) => !x.agenda && this._total(x) > 0).map((x) => `<option value="${x.id}" ${x.id === this._pv.routine ? "selected" : ""}>${esc(x.name)}</option>`), "</optgroup>",
      ...(this._data.routines.some((x) => x.agenda && x.steps?.length) ? [`<optgroup label="${esc(T("Rutiner utan tid"))}">`,
        ...this._data.routines.filter((x) => x.agenda && x.steps?.length).map((x) => `<option value="${x.id}" ${x.id === this._pv.routine ? "selected" : ""}>${esc(x.name)}</option>`), "</optgroup>"] : []),
      ...(this._bdData().boards.length ? [`<optgroup label="${esc(T("Tavlor"))}">`, ...this._bdData().boards.map((b) => `<option value="b:${b.id}" ${`b:${b.id}` === this._pv.routine ? "selected" : ""}>${esc(b.title || T(BOARD_NAMES[b.type]))}</option>`), "</optgroup>"] : [])].join("");
    const places = this._pvTargets().map(([k, label]) => `<option value="${esc(k)}" ${k === this._pv.place ? "selected" : ""}>${esc(label)}</option>`).join("");
    if (!target) return `<div class="card muted">${esc(T("Lägg till en skärm under ⚙ Inställningar → Skärmar först."))}</div>`;
    const url = this._screenUrl(target[2], target[3]);
    return `<div class="card">
      <div class="row">
        <label class="inl">${esc(T("Visa"))} <select data-pv="routine">${opts}</select></label>
        <label class="inl">${esc(T("på"))} <select data-pv="place">${places}</select></label>
        <label class="inl">${esc(T("Storlek"))} <select data-pv="size">${sizes}</select></label>
        <span style="flex:1"></span>
        <a class="btn" href="${esc(url)}" target="_blank" rel="noreferrer">${esc(T("Öppna skärmens sida"))} ↗</a>
      </div>
      ${r ? this._pvSliderHtml()
        : pvBoard ? `<p class="muted" style="margin-bottom:0">${esc(T("Visar tavlan här utan att skärmarna påverkas."))}</p>`
        : `<p class="muted" style="margin-bottom:0">${esc(T("Visar exakt det som skärmens sida visar just nu (även när tv:n är avstängd) – rutin, tavla, delad skärm eller svart. Välj en rutin eller tavla för att prova den här utan att skärmarna påverkas."))}</p>`}
      ${this._pvFrameHtml()}
    </div>`;
  }

  /** The preview's black box exactly as large as the page in it (the chosen size – a 16:9 TV in the editors),
      centred, as large as the column and 62 % of the window's height allow; again whenever the column changes. */
  _pvLayout() {
    const box = this.shadowRoot.getElementById("pvbox"), wrap = this.shadowRoot.getElementById("pvwrap"), fr = this.shadowRoot.getElementById("pvframe");
    if (!box || !wrap || !fr) return;
    if (this._pvBox !== box) {
      this._pvBox = box;
      this._pvRo ||= typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => this._pvLayout()) : null;
      this._pvRo?.disconnect(); this._pvRo?.observe(box);
    }
    const [w, h] = (this._tab === "preview" && PREVIEW_SIZES.find(([k]) => k === this._pv.size) || PREVIEW_SIZES[0])[2];
    const k = Math.min(box.clientWidth / w, Math.max(240, window.innerHeight * 0.62) / h);
    if (!(k > 0)) return;
    fr.style.width = `${w}px`; fr.style.height = `${h}px`; fr.style.transform = `scale(${k})`; fr.style.left = "0";
    wrap.style.width = `${Math.floor(w * k)}px`; wrap.style.height = `${Math.floor(h * k)}px`;
  }

  async _pvSend() {
    const fr = this.shadowRoot.getElementById("pvframe");
    if (!fr?.contentWindow) return;
    try {
      // Asked the same way as the screen's page (the same answer), or something tried out on that screen.
      // The editors show the whole page (as on the screen's first address).
      const target = this._pvTarget(), tab = this._tab === "preview";
      const msg = { screen: target?.[2].id || null, view: tab ? target?.[3] || null : null };
      const pvb = tab && String(this._pv.routine || "").startsWith("b:") ? this._pv.routine.slice(2) : null;
      if (this._boardOpen() || pvb) {
        msg.board = pvb || this._bdSel || null;
        // The board being edited, as it is now (not saved): its settings; fish, trophies and such follow on Save.
        const bd = !pvb && this._bdData().boards.find((x) => x.id === this._bdSel);
        if (bd?.id) {
          msg.board_draft = cleanBoard(bd);
          // What Save sends with commands of its own: the aquarium's fish and look, emptied rows, trophies.
          msg.board_local = Object.fromEntries(["fish", "seed", "moves", "planted", "rows", "pot"].filter((k) => k in bd).map((k) => [k, bd[k]]));
        }
      } else if (this._routineOpen()) Object.assign(msg, this._pvDraft());
      else if (tab && this._pv.routine) {
        const { r } = this._pvCtx();
        Object.assign(msg, { routine: this._pv.routine }, r?.agenda ? { step: this._pvStepAt(r, this._pv.position) } : { position: this._pv.position });
      } else if (!tab) return;
      const state = await this._ws("preview_state", msg);
      this._pvLast = { key: this._pvKey(), state };
      fr.contentWindow.postMessage({ type: "bildschema-state", state }, location.origin);
    } catch (_e) { /* next tick tries again */ }
  }

  /** The routine being edited (not saved), where the slider is: an untimed routine's step shown as the current one,
      or a timed one as if started that many seconds ago. */
  _pvDraft() {
    const { r, st } = this._pvCtx();
    const draft = this._clean()[this._routines.indexOf(r)];
    return { draft: { ...draft, name: draft.name || "…" }, ...(r.agenda ? { step: this._pvStepAt(r, st.position || 0) } : { position: st.position || 0 }) };
  }

  /** Once a second while a preview with a routine is open: ▶ moves on; the preview tab asks every second (it can
      show what the screen shows now), an editor every 15 s (so a timed routine stays where the slider is). */
  _startPreview() {
    this._stopPreview();
    requestAnimationFrame(() => this._pvLayout());
    this._pvSend();
    let n = 0;
    this._pvTimer = setInterval(() => {
      const tab = this._tab === "preview" && !this._settingsOpen;
      if (!tab && !this._routineOpen()) { if (!this._boardOpen()) this._stopPreview(); return; }
      const { r, st } = this._pvCtx();
      if (r && st.playing && !r.agenda) this._pvSetPos(Math.min(this._pvMax(r) + 30, (st.position || 0) + 1), true);
      if (tab || st.playing || ++n % 15 === 0) this._pvSend();
    }, 1000);
  }

  _stopPreview() { clearInterval(this._pvTimer); this._pvTimer = null; }

  // ------------------------------------------------------------ HTTPS for https pages (DuckDNS, nothing reachable from outside)
  async _tlsPoll() {
    clearTimeout(this._tlsTimer);
    if (!this._settingsOpen || !this._hass || this._standalone) return;
    const wasRunning = this._tls?.job?.running;
    try {
      const st = await this._ws("tls_status");
      const changed = JSON.stringify(st) !== JSON.stringify(this._tls);
      this._tls = st; this._tlsErr = null;
      if (wasRunning && !st.job?.running) {
        // The setup changed the settings on the server (HTTPS on, certificate files, the name).
        this._apply(await this._ws("get"), false);
        this._tlsProbe(false);
      } else if (changed && st.https?.running && st.domain && !this._probe) this._tlsProbe(false);
      if (changed || wasRunning) this._render();
    } catch (err) { this._tlsErr = errText(err); }
    this._tlsTimer = setTimeout(() => this._tlsPoll(), this._tls?.job?.running ? 2000 : 15000);
  }

  _tlsReady() {
    const f = this._tlsForm || {}, a = this._tls?.addon || {};
    const other = (a.domains || []).length && !(a.domains || []).includes(this._tlsName(f.name));
    return !!((f.name || "").trim() && (f.token || "").trim() && f.terms && (!other || f.replace) && !this._tls?.job?.running);
  }

  _tlsName(n) { n = (n || "").trim().toLowerCase().replace(/^[a-z]+:\/\//, "").split("/")[0].split(":")[0].replace(/\.duckdns\.org$/, ""); return n ? `${n}.duckdns.org` : ""; }

  async _tlsSetup() {
    const f = this._tlsForm || {};
    try {
      this._tls = await this._ws("tls_setup", { name: f.name, token: f.token, replace: !!f.replace });
      this._tlsRedo = false; this._probe = null;
      this._render();
      this._tlsPoll();
    } catch (err) { this._toast(errText(err), true); }
  }

  /** Can this browser reach the HTTPS address? (The answer for an https page on the same network is the same.) */
  async _tlsProbe(rerender) {
    const st = this._tls;
    if (!st?.domain) return;
    this._probe = { state: "run" };
    if (rerender) this._render();
    const ctl = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = setTimeout(() => ctl?.abort(), 8000);
    try {
      const res = await fetch(`https://${st.domain}:${st.https_port}/ping`, { cache: "no-store", signal: ctl?.signal });
      this._probe = { state: res.ok ? "ok" : "err" };
    } catch (_e) { this._probe = { state: "err" }; }
    clearTimeout(timer);
    this._render();
  }

  // ------------------------------------------------------------ remote access with Tailscale (standalone version only)
  _tailscaleHtml() {
    if (!this._standalone) return "";
    const t = this._ts, head = `<h2>🔒 ${esc(T("Fjärråtkomst (Tailscale)"))}</h2>`;
    const intro = `<p class="muted">${esc(T("Nå Bildschema hemifrån via ditt eget Tailscale-nätverk. Inget öppnas mot internet."))}</p>`;
    if (!t) return `<div class="card" id="tailscale">${head}<p class="muted">${esc(T("Läser in …"))}</p></div>`;
    let body;
    if (!t.installed) {
      body = `${t.error ? `<p class="muted">⚠ ${esc(t.error)}</p>` : ""}
        <div class="actions"><button class="btn primary" data-act="tsinstall" ${t.installing ? "disabled" : ""}>${esc(T(t.installing ? "Installerar … (en minut eller två)" : "Installera Tailscale"))}</button></div>`;
    } else if (t.state === "Running") {
      body = `<p>✓ ${esc(T("Ansluten som {0}", t.dns || t.name || ""))}</p>
        ${t.address ? `<div class="row" style="flex-wrap:nowrap"><div class="url" style="flex:1">${esc(t.address)}</div></div>` : ""}
        <p class="muted">${esc(T("Adressen fungerar på enheter som är inloggade i samma Tailscale-nätverk."))}</p>
        <div class="actions"><button class="btn" data-act="tsdown">${esc(T("Koppla från"))}</button></div>`;
    } else if (t.auth_url) {
      body = `<p>${esc(T("Logga in i ditt Tailscale-konto och godkänn den här datorn:"))}</p>
        <p><a href="${esc(t.auth_url)}" target="_blank" rel="noreferrer">${esc(t.auth_url)}</a></p>
        <img src="/api/bildschema/qr.svg?d=${encodeURIComponent(t.auth_url)}" alt="" style="width:180px;height:180px;background:#fff;padding:6px;border-radius:8px">
        <p class="muted">${esc(T("Väntar på inloggningen …"))}</p>`;
    } else {
      body = `${t.error ? `<p class="muted">⚠ ${esc(t.error)}</p>` : ""}
        <div class="actions"><button class="btn primary" data-act="tsup">${esc(T("Anslut"))}</button></div>`;
    }
    return `<div class="card" id="tailscale">${head}${intro}${body}</div>`;
  }

  async _tsLoad() {
    try { this._ts = await this._ws("ts_status"); } catch (err) { this._ts = { installed: false, error: errText(err) }; }
    if (this._settingsOpen) this._render();
    // Follow an installation or a login until it is done.
    clearTimeout(this._tsTimer);
    if (this._settingsOpen && (this._ts?.installing || (this._ts?.auth_url && this._ts.state !== "Running"))) this._tsTimer = setTimeout(() => this._tsLoad(), 3000);
  }

  async _tsDo(cmd) {
    try { this._ts = await this._ws(cmd); } catch (err) { this._toast(errText(err), true); }
    this._render();
    this._tsLoad();
  }

  // ------------------------------------------------------------ devices: TVs and speakers (standalone version only)
  _devicesHtml() {
    if (!this._standalone) return "";
    const d = this._devs, head = `<h2>📡 ${esc(T("Enheter"))}</h2>`;
    if (!d) return `<div class="card" id="devices">${head}<p class="muted">${esc(this._devErr || T("Läser in …"))}</p></div>`;
    const rows = d.devices.map((x) => `<div class="row" style="flex-wrap:wrap;margin:8px 0;gap:8px">
        <span style="flex:1;min-width:180px"><b>${esc(x.name)}</b> <span class="muted">${esc(x.type)} · ${esc(x.host)}</span>
          ${x.paired ? "" : ` <span class="badge" style="background:var(--warning-color);color:#fff">${esc(T("inte parkopplad"))}</span>`}</span>
        ${x.tv ? `<label class="field" style="margin:0;max-width:170px">${esc(T("MAC-adress (för att väcka)"))}<input data-devmac="${esc(x.entity)}" value="${esc(x.mac)}" placeholder="aa:bb:cc:dd:ee:ff"></label>` : ""}
        ${!x.paired || x.pin ? `<button class="btn small" data-act="devpair" data-ent="${esc(x.entity)}">${esc(T(x.pin ? "Parkoppla med PIN" : "Parkoppla"))}</button>` : ""}
        ${x.tv ? `<button class="btn small" data-act="devtest" data-ent="${esc(x.entity)}">${esc(T("Testa"))}</button>` : ""}
        <button class="btn small danger" data-act="devremove" data-ent="${esc(x.entity)}">${esc(T("Ta bort"))}</button></div>`).join("");
    const f = this._devFlow;
    let flow = "";
    if (f) {
      const dev = d.devices.find((x) => x.entity === f.entity);
      const msg = f.step === "error" ? f.error : f.step === "done" ? T("Klart!") : f.step === "code" ? T("Skriv in koden som visas på {0}:", dev?.name || "")
        : T("Godkänn anslutningen på {0} (svara med fjärrkontrollen) …", dev?.name || "");
      flow = `<div class="card" style="margin:10px 0;padding:12px"><p>${esc(msg)}</p>
        ${f.step === "code" ? `<div class="row"><input data-devcode value="${esc(this._devCode || "")}" style="max-width:160px;font-size:20px;letter-spacing:2px" autocomplete="off">
          <button class="btn primary" data-act="devcode">${esc(T("Skicka"))}</button></div>` : ""}
        <div class="actions"><button class="btn" data-act="devflowclose">${esc(T(f.step === "waiting" || f.step === "code" ? "Avbryt" : "Stäng"))}</button></div></div>`;
    }
    const found = (d.found || []).filter((x) => !x.added);
    const scan = d.scan || {};
    const m = this._devManual;
    return `<div class="card" id="devices">${head}
      <p class="muted">${esc(T("Tv-apparater och högtalare som Bildschema styr. Tillagda enheter kan sedan väljas som skärmar och högtalare, som i Home Assistant."))}</p>
      ${d.airplay ? "" : `<p class="muted">⚠ ${esc(T("AirPlay-programmet saknas på datorn – kör sudo bildschema update."))}</p>`}
      ${rows || `<p class="muted">${esc(T("Inga enheter ännu."))}</p>`}
      ${flow}
      <div class="actions"><button class="btn" data-act="devscan" ${scan.running ? "disabled" : ""}>🔍 ${esc(T(scan.running ? "Söker …" : "Sök i hemnätverket"))}</button>
        <button class="btn" data-act="devmanual">+ ${esc(T("Lägg till tv med adress"))}</button></div>
      ${scan.error ? `<p class="muted">${esc(scan.error)}</p>` : ""}
      ${scan.at && !scan.running ? (found.length ? found.map((x) => `<div class="row" style="flex-wrap:nowrap;margin:6px 0">
          <span style="flex:1"><b>${esc(x.name)}</b> <span class="muted">${esc(x.type)} · ${esc(x.host)}${x.model ? " · " + esc(x.model) : ""}</span></span>
          <button class="btn small primary" data-act="devadd" data-key="${esc(x.key)}">${esc(T("Lägg till"))}</button></div>`).join("")
        : `<p class="muted">${esc(T("Inget nytt hittades. Tv:n måste vara påslagen och i samma nätverk."))}</p>`) : ""}
      ${m ? `<div class="card" style="margin:10px 0 0;padding:12px"><div class="grid2">
          <label class="field">${esc(T("Typ"))}<select data-devm="platform">${[["webos", "LG webOS"], ["samsung", "Samsung"], ["android", "Android TV / Google TV"]].map(([v, l]) => `<option value="${v}" ${m.platform === v ? "selected" : ""}>${l}</option>`).join("")}</select></label>
          <label class="field">${esc(T("Adress (IP)"))}<input data-devm="host" value="${esc(m.host || "")}" placeholder="192.168.1.50"></label></div>
        <div class="grid2"><label class="field">${esc(T("Namn"))}<input data-devm="name" value="${esc(m.name || "")}"></label>
          <label class="field">${esc(T("MAC-adress (för att väcka)"))}<input data-devm="mac" value="${esc(m.mac || "")}"></label></div>
        <div class="actions"><button class="btn primary" data-act="devmadd">${esc(T("Lägg till"))}</button><button class="btn" data-act="devmcancel">${esc(T("Avbryt"))}</button></div></div>` : ""}
    </div>`;
  }

  async _devLoad() {
    try { this._devs = await this._ws("devices"); this._devErr = null; } catch (err) { this._devErr = errText(err); }
    if (this._settingsOpen) this._render();
  }

  async _devChanged(res) {
    if (res?.devices) this._devs = { devices: res.devices, found: res.found, scan: res.scan, airplay: res.airplay };
    await this._hass.reloadDevices?.();
    this._render();
  }

  async _devScan() {
    try { this._devs = await this._ws("dev_scan"); } catch (err) { this._toast(errText(err), true); return; }
    this._render();
    for (let i = 0; i < 40 && this._devs?.scan?.running; i++) {
      await new Promise((r) => setTimeout(r, 1000));
      try { this._devs = await this._ws("devices"); } catch (_e) { break; }
    }
    this._render();
  }

  async _devStartFlow(promise) {
    try {
      const res = await promise;
      await this._devChanged(res);
      if (!res.flow) { this._toast(T("Enheten är tillagd.")); return; }
      this._devFlow = { flow: res.flow, entity: res.entity, step: res.step, error: res.error };
      this._devCode = "";
      this._render();
      this._devPoll(res.flow);
    } catch (err) { this._toast(errText(err), true); }
  }

  async _devPoll(flow) {
    while (this._devFlow?.flow === flow && this._devFlow.step === "waiting") {
      await new Promise((r) => setTimeout(r, 1500));
      if (this._devFlow?.flow !== flow) return;
      try {
        const res = await this._ws("dev_flow", { flow });
        this._devFlow = { ...this._devFlow, step: res.step, error: res.error };
        if (res.step !== "waiting") await this._devChanged(res);
      } catch (err) { this._devFlow = { ...this._devFlow, step: "error", error: errText(err) }; }
      this._render();
    }
    if (this._devFlow?.flow === flow && this._devFlow.step === "done") { this._toast(T("Enheten är parkopplad.")); this._devFlow = null; this._render(); }
  }

  // ------------------------------------------------------------ calendars (standalone version only)
  _calendarsHtml() {
    if (!this._standalone) return "";
    const c = this._cals, busy = this._calBusy;
    const head = `<h2>📅 ${esc(T("Kalendrar"))}</h2>`;
    if (!c) return `<div class="card" id="calendars">${head}<p class="muted">${esc(this._calsErr || T("Läser in …"))}</p></div>`;
    const accounts = c.accounts.map((a) => `<div style="margin:10px 0">
        <div class="row" style="flex-wrap:nowrap"><b style="flex:1">${esc(a.kind === "google" ? "Google" : "CalDAV")}: ${esc(a.name)}</b>
          <button class="btn small danger" data-act="calremove" data-acc="${esc(a.account)}">${esc(T("Ta bort konto"))}</button></div>
        ${c.calendars.filter((x) => x.account === a.account).map((x) => `<label class="check"><input type="checkbox" data-calon="${esc(x.entity)}" ${x.enabled ? "checked" : ""}>
          ${esc(x.name)}${x.writable ? "" : ` <span class="muted">(${esc(T("bara läsning"))})</span>`}</label>`).join("")}</div>`).join("");
    let form = "";
    const g = this._gForm, d = this._dForm, flow = this._gFlow;
    if (flow) {
      form = `<div class="card" style="margin:10px 0 0;padding:12px">
        <p>${esc(T("Öppna adressen nedan på mobilen eller datorn, logga in med ditt Google-konto och skriv in koden:"))}</p>
        <p><a href="${esc(flow.verification_url)}" target="_blank" rel="noreferrer">${esc(flow.verification_url)}</a></p>
        <p style="font-size:28px;font-weight:700;letter-spacing:2px">${esc(flow.user_code)}</p>
        <p class="muted">${esc(flow.error || T("Väntar på att du godkänner …"))}</p>
        <div class="actions"><button class="btn" data-act="calcancel">${esc(T(flow.error ? "Stäng" : "Avbryt"))}</button></div></div>`;
    } else if (g) {
      form = `<div class="card" style="margin:10px 0 0;padding:12px">
        <p class="muted">${esc(T("Google kräver ett eget projekt i Google Cloud Console med Google Calendar API påslaget och inloggningsuppgifter av typen \"TVs and Limited Input devices\". Se README för steg för steg."))}</p>
        <label class="field">Client ID<input data-cg="client_id" value="${esc(g.client_id || "")}" autocomplete="off"></label>
        <label class="field">Client secret<input data-cg="client_secret" type="password" value="${esc(g.client_secret || "")}" autocomplete="off"></label>
        <div class="actions"><button class="btn primary" data-act="calgstart" ${busy ? "disabled" : ""}>${esc(T("Fortsätt"))}</button>
          <button class="btn" data-act="calcancel">${esc(T("Avbryt"))}</button></div></div>`;
    } else if (d) {
      const needUrl = d.preset === "nextcloud" || d.preset === "other";
      form = `<div class="card" style="margin:10px 0 0;padding:12px">
        <label class="field">${esc(T("Tjänst"))}<select data-cd="preset">
          ${[["icloud", "iCloud"], ["fastmail", "Fastmail"], ["nextcloud", "Nextcloud"], ["other", T("Annan CalDAV-server")]].map(([v, l]) => `<option value="${v}" ${d.preset === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>
        ${needUrl ? `<label class="field">${esc(T("Serverns adress"))}<input data-cd="url" value="${esc(d.url || "")}" placeholder="${d.preset === "nextcloud" ? "https://moln.example.se/remote.php/dav" : "https://"}" autocapitalize="off"></label>` : ""}
        <div class="grid2"><label class="field">${esc(T("Användarnamn"))}<input data-cd="username" value="${esc(d.username || "")}" autocapitalize="off" autocomplete="off"></label>
          <label class="field">${esc(T("Lösenord"))}<input data-cd="password" type="password" value="${esc(d.password || "")}" autocomplete="off"></label></div>
        ${d.preset === "icloud" ? `<p class="muted">${esc(T("För iCloud: användarnamnet är din Apple-ID-adress, och lösenordet ett appspecifikt lösenord som du skapar på account.apple.com → Inloggning och säkerhet."))}</p>` : ""}
        ${d.preset === "fastmail" ? `<p class="muted">${esc(T("För Fastmail: skapa ett applösenord med åtkomst till kalendrar (CalDAV) under Inställningar → Integritet och säkerhet."))}</p>` : ""}
        <div class="actions"><button class="btn primary" data-act="caldadd" ${busy ? "disabled" : ""}>${esc(T(busy ? "Letar efter kalendrar …" : "Lägg till"))}</button>
          <button class="btn" data-act="calcancel">${esc(T("Avbryt"))}</button></div></div>`;
    }
    return `<div class="card" id="calendars">${head}
      <p class="muted">${esc(T("Kalendrar som är ibockade syns i kalendern och kan väljas för att styra skärmarna."))}</p>
      ${accounts || `<p class="muted">${esc(T("Inga kalendrar ännu."))}</p>`}
      ${form || `<div class="actions"><button class="btn" data-act="calgoogle">+ Google</button><button class="btn" data-act="calcaldav">+ CalDAV (iCloud, Fastmail, Nextcloud …)</button></div>`}
    </div>`;
  }

  async _calsLoad() {
    try { this._cals = await this._ws("calendars"); this._calsErr = null; } catch (err) { this._calsErr = errText(err); }
    if (this._settingsOpen) this._render();
  }

  async _calsChanged(res) {
    if (res?.accounts) this._cals = { accounts: res.accounts, calendars: res.calendars };
    await this._hass.reloadCalendars?.();
    this._cal = null; this._calLoaded = null;
    this._render();
  }

  async _calGoogleStart() {
    const g = this._gForm || {};
    if (!g.client_id || !g.client_secret) { this._toast(T("Fyll i Client ID och Client secret."), true); return; }
    this._calBusy = true; this._render();
    try {
      this._gFlow = await this._ws("cal_google_start", { client_id: g.client_id, client_secret: g.client_secret });
      this._gForm = null;
      this._calGooglePoll(this._gFlow.flow);
    } catch (err) { this._toast(errText(err), true); }
    this._calBusy = false; this._render();
  }

  async _calGooglePoll(flow) {
    while (this._gFlow?.flow === flow) {
      await new Promise((r) => setTimeout(r, 3000));
      if (this._gFlow?.flow !== flow) return;
      let res;
      try { res = await this._ws("cal_google_poll", { flow }); } catch (err) { res = { status: "error", error: errText(err) }; }
      if (res.status === "done") { this._gFlow = null; this._toast(T("Google-kontot är tillagt.")); await this._calsChanged(res); return; }
      if (res.status === "error") { this._gFlow = { ...this._gFlow, error: res.error }; this._render(); return; }
    }
  }

  async _calDavAdd() {
    const d = this._dForm || {};
    const url = d.preset === "icloud" || d.preset === "fastmail" ? d.preset : (d.url || "");
    if (!url || !d.username || !d.password) { this._toast(T("Fyll i alla fält."), true); return; }
    this._calBusy = true; this._render();
    try {
      const res = await this._ws("cal_caldav_add", { url, username: d.username, password: d.password });
      this._dForm = null;
      this._toast(T("Kalendrarna är tillagda."));
      await this._calsChanged(res);
    } catch (err) { this._toast(errText(err), true); }
    this._calBusy = false; this._render();
  }

  // ------------------------------------------------------------ the computer (standalone version only)
  _systemHtml() {
    if (!this._standalone) return "";
    const sy = this._system;
    if (!sy) return `<div class="card" id="system"><h2>🖥 ${esc(T("Datorn"))}</h2><p class="muted">${esc(this._systemErr || T("Läser in …"))}</p></div>`;
    const opts = (list, cur) => list.map(([v, label]) => `<option value="${esc(v)}" ${v === cur ? "selected" : ""}>${esc(label)}</option>`).join("");
    const kbs = Object.entries(sy.keyboards || {}).sort((a, b) => a[1].localeCompare(b[1]));
    return `<div class="card" id="system"><h2>🖥 ${esc(T("Datorn"))}</h2>
      <div class="grid2"><label class="field">${esc(T("Språk"))}<select data-sys="language">${opts(Object.entries(sy.languages), (this._sysPending || {}).language ?? sy.language)}</select></label>
        <label class="field">${esc(T("Tidszon"))}<select data-sys="time_zone">${opts(sy.time_zones.map((z) => [z, z.replace(/_/g, " ")]), (this._sysPending || {}).time_zone ?? sy.time_zone)}</select></label></div>
      <div class="grid2"><label class="field">${esc(T("Tangentbordslayout"))}<select data-sys="keyboard">
          ${sy.keyboard && !sy.keyboards[sy.keyboard] ? `<option value="" selected>${esc(sy.keyboard)}</option>` : !sy.keyboard ? `<option value="" selected>–</option>` : ""}
          ${opts(kbs, (this._sysPending || {}).keyboard ?? sy.keyboard)}</select></label><span></span></div>
      <p class="muted">${esc(T("Språket gäller Bildschema. Tidszon och tangentbordslayout ändras för hela datorn."))}</p>
      ${sy.kiosk ? `<label class="check"><input type="checkbox" data-sys="kiosk" ${((this._sysPending || {}).kiosk ?? sy.kiosk) === "on" ? "checked" : ""}>${esc(T("Visa Bildschema på datorns egen skärm (HDMI)"))}</label>
      <p class="muted">${esc(T("Sidan visas i helskärm på skärmen eller tv:n som sitter i datorn, och styrs under Skärmar som \"HDMI ut\". När den startar visas en QR-kod till inloggningen i två minuter."))}</p>
      <div class="grid2"><label class="field">${esc(T("Ljud på datorns egen skärm"))}<select data-sys="audio_output">${opts([["hdmi", T("HDMI (skärmen eller tv:n)")], ["analog", T("Hörlursutgången (3,5 mm)")]], (this._sysPending || {}).audio_output ?? sy.audio_output)}</select></label><span></span></div>` : ""}
      ${sy.can_update ? this._updateHtml(sy) : ""}</div>`;
  }

  /** Standalone: Bildschema's version, and updating it from here (the same as "sudo bildschema update"). */
  _updateHtml(sy) {
    if (sy.updating && !(this._upd || {}).running) setTimeout(() => this._updWait());  // (an update was started before this page opened)
    const u = this._upd || {};
    let line = "";
    if (u.running) line = `<span class="muted">${esc(T("Uppdaterar … sidan laddas om när det är klart (några minuter)."))}</span>`;
    else if (u.busy) line = `<span class="muted">${esc(T("Söker …"))}</span>`;
    else if (u.error) line = `<span class="muted">${esc(u.error)}</span>`;
    else if (u.newer) line = `<span>${esc(T("Version {0} finns.", u.latest))}</span> <button class="btn primary small" data-act="updrun">${esc(T("Uppdatera nu"))}</button>`;
    else if (u.latest) line = `<span class="muted">${esc(T("Du har den senaste versionen."))}</span>`;
    return `<div class="row" style="margin-top:12px;align-items:center;gap:10px;flex-wrap:wrap"><span>Bildschema ${esc(sy.version || VERSION)}</span>
      ${u.running ? "" : `<button class="btn small" data-act="updcheck">${esc(T("Sök efter uppdatering"))}</button>`} ${line}</div>
      <div class="row" style="margin-top:12px;gap:10px;flex-wrap:wrap">
        <button class="btn small" data-act="power" data-power="reboot">${esc(T("Starta om datorn"))}</button>
        <button class="btn small" data-act="power" data-power="poweroff">${esc(T("Stäng av datorn"))}</button></div>`;
  }

  async _systemLoad() {
    try { this._system = await this._ws("system"); this._systemErr = null; this._sysPending = {}; } catch (err) { this._systemErr = errText(err); }
    if (this._settingsOpen) this._render();
  }

  /** Changes on the card "The computer" wait for "Save settings", like the other settings. */
  _systemSet(key, value) {
    if (!this._system) return;
    this._sysPending = { ...(this._sysPending || {}) };
    if (!value || value === this._system[key]) delete this._sysPending[key];
    else this._sysPending[key] = value;
  }

  /** Saves the waiting changes on "The computer". A new language needs the page loaded again: the settings
   *  are opened again afterwards. */
  async _systemSave() {
    const pending = this._sysPending || {};
    if (!Object.keys(pending).length) return;
    this._system = await this._ws("system_set", pending);
    this._sysPending = {};
    if (pending.kiosk) this._apply(await this._ws("get"), true);  // "This computer's screen" may have been added
    if (pending.language) {
      try { sessionStorage.setItem("bildschema-reopen-settings", "system"); } catch (_e) { /* private mode */ }
      location.reload();
    }
  }

  async _updCheck() {
    this._upd = { busy: true }; this._render();
    try { this._upd = await this._ws("update_check"); } catch (err) { this._upd = { error: errText(err) }; }
    this._render();
  }

  /** Starts the update; Bildschema restarts during it, so the page asks again until the new version answers. */
  async _updRun() {
    try { await this._ws("update_run"); } catch (err) { this._upd = { error: errText(err) }; this._render(); return; }
    this._updWait();
  }

  _updWait() {
    if ((this._upd || {}).running) return;
    this._upd = { running: true }; this._render();
    const from = this._system?.version;
    const started = Date.now();
    const poll = async () => {
      try {
        const sy = await this._ws("system");
        if (sy.version && sy.version !== from) { location.reload(); return; }
      } catch (_e) { /* restarting */ }
      if (Date.now() - started < 30 * 60000) setTimeout(poll, 5000);
    };
    setTimeout(poll, 10000);
  }

  /** Restart or turn off the computer (standalone). After a restart the page waits for Bildschema and loads again. */
  async _power(action) {
    const q = action === "reboot" ? T("Starta om datorn? Bildschema är borta en eller ett par minuter.")
      : T("Stäng av datorn? Den startar inte igen förrän strömmen kopplas ur och in igen.");
    if (!await this._ask(q)) return;
    try { await this._ws("power", { action }); } catch (err) { this._toast(errText(err), true); return; }
    if (action !== "reboot") { this._toast(T("Datorn stängs av.")); return; }
    this._toast(T("Datorn startar om …"));
    // Waits until Bildschema has gone away and answers again (or a while has passed), then loads the page again.
    const started = Date.now();
    let away = false;
    const poll = async () => {
      let up = false;
      try { up = (await fetch("/ping", { cache: "no-store" })).ok; } catch (_e) { up = false; }
      if (!up) away = true;
      else if (away || Date.now() - started > 120000) { location.reload(); return; }
      if (Date.now() - started < 15 * 60000) setTimeout(poll, 4000);
    };
    setTimeout(poll, 5000);
  }

  _reopenSettings() {
    let where = null;
    try { where = sessionStorage.getItem("bildschema-reopen-settings"); sessionStorage.removeItem("bildschema-reopen-settings"); } catch (_e) { return; }
    if (!where || this._settingsOpen) return;
    requestAnimationFrame(() => {
      this.shadowRoot.querySelector('[data-act="settings"]')?.click();
      setTimeout(() => this.shadowRoot.getElementById(where)?.scrollIntoView({ block: "start" }), 400);
    });
  }

  // ------------------------------------------------------------ users of the remote control web page
  _remoteUrls() {
    const s = this._data.settings, host = location.hostname, h = host.includes(":") ? `[${host}]` : host, out = [];
    if (s.http !== false) out.push(`http://${h}:${s.port}/fjarrkontroll`);
    if (s.https) out.push(`https://${s.tls_domain || h}:${s.https_port || 8125}/fjarrkontroll`);
    return out;
  }

  /** Whether the remote control's accounts can be administrators – only in the standalone version (step 4);
   *  in Home Assistant all are users and Home Assistant's own accounts decide who administers Bildschema. */
  get _webAdmins() { return this._standalone; }

  /** Settings → Sound: sound sync – how late each screen's page (its browser) and each speaker plays a sound.
   *  Sounds are started that much earlier, so all are heard at once. The test ticks everywhere with the values
   *  in the fields (not yet saved). */
  _soundSyncHtml() {
    const s = this._settings, delays = s.sound_delays || {};
    const screens = (s.screens || []).filter((x) => x.enabled !== false && x.type !== "local");
    const tvs = new Set(screens.map((x) => x.entity).filter(Boolean));
    const speakers = Object.values(this._hass.states).filter((st) => st.entity_id.startsWith("media_player.")
        && !tvs.has(st.entity_id) && (this._isSpeaker(st) || delays[st.entity_id] != null))
      .sort((a, b) => (a.attributes.friendly_name || a.entity_id).localeCompare(b.attributes.friendly_name || b.entity_id));
    const test = this._syncTest || (this._syncTest = new Set());
    const ms = (attrs, v) => `<input type="number" min="0" max="5000" step="10" ${attrs} value="${Number(v) || 0}" style="width:6em"> ms`;
    return `<div class="sublabel" style="margin-top:12px">${esc(T("Ljudsynk"))}</div>
      <p class="muted">${esc(T("Hur sent varje mottagare spelar ett ljud. Ljuden startas så mycket tidigare, så att de hörs samtidigt överallt. Tryck på Testa och ändra tills klicken hörs som ett."))}</p>
      <table class="tstab">
        ${screens.map((x) => `<tr><td>🖥 ${esc(x.name || x.id)}</td><td>${ms(`data-sync="screen" data-id="${esc(x.id)}"`, x.sound_delay)}</td><td></td></tr>`).join("")}
        ${speakers.map((st) => `<tr><td>🔊 ${esc(st.attributes.friendly_name || st.entity_id)}</td><td>${ms(`data-sync="player" data-id="${esc(st.entity_id)}"`, delays[st.entity_id])}</td>
          <td><label class="check inl2"><input type="checkbox" data-sync="test" value="${esc(st.entity_id)}" ${test.has(st.entity_id) ? "checked" : ""}>${esc(T("med i testet"))}</label></td></tr>`).join("")}
      </table>
      <div class="actions"><button class="btn" data-act="synctest">🔊 ${esc(T("Testa – klick överallt samtidigt"))}</button></div>
      <p class="muted">${esc(T("Testet spelar på alla skärmars sidor som är öppna och på de högtalare som är med i testet. Spara inställningarna när det låter rätt."))}</p>`;
  }

  /** What the remote control shows: boards always listed, and whether sounds play when tapped. */
  _remoteSettingsHtml() {
    const s = this._settings, pinned = new Set(s.remote_pinned || []);
    const boards = (this._data.boards?.boards || []).filter((b) => b.type === "checklist" || b.type === "progress");
    return `<div class="card" id="remoteset"><h2>📱 ${esc(T("Fjärrkontroll – vad som visas"))}</h2>
      <div class="sublabel">${esc(T("Alltid i Fjärrkontrollen"))}</div>
      ${boards.length ? `<div class="row" style="flex-wrap:wrap">${boards.map((b) => `<label class="check inl2"><input type="checkbox" data-rmt="pin" value="b:${esc(b.id)}" ${pinned.has(`b:${b.id}`) ? "checked" : ""}>${BOARD_ICONS[b.type]} ${esc(b.title || T(BOARD_NAMES[b.type]))}</label>`).join("")}</div>`
        : `<p class="muted">${esc(T("Inga checklistor eller läxtavlor ännu."))}</p>`}
      <p class="muted" style="margin:4px 0 0">${esc(T("Annars visar Fjärrkontrollen bara det som visas på en skärm just nu (rutiner utan tid som pågår, checklistor och läxor som visas)."))}</p>
      <label class="check" style="margin-top:12px"><input type="checkbox" data-rmt="tap" ${s.remote_tap_play ? "checked" : ""}>${esc(T("Ljud spelas direkt när man trycker på dem (ingen spela-knapp)"))}</label></div>`;
  }

  _usersHtml() {
    const list = this._users, ed = this._userEdit, roles = this._webAdmins;
    const role = (r) => T(r === "admin" ? "Administratör" : "Användare");
    const rows = (list || []).map((u) => `<div class="row" style="flex-wrap:nowrap;margin:6px 0">
        <span style="flex:1"><b>${esc(u.name)}</b> <span class="muted">${esc(u.username)}${roles ? ` · ${esc(role(u.role))}` : ""}</span></span>
        <button class="btn small" data-act="useredit" data-id="${esc(u.id)}">${esc(T("Ändra"))}</button>
        <button class="btn small danger" data-act="userdel" data-id="${esc(u.id)}">${esc(T("Ta bort"))}</button></div>`).join("");
    const form = ed ? `<div class="card" style="margin:10px 0 0;padding:12px">
        <div class="grid2"><label class="field">${esc(T("Namn"))}<input data-us="name" value="${esc(ed.name || "")}"></label>
          <label class="field">${esc(T("Användarnamn"))}<input data-us="username" value="${esc(ed.username || "")}" autocapitalize="off" autocomplete="off"></label></div>
        <div class="grid2"><label class="field">${esc(T(ed.id ? "Nytt lösenord (tomt = oförändrat)" : "Lösenord"))}<input data-us="password" type="password" autocomplete="new-password" value="${esc(ed.password || "")}"></label>
          ${roles ? `<label class="field">${esc(T("Behörighet"))}<select data-us="role"><option value="user" ${ed.role !== "admin" ? "selected" : ""}>${esc(T("Användare"))}</option>
            <option value="admin" ${ed.role === "admin" ? "selected" : ""}>${esc(T("Administratör"))}</option></select></label>` : ""}</div>
        <div class="actions"><button class="btn primary" data-act="usersave">${esc(T("Spara användare"))}</button><button class="btn" data-act="usercancel">${esc(T("Avbryt"))}</button></div></div>` : "";
    return `<div class="card" id="users"><h2>📱 ${esc(T("Fjärrkontroll – användare"))}</h2>
      <p class="muted">${esc(T("Fjärrkontrollen är en webbsida där man bockar av rutiner utan tid och checklistor, på vilken enhet som helst i hemnätverket. Man loggar in med ett av kontona nedan (de är Bildschemas egna, inte Home Assistants). Här i Home Assistant finns samma sak under fliken Fjärrkontroll."))}</p>
      ${this._remoteUrls().map((u) => `<div class="row" style="flex-wrap:nowrap"><div class="url" style="flex:1">${esc(u)}</div>
        <a class="btn" href="${esc(u)}" target="_blank" rel="noreferrer" title="${esc(T("Öppna"))}">↗</a></div>`).join("")}
      ${list == null ? `<p class="muted">${esc(T("Läser in …"))}</p>` : rows || `<p class="muted">${esc(T("Inga användare ännu."))}</p>`}
      ${form || `<div class="actions"><button class="btn" data-act="usernew">+ ${esc(T("Ny användare"))}</button></div>`}
      <p class="muted">${esc(T("Inloggningen gäller 90 dagar på varje enhet."))}</p>
      ${roles ? "" : this._remoteAdminsHtml()}
    </div>`;
  }

  /** Home Assistant: users and accounts who get the remote control's menu (show / close / sounds) like an
      administrator – but not the rest of the panel. (The standalone version has the role Administrator instead.) */
  _remoteAdminsHtml() {
    if (!this._remoteAccounts) { this._remoteUsersHtml(null, ""); return ""; }  // (loads the accounts)
    const chosen = new Set(this._settings.remote_admins || []);
    const ha = this._remoteAccounts.some((a) => a.kind === "ha");
    return `<div class="sublabel" style="margin-top:14px">${esc(T("Admin-fjärrkontroll"))}</div>
      <p class="muted" style="margin:2px 0 6px">${esc(T("Får visa och stänga rutiner och tavlor och spela ljud i Fjärrkontrollen, som en administratör – men inte ändra något i panelen."))}</p>
      ${this._remoteAccounts.length ? `<div class="row" style="flex-wrap:wrap">${this._remoteAccounts.map((a) => `<label class="check inl2"><input type="checkbox" data-rmt="admin" value="${esc(a.id)}" ${chosen.has(a.id) ? "checked" : ""}>${esc(a.name || a.id)}${
        ha ? ` <span class="muted">(${esc(a.kind === "ha" ? "Home Assistant" : T("Fjärrkontrollens webbsida"))})</span>` : ""}</label>`).join("")}</div>`
        : `<p class="muted" style="margin:4px 0">${esc(T("Det finns inga konton som inte är administratörer."))}</p>`}`;
  }

  async _usersLoad() {
    try { this._users = (await this._ws("users")).users; } catch (_e) { this._users = []; }
    if (this._settingsOpen) this._render();
  }

  async _userSave() {
    const ed = this._userEdit;
    try {
      const res = await this._ws("user_save", { ...(ed.id ? { user: ed.id } : {}), name: ed.name || "", username: ed.username || "", role: ed.role || "user", password: ed.password || "" });
      this._users = res.users; this._userEdit = null;
      this._toast(T("Användaren är sparad."));
    } catch (err) { this._toast(errText(err), true); }
    this._render();
  }

  // ------------------------------------------------------------ backup to / from a file
  _backupHtml() {
    const undo = this._bkUndo;
    const when = (iso) => { try { return new Date(iso).toLocaleString(LANG === "sv" ? "sv-SE" : undefined, { dateStyle: "short", timeStyle: "short" }); } catch (_e) { return iso; } };
    return `<div class="card" id="backup"><h2>💾 ${esc(T("Säkerhetskopia"))}</h2>
      <p class="muted">${esc(T("Rutiner (med och utan tid), tavlor (med poäng och avbockningar), inställningar, uppladdade bilder och ljudklipp i en zip-fil."))}</p>
      <label class="check"><input type="checkbox" data-f="bksecrets" ${this._bkSecrets ? "checked" : ""}>${esc(T("Inkludera användarkonton och inloggningar"))}</label>
      ${this._bkSecrets ? `<p class="muted" style="margin:4px 0 8px">${esc(T(this._standalone
          ? "Fjärrkontrollens konton, inloggningarna till kalendrarna, parkopplade enheter, nyckeln i visningsadresserna och SSH-nyckeln för Raspberry Pi följer med. Filen krypteras med lösenordet, som behövs vid återställning – det går inte att få tillbaka."
          : "Fjärrkontrollens konton, nyckeln i visningsadresserna och SSH-nyckeln för Raspberry Pi följer med. Filen krypteras med lösenordet, som behövs vid återställning – det går inte att få tillbaka."))}</p>
        <div class="grid2" style="max-width:700px">
          <label class="field">${esc(T("Lösenord"))}<input type="password" data-f="bkpass" autocomplete="new-password" value="${esc(this._bkPass || "")}"></label>
          <label class="field">${esc(T("Samma lösenord igen"))}<input type="password" data-f="bkpass2" autocomplete="new-password" value="${esc(this._bkPass2 || "")}"></label></div>
        <p class="muted" id="bkpwnote" style="margin-top:0">${esc(this._bkPwNote())}</p>`
        : `<p class="muted" style="margin:4px 0 8px">${esc(T("Utan dem är filen inte krypterad. Vid återställning behålls kontona, inloggningarna och nycklarna som finns här."))}</p>`}
      <div class="row">
        <button class="btn" data-act="backupdl" ${this._bkBusy || !this._bkPwOk() ? "disabled" : ""}>⬇ ${esc(T("Ladda ner säkerhetskopia"))}</button>
        <label class="btn ${this._bkBusy ? "disabled" : ""}">⬆ ${esc(T("Återställ från fil …"))}<input type="file" accept=".zip,application/zip" data-f="restorefile" hidden ${this._bkBusy ? "disabled" : ""}></label>
        ${undo ? `<button class="btn" data-act="backupundo" ${this._bkBusy ? "disabled" : ""}>↶ ${esc(T("Ångra senaste återställning"))}</button>` : ""}
      </div>
      ${this._bkBusy ? `<p class="muted">⏳ ${esc(this._bkBusy)}</p>` : ""}
      ${undo ? `<p class="muted">${esc(T("Innan en återställning sparas en kopia av hur allt såg ut. Den senaste är från {0}.", when(undo.created)))}</p>` : ""}
    </div>`;
  }

  /** With accounts and logins: two passwords, the same and not empty. */
  _bkPwOk() { return !this._bkSecrets || (!!this._bkPass && this._bkPass === this._bkPass2); }
  _bkPwNote() {
    if (!this._bkPass) return T("Fyll i ett lösenord.");
    return this._bkPass === this._bkPass2 ? "" : T("Lösenorden är inte lika.");
  }

  async _backupInfo() {
    try { this._bkUndo = (await this._ws("backup_info")).undo; } catch (_e) { this._bkUndo = null; }
    if (this._settingsOpen) this._render();
  }

  async _backupDownload() {
    this._bkBusy = T("Gör säkerhetskopia …"); this._render();
    try {
      if (!this._bkPwOk()) return;
      const pw = this._bkSecrets ? this._bkPass : "";
      const res = pw ? await this._hass.fetchWithAuth("/api/bildschema/backup", { method: "POST", body: JSON.stringify({ password: pw }), headers: { "Content-Type": "application/json" } })
        : await this._hass.fetchWithAuth("/api/bildschema/backup");
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).message || res.statusText);
      const blob = await res.blob();
      const name = /filename="([^"]+)"/.exec(res.headers.get("Content-Disposition") || "")?.[1] || "bildschema.zip";
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = name;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
      this._toast(T("Säkerhetskopian är nedladdad ({0} MB).", (blob.size / 1048576).toFixed(1)));
    } catch (err) { this._toast(T("Säkerhetskopian misslyckades: {0}", err.message || err), true); }
    this._bkBusy = null; this._render();
  }

  async _backupRestore(file, undo) {
    if (!undo && !file) return;
    const q = undo ? T("Ångra den senaste återställningen? Allt i Bildschema går tillbaka till hur det var innan den.")
      : T("Ersätta rutiner, tavlor, inställningar, bilder och ljud med innehållet i \"{0}\"? Konton, inloggningar och nycklar som finns här behålls, och nya i filen läggs till. Det som finns nu sparas först, så att du kan ångra.", file.name);
    if (!await this._ask(q)) { this._render(); return; }
    let pwHeader = {};
    if (!undo) {
      // A password protected backup starts with this marker.
      const head = new Uint8Array(await file.slice(0, 15).arrayBuffer());
      if (String.fromCharCode(...head) === "BILDSCHEMA-ENC\u0001") {
        const pw = prompt(T("Säkerhetskopian är skyddad med lösenord. Ange lösenordet:"));
        if (!pw) { this._render(); return; }
        pwHeader = { "X-Bildschema-Password": btoa(String.fromCharCode(...new TextEncoder().encode(pw))) };
      }
    }
    this._bkBusy = T("Återställer … Bildschema startar om, det tar en stund."); this._render();
    try {
      if (undo) await this._ws("backup_undo");
      else {
        const res = await this._hass.fetchWithAuth("/api/bildschema/restore", { method: "POST", body: file, headers: { "Content-Type": "application/zip", ...pwHeader } });
        if (!res.ok) throw new Error((await res.json().catch(() => ({}))).message || res.statusText);
      }
      this._toast(T("Återställt. Sidan laddas om …"));
      setTimeout(() => location.reload(), 4000);
    } catch (err) {
      this._toast(T("Återställningen misslyckades: {0}", err.message || err), true);
      this._bkBusy = null; this._render();
    }
  }

  _tlsHtml() {
    if (this._standalone) return "";
    const st = this._tls, s = this._data.settings;
    const head = `<h2>${esc(T("HTTPS med DuckDNS (för https-sidor)"))}</h2>`;
    if (!st) return `<div class="card" id="tlscard">${head}<p class="muted">${esc(this._tlsErr || T("Läser in …"))}</p></div>`;
    const icon = { ok: "✓", err: "✗", run: "⏳", pending: "○" };
    const item = (state, title, sub = "") => `<li><span class="ic ${state}">${icon[state]}</span><div>${title}${sub ? `<div class="sub">${sub}</div>` : ""}</div></li>`;
    const ip = st.local_ip || "?", dom = st.domain;
    const job = st.job;
    const ready = dom && st.https?.running;
    let html = `<div class="card" id="tlscard">${head}
      <p class="muted">${esc(T("Vissa tjänster (t.ex. DAKboard) bäddar bara in sidor med https. Här ordnar Bildschema det åt dig med ett gratis namn från DuckDNS som pekar på Home Assistant i ditt hemnät. Inga portar öppnas och ingenting går att nå från internet. Tv:n, Raspberry Pi:n och allt annat fortsätter använda vanlig http som förut – bara https-sidorna berörs."))}</p>`;

    if (ready) html += `<p class="ok">${esc(T("Klart. Adresserna finns under Skärmar → din https-sida (lägg till en med \"+ Lägg till skärm\" om den saknas)."))}</p>`;

    // Checklist
    if (dom && !job?.running) {
      const a = st.addon || {};
      const res = st.resolves_to || [];
      const certOk = st.cert && !st.cert.missing && !st.cert.error && (st.cert.names || []).includes(dom);
      const until = certOk ? new Date(st.cert.not_after).toLocaleDateString(LANG === "sv" ? "sv-SE" : undefined) : "";
      const pr = this._probe?.state || "pending";
      html += `<div class="sublabel" style="margin-top:14px">${esc(T("Kontroll"))}</div><ul class="checklist">`
        + (st.supervisor ? item(a.state === "running" ? "ok" : "err", esc(T("DuckDNS-appen är igång")),
            a.state === "running" ? "" : `${esc(T("Status: {0}", a.state || "?"))} · <a href="/hassio/addon/${"core_duckdns"}/info" target="_top">${esc(T("Öppna appen"))}</a>`) : "")
        + (dom ? item(res.includes(ip) ? "ok" : "err", esc(T("{0} pekar på Home Assistant ({1})", dom, ip)),
            res.includes(ip) ? "" : esc(res.length ? T("Pekar just nu på {0}. Ändringar hos DuckDNS kan ta några minuter.", res.join(", ")) : T("Namnet går inte att slå upp just nu (DuckDNS nere, eller nyss skapat)."))) : "")
        + item(certOk ? "ok" : (job?.running ? "run" : "err"), esc(T("Certifikat från Let's Encrypt")),
            certOk ? esc(T("Gäller till {0}. Förnyas automatiskt av DuckDNS-appen, och Bildschema läser in det nya själv.", until)) : esc(st.cert?.error || T("Finns inte ännu.")))
        + item(st.https?.running ? "ok" : (job?.running ? "run" : "err"), esc(T("HTTPS är igång på port {0}", st.https_port)), st.https?.running ? "" : esc(st.https?.error || ""))
        + (dom ? item(pr, `${esc(T("Den här webbläsaren når https-adressen"))} <button class="btn small" data-act="tlsprobe">${esc(T("Testa igen"))}</button>`,
            pr === "err" ? esc(T("Fungerar bara när du är hemma. Är allt annat grönt spärrar routern troligen namn som pekar på lokala adresser (\"DNS rebind-skydd\"): lägg till {0} som undantag i routern, eller lägg in en lokal DNS-post {0} → {1}.", dom, ip)) : "") : "")
        + `</ul>`;
      if (ready) html += `<div class="hint"><b>${esc(T("Om DuckDNS ligger nere"))}</b><br>${esc(T("Då kan bara https-sidorna påverkas. Gardera dig genom att lägga in en lokal DNS-post i routern: {0} → {1}. Ge också Home Assistant en fast adress i routern (DHCP-reservation). Ändras adressen ändå uppdaterar Bildschema DuckDNS själv.", dom, ip))}</div>
        <p class="muted" style="margin-bottom:0">${esc(T("Vad syns utåt? Bara att namnet finns och att det pekar på en lokal adress ({0}) som ingen utanför ditt nät kan nå.", ip))}</p>`;
    }

    // Progress of a running/finished setup
    if (job) {
      const labels = { check: T("Kontrollerar namn och token hos DuckDNS"), point: T("Pekar namnet på Home Assistants lokala adress ({0})", ip), install: T("Installerar DuckDNS-appen"),
        configure: T("Ställer in DuckDNS-appen"), start: T("Startar DuckDNS-appen"), cert: T("Hämtar certifikat från Let's Encrypt (tar oftast 1–3 minuter)"), https: T("Startar HTTPS på port {0}", st.https_port) };
      if (job.running || (job.error && !ready)) {
        html += `<div class="sublabel" style="margin-top:14px">${esc(job.running ? T("Ställer in …") : T("Inställningen stoppade"))}</div><ul class="checklist">`
          + Object.keys(labels).map((k) => item(job.steps[k], esc(labels[k]), esc(job.detail?.[k] || ""))).join("") + `</ul>`;
        if (job.error && job.steps.cert === "err") html += `<p><a href="/hassio/addon/core_duckdns/logs" target="_top">${esc(T("Öppna DuckDNS-appens logg"))} ↗</a></p>`;
      }
    }

    // The setup form
    if (!st.supervisor) {
      html += `<div class="hint">${esc(T("Den automatiska inställningen kräver Home Assistant OS (eller Supervised), där appar finns. Har du en annan installation: skaffa ett certifikat för ett namn som pekar på HA:s lokala adress, lägg filerna där HA når dem och fyll i sökvägarna under Webbserver → HTTPS."))}</div>`;
    } else if (!job?.running && (!dom || this._tlsRedo || (job?.error && !ready))) {
      const f = (this._tlsForm ||= { name: dom ? dom.replace(/\.duckdns\.org$/, "") : "" });
      const a = st.addon || {};
      const other = (a.domains || []).filter((d) => d !== this._tlsName(f.name));
      html += `<div class="sublabel" style="margin-top:14px">${esc(dom ? T("Ställ in på nytt") : T("Så här gör du (tar ett par minuter)"))}</div>
        <ol class="guide">
          <li>${esc(T("Öppna DuckDNS och logga in, t.ex. med ditt Google- eller GitHub-konto."))} <a class="btn small" href="https://www.duckdns.org" target="_blank" rel="noreferrer">duckdns.org ↗</a></li>
          <li>${esc(T("Hitta på ett namn, skriv det i rutan under \"domains\" och tryck \"add domain\". Bry dig inte om adressen som står där – Bildschema ändrar den."))}
            <label class="field">${esc(T("Namnet"))}<span class="row" style="flex-wrap:nowrap;gap:6px"><input data-tls="name" value="${esc(f.name || "")}" placeholder="${esc(T("t.ex. familjen-andersson"))}" autocomplete="off" style="flex:1"><span class="muted">.duckdns.org</span></span></label></li>
          <li>${esc(T("Kopiera din token – den långa raden vid \"token\" överst på sidan – och klistra in här."))}
            <label class="field">Token<input data-tls="token" type="password" value="${esc(f.token || "")}" autocomplete="off" placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"></label></li>
          <li><label class="check"><input type="checkbox" data-tls="terms" ${f.terms ? "checked" : ""}>${T("Jag godkänner Let's Encrypts <a href=\"https://letsencrypt.org/repository/\" target=\"_blank\" rel=\"noreferrer\">villkor</a> (gratis certifikat).")}</label>
            ${other.length ? `<label class="check"><input type="checkbox" data-tls="replace" ${f.replace ? "checked" : ""}>${esc(T("Ersätt nuvarande inställningar i DuckDNS-appen ({0}). Det som använder dem i dag slutar fungera.", other.join(", ")))}</label>` : ""}</li>
          <li>${esc(T("Tryck på knappen. Bildschema installerar och ställer in DuckDNS-appen, hämtar certifikatet och startar HTTPS."))}</li>
        </ol>
        <div class="actions"><button class="btn primary" data-act="tlssetup" ${this._tlsReady() ? "" : "disabled"}>${esc(T("Ställ in allt automatiskt"))}</button></div>`;
    } else if (dom && !job?.running) {
      html += `<div class="actions"><button class="btn" data-act="tlsredo">${esc(T("Byt namn eller ställ in på nytt"))}</button></div>`;
    }
    return html + `</div>`;
  }

  /** Settings open "on top" of the page you were on; the cog or ✕ takes you back there. */
  // Calendars, TVs, speakers … that the settings and routines use but that aren't here (e.g. after a
  // backup from another computer, or from Home Assistant to the standalone version and back).
  _missingEntities() {
    if (!this._admin || !this._data || !this._hass?.states || (this._standalone && !this._hass.statesLoaded)) return [];
    const states = this._hass.states;
    const domains = this._standalone ? ["calendar", "media_player"] : ["calendar", "media_player", "light", "tts"];
    const re = new RegExp(`^(${domains.join("|")})\\.[a-z0-9_]+$`);
    const found = new Map();
    const walk = (v, where) => {
      if (typeof v === "string") {
        if (re.test(v) && !states[v]) { if (!found.has(v)) found.set(v, new Set()); found.get(v).add(where); }
      } else if (Array.isArray(v)) v.forEach((x) => walk(x, where));
      else if (v && typeof v === "object") Object.values(v).forEach((x) => walk(x, where));
    };
    const s = this._data.settings || {};
    walk(s.calendar, T("Kalendern"));
    if (!this._standalone) walk(s.tts_engine, T("Uppläsningstjänsten"));
    (s.screens || []).forEach((sc) => walk(sc.entity, T("Skärmen \"{0}\"", sc.name || "?")));
    (this._data.routines || []).forEach((r) => walk(r, T(r.agenda ? "Rutinen utan tid \"{0}\"" : "Rutinen \"{0}\"", r.name || "?")));
    return [...found].map(([id, where]) => ({ id, where: [...where] }));
  }

  /** What the display page shows of a routine: "both" (default), "list" (all steps) or "now" (the current step). */
  _routineDisplay(r) {
    return ["both", "list", "now"].includes(r.display) ? r.display : "both";
  }

  /** A routine's "Display": both parts, all steps or only the current step (+ for untimed: touch, remote accounts). */
  _routineViewHtml(r) {
    const v = this._routineDisplay(r);
    const names = { both: "Visa båda", list: "Visa alla moment (övre delen)", now: "Visa enbart pågående moment (nedre delen)" };
    const head = foldHead("view", T("Visning"), T(names[v]), this._isOpen("view"));
    if (!this._isOpen("view")) return head;
    const opt = (val, text) => `<option value="${val}" ${v === val ? "selected" : ""}>${esc(text)}</option>`;
    return `${head}<label class="field" style="max-width:420px;margin-top:6px">${esc(T("På skärmen"))}<select data-agview="1">
      ${opt("both", T("Visa båda (standard)"))}${opt("list", T(names.list))}${opt("now", T(names.now))}</select></label>
      ${r.agenda ? `<label class="check"><input type="checkbox" data-agtouch="1" ${r.touch ? "checked" : ""}>${esc(T("Bocka av genom att trycka på skärmen (pekskärm)"))} <span class="muted">${esc(T("– aldrig på tv-apparater"))}</span></label>
      ${this._remoteUsersHtml(r.remote_users, 'data-agru="1"')}` : ""}
      <div class="sublabel" style="margin-top:12px">${esc(T("Klocka och rubrik"))}</div>
      ${clockRows(r.clock_view, 'data-cko="r"', { title: true, dflt: this._clockDefault(r) })}`;
  }

  /** The default for the clock and the name (under Appearance), filled in. */
  _clockDefault(r = null) {
    // Only a part of a routine shown (Display): no clock or name unless chosen.
    if (r && this._routineDisplay(r) !== "both") return { clock: { ...CLOCK_BASE, on: false }, title: { ...CLOCK_BASE, on: false } };
    const d = this._settings?.clock_view || this._data.settings.clock_view || {};
    return { clock: { ...CLOCK_BASE, ...(d.clock || {}) }, title: { ...CLOCK_BASE, ...(d.title || {}) } };
  }

  /** A board's section "Display": where the clock is (boards filling the screen have their own default). */
  _boardViewHtml(b, i) {
    const full = ["photos", "aquarium", "web"].includes(b.type);
    const dflt = full ? { clock: { on: b.type !== "web" || !!b.clock, pos: "br", size: 100, mode: "overlay" } } : this._clockDefault();
    const head = foldHead("bview", T("Visning"), clockSummary(b.clock_view || dflt, false), this._isOpen("bview"));
    if (!this._isOpen("bview")) return head;
    return `${head}<div style="margin:6px 0 0 4px">${clockRows(b.clock_view, `data-cko="b" data-b="${i}"`, { title: false, dflt, full })}</div>`;
  }

  /** A change in clockRows: routine (r), board (b) or the default under Appearance (s). */
  _clockInput(t) {
    const [part, field] = t.dataset.ck.split(":"), scope = t.dataset.cko;
    let obj, dflt;
    if (scope === "s") { obj = this._settings; dflt = { clock: { ...CLOCK_BASE }, title: { ...CLOCK_BASE } }; }
    else if (scope === "b") {
      obj = this._bdData().boards[Number(t.dataset.b)];
      const full = ["photos", "aquarium", "web"].includes(obj.type);
      dflt = full ? { clock: { on: obj.type !== "web" || !!obj.clock, pos: "br", size: 100, mode: "overlay" }, title: { ...CLOCK_BASE, on: false } } : this._clockDefault();
    } else { obj = this._routine; dflt = this._clockDefault(obj); }
    if (part === "own") {
      obj.clock_view = t.value === "own" ? JSON.parse(JSON.stringify(dflt)) : null;
    } else {
      const cv = (obj.clock_view ||= JSON.parse(JSON.stringify(dflt)));
      const p = (cv[part] ||= { ...CLOCK_BASE });
      p[field] = t.type === "checkbox" ? t.checked : field === "size" ? Number(t.value) : t.value;
      const out = t.type === "range" && t.parentNode.querySelector(".sclval");
      if (out) out.textContent = `${t.value} %`;
    }
    if (scope === "s") { this._setStatusLater(); if (part === "own" || t.type !== "range") this._render(); return; }
    if (scope === "b") this._bdChanged(part === "own");
    else {
      this._dirty = true;
      for (const btn of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) btn.disabled = false;
      if (part === "own") this._render();
      this._pvSendSoon();
    }
  }

  /** Which accounts may tick off / fill in from the remote control. */
  _remoteUsersHtml(list, attr) {
    if (!this._remoteAccounts) {
      if (!this._raLoading) {
        this._raLoading = true;
        this._ws("remote_accounts", {}).then((res) => { this._remoteAccounts = res.accounts || []; this._render(); },
          () => { this._remoteAccounts = []; this._render(); });
      }
      return "";
    }
    const acc = this._remoteAccounts;
    const boxes = acc.map((a) => `<label class="check inl2"><input type="checkbox" ${attr} value="${esc(a.id)}" ${(list || []).includes(a.id) ? "checked" : ""}>${esc(a.name || a.id)}${
      this._hass?.standalone || !acc.some((x) => x.kind === "ha") ? "" : ` <span class="muted">(${esc(a.kind === "ha" ? "Home Assistant" : T("Fjärrkontrollens webbsida"))})</span>`}</label>`).join("");
    return `<div class="sublabel" style="margin-top:10px">${esc(T("Får styras från Fjärrkontrollen av"))}</div>
      ${acc.length ? `<div class="row" style="flex-wrap:wrap">${boxes}</div>` : `<p class="muted" style="margin:4px 0">${esc(T("Det finns inga konton som inte är administratörer."))}</p>`}
      <p class="muted" style="margin:4px 0">${esc(T("Administratörer får alltid styra."))}</p>`;
  }

  /** A checkbox in _remoteUsersHtml changed: the new list. */
  _remoteUsersFrom(list, input) {
    const set = new Set(list || []);
    input.checked ? set.add(input.value) : set.delete(input.value);
    return [...set];
  }

  _missingNote() {
    const n = this._missingEntities().length;
    if (!n) return "";
    return `<div class="card"><div class="row"><span style="flex:1">⚠ ${esc(T("Rutinerna eller inställningarna använder {0} som inte finns här (kalendrar, tv-apparater, högtalare …).", n === 1 ? T("en sak") : T("{0} saker", n)))}</span>
      <button class="btn" data-act="settings" data-scroll="missing">${esc(T("Välj ersättare"))}</button></div></div>`;
  }

  _missingHtml() {
    const list = this._missingEntities();
    if (!list.length) return "";
    const kinds = { calendar: T("Kalender"), media_player: T("Tv eller högtalare"), light: T("Lampa"), tts: T("Uppläsningstjänst") };
    const states = Object.values(this._hass.states);
    const name = (x) => x.attributes.friendly_name || x.entity_id;
    const rows = list.map(({ id, where }) => {
      const domain = id.split(".")[0];
      const choices = states.filter((x) => x.entity_id.startsWith(domain + ".")).sort((a, b) => name(a).localeCompare(name(b)));
      return `<div class="row" style="flex-wrap:wrap;align-items:flex-start;margin:8px 0">
        <div style="flex:1;min-width:200px"><b>${esc(kinds[domain])}</b> <code>${esc(id)}</code><div class="muted">${esc(where.join(", "))}</div></div>
        <select data-remap="${esc(id)}" style="min-width:200px"><option value="-">${esc(T("– låt stå kvar –"))}</option>
          ${choices.map((x) => `<option value="${esc(x.entity_id)}">${esc(name(x))}</option>`).join("")}
          <option value="">${esc(T("Ta bort"))}</option></select></div>`;
    }).join("");
    return `<div class="card" id="missing"><h2>⚠ ${esc(T("Saknas här"))}</h2>
      <p class="muted">${esc(T("Rutinerna eller inställningarna använder kalendrar, tv-apparater eller högtalare som inte finns här – t.ex. efter en säkerhetskopia från en annan dator. Välj vad som ska användas i stället."))}</p>
      ${rows}
      <div class="actions"><button class="btn primary" data-act="remap">${esc(T("Byt"))}</button></div></div>`;
  }

  async _remap() {
    const map = {};
    this.shadowRoot.querySelectorAll("select[data-remap]").forEach((el) => { if (el.value !== "-") map[el.dataset.remap] = el.value; });
    if (!Object.keys(map).length) return;
    if (Object.values(map).includes("") && !await this._ask(T("Ta bort dem som är valda för \"Ta bort\" ur rutinerna och inställningarna?"), T("Ta bort"))) return;
    this._do(async () => {
      this._apply(await this._ws("replace_entities", { map }), false);
      this._cal = null; this._render();
      this._toast(T("Bytt."));
    });
  }

  _renderSettings() {
    return `<div class="sethead"><h2>⚙ ${esc(T("Inställningar"))}</h2><button class="btn" data-act="settings">✕ ${esc(T("Stäng"))}</button></div>` + this._renderSettingsBody();
  }

  /** Runs going on now (from the routines' calendar events, or started by hand). */
  _runsNow() {
    const now = Date.now();
    return (this._data?.runs || []).filter((x) => x.start <= now && now < x.end);
  }

  _renderSettingsBody() {
    const s = this._settings, srv = this._data.server || {};
    const manual = this._data.manual || [];
    const rname = (id) => this._data.routines.find((r) => r.id === id)?.name || "?";
    const chk = (f, label) => `<label class="check"><input type="checkbox" data-s="${f}" ${s[f] ? "checked" : ""}>${esc(T(label))}</label>`;
    return `${this._missingHtml()}
      <div class="card"><h2>${esc(T("Just nu"))}</h2>
        ${manual.map((x) => `<div class="row" style="margin-top:8px"><span>${T("Startad för hand: <b>{0}</b>", esc(rname(x.routine)))}</span><button class="btn" data-act="stopnow" data-rid="${esc(x.routine)}">${esc(T("Stoppa"))}</button></div>`).join("")
          || `<p class="muted" style="margin:0">${esc(T("Ingen rutin är startad för hand. Kalendern styr."))}</p>`}
        ${this._runsNow().filter((x) => !x.manual).map((x) => `<div class="row" style="margin-top:8px"><span>${T("Pågår enligt kalendern: <b>{0}</b>", esc(rname(x.routine)))}</span>
          <button class="btn" data-act="stopnow" data-rid="${esc(x.routine)}">${esc(T("Stoppa den här gången"))}</button></div>`).join("")}
      </div>
      <div class="card"><h2>${esc(T("Ljud"))}</h2>
        ${this._standalone ? "" : `<label class="field">${esc(T("Uppläsningstjänst (TTS) för högtalare"))}<select data-s="tts_engine">
          <option value="">${esc(T("– ingen –"))}</option>
          ${Object.values(this._hass.states).filter((x) => x.entity_id.startsWith("tts.")).map((x) => `<option value="${esc(x.entity_id)}" ${x.entity_id === s.tts_engine ? "selected" : ""}>${esc(x.attributes.friendly_name || x.entity_id)}</option>`).join("")}
        </select></label>`}
        <p class="muted">${esc(T("På skärmarnas sidor läser webbläsaren själv upp texten. Webbläsare spelar bara ljud efter att någon tryckt på skärmen en gång. I kioskläge (t.ex. Chromium på Raspberry Pi) kan du starta med --autoplay-policy=no-user-gesture-required."))}</p>
        <div class="sublabel">${esc(T("Ljudfiler"))}</div>
        <div class="soundlist">${this._data.sounds.map((x) => `<div class="row snd"><button class="icon" data-act="playsound" data-id="${esc(x.id)}">▶</button><span style="flex:1">${esc(x.name)}</span>
          ${x.builtin ? `<span class="muted">${esc(T("inbyggt"))}</span>` : `<button class="icon" data-act="delsound" data-id="${esc(x.id)}" title="${esc(T("Ta bort"))}">✕</button>`}</div>`).join("")}</div>
        <div class="actions"><label class="btn">⤒ ${esc(this._uploading === "lib" ? T("Laddar upp …") : T("Ladda upp ljudklipp"))}<input type="file" accept="audio/*,video/*" multiple data-f="uploadsound" style="display:none"></label></div>
        ${this._soundSyncHtml()}
        <p class="muted">${esc(T("AirPlay 2: använd Music Assistant (öppen källkod) eller Apple TV-integrationen för HomePod. Sonos fungerar direkt. Music Assistant hanterar även Chromecast, Snapcast och Squeezebox."))}</p>
      </div>
      <div class="card"><h2>${esc(T("Utseende"))}</h2>
        <label class="field">${esc(T("Tema"))}<select data-s="theme">${this._themes().map(([v, name]) => `<option value="${v}" ${(s.theme || "dark") === v ? "selected" : ""}>${esc(T(name))}</option>`).join("")}</select></label>
        ${chk("idle_black", "Svart skärm när ingen rutin visas")}
        ${chk("show_seconds", "Visa sekunder på klockan")}
        <div class="sublabel" style="margin-top:8px">${esc(T("Klocka och rubrik med rutiner och tavlor (förval – kan ändras per rutin och tavla)"))}</div>
        ${clockRows(this._clockDefault(), 'data-cko="s"', { title: true, base: true })}
        <div class="sublabel" style="margin-top:8px">${esc(T("Textstorlek"))}</div>
        <table class="tstab"><tr><th></th><th>${esc(T("På skärmarna"))}</th><th>${esc(T("Inbäddade sidor"))}</th></tr>
          ${[["routine", "Rutiner"], ["agenda", "Rutiner utan tid"], ["highscore", "Highscore"], ["checklist", "Checklista"], ["progress", "Läxor"]].map(([kind, label]) => `<tr><td>${esc(T(label))}</td>${[0, 1].map((e) => {
            const v = textSizeOf(s, kind, e);
            return `<td><select data-ts="${kind}:${e}">${TEXT_SIZES.map((name, i) => `<option value="${i + 1}" ${v === i + 1 ? "selected" : ""}>${esc(T(name))}</option>`).join("")}</select></td>`;
          }).join("")}</tr>`).join("")}</table>
        <p class="muted" style="margin:4px 0 10px">${esc(T("Tavlor fyller redan skärmen: större text där gör att listan rullar sakta om den inte får plats. Fotovisare och webbsidor har egna inställningar."))}</p>
        ${chk("dim_done", "Tona ner avklarade moment")}
        ${chk("blur_bg", "Suddig bakgrund av bilden runt bilderna (\"glas\")")}
        ${chk("animate_row", "Rörliga bilder rör sig även i raden (annars bara i den stora rutan)")}
        ${chk("show_total", "Visa momentets totala tid längst ner (t.ex. \"/ 20:00\")")}
        <label class="field">${esc(T("Visa rutinen så här många minuter efter att den är klar"))}<input type="number" min="0" data-s="linger_minutes" value="${esc(s.linger_minutes)}"></label>
        ${this._nightHtml()}
      </div>
      ${this._devicesHtml()}
      ${this._screensHtml()}
      <div class="card"><h2>${esc(T("Webbserver"))}</h2>
        <p class="${srv.running ? "ok" : "err"}">${esc(srv.running ? T("Webbservern är igång.") : T("Webbservern är inte igång."))} ${srv.error ? esc(srv.error) : ""}</p>
        <p class="muted">${esc(T("Skärmarnas sidor har en egen webbserver och kräver ingen inloggning i Home Assistant. Använd Home Assistant-datorns adress i ditt lokala nätverk (inte Nabu Casa-adressen). Adresserna finns under Skärmar."))}</p>
        ${chk("http", "HTTP (för tv, Raspberry Pi, surfplattor m.m.)")}
        ${s.http !== false ? `<label class="field">${esc(T("Port"))}<input type="number" min="1024" max="65535" data-s="port" value="${esc(s.port)}"></label>` : ""}
        ${chk("https", "HTTPS (på en egen port, för https-sidor)")}
        ${s.https ? `<label class="field">${esc(T("HTTPS-port"))}<input type="number" min="1024" max="65535" data-s="https_port" value="${esc(s.https_port || 8125)}"></label>
          <label class="field">${esc(T("Certifikatfil"))}<input data-s="cert_file" value="${esc(s.cert_file)}"></label>
          <label class="field">${esc(T("Nyckelfil"))}<input data-s="key_file" value="${esc(s.key_file)}"></label>` : ""}
        ${chk("require_key", "Kräv åtkomstnyckel i adressen")}
        ${s.require_key ? `<div class="row"><button class="btn" data-act="newkey">${esc(T("Ny nyckel"))}</button></div>` : `<p class="muted">${esc(T("Utan nyckel kan alla i nätverket som når porten se sidan."))}</p>`}
      </div>
      ${this._calendarsHtml()}
      ${this._systemHtml()}
      ${this._tailscaleHtml()}
      ${this._usersHtml()}
      ${this._remoteSettingsHtml()}
      ${this._tlsHtml()}
      ${this._backupHtml()}
      <div class="savebar"><button class="btn primary" data-act="savesettings" ${this._savingSettings ? "disabled" : ""}>${esc(this._savingSettings ? T("Sparar …") : T("Spara inställningar"))}</button>
        <span id="setstatus">${this._setStatusHtml()}</span></div>`;
  }

  // ------------------------------------------------------------ events
  /** A question with two buttons (the browser's own confirm() shows only OK in the phone app): true = the first. */
  /** A box with one button per choice ([value, label]) and Cancel: the value chosen, or null. */
  _choose(text, choices) {
    return new Promise((done) => {
      const box = document.createElement("div");
      box.style.cssText = "position:fixed;inset:0;z-index:100000;background:rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center;padding:16px;font-family:var(--paper-font-body1_-_font-family,Roboto,system-ui,sans-serif)";
      const btn = "display:block;width:100%;text-align:left;padding:12px 14px;margin:0 0 8px;border-radius:10px;border:2px solid var(--divider-color,#ddd);background:transparent;color:inherit;font-size:16px;cursor:pointer";
      box.innerHTML = `<div style="background:var(--card-background-color,#fff);color:var(--primary-text-color,#222);border-radius:14px;padding:20px;max-width:380px;width:100%;max-height:90vh;overflow:auto;box-shadow:0 8px 32px rgba(0,0,0,.35)">
        <p style="margin:0 0 14px;font-size:16px;font-weight:600"></p><div data-list></div>
        <div style="display:flex;justify-content:flex-end;margin-top:6px"><button data-no style="padding:10px 16px;border-radius:10px;border:2px solid var(--divider-color,#ddd);background:transparent;color:inherit;font-size:15px"></button></div></div>`;
      box.querySelector("p").textContent = text;
      box.querySelector("[data-no]").textContent = T("Avbryt");
      for (const [value, label] of choices) {
        const b = document.createElement("button");
        b.style.cssText = btn; b.textContent = label; b.dataset.v = value;
        box.querySelector("[data-list]").appendChild(b);
      }
      const end = (v) => { box.remove(); window.removeEventListener("keydown", key, true); done(v); };
      const key = (ev) => { if (ev.key === "Escape") end(null); };
      box.addEventListener("click", (ev) => { const t = ev.target.closest("button"); if (ev.target === box || t?.hasAttribute("data-no")) end(null); else if (t?.dataset.v) end(t.dataset.v); });
      window.addEventListener("keydown", key, true);
      document.body.appendChild(box);
    });
  }

  _ask(text, ok = T("OK"), cancel = T("Avbryt")) {
    return new Promise((done) => {
      const box = document.createElement("div");
      box.style.cssText = "position:fixed;inset:0;z-index:100000;background:rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center;padding:16px;font-family:var(--paper-font-body1_-_font-family,Roboto,system-ui,sans-serif)";
      box.innerHTML = `<div style="background:var(--card-background-color,#fff);color:var(--primary-text-color,#222);border-radius:14px;padding:20px;max-width:440px;width:100%;box-shadow:0 8px 32px rgba(0,0,0,.35)">
        <p style="margin:0 0 18px;font-size:16px;line-height:1.45;white-space:pre-line"></p>
        <div style="display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap">
          <button data-no style="padding:10px 16px;border-radius:10px;border:2px solid var(--divider-color,#ddd);background:transparent;color:inherit;font-size:15px"></button>
          <button data-yes style="padding:10px 16px;border-radius:10px;border:0;background:var(--primary-color,#03a9f4);color:var(--text-primary-color,#fff);font-size:15px;font-weight:600"></button></div></div>`;
      box.querySelector("p").textContent = text;
      box.querySelector("[data-yes]").textContent = ok;
      box.querySelector("[data-no]").textContent = cancel;
      const end = (v) => { box.remove(); window.removeEventListener("keydown", key, true); done(v); };
      const key = (ev) => { if (ev.key === "Escape") end(false); else if (ev.key === "Enter") end(true); };
      box.addEventListener("click", (ev) => { if (ev.target === box || ev.target.hasAttribute("data-no")) end(false); else if (ev.target.hasAttribute("data-yes")) end(true); });
      window.addEventListener("keydown", key, true);
      document.body.appendChild(box);
      box.querySelector("[data-yes]").focus();
    });
  }

  async _click(e) {
    if (e.target.closest?.("[data-vcenter]")) { this._vCenter(this._vMod); return; }  // (the framing: centre)
    if (e.target.closest?.("[data-vmod]")) return;  // (held: see _viewPointer)
    const el = e.target.closest("[data-act]");
    if (!el) {
      // A click on an empty spot in the week view places the chosen routine there.
      const mday = e.target.closest(".mday");
      if (mday && this._canWrite() && this._calRoutineObj()) {
        const d = new Date(this._monthDays()[Number(mday.dataset.i)]);
        const [h, m] = (this._lastTime || "07:00").split(":").map(Number); d.setHours(h, m, 0, 0);
        this._draft = { start: d }; this._rep.days = [DAYS[(d.getDay() + 6) % 7]]; this._render(); return;
      }
      const day = e.target.closest(".day");
      if (day && this._canWrite() && this._calRoutineObj()) { this._draft = { start: this._slot(day, e.clientY).start }; this._rep.days = [DAYS[(this._draft.start.getDay() + 6) % 7]]; this._render(); }
      return;
    }
    if (["closepicker", "closecal", "closestep", "closeview", "closelight"].includes(el.dataset.act) && e.target.closest("[data-stop]") && !el.matches("button")) return;
    const act = el.dataset.act, i = Number(el.dataset.i);
    const r = this._routine;
    const changed = () => { this._dirty = true; this._render(); };
    if (/^(bd|pl)/.test(act)) { this._bdAction(act, el); return; }
    switch (act) {
      case "retryload": this._retries = 0; this._load(); break;
      case "pvplay": { const { st } = this._pvCtx(); this._pvSetPos(st.position || 0, !st.playing); if (!this._pvTimer) this._startPreview(); break; }
      case "allplayers": this._allPlayers = !this._allPlayers; this._render(); break;
      case "backupdl": this._backupDownload(); break;
      case "logout": this._hass.logout(); break;
      case "usernew": this._userEdit = { role: "user" }; this._render(); break;
      case "devscan": this._devScan(); break;
      case "tsinstall": this._tsDo("ts_install"); break;
      case "tsup": this._tsDo("ts_up"); break;
      case "tsdown": this._tsDo("ts_down"); break;
      case "devadd": this._devStartFlow(this._ws("dev_add", { key: el.dataset.key })); break;
      case "devpair": this._devStartFlow(this._ws("dev_pair", { entity_id: el.dataset.ent })); break;
      case "devmanual": this._devManual = { platform: "webos" }; this._render(); break;
      case "devmcancel": this._devManual = null; this._render(); break;
      case "devmadd": {
        const m = this._devManual || {};
        this._devStartFlow(this._ws("dev_add", { platform: m.platform || "webos", host: m.host || "", name: m.name || "", mac: m.mac || "" }).then((r) => { this._devManual = null; return r; }));
        break;
      }
      case "devflowclose": this._devFlow = null; this._render(); break;
      case "devcode": {
        const f = this._devFlow;
        if (!f) break;
        this._ws("dev_code", { flow: f.flow, code: this._devCode || "" }).then(async (res) => { this._devFlow = null; await this._devChanged(res); this._toast(T("Enheten är parkopplad.")); },
          (err) => this._toast(errText(err), true));
        break;
      }
      case "devtest":
        this._ws("dev_test", { entity_id: el.dataset.ent }).then(async (res) => {
          await this._devChanged(res);
          const st = res.state || {};
          this._toast(st.on ? T("Påslagen") + (st.source ? ` (${st.source})` : "") : T("Avstängd eller utom räckhåll"));
        }, (err) => this._toast(errText(err), true));
        break;
      case "devremove": {
        const x = (this._devs?.devices || []).find((v) => v.entity === el.dataset.ent);
        if (x && await this._ask(T("Ta bort \"{0}\" från Bildschema?", x.name), T("Ta bort"))) this._ws("dev_remove", { entity_id: x.entity }).then((res) => this._devChanged(res), (err) => this._toast(errText(err), true));
        break;
      }
      case "calgoogle": this._gForm = {}; this._dForm = null; this._render(); break;
      case "calcaldav": this._dForm = { preset: "icloud" }; this._gForm = null; this._render(); break;
      case "calcancel": this._gForm = null; this._dForm = null; this._gFlow = null; this._render(); break;
      case "calgstart": this._calGoogleStart(); break;
      case "caldadd": this._calDavAdd(); break;
      case "calremove": {
        const a = (this._cals?.accounts || []).find((x) => x.account === el.dataset.acc);
        if (a && await this._ask(T("Ta bort kontot \"{0}\" och dess kalendrar från Bildschema? Själva kalendrarna påverkas inte.", a.name), T("Ta bort"))) {
          this._ws("cal_account_remove", { account: a.account }).then((res) => this._calsChanged(res), (err) => this._toast(errText(err), true));
        }
        break;
      }
      case "useredit": this._userEdit = { ...(this._users || []).find((u) => u.id === el.dataset.id) }; this._render(); break;
      case "usercancel": this._userEdit = null; this._render(); break;
      case "usersave": this._userSave(); break;
      case "userdel": {
        const u = (this._users || []).find((x) => x.id === el.dataset.id);
        if (u && await this._ask(T("Ta bort användaren \"{0}\"?", u.name), T("Ta bort"))) {
          this._ws("user_delete", { user: u.id }).then((res) => { this._users = res.users; this._render(); }, (err) => this._toast(errText(err), true));
        }
        break;
      }
      case "backupundo": this._backupRestore(null, true); break;
      case "fold": {
        // One way to open and close every folded section (sound, screens, light, display, size).
        const k = el.dataset.key, set = (this._opened ||= new Set());
        set.has(k) ? set.delete(k) : set.add(k);
        if (k === "light" && set.has(k)) this._loadPicker();
        this._render(); break;
      }
      case "reloadpage": location.reload(); break;
      case "settings":
        this._settingsOpen = !this._settingsOpen;
        if (!this._settingsOpen) this._stopPreview?.();
        if (this._settingsOpen) this._tlsPoll(); else clearTimeout(this._tlsTimer);
        if (this._settingsOpen) this._backupInfo();
        if (this._settingsOpen) this._usersLoad();
        if (this._settingsOpen && this._standalone) { this._systemLoad(); this._calsLoad(); this._devLoad(); this._tsLoad(); }
        if (this._settingsOpen) clearInterval(this._bdPoll); else if (this._boardOpen()) this._bdStart();
        this._render(); if (!this._settingsOpen && this._tab === "preview") this._startPreview();
        if (this._settingsOpen && el.dataset.scroll) requestAnimationFrame(() => this.shadowRoot.getElementById(el.dataset.scroll)?.scrollIntoView({ block: "start", behavior: "smooth" }));
        break;
      case "tab":
        this._settingsOpen = false;
        this._stopPreview();
        this._tab = el.dataset.tab;
        if (this._tab === "calendar") this._scrollToday = true;
        if (this._boardOpen()) this._bdStart(); else clearInterval(this._bdPoll);
        this._render();
        if (this._tab === "preview") this._startPreview();
        break;
      case "select": this._sel = el.dataset.id; this._kind = this._routine?.agenda ? "agenda" : "routine"; clearInterval(this._bdPoll); this._render(); this._refreshCal(); break;
      case "newagenda": {
        this._kind = "agenda";
        const na = { id: uid(), name: T("Ny rutin utan tid"), agenda: true, touch: false, remote_users: [], steps: [{ id: uid(), title: "", minutes: 0, image: null }] };
        this._routines.push(na); this._sel = na.id; changed(); break;
      }
      case "newroutine": {
        this._kind = "routine";
        const nr = { id: uid(), name: T("Ny rutin"), steps: [{ id: uid(), title: "", minutes: 5, image: null }] };
        this._routines.push(nr); this._sel = nr.id; changed(); break;
      }
      case "addstep": r.steps.push({ id: uid(), title: "", minutes: r.agenda ? 0 : 5, image: null }); changed(); break;
      case "remove": r.steps.splice(i, 1); changed(); break;
      case "up": [r.steps[i - 1], r.steps[i]] = [r.steps[i], r.steps[i - 1]]; changed(); break;
      case "down": [r.steps[i + 1], r.steps[i]] = [r.steps[i], r.steps[i + 1]]; changed(); break;
      case "delroutine":
        if (!await this._ask(T(r.agenda ? "Ta bort rutinen utan tid \"{0}\"?" : "Ta bort rutinen \"{0}\"?", r.name), T("Ta bort"))) return;
        this._routines = this._routines.filter((x) => x !== r); this._sel = this._routines[0]?.id ?? null; changed(); break;
      case "revert": this._routines = clone(this._data.routines); this._dirty = false;
        if (!this._routine) this._sel = this._routines[0]?.id ?? null; this._render(); break;
      case "save": this._saveRoutines(); break;
      case "shownow": case "showstop": this._showNow(el.dataset.kind, el.dataset.id, act === "showstop"); break;
      case "stopnow": this._do(async () => {
        this._apply(await this._ws("stop", { ref: `r:${el.dataset.rid || ""}` }), false); this._render();
      }); break;
      case "pick": this._picker = { step: i }; this._render(); break;
      case "mediabrowse":
        if (this._picker.media) { this._picker.media = null; this._render(); break; }
        this._picker.media = { stack: [], node: null };
        this._render(); this._mediaOpen(null); break;
      case "mediaopen": {
        const m = this._picker.media, c = m.node.children.filter((x) => x.can_expand || isImage(x))[Number(el.dataset.n)];
        m.stack.push(m.node.media_content_id); m.node = null; this._render(); this._mediaOpen(c.media_content_id); break;
      }
      case "mediaback": { const m = this._picker.media; const prev = m.stack.pop(); m.node = null; this._render(); this._mediaOpen(prev || null); break; }
      case "mediapick": {
        const m = this._picker.media; if (m.importing) break;
        this._mediaPick(m.node.children.filter((x) => x.can_expand || isImage(x))[Number(el.dataset.n)]); break;
      }
      case "closepicker": this._picker = null; this._render(); break;
      case "choose": {
        e.stopPropagation();
        if (e.target.closest(".del")) return;
        setStepImage(r.steps[this._picker.step], el.dataset.id || null); this._newImageView(r.steps[this._picker.step]);
        this._picker = null; changed(); break;
      }
      case "delimg":
        e.stopPropagation();
        if (!await this._ask(T("Ta bort bilden från biblioteket? Den tas också bort från alla moment."), T("Ta bort"))) return;
        this._do(async () => {
          const id = el.dataset.id;
          this._apply(await this._ws("delete_image", { image_id: id }), false);
          for (const rt of this._routines) for (const s of rt.steps) if (s.image === id) s.image = null;
          this._render();
        });
        break;
      case "wkprev": case "wknext": case "wktoday": {
        const month = this._prefs.calView === "month";
        if (act === "wktoday") { this._week = mondayOf(new Date()); this._month = monthOf(new Date()); this._scrollToday = true; }
        else if (month) this._month = new Date(this._month.getFullYear(), this._month.getMonth() + (act === "wkprev" ? -1 : 1), 1);
        else this._week = addDays(this._week, act === "wkprev" ? -7 : 7);
        this._cal = null; this._refreshCal(); break;
      }
      case "calview": {
        const v = el.dataset.v;
        if (v === this._prefs.calView) break;
        // Keep looking at the same period: today if it is in view, else the start of what was shown.
        const now = new Date();
        if (v === "month") this._month = monthOf(this._week <= now && now < addDays(this._week, 7) ? now : addDays(this._week, 3));
        else this._week = mondayOf(sameMonth(this._month, now) ? now : this._month);
        this._prefs.calView = v; savePrefs(this._prefs);
        this._scrollToday = true; this._cal = null; this._refreshCal(); break;
      }
      case "mweek": this._week = mondayOf(this._monthDays()[Number(el.dataset.i)]); this._prefs.calView = "week"; savePrefs(this._prefs); this._cal = null; this._scrollToday = true; this._refreshCal(); break;
      case "openev": this._openEv = this._events()[Number(el.dataset.ev)]; this._render(); break;
      case "closecal": this._draft = null; this._openEv = null; this._render(); break;
      case "createev": this._createEvent(); break;
      case "delev": this._deleteEvent(el.dataset.range); break;
      case "moveev": this._moveEvent(el.dataset.range); break;
      case "copy": this._copy(el.dataset.url); break;
      case "scrdelview": { const sc = this._settings.screens[i]; if (sc) { sc.views = (sc.views || []).filter((v) => v !== el.dataset.addr); sc.no_clock = (sc.no_clock || []).filter((v) => v !== el.dataset.addr); this._render(); } break; }
      case "tlssetup": this._tlsSetup(); break;
      case "tlsprobe": this._tlsProbe(true); break;
      case "tlsredo": this._tlsRedo = !this._tlsRedo; this._render(); break;
      case "newkey":
        if (!await this._ask(T("Skapa en ny nyckel? Skärmar med den gamla adressen slutar fungera."))) return;
        this._do(async () => { this._apply(await this._ws("new_key"), false); this._render(); });
        break;
      case "savesettings": this._saveSettings(); break;
      case "remap": this._remap(); break;
      case "preview": this._previewSound(el.dataset.scope, el.dataset.cue); break;
      case "stepsound": this._stepModal = i; this._render(); break;
      case "viewundo": this._vUndo(); break;
      case "stepview": this._viewModal = i; this._vHist = []; this._vHist.push(this._vSnap()); this._render(); this._stillPreview(); this._paintGlass(); break;
      case "closeview": this._vCommit(); this._viewModal = null; this._vHist = null; this._render(); break;
      case "viewreset": {
        const st = r.steps[this._viewModal], img = this._img(st.image), ir = img && this._imgRatio(img);
        const nv = ir ? defaultView(this._ratios(r, this._viewModal)[el.dataset.vt], ir) : { ...DEFAULT_VIEW };
        st.view = { ...(st.view || {}), [el.dataset.vt]: nv }; this._dirty = true; this._render(); this._stillPreview(); this._paintGlass(); this._vCommit(); break; }
      case "closestep": this._stepModal = null; this._render(); break;
      case "lighttest": {
        const l = r.light;
        if (!l?.lights?.length) { this._toast(T("Välj minst en lampa."), true); break; }
        this._ws("light_test", { light: cleanLight(l) }).then(() => this._toast(T("Soluppgång på 30 sekunder, sedan återställs lamporna.")), (err) => this._toast(errText(err), true));
        break;
      }
      case "resetstep": { const st = r.steps[this._stepModal]; if (st) { st.sound = null; this._dirty = true; } this._render(); break; }
      case "synctest": {
        const s = this._settings, players = [...(this._syncTest || [])];
        const screens = Object.fromEntries((s.screens || []).filter((x) => x.enabled !== false).map((x) => [x.id, Number(x.sound_delay) || 0]));
        const delays = Object.fromEntries(players.map((id) => [id, Number((s.sound_delays || {})[id]) || 0]));
        try { await this._ws("sound_sync_test", { players, delays, screens }); } catch (err) { this._toast(errText(err), true); }
        break;
      }
      case "playsound": { const x = this._data.sounds.find((y) => y.id === el.dataset.id); if (x) try { new Audio(x.url).play(); } catch (_e) {} break; }
      case "testcue": this._testCue(el.dataset.scope, el.dataset.cue); break;
      case "scrtoggle": { const set = (this._scrOpen ||= new Set()); set.has(el.dataset.id) ? set.delete(el.dataset.id) : set.add(el.dataset.id); this._render(); break; }
      case "delscreen": if (await this._ask(T("Ta bort skärmen?"), T("Ta bort"))) { this._settings.screens.splice(i, 1); this._render(); } break;
      case "scr": this._screenAction(i, el.dataset.a); break;
      case "updcheck": this._updCheck(); break;
      case "power": this._power(el.dataset.power); break;
      case "updrun": this._updRun(); break;
      case "copykey": this._copy(`mkdir -p ~/.ssh && echo '${this._data.ssh_public_key}' >> ~/.ssh/authorized_keys`); break;
      case "delsound":
        if (!await this._ask(T("Ta bort ljudet? Rutiner som använder det får \"Pling\" i stället."), T("Ta bort"))) return;
        this._do(async () => {
          const id = el.dataset.id;
          this._apply(await this._ws("delete_sound", { sound_id: id }), false);
          for (const rt of this._routines) for (const c of Object.values(rt.sound?.cues || {})) if (c.sound === id) c.sound = "builtin:pling";
          this._render();
        });
        break;
    }
  }

  _input(e) {
    const t = e.target, f = t.dataset.f;
    if (t.dataset.f === "bkpass" || t.dataset.f === "bkpass2") {
      this[t.dataset.f === "bkpass" ? "_bkPass" : "_bkPass2"] = t.value;
      const n = this.shadowRoot.getElementById("bkpwnote"), btn = this.shadowRoot.querySelector('[data-act="backupdl"]');
      if (n) n.textContent = this._bkPwNote();
      if (btn) btn.disabled = !!this._bkBusy || !this._bkPwOk();
      return;
    }
    if (t.dataset.s && t.type !== "checkbox" && t.tagName !== "SELECT") { this._settings[t.dataset.s] = t.type === "number" ? Number(t.value) : t.value; return; }
    if (t.dataset.scale) { this._scaleInput(t); return; }
    if (t.dataset.ck && t.type === "range") { this._clockInput(t); return; }
    if (t.dataset.fishK && t.tagName !== "SELECT") { this._fishInput(t); return; }
    if ((t.dataset.bd || t.dataset.nt) && t.type !== "checkbox" && t.tagName !== "SELECT") { this._bdInput(t, false); return; }
    if (t.dataset.pv === "position") { this._pvSetPos(Number(t.value)); this._pvSend(); return; }
    if (t.dataset.vsize) {
      const fill = Number(t.dataset.fill), kmax = Number(t.dataset.kmax);
      let k = SIZE_MIN * Math.pow(kmax / SIZE_MIN, Number(t.value) / 1000);
      // Snap to "whole picture" and "fills the box" near them.
      for (const m of [1, fill]) if (Math.abs(Math.log(k / m)) < 0.04) k = m;
      this._vLast = t.dataset.vsize;
      this._vSetSize(t.dataset.vsize, k);
      return;
    }
    if (t.dataset.still) {
      const step = this._routine.steps[this._viewModal], img = this._img(step.image);
      step.still = Number(t.value);
      const lbl = this.shadowRoot.getElementById("stilllabel");
      if (lbl) lbl.textContent = T("Bildruta {0} av {1}", step.still + 1, img.frames);
      this._vCommitSoon();
      this._dirty = true;
      for (const b of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) b.disabled = false;
      this._stillPreview();
      return;
    }
    if (t.dataset.scr !== undefined && t.type !== "checkbox" && t.tagName !== "SELECT") { this._screenChange(t, false); return; }
    if (t.dataset.lt && t.type !== "checkbox" && t.tagName !== "SELECT") { this._lightChange(t, false); return; }
    if (t.dataset.us && this._userEdit) { this._userEdit[t.dataset.us] = t.value; return; }
    if (t.dataset.cg && this._gForm) { this._gForm[t.dataset.cg] = t.value; return; }
    if (t.dataset.devm && this._devManual) { this._devManual[t.dataset.devm] = t.value; return; }
    if (t.hasAttribute?.("data-devcode")) { this._devCode = t.value; return; }
    if (t.dataset.cd && this._dForm) { this._dForm[t.dataset.cd] = t.value; if (t.dataset.cd === "preset") this._render(); return; }
    if (t.dataset.sys) { this._systemSet(t.dataset.sys, t.type === "checkbox" ? (t.checked ? "on" : "off") : t.value); return; }
    if (t.dataset.ltfilter) { this._ltFilter = { ...(this._ltFilter || {}), [t.dataset.ltfilter]: t.value }; this._render(); return; }
    const r = this._routine;
    if (t.dataset.scope && ((t.dataset.cue && ["text", "seconds"].includes(t.dataset.k)) || t.dataset.snd === "volume")) { this._soundChange(t, false); return; }
    if (!f || !r || f === "upload" || f === "calendar") return;
    if (f === "name") {
      r.name = t.value;
      const h = this.shadowRoot.getElementById("hintname");
      if (h) h.innerHTML = T("Rutinen startar när en händelse i kalendern som heter <b>{0}</b> börjar.", esc(r.name));
      const item = this.shadowRoot.querySelector(`.item[data-id="${r.id}"]`);
      if (item?.firstChild) item.firstChild.textContent = r.name || "…";
    } else if (f === "title") {
      r.steps[Number(t.dataset.i)].title = t.value;
      const w = titleWidth(r);  // the column follows the longest title as you type
      this.shadowRoot.querySelectorAll(".steps, .step.muted").forEach((el) => el.style.setProperty("--tw", w));
    }
    else if (f === "minutes") r.steps[Number(t.dataset.i)].minutes = t.value === "" ? 0 : Number(t.value);
    if (!this._dirty) {
      this._dirty = true;
      // Enable the buttons without re-rendering (keeps focus in the field).
      for (const b of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) b.disabled = false;
    }
    const total = this.shadowRoot.getElementById("total");
    if (total) total.textContent = T("Totalt {0}", dur(this._total(r)));
    this._pvSendSoon();
    if (f === "minutes" || f === "name") this._refreshCal();
  }

  _change(e) {
    const t = e.target;
    if (t.dataset.f === "upload") { this._upload([...t.files]); return; }
    if (t.dataset.devmac) {
      this._ws("dev_update", { entity_id: t.dataset.devmac, mac: t.value }).then((res) => this._devChanged(res), (err) => this._toast(errText(err), true));
      return;
    }
    if (t.dataset.calon) {
      this._ws("cal_toggle", { entity_id: t.dataset.calon, enabled: t.checked }).then((res) => this._calsChanged(res), (err) => this._toast(errText(err), true));
      return;
    }
    if (t.dataset.aqfile != null) { const file = t.files[0], b = this._bdData().boards[Number(t.dataset.aqfile)]; t.value = ""; if (file && b) this._aqRestore(b, file); return; }
    if (t.dataset.f === "restorefile") { const f = t.files[0]; t.value = ""; this._backupRestore(f, false); return; }
    if (t.dataset.f === "bksecrets") { this._bkSecrets = t.checked; this._render(); return; }
    if (t.dataset.bdup !== undefined) { this._bdUpload(t); return; }
    if (t.dataset.addscreen) { if (t.value) this._addScreen(t.value); return; }
    if (t.dataset.showon) { this._showOn = t.value; return; }
    if (t.dataset.scown) {
      const b = this._bdData().boards[Number(t.dataset.b)];
      b[t.dataset.scown] = t.checked ? { w: 90, h: 90 } : null;
      this._bdChanged(true); this._render(); return;
    }
    if (t.dataset.fishK) { if (t.tagName === "SELECT") this._fishInput(t); return; }
    if (t.dataset.bd || t.dataset.nt) { if (t.type === "checkbox" || t.tagName === "SELECT") this._bdInput(t, true); return; }
    if (t.dataset.scr !== undefined) { this._screenChange(t, t.type === "checkbox" || t.tagName === "SELECT"); return; }
    if (t.dataset.ds !== undefined) {
      const all = (this._settings.screens || []).map((x) => x.id);
      const set = new Set(this._settings.default_screens ?? all);
      t.checked ? set.add(t.dataset.ds) : set.delete(t.dataset.ds);
      this._settings.default_screens = all.every((id) => set.has(id)) ? null : all.filter((id) => set.has(id));
      return;
    }
    if (t.dataset.rs !== undefined) { this._routineScreens(t); return; }
    if (t.dataset.agtouch) { this._routine.touch = t.checked; this._dirty = true; this._render(); return; }
    if (t.dataset.agru) { this._routine.remote_users = this._remoteUsersFrom(this._routine.remote_users, t); this._dirty = true; this._render(); return; }
    if (t.dataset.agview) { this._routine.display = t.value; this._dirty = true; this._render(); return; }
    if (t.dataset.ck) { if (t.type !== "range") this._clockInput(t); return; }
    if (t.dataset.sbon !== undefined || t.dataset.sbmin !== undefined) {
      const r = this._routine, id = t.dataset.sbon ?? t.dataset.sbmin, sb = { ...(r.show_before || {}) };
      if (t.dataset.sbon !== undefined) {
        if (t.checked) sb[id] = Number((this._data.settings.screens || []).find((x) => x.id === id)?.minutes_before) || 2;
        else delete sb[id];
      } else sb[id] = Math.min(120, Math.max(0.5, Number(t.value) || 0.5));
      r.show_before = Object.keys(sb).length ? sb : null;
      this._dirty = true; this._render(); return;
    }
    if (t.dataset.dim) { this._dimChange(t); return; }
    if (t.dataset.lt) { this._lightChange(t, t.type === "checkbox"); return; }
    if (t.dataset.vsize) { this._paintGlass(); return; }
    if (t.dataset.pv === "routine") {
      this._pv.routine = t.value; this._pv.position = 0;
      this._pv.playing = !!this._data.routines.find((x) => x.id === t.value && !x.agenda);
      this._render(); this._startPreview(); return;
    }
    if (t.dataset.pv === "place") { this._pv.place = t.value; this._render(); this._startPreview(); return; }
    if (t.dataset.pv === "size") { this._pv.size = t.value; this._render(); this._startPreview(); return; }
    if (t.dataset.f === "uploadsound") { this._uploadSounds([...t.files]); t.value = ""; return; }
    if (t.dataset.k === "upload" && t.dataset.scope) { this._uploadSounds([...t.files], t.dataset.scope, t.dataset.cue); t.value = ""; return; }
    if (t.dataset.scope && (t.dataset.snd === "player" || t.dataset.snd === "browser" || t.dataset.snd === "own_targets" || t.dataset.k === "mode" || t.dataset.k === "sound")) { this._soundChange(t, true); return; }
    if (t.dataset.f === "calendar") {
      this._do(async () => {
        this._apply(await this._ws("save_settings", { settings: { calendar: t.value || null } }), false);
        this._cal = null; this._render();
      });
      return;
    }
    if (t.dataset.xcal) {
      const set = new Set(this._prefs.calExtra);
      t.checked ? set.add(t.dataset.xcal) : set.delete(t.dataset.xcal);
      // Keep the order they were chosen in, so each calendar keeps its colour.
      this._prefs.calExtra = [...this._prefs.calExtra.filter((x) => set.has(x)), ...[...set].filter((x) => !this._prefs.calExtra.includes(x))];
      savePrefs(this._prefs); this._cal = null; this._refreshCal(); return;
    }
    if (t.dataset.c === "routine") { this._calRoutine = t.value; return; }
    if (t.dataset.r) {
      const k = t.dataset.r, rep = this._rep;
      if (k === "day") { const set = new Set(rep.days); t.checked ? set.add(t.value) : set.delete(t.value); rep.days = DAYS.filter((d) => set.has(d)); }
      else rep[k] = t.type === "number" ? Math.max(1, Number(t.value) || 1) : t.value;
      if (k === "mode" || k === "freq" || k === "end") this._render();
      return;
    }
    if (t.dataset.c === "dstart" && this._draft && t.value) {
      const [h, m] = t.value.split(":").map(Number);
      const s = new Date(this._draft.start); s.setHours(h, m, 0, 0); this._draft.start = s; this._lastTime = t.value;
      const r = this._calRoutineObj(), out = this.shadowRoot.getElementById("dend");
      if (r && out) out.textContent = hm(new Date(s.getTime() + this._itemMinutes(r) * 60000));
      const ein = this.shadowRoot.querySelector('[data-c="dendin"]');
      if ((r?.board || r?.agenda) && ein) ein.value = hm(new Date(s.getTime() + this._itemMinutes(r) * 60000));
      return;
    }
    if (t.dataset.c === "dendin" && this._draft && t.value) {
      // A board: the end time decides how long (past midnight if it is earlier than the start).
      const [h, m] = t.value.split(":").map(Number);
      const s = this._draft.start, e = new Date(s); e.setHours(h, m, 0, 0);
      if (e <= s) e.setDate(e.getDate() + 1);
      this._draft.minutes = Math.round((e - s) / 60000);
      const d = this.shadowRoot.getElementById("ddur"); if (d) d.textContent = `(${dur(this._draft.minutes)})`;
      return;
    }
    if (t.dataset.tls) {
      const f = (this._tlsForm ||= {});
      f[t.dataset.tls] = t.type === "checkbox" ? t.checked : t.value;
      const btn = this.shadowRoot.querySelector('[data-act="tlssetup"]');
      if (btn) btn.disabled = !this._tlsReady();
      return;
    }
    if (t.dataset.sync) {  // Settings → Sound sync
      const v = Math.max(0, Math.min(5000, Math.round(Number(t.value) || 0)));
      if (t.dataset.sync === "test") t.checked ? this._syncTest.add(t.value) : this._syncTest.delete(t.value);
      else if (t.dataset.sync === "screen") { const sc = (this._settings.screens || []).find((x) => x.id === t.dataset.id); if (sc) sc.sound_delay = v; }
      else this._settings.sound_delays = { ...(this._settings.sound_delays || {}), [t.dataset.id]: v };
      return;
    }
    if (t.dataset.rmt) {  // Settings → Remote control: what is shown (not data-rs: that is a routine's screens)
      if (t.dataset.rmt === "tap") {
        this._settings.remote_tap_play = t.checked;
      } else if (t.dataset.rmt === "admin") {
        const set = new Set(this._settings.remote_admins || []);
        t.checked ? set.add(t.value) : set.delete(t.value);
        this._settings.remote_admins = [...set];
      } else {
        const set = new Set(this._settings.remote_pinned || []);
        t.checked ? set.add(t.value) : set.delete(t.value);
        this._settings.remote_pinned = [...set];
      }
      return;
    }
    if (t.dataset.ts) {
      // Routines keep the old settings (text_size, text_size_embedded); the others are per kind.
      const [kind, e] = t.dataset.ts.split(":"), v = Number(t.value) || 1;
      if (kind === "routine") this._settings[e === "1" ? "text_size_embedded" : "text_size"] = v;
      else {
        const all = (this._settings.text_sizes = { ...(this._settings.text_sizes || {}) });
        all[kind] = [textSizeOf(this._settings, kind, 0), textSizeOf(this._settings, kind, 1)];
        all[kind][Number(e)] = v;
      }
      return;
    }
    if (t.dataset.s) {
      const k = t.dataset.s;
      this._settings[k] = t.type === "checkbox" ? t.checked : t.type === "number" ? Number(t.value) : t.value;
      if (k === "https" || k === "http" || k === "require_key") this._render();
    }
  }

  // ------------------------------------------------------------ sound
  _sound(r) {
    if (!r.sound) r.sound = { players: [], browser: false, volume: null, cues: {} };
    for (const k of CUE_KINDS) {
      if (!r.sound.cues[k]) r.sound.cues[k] = { mode: "off", sound: DEFAULT_SOUND[k], text: T(DEFAULT_TEXT[k]), seconds: 10 };
    }
    return r.sound;
  }

  _stepSound(step) {
    if (!step.sound) step.sound = { own_targets: false, players: [], browser: false, volume: null, cues: {} };
    for (const k of STEP_KINDS) {
      if (!step.sound.cues[k]) step.sound.cues[k] = { mode: "inherit", sound: DEFAULT_SOUND[k], text: T(DEFAULT_TEXT[k]), seconds: 10 };
    }
    return step.sound;
  }

  /** The sound settings object a panel control belongs to: "r" = the routine, "s3" = step 3. */
  _scopeObj(scope) {
    if (scope === "e") {
      // An untimed routine's or a board's sounds for events.
      if (this._kind === "board") { const b = this._bdData().boards.find((x) => x.id === this._bdSel); return b ? this._evSound(b, evKinds(b)) : null; }
      return this._routine ? this._evSound(this._routine, ["start", "done"]) : null;
    }
    const r = this._routine;
    if (!r) return null;
    return scope === "r" ? this._sound(r) : this._stepSound(r.steps[Number(scope.slice(1))]);
  }

  _evSound(obj, kinds) {
    if (!obj.sound) obj.sound = { players: [], browser: false, volume: null, cues: {} };
    obj.sound.cues ||= {};
    for (const k of kinds) {
      const c = obj.sound.cues[k];
      if (!c || c.mode === "inherit") obj.sound.cues[k] = { mode: "off", sound: EV_DEFAULT_SOUND[k], text: T(EV_DEFAULT_TEXT[k]), seconds: 10 };
    }
    return obj.sound;
  }

  /** "Sound" for an untimed routine or a board: a sound (or read-out text) when it starts, when all is done … */
  _eventSoundHtml(obj, kinds, labels) {
    const snd = this._evSound(obj, kinds);
    const head = foldHead("sound", T("Ljud"), soundSummary(snd, kinds, labels), this._isOpen("sound"));
    if (!this._isOpen("sound")) return head;
    const anyTts = kinds.some((k) => snd.cues[k].mode === "tts");
    return `${head}<div class="cues">${kinds.map((k) => this._cueRow("e", k, snd.cues[k], false, snd, T(labels[k]))).join("")}</div>
      ${anyTts ? `<p class="muted">${T(kinds.includes("row") ? "I uppläsningar kan du använda <code>{rutin}</code> (namnet) och <code>{moment}</code> (ämnet)." : "I uppläsningar kan du använda <code>{rutin}</code> (namnet).")}</p>` : ""}
      ${anyTts && !this._data.settings.tts_engine && !this._standalone ? `<p class="muted">${esc(T("Välj en uppläsningstjänst under Inställningar (⚙) → Ljud för uppläsning på högtalare."))}</p>` : ""}
      ${this._targetsHtml("e", snd)}`;
  }

  _hasOwnSound(step) {
    const snd = step.sound;
    return !!(snd && (snd.own_targets || Object.values(snd.cues || {}).some((c) => c.mode && c.mode !== "inherit")));
  }

  _cueRow(scope, k, c, inherit, targets, labelText = null) {
    const a = `data-scope="${scope}" data-cue="${k}"`;
    const soundOpts = this._data.sounds.map((x) => `<option value="${esc(x.id)}" ${x.id === c.sound ? "selected" : ""}>${esc(x.name)}</option>`).join("");
    const label = k === "warn"
      ? `${esc(T("Innan ett moment slutar"))}${c.mode !== "inherit" ? `: <input type="number" min="1" max="3600" ${a} data-k="seconds" value="${esc(c.seconds)}" style="width:72px"> ${esc(T("sek före"))}` : ""}`
      : esc(labelText ?? T(CUE_LABEL[k]));
    let detail = "";
    if (c.mode === "sound") {
      detail = `<select ${a} data-k="sound">${soundOpts}</select>
        <button class="icon" data-act="preview" ${a} title="${esc(T("Lyssna här"))}">▶</button>
        <label class="btn small" title="${esc(T("Ladda upp ett eget ljudklipp"))}">${esc(T("Ladda upp"))}<input type="file" accept="audio/*,video/*" ${a} data-k="upload" style="display:none"></label>`;
    }
    if (c.mode === "tts") detail = `<input ${a} data-k="text" value="${esc(c.text)}" style="flex:1;min-width:200px">`;
    const modes = (inherit ? [["inherit", "Som rutinen"]] : []).concat([["off", "Av"], ["sound", "Ljud"], ["tts", "Uppläsning"]]);
    const canTest = c.mode === "sound" || c.mode === "tts";
    return `<div class="cue"><div class="cuelabel">${label}</div>
      <div class="row"><select ${a} data-k="mode">${modes.map(([v, l]) => `<option value="${v}" ${c.mode === v ? "selected" : ""}>${esc(T(l))}</option>`).join("")}</select>${detail}
      ${canTest && targets.players?.length ? `<button class="btn small" data-act="testcue" ${a}>${esc(T("Provspela på högtalarna"))}</button>` : ""}
      ${this._uploading === `${scope}:${k}` ? `<span class="muted">${esc(T("Laddar upp …"))}</span>` : ""}</div></div>`;
  }

  /** Speakers (and browsers) only, unless "show all" is ticked; chosen ones always stay visible. */
  _isSpeaker(st) {
    const ent = this._hass.entities?.[st.entity_id] || {};
    const platform = ent.platform || "";
    const dc = st.attributes.device_class;
    if (SPEAKER_PLATFORMS.includes(platform)) return true;
    if (NOT_SPEAKERS.includes(platform)) return false;
    if (dc === "speaker" || dc === "receiver") return true;
    if (dc === "tv") return false;
    return false;
  }

  _targetsHtml(scope, cfg) {
    const chosen = new Set(cfg.players || []);
    const players = Object.values(this._hass.states).filter((st) => st.entity_id.startsWith("media_player."))
      .filter((st) => this._allPlayers || chosen.has(st.entity_id) || this._isSpeaker(st))
      .sort((a, b) => (a.attributes.friendly_name || a.entity_id).localeCompare(b.attributes.friendly_name || b.entity_id));
    const plist = players.length ? players.map((st) => {
      const announce = (st.attributes.supported_features || 0) & 1048576;
      return `<label class="check pl"><input type="checkbox" data-scope="${scope}" data-snd="player" value="${esc(st.entity_id)}" ${(cfg.players || []).includes(st.entity_id) ? "checked" : ""}>
        ${esc(st.attributes.friendly_name || st.entity_id)}${announce ? ` <span class="badge ok" title="${esc(T("Musik som spelas pausas och fortsätter efter ljudet."))}">${esc(T("utrop"))}</span>` : ""}</label>`;
    }).join("") : `<p class="muted">${esc(T(this._standalone ? "Inga högtalare ännu. Lägg till dem under Inställningar → Enheter." : "Inga högtalare hittades i Home Assistant."))}</p>`;
    return `<div class="sndgrid">
        <div><div class="sublabel">${esc(T("Spela upp på"))}</div>
          <label class="check"><input type="checkbox" data-scope="${scope}" data-snd="browser" ${cfg.browser ? "checked" : ""}>${esc(T("Skärmarnas sidor (webbläsaren)"))}</label>
          <div class="players">${plist}</div>
          <label class="check small"><input type="checkbox" data-act="allplayers" ${this._allPlayers ? "checked" : ""}>${esc(T("Visa alla mediaspelare (även tv, telefoner, Jellyfin …)"))}</label></div>
        <div><label class="field">${esc(T("Volym för utrop (0–100, tomt = oförändrad)"))}<input type="number" min="0" max="100" data-scope="${scope}" data-snd="volume" value="${cfg.volume ?? ""}" style="width:110px"></label>
          <p class="muted" style="margin-top:0">${esc(T("Volymen gäller högtalare med utrop, t.ex. Sonos och Music Assistant."))}</p></div>
      </div>`;
  }

  _soundHtml(r) {
    const snd = this._sound(r);
    const rows = CUE_KINDS.map((k) => this._cueRow("r", k, snd.cues[k], false, snd)).join("");
    const anyTts = CUE_KINDS.some((k) => snd.cues[k].mode === "tts") || r.steps.some((st) => Object.values(st.sound?.cues || {}).some((c) => c.mode === "tts"));
    const head = foldHead("sound", T("Ljud"), soundSummary(snd, CUE_KINDS, CUE_LABEL), this._isOpen("sound"));
    if (!this._isOpen("sound")) return head;
    return `${head}
      <p class="muted" style="margin-top:4px">${esc(T("Gäller alla moment. Tryck på högtalaren vid ett moment för att välja annat för just det momentet."))}</p>
      <div class="cues">${rows}</div>
      ${anyTts ? `<p class="muted">${T("I uppläsningar kan du använda <code>{moment}</code>, <code>{nasta}</code>, <code>{sekunder}</code> och <code>{rutin}</code>.")}</p>` : ""}
      ${anyTts && !this._data.settings.tts_engine ? `<p class="muted">${esc(T("Välj en uppläsningstjänst under Inställningar (⚙) → Ljud för uppläsning på högtalare."))}</p>` : ""}
      ${this._targetsHtml("r", snd)}`;
  }

  /** Which screens a routine wakes: the default from the settings, or its own choice. */
  /** The section "Screens" – routines (timed and untimed) and boards: where it is shown (by the calendar and with
      "show now on its screens"); a routine can also be shown on a screen a while before it starts. A box per screen. */
  _showOnHtml(x, board = null) {
    const screens = (this._data.settings.screens || []).filter((sc) => !board || sc.enabled !== false);
    const def = this._data.settings.default_screens;
    // Routines: none chosen = as the default in the settings; boards: none chosen = every screen.
    const defIds = board || def == null ? screens.map((sc) => sc.id) : def;
    const own = Array.isArray(x.screens), ids = own ? x.screens : defIds, attr = board ? `data-b="${board.i}"` : "";
    const names = screens.filter((sc) => ids.includes(sc.id)).map((sc) => sc.name || sc.type);
    const summary = !screens.length ? T("inga skärmar inställda") : (own ? "" : T(board ? "alla" : "som förvalet") + ": ") + (names.join(", ") || T("inga"));
    const head = foldHead(board ? "bscreens" : "screens", T("Skärmar"), summary, this._isOpen(board ? "bscreens" : "screens"));
    if (!this._isOpen(board ? "bscreens" : "screens")) return head;
    if (!screens.length) return head + `<p class="muted">${esc(T("Inga skärmar är inställda. Lägg till en LG-tv eller Raspberry Pi under Inställningar (⚙)."))}</p>`;
    return head + `<p class="muted" style="margin-top:4px">${esc(T(board ? "Skärmarna där tavlan visas enligt kalendern och med \"Visa nu\"." : "Skärmarna som slås på och visar sidan när rutinen snart börjar."))}</p>
      <label class="check"><input type="checkbox" data-rs="default" ${attr} ${own ? "" : "checked"}>${esc(T(board ? "Alla skärmar" : "Som förvalet i inställningarna"))}</label>
      <div class="cues" style="margin-left:26px">${screens.map((sc) => {
        const on = ids.includes(sc.id), before = !board && (x.show_before || {})[sc.id];
        return `<div class="cue row" style="gap:14px;min-height:36px">
          <label class="check inl2" style="min-width:160px;${own ? "" : "opacity:.55"}"><input type="checkbox" data-rs="${esc(sc.id)}" ${attr} ${on ? "checked" : ""} ${own ? "" : "disabled"}>${esc(sc.name || sc.type)}</label>
          ${on && !board ? `<label class="check inl2"><input type="checkbox" data-sbon="${esc(sc.id)}" ${before ? "checked" : ""}>${esc(T("Visa rutinen innan start"))}</label>
            ${before ? `<span><input type="number" min="0.5" max="120" step="0.5" data-sbmin="${esc(sc.id)}" value="${esc(before)}" style="width:72px"> ${esc(T("minuter före"))}</span>` : ""}` : ""}</div>`;
      }).join("")}</div>
      ${board ? "" : `<p class="muted">${esc(T("\"Visa rutinen innan start\": skärmen visar rutinen med nedräkning så länge före start (och startas tidigt nog för det). Annars visar den som när ingen rutin pågår fram till start."))}</p>`}`;
  }

  /** A box in _showOnHtml: the routine's or the board's screens (unticking "default"/"all" starts from what it showed). */
  _routineScreens(t) {
    const board = t.dataset.b != null ? this._bdData().boards[Number(t.dataset.b)] : null, x = board || this._routine;
    if (!x) return;
    const screens = this._data.settings.screens || [];
    const def = this._data.settings.default_screens;
    if (t.dataset.rs === "default") {
      x.screens = t.checked ? null : [...(board || def == null ? screens.map((sc) => sc.id) : def)];
    } else {
      const set = new Set(x.screens || []);
      t.checked ? set.add(t.dataset.rs) : set.delete(t.dataset.rs);
      x.screens = screens.map((sc) => sc.id).filter((id) => set.has(id));
    }
    if (board) { this._bdChanged(true); return; }
    this._dirty = true;
    this._render();
  }

  /** The routine's light settings (made on first use). */
  _rLight(r = this._routine) {
    if (!r.light) r.light = { on: false, lights: [], duration: 30, offset: 0, bri_from: 0, bri_to: 100, k_from: null, k_to: 3000, color: true, off: false, fade: 2 };
    if (!r.light.dim) r.light.dim = { on: false, lights: [], step: r.steps[0]?.id || null, bri: 30, minutes: 1 };
    return r.light;
  }

  _lightPick(which, l) {
    const lights = Object.values(this._hass.states).filter((x) => x.entity_id.startsWith("light."))
      .map((x) => [x.entity_id, x.attributes.friendly_name || x.entity_id]).sort((a, b) => a[1].localeCompare(b[1]));
    const attr = which === "dim" ? 'data-dim="light"' : 'data-lt="light"', filter = this._ltFilter?.[which] || "";
    if (this._pickerOk) return `<div id="ltpick-${which}" class="ltpick"></div>`;
    return `<input class="ltfilter" data-ltfilter="${which}" placeholder="${esc(T("Sök lampa …"))}" value="${esc(filter)}">
      <div class="ltlist">${lights.length ? lights.filter(([id, name]) => l.lights.includes(id) || !filter || `${id} ${name}`.toLowerCase().includes(filter.toLowerCase())).map(([id, name]) => `<label class="check" style="margin:4px 0"><input type="checkbox" ${attr} value="${esc(id)}" ${l.lights.includes(id) ? "checked" : ""}>${esc(name)}</label>`).join("") : `<p class="muted">${esc(T("Inga lampor hittades i Home Assistant."))}</p>`}</div>`;
  }

  _lightHtml(r) {
    const l = r.light || {}, d = l.dim || {};
    const parts = [...(l.on && l.lights?.length ? [T("väckningsljus")] : []), ...(d.on && d.lights?.length ? [T("dimning")] : [])];
    const head = foldHead("light", T("Ljus"), parts.join(", ") || T("av"), this._isOpen("light"));
    if (!this._isOpen("light")) return head;
    const L = this._rLight(r), D = L.dim;
    const num = (k, min, max, step = 1) => `<input type="number" data-lt="${k}" min="${min}" max="${max}" step="${step}" value="${esc(L[k] ?? "")}">`;
    const kGrad = `linear-gradient(90deg, ${[2000, 2700, 3500, 4500, 5500, 6500].map((k) => kelvinCss(k)).join(", ")})`;
    const slider = (k, label, min, max, stp, cls, style = "") => `<div class="lslider">
        <div class="lshead"><span>${esc(T(label))}</span><b id="ltv-${k}">${esc(lightLabel(k, L[k]))}</b></div>
        <input type="range" class="lrange ${cls}" data-lt="${k}" min="${min}" max="${max}" step="${stp}" value="${esc(k === "k_from" ? (L.k_from ?? min) : (L[k] ?? 0))}" style="${style}"></div>`;
    const wake = !L.on ? "" : `<div style="margin-left:26px">
      <div class="sublabel">${esc(T("Lampor"))}</div>${this._lightPick("wake", L)}
      <div class="sublabel">${esc(T("Så här ser soluppgången ut"))}</div>
      <div class="sunbar" id="sunbar" style="${sunbarCss(L)}"></div>
      <div class="lgrid">
        ${slider("bri_from", "Ljusstyrka i början", 0, 100, 1, "bri")}
        ${slider("bri_to", "Ljusstyrka till slut", 1, 100, 1, "bri")}
        ${slider("k_from", "Vitt i början", 2000, 6500, 100, "kel", `background:${kGrad}`)}
        ${slider("k_to", "Vitt till slut", 2000, 6500, 100, "kel", `background:${kGrad}`)}
      </div>
      <label class="check"><input type="checkbox" data-lt="color" ${L.color !== false ? "checked" : ""}>${esc(T("Färglampor börjar i rött och går via orange till samma vita ljus"))}</label>
      <div class="ltrow">${esc(T("Soluppgången pågår under"))} ${num("duration", 0, 180)} ${esc(T("minuter"))}</div>
      <div class="ltrow">${esc(T("Fullt ljus"))} <input type="number" data-lt="offset_abs" min="0" max="120" value="${esc(Math.abs(Number(L.offset) || 0))}"> ${esc(T("minuter"))}
        <select data-lt="offset_dir"><option value="before" ${Number(L.offset) >= 0 ? "selected" : ""}>${esc(T("före"))}</option><option value="after" ${Number(L.offset) < 0 ? "selected" : ""}>${esc(T("efter"))}</option></select>
        ${esc(T("rutinens start"))}</div>
      <label class="check ltrow"><input type="checkbox" data-lt="off" ${L.off ? "checked" : ""}>${esc(T("Släck lamporna efter under"))} ${num("fade", 0, 60, 0.5)} ${esc(T("minuter"))}</label>
      <p class="muted">${esc(T("Lampor med bara vitt går från varmaste vitt; lampor utan färg ändrar bara ljusstyrkan. Utan \"Släck lamporna\" lyser de kvar när rutinen är klar; med den släcks de när rutinen slutar eller stoppas. Släcker någon lampan under tiden får den vara släckt."))}</p>
      <div class="actions"><button class="btn" data-act="lighttest">▶ ${esc(T("Prova (30 s)"))}</button></div></div>`;
    const steps = r.steps.map((st, i) => `<option value="${esc(st.id || "")}" ${st.id === D.step ? "selected" : ""}>${esc(`${i + 1}. ${st.title || T("moment {0}", i + 1)}`)}</option>`).join("");
    const dim = !D.on ? "" : `<div style="margin-left:26px">
      <div class="sublabel">${esc(T("Lampor"))}</div>${this._lightPick("dim", D)}
      <div class="ltrow">${esc(T("När momentet"))} <select data-dim="step">${steps}</select>
        <select data-dim="when"><option value="start" ${D.when !== "end" ? "selected" : ""}>${esc(T("börjar"))}</option><option value="end" ${D.when === "end" ? "selected" : ""}>${esc(T("slutar"))}</option></select></div>
      <div class="ltrow">${esc(T("till"))} <input type="number" data-dim="bri" min="0" max="100" value="${esc(D.bri)}"> % ${esc(T("ljusstyrka under"))} <input type="number" data-dim="minutes" min="0" max="60" step="0.5" value="${esc(D.minutes)}"> ${esc(T("minuter"))}</div>
      <p class="muted">${esc(T("Bara lampor som är tända då dimmas; släckta lampor tänds inte. 0 % = släck."))}</p></div>`;
    return `${head}
      <label class="check" style="margin-top:6px"><input type="checkbox" data-lt="on" ${L.on ? "checked" : ""}>🌅 ${esc(T("Väckningsljus"))}</label>${wake}
      <label class="check"><input type="checkbox" data-dim="on" ${D.on ? "checked" : ""}>${esc(T("Dimma ner lampor vid ett moment"))}</label>${dim}`;
  }

  _dimChange(t) {
    const D = this._rLight().dim, k = t.dataset.dim;
    if (k === "on") D.on = t.checked;
    else if (k === "light") {
      const set = new Set(D.lights);
      t.checked ? set.add(t.value) : set.delete(t.value);
      D.lights = [...set];
    } else if (k === "step") D.step = t.value;
    else if (k === "when") D.when = t.value === "end" ? "end" : "start";
    else if (t.value !== "") D[k] = Math.min(k === "bri" ? 100 : 60, Math.max(0, Number(t.value)));
    this._dirty = true;
    this._render();
  }

  /** The remote control (agendas and checklists to tick off) – the same element as on the web page. */
  _mountRemote() {
    const box = this.shadowRoot.getElementById("remotebox");
    if (!box) return;
    if (!customElements.get("bildschema-remote")) {
      if (!this._rmLoading) this._rmLoading = import(`/bildschema_static/bildschema-remote.js?v=${VERSION}`).then(() => this._render(), () => {});
      return;
    }
    let el = this._remoteEl;
    if (!el) {
      el = this._remoteEl = document.createElement("bildschema-remote");
      el.call = (msg) => this._hass.callWS(msg);
    }
    el.lang = LANG;
    box.appendChild(el);
  }

  /** The same card as on dashboards, for ticking off the agenda being edited (moved into each redraw). */
  _mountAgendaCard() {
    const box = this.shadowRoot.getElementById("agcard"), r = this._routine;
    if (!box || !r?.agenda) return;
    if (!customElements.get("bildschema-agenda-card")) {
      if (!this._agLoading) {
        this._agLoading = import(`/bildschema_static/bildschema-agenda-card.js?v=${VERSION}`).then(() => this._render(), () => {});
      }
      return;
    }
    let card = this._agCard;
    if (!card) card = this._agCard = document.createElement("bildschema-agenda-card");
    if (card._for !== r.id) { card._for = r.id; card.setConfig({ agenda: r.id, embedded: true }); }
    card.hass = this._hass;
    box.appendChild(card);
  }

  /** Home Assistant's own entity picker (search, areas, icons), limited to lamps. It is only loaded by
      HA when some page needs it, so it is loaded here; if that fails the plain list with a search box is used. */
  async _loadPicker() {
    if (this._pickerOk || this._pickerTried) return;
    this._pickerTried = true;
    try {
      if (!customElements.get("ha-selector") && window.loadCardHelpers) {
        const helpers = await window.loadCardHelpers();
        const card = await helpers.createCardElement({ type: "entities", entities: [] });
        await card?.constructor?.getConfigElement?.();
      }
      await Promise.race([customElements.whenDefined("ha-selector"), new Promise((_r, no) => setTimeout(no, 4000))]);
      this._pickerOk = true;
      if (this._isOpen("light")) this._render();
    } catch (_e) { /* the plain list is used */ }
  }

  _mountLightPickers() {
    if (!this._routine || !this._pickerOk) return;
    this._ltPickers = this._ltPickers || {};
    for (const which of ["wake", "dim"]) {
      const box = this.shadowRoot.getElementById(`ltpick-${which}`);
      if (!box) continue;
      const target = () => (which === "dim" ? this._rLight().dim : this._rLight());
      let el = this._ltPickers[which];
      if (!el) {
        el = this._ltPickers[which] = document.createElement("ha-selector");
        el.selector = { entity: { multiple: true, filter: { domain: "light" } } };
        el.addEventListener("value-changed", (ev) => {
          if (!this._routine) return;
          target().lights = (ev.detail?.value || []).filter((x) => typeof x === "string" && x.startsWith("light."));
          el.value = target().lights;
          this._dirty = true;
          for (const b of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) b.disabled = false;
        });
      }
      el.hass = this._hass;
      el.value = [...target().lights];
      box.appendChild(el);  // the same element is moved into each redraw, so an open list stays open
    }
  }

  _lightChange(t, rerender) {
    if (!this._routine) return;
    const l = this._rLight(), k = t.dataset.lt;
    if (k === "light") {
      const set = new Set(l.lights);
      t.checked ? set.add(t.value) : set.delete(t.value);
      l.lights = [...set];
    } else if (k === "on" || k === "color" || k === "off") l[k] = t.checked;
    else if (k === "k_from") l.k_from = Number(t.value) <= 2000 ? null : Number(t.value);  // far left = the lamp's warmest
    // Full light N minutes before/after the start (stored as before the start, minus = after – as since 0.0.100).
    else if (k === "offset_abs" || k === "offset_dir") {
      const row = t.closest(".ltrow"), n = Math.min(120, Math.abs(Number(row.querySelector('[data-lt="offset_abs"]').value) || 0));
      l.offset = row.querySelector('[data-lt="offset_dir"]').value === "after" ? -n : n;
    }
    else if (t.value !== "") l[k] = Number(t.value);
    // The sliders show their value and the sunrise strip follows, without redrawing the window.
    const lbl = this.shadowRoot.getElementById(`ltv-${k}`);
    if (lbl) lbl.textContent = lightLabel(k, l[k]);
    const bar = this.shadowRoot.getElementById("sunbar");
    if (bar) bar.setAttribute("style", sunbarCss(l));
    this._dirty = true;
    if (rerender) this._render();
    else for (const b of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) b.disabled = false;
  }

  _renderStepSound() {
    const r = this._routine;
    const i = this._stepModal;
    const step = r?.steps[i];
    if (!step) return "";
    const snd = this._stepSound(step);
    const routineSnd = this._sound(r);
    const targets = snd.own_targets ? snd : routineSnd;
    return `<div class="modal" data-act="closestep"><div class="card" data-stop="1" style="width:min(720px,100%)">
      <h2>🔊 ${esc(T("Ljud för \"{0}\"", step.title || T("moment {0}", i + 1)))}</h2>
      <div class="cues">${STEP_KINDS.map((k) => this._cueRow(`s${i}`, k, snd.cues[k], true, targets)).join("")}</div>
      <label class="check" style="margin-top:14px"><input type="checkbox" data-scope="s${i}" data-snd="own_targets" ${snd.own_targets ? "checked" : ""}>${esc(T("Egna högtalare för det här momentet"))}</label>
      ${snd.own_targets ? this._targetsHtml(`s${i}`, snd) : ""}
      <div class="actions"><button class="btn primary" data-act="closestep">${esc(T("Klar"))}</button>
        <button class="btn" data-act="resetstep">${esc(T("Allt som rutinen"))}</button></div>
    </div></div>`;
  }

  _soundChange(t, rerender) {
    const scope = t.dataset.scope;
    const snd = scope && this._scopeObj(scope);
    if (!snd) return false;
    if (t.dataset.snd === "player") {
      const set = new Set(snd.players || []);
      t.checked ? set.add(t.value) : set.delete(t.value);
      snd.players = [...set];
    } else if (t.dataset.snd === "browser") snd.browser = t.checked;
    else if (t.dataset.snd === "own_targets") snd.own_targets = t.checked;
    else if (t.dataset.snd === "volume") snd.volume = t.value === "" ? null : Math.max(0, Math.min(100, Number(t.value)));
    else if (t.dataset.cue) {
      const c = snd.cues[t.dataset.cue], k = t.dataset.k;
      c[k] = k === "seconds" ? Math.max(1, Number(t.value) || 1) : t.value;
    } else return false;
    if (scope === "e" && this._kind === "board") { this._bdChanged(rerender); if (rerender) this._render(); return true; }
    this._dirty = true;
    if (rerender) this._render();
    else for (const b of this.shadowRoot.querySelectorAll('[data-act="save"],[data-act="revert"]')) b.disabled = false;
    return true;
  }

  /** The cue that actually plays for a control (a step's "as the routine" uses the routine's). */
  _effectiveCue(scope, kind) {
    const own = this._scopeObj(scope)?.cues?.[kind];
    if (scope !== "r" && scope !== "e" && (!own || own.mode === "inherit")) return this._sound(this._routine).cues[kind];
    return own;
  }

  _previewSound(scope, kind) {
    const c = this._effectiveCue(scope, kind);
    const x = c && this._data.sounds.find((y) => y.id === c.sound);
    if (x) try { new Audio(x.url).play(); } catch (_e) { /* ignore */ }
  }

  _testCue(scope, kind) {
    const r = this._routine;
    const c = this._effectiveCue(scope, kind);
    if (scope === "e") {
      const t = this._scopeObj("e"), name = this._kind === "board" ? this._bdData().boards.find((x) => x.id === this._bdSel)?.title : r?.name;
      this._do(async () => {
        await this._ws("test_sound", { players: t.players, cue: { mode: c.mode, sound: c.sound, text: c.text, seconds: 10 }, volume: t.volume ?? null, routine: name || "" });
        this._toast(T("Skickat till högtalarna."));
      });
      return;
    }
    const own = scope === "r" ? this._sound(r) : this._stepSound(r.steps[Number(scope.slice(1))]);
    const targets = scope !== "r" && own.own_targets ? own : this._sound(r);
    this._do(async () => {
      await this._ws("test_sound", { players: targets.players, cue: { mode: c.mode, sound: c.sound, text: c.text, seconds: Number(c.seconds) || 10 }, volume: targets.volume ?? null, routine: r.name });
      this._toast(T("Skickat till högtalarna."));
    });
  }

  /** Uploads go over HTTP (large files, converted to mp3 by ffmpeg in Home Assistant). */
  async _uploadSoundFile(file) {
    const body = new FormData();
    body.append("file", file, file.name);
    const res = await this._hass.fetchWithAuth("/api/bildschema/upload_sound", { method: "POST", body });
    let json = {};
    try { json = await res.json(); } catch (_e) { /* not json */ }
    if (!res.ok) throw new Error(json.message || `HTTP ${res.status}`);
    return json.sound;
  }

  async _uploadSounds(files, scope, kind) {
    this._uploading = scope ? `${scope}:${kind}` : "lib";
    this._render();
    let last = null;
    for (const file of files) {
      try { last = await this._uploadSoundFile(file); }
      catch (err) { this._toast(`${file.name}: ${errText(err) || T("Filen kunde inte läsas.")}`, true); }
    }
    try { this._apply(await this._ws("get"), false); } catch (_e) { /* keep going */ }
    this._uploading = null;
    if (last && scope) {
      const c = this._scopeObj(scope).cues[kind];
      c.sound = last.id; c.mode = "sound";
      if (scope === "e" && this._kind === "board") this._bdChanged(true); else this._dirty = true;
    }
    if (last) this._toast(T("Uppladdat: {0}", last.name));
    this._render();
  }

  // ------------------------------------------------------------ screens (LG webOS / Raspberry Pi)
  _screensHtml() {
    const list = this._settings.screens || (this._settings.screens = []);
    const status = this._data.screen_status || {};
    const players = Object.values(this._hass.states).filter((x) => x.entity_id.startsWith("media_player."));
    const items = list.map((sc, i) => {
      const f = (k, label, extra = "") => `<label class="field">${esc(T(label))}<input data-scr="${i}" data-k="${k}" value="${esc(sc[k] ?? "")}" ${extra}></label>`;
      const c = (k, label) => `<label class="check"><input type="checkbox" data-scr="${i}" data-k="${k}" ${sc[k] ? "checked" : ""}>${esc(T(label))}</label>`;
      let specific = "";
      const page = PAGE_TYPES.includes(sc.type);
      if (sc.type === "web") {
        specific = `<p class="muted">${esc(T("En sida som öppnas i valfri webbläsare (surfplatta, mobil, tv). Inget slås på eller av – öppna adressen och tryck en gång för helskärm."))}</p>`;
      } else if (sc.type === "https") {
        specific = `<p class="muted">${esc(T("Samma sida över https, för tjänster som bara bäddar in sidor med https (t.ex. DAKboard: lägg till ett block av typen \"Website\" och klistra in adressen). Kräver HTTPS under Webbserver eller HTTPS med DuckDNS. Sidan laddar om sig själv vid behov."))}</p>`;
      } else if (sc.type === "local") {
        specific = `<p class="muted">${esc(T("Datorns egen skärm (HDMI). På: sidan visas och tv:n slås på via HDMI-CEC. Av: bildutgången stängs av (äldre skärmar går i viloläge) och tv:n ställs i viloläge via HDMI-CEC."))}</p>`;
      } else if (sc.type !== "pi") {
        const PLATFORMS = { webos: ["webostv"], android: ["androidtv", "androidtv_remote"], samsung: ["samsungtv"] }[sc.type] || [];
        const known = !!this._hass.entities;
        const tvs = players.filter((x) => !known || PLATFORMS.includes(this._hass.entities[x.entity_id]?.platform) || x.entity_id === sc.entity);
        const tv = this._hass.states[sc.entity];
        const platform = this._hass.entities?.[sc.entity]?.platform;
        const canVol = !tv || (Number(tv.attributes.supported_features || 0) & 4);
        const sources = tv?.attributes.source_list || [];
        const label = { webos: "Tv (integrationen LG webOS TV)", android: "Tv (Android Debug Bridge eller Android TV Remote)", samsung: "Tv (integrationen Samsung Smart TV)" }[sc.type];
        // What this TV's integration can do (settings it can't use are left out).
        const ent = this._hass.entities?.[sc.entity];
        const hasRemote = !!(ent?.device_id && Object.entries(this._hass.entities || {}).some(([id, e]) => e.device_id === ent.device_id && id.startsWith("remote.")));
        const canOk = !tv || sc.type === "webos" || platform === "androidtv" || hasRemote;
        const inputSel = sc.type === "android" || !sources.length ? "" : `<label class="field">${esc(T("Ingång efter rutinen"))}<select data-scr="${i}" data-k="off_source">
            ${[["__auto", T("Samma som innan rutinen")], ["", T("– byt inte –")], ...(sc.off_source && !sources.includes(sc.off_source) ? [sc.off_source] : []).concat(sources.filter((x) => !/browser|webbläsare|internet/i.test(x))).map((x) => [x, x])]
              .map(([v, l]) => `<option value="${esc(v)}" ${(sc.off_source == null ? "__auto" : sc.off_source) === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>`;
        const notes = {
          webos: T("Slå på \"Quick Start+\" och \"Slå på via Wi-Fi\" (eller \"Mobil-tv på\") i tv:ns inställningar så att den kan väckas."),
          android: T("Fungerar med Android TV, Google TV och Fire TV (även Sony, Philips, TCL m.fl.). Tv:n behöver en webbläsare som öppnar webblänkar, t.ex. TV Bro eller Chrome (Fire TV har Silk). Integrationen Android Debug Bridge rekommenderas: med den kan volymen ställas in och webbläsaren stängas. Android TV Remote kan inte ställa en exakt volym."),
          samsung: T("Home Assistant kan starta tv:ns webbläsare men inte ge den en adress. Ställ därför in webbläsarens startsida på tv:n en gång (Internet → Inställningar → Startsida → Annan) till adressen nedan."),
        }[sc.type];
        let home = "";
        if (sc.type === "samsung") {
          home = `<div class="url small">${esc(this._screenUrl(sc))}</div>`;
        }
        specific = `<div class="grid2">
          <label class="field">${esc(T(label))}<select data-scr="${i}" data-k="entity"><option value="">${esc(T("– välj –"))}</option>
            ${tvs.map((x) => `<option value="${esc(x.entity_id)}" ${x.entity_id === sc.entity ? "selected" : ""}>${esc(x.attributes.friendly_name || x.entity_id)}</option>`).join("")}</select></label>
          ${f("mac", "MAC-adress för Wake-on-LAN (valfritt)", 'placeholder="AA:BB:CC:DD:EE:FF"')}
          ${canOk ? `<label class="check" style="grid-column:1/-1"><input type="checkbox" data-scr="${i}" data-k="press_ok" ${sc.press_ok !== false ? "checked" : ""}>${esc(T("Tryck OK på tv:n när sidan har öppnats (ger helskärm utan webbläsarens list och slår på ljudet i webbläsaren)"))}</label>` : ""}
          ${inputSel}</div>
          ${canVol ? `<div class="volrow">
            <label class="check" style="margin:0"><input type="checkbox" data-scr="${i}" data-k="volume_on" ${sc.volume != null ? "checked" : ""}>${esc(T("Ställ in volymen under rutinen"))}</label>
            ${sc.volume != null ? `<input type="range" min="0" max="100" step="1" data-scr="${i}" data-k="volume" value="${esc(sc.volume)}"><output>${esc(sc.volume)}</output>` : ""}
          </div>` : ""}
          <p class="muted" style="margin-top:4px">${esc(sc.type === "android" ? (canVol ? T("Volymen noteras innan och ställs tillbaka efteråt, och tv:n går tillbaka till appen den visade. En tv som redan var på lämnas på.") : T("Tv:n går tillbaka till appen den visade efteråt. En tv som redan var på lämnas på."))
            : canVol ? T("Ingång och volym noteras innan tv:n byter och ställs tillbaka efteråt, och webbläsaren stängs. En tv som redan var på lämnas på.")
            : T("Ingången noteras innan tv:n byter och ställs tillbaka efteråt. En tv som redan var på lämnas på."))}
            ${!canVol && tv ? esc(T("Volymen kan inte ställas in exakt med den här integrationen{0}.", platform === "androidtv_remote" ? T(" (använd Android Debug Bridge i stället)") : "")) : ""}</p>
          <p class="muted">${esc(notes)}</p>${home}`;
      } else {
        const key = this._data.ssh_public_key;
        if (sc.auth !== "password" && !key && !this._keyLoading) this._loadKey();
        specific = `<div class="grid2">${f("host", "Adress (t.ex. 192.168.1.50)")}${f("username", "Användarnamn", 'placeholder="pi"')}
          ${f("port", "SSH-port", 'type="number" min="1" max="65535"')}
          <label class="field">${esc(T("Inloggning"))}<select data-scr="${i}" data-k="auth">
            <option value="key" ${sc.auth !== "password" ? "selected" : ""}>${esc(T("SSH-nyckel (rekommenderas)"))}</option>
            <option value="password" ${sc.auth === "password" ? "selected" : ""}>${esc(T("Lösenord"))}</option></select></label></div>
          ${sc.auth === "password" ? f("password", "Lösenord", 'type="password" autocomplete="new-password"')
            : `<div class="sublabel">${esc(T("Kör det här en gång på Raspberry Pi:n (som samma användare) så att Home Assistant får logga in:"))}</div>
               <div class="url small">${key ? esc(`mkdir -p ~/.ssh && echo '${key}' >> ~/.ssh/authorized_keys`) : "…"}</div>
               ${key ? `<div class="actions" style="margin-top:6px"><button class="btn small" data-act="copykey">${esc(T("Kopiera"))}</button></div>` : ""}`}
          ${c("screen_power", "Väck skärmen (och släck den vid avstängning)")}
          ${c("cec", "Slå på/stäng av tv:n via HDMI-CEC")}
          <p class="muted">${esc(T("Raspberry Pi OS med skrivbord och Chromium. För HDMI-CEC behövs paketet cec-utils."))}</p>`;
      }
      const st = status[sc.id];
      const open = this._scrOpen?.has(sc.id);
      const badge = T(SCREEN_NAMES[sc.type] || sc.type);
      if (!open) {
        return `<div class="scr folded">
          <button class="scrhead" data-act="scrtoggle" data-id="${esc(sc.id)}"><span class="chev">▸</span><b>${esc(sc.name || badge)}</b>
            <span class="badge no">${esc(badge)}</span>${sc.enabled === false ? `<span class="muted">${esc(T("inaktiv"))}</span>` : ""}
            ${st?.doing ? `<span class="muted" style="font-size:13px;margin-left:auto">⏳ ${esc(T(DOING[st.doing] || "Arbetar …"))}</span>`
              : st?.at ? `<span class="${st.ok ? "ok" : "err"}" style="font-size:13px;margin-left:auto">${esc(st.ok ? "✓" : "✗")} ${esc(new Date(st.at).toLocaleString(LANG === "sv" ? "sv-SE" : undefined, { dateStyle: "short", timeStyle: "short" }))}</span>` : ""}</button>
        </div>`;
      }
      return `<div class="scr">
        <div class="row"><button class="icon" data-act="scrtoggle" data-id="${esc(sc.id)}" title="${esc(T("Fäll ihop"))}">▾</button>
          <input data-scr="${i}" data-k="name" value="${esc(sc.name)}" placeholder="${esc(T("Namn"))}" style="flex:1;font-weight:600">
          <span class="badge no">${esc(badge)}</span>
          <label class="check" style="margin:0"><input type="checkbox" data-scr="${i}" data-k="enabled" ${sc.enabled !== false ? "checked" : ""}>${esc(T("Aktiv"))}</label>
          <button class="icon" data-act="delscreen" data-i="${i}" title="${esc(T("Ta bort"))}">✕</button></div>
        ${specific}
        ${this._screenAddressesHtml(sc, i)}
        <div class="grid2" style="margin-top:10px">
          <label class="field">${esc(T("Tavla när inget annat visas"))}<select data-scr="${i}" data-k="board"><option value="">${esc(T("Ingen"))}</option>
            ${this._bdData().boards.map((x) => `<option value="${esc(x.id)}" ${sc.board === x.id ? "selected" : ""}>${esc(x.title || T(BOARD_NAMES[x.type]))}</option>`).join("")}</select></label>
          ${sc.board ? `<label class="check" style="align-self:end">${`<input type="checkbox" data-scr="${i}" data-k="board_night" ${sc.board_night ? "checked" : ""}>`}${esc(T("Även på natten"))}</label>` : ""}</div>
        ${sc.board && !page ? `<p class="muted" style="margin-top:0">${esc(T("Skärmen hålls på medan tavlan visas (på natten släcks den, om inte \"Även på natten\" är ikryssat)."))}</p>` : ""}
        ${page ? c("clear", "Genomskinlig bakgrund (sidan som bäddar in syns igenom)") : `<div class="row" style="margin:6px 0 10px">${esc(T("Starta"))} <input type="number" min="0" max="120" step="0.5" data-scr="${i}" data-k="minutes_before" value="${esc(sc.minutes_before ?? 2)}" style="width:80px"> ${esc(T("minuter före rutinen"))}</div>`}
        <label class="field" style="max-width:320px">${esc(T("Tema på den här skärmen"))}<select data-scr="${i}" data-k="theme"><option value="">${esc(T("Som under Utseende"))}</option>${this._themes().map(([v, name]) => `<option value="${v}" ${sc.theme === v ? "selected" : ""}>${esc(T(name))}</option>`).join("")}</select></label>
        <label class="check"><input type="checkbox" data-scr="${i}" data-k="split" ${sc.split !== false ? "checked" : ""}>${esc(T("Dela skärmen när två saker ska visas samtidigt"))} <span class="muted">${esc(T("(t.ex. en rutin och en rutin utan tid – den som började först till vänster)"))}</span></label>
        ${page ? "" : `${c("turn_off", sc.type === "pi" || sc.type === "local" ? "Stäng av när rutinen är klar (efter visningstiden)" : "Stäng av när rutinen är klar (om tv:n var avstängd innan)")}
        <div class="actions">
          ${sc.type === "pi" ? `<button class="btn" data-act="scr" data-a="test" data-i="${i}">${esc(T("Testa anslutning"))}</button>` : ""}
          <button class="btn" data-act="scr" data-a="on" data-i="${i}">${esc(T("Slå på och visa sidan"))}</button>
          <button class="btn" data-act="scr" data-a="off" data-i="${i}">${esc(T("Stäng av"))}</button>
        </div>`}
        ${this._seenHtml(sc)}
        ${st?.doing ? `<p class="muted" style="margin-bottom:0">⏳ ${esc(T(DOING[st.doing] || "Arbetar …"))}</p>` : ""}
        ${st?.at ? `<p class="${st.ok ? "ok" : "err"}" style="margin-bottom:0">${esc(T("Senast"))} ${esc(new Date(st.at).toLocaleString(LANG === "sv" ? "sv-SE" : undefined, { dateStyle: "short", timeStyle: "short" }))}: ${esc(st.text)}</p>` : ""}
      </div>`;
    }).join("");
    const srv = this._data.server || {};
    return `<div class="card" id="screens"><h2>${esc(T("Skärmar"))}</h2>
      <p class="muted">${esc(T("Varje skärm har en egen sida. Tv-apparater och Raspberry Pi slås på och öppnar sidan när något ska visas; webbsidor och https-sidor öppnar du själv. Glöm inte att spara inställningarna."))}</p>
      ${srv.running ? "" : `<p class="err">${esc(T("Webbservern är inte igång."))} ${srv.error ? esc(srv.error) : ""}</p>`}
      ${items}
      <div class="actions">${this._addScreenHtml(list)}</div>
      ${list.length ? `<div class="scr" style="margin-top:14px"><b>${esc(T("Förval för rutiner"))}</b>
        <p class="muted" style="margin:4px 0 8px">${esc(T("Skärmarna som visar en rutin om inget annat är valt under rutinen (Rutiner → Skärmar)."))}</p>
        <div class="row">${list.map((sc) => `<label class="check inl2"><input type="checkbox" data-ds="${esc(sc.id)}" ${this._settings.default_screens == null || this._settings.default_screens.includes(sc.id) ? "checked" : ""}>${esc(sc.name || sc.type)}</label>`).join("")}</div></div>` : ""}
    </div>`;
  }

  /** A screen's page: its address (the whole page) and any of its other addresses (only the timeline / the current step). */
  _screenUrl(sc, view = "") {
    let u = sc.type === "https" ? this._httpsUrl(view) : this._displayUrl(view);
    if (!sc.legacy) u += (u.includes("?") ? "&" : "?") + `screen=${encodeURIComponent(sc.id)}`;  // (the old addresses of the page screens go on working)
    return u;
  }

  _screenAddressesHtml(sc, i) {
    const NAMES = { "": "Hela sidan", timeline: "Bara tidslinjen (utan klocka och stor ruta)", now: "Bara aktuellt moment (stora rutan med info)" };
    const row = (view) => {
      const u = this._screenUrl(sc, view);
      return `<div class="sublabel" style="margin-top:8px">${esc(T(NAMES[view]))}</div>
        <div class="row" style="flex-wrap:nowrap"><div class="url small" style="flex:1">${esc(u)}</div>
          <a class="btn small" href="${esc(u)}" target="_blank" rel="noreferrer" title="${esc(T("Öppna"))}">↗</a>
          <button class="btn small" data-act="copy" data-url="${esc(u)}" title="${esc(T("Kopiera adress"))}">⧉</button>
          ${view ? `<button class="icon" data-act="scrdelview" data-i="${i}" data-addr="${view}" title="${esc(T("Ta bort"))}">✕</button>` : ""}</div>
        <label class="check" style="margin-top:2px"><input type="checkbox" data-scr="${i}" data-k="noclock" value="${view || "full"}" ${(sc.no_clock || []).includes(view || "full") ? "checked" : ""}>${esc(T("Utan klocka"))}</label>`;
    };
    const views = (sc.views || []).filter((v) => NAMES[v]);
    const more = ["timeline", "now"].filter((v) => !views.includes(v));
    return `<div class="addr">${row("")}${views.map(row).join("")}
      ${more.length ? `<select data-scr="${i}" data-k="addview" class="addscr" style="margin-top:8px"><option value="">+ ${esc(T("Lägg till adress …"))}</option>
        ${more.map((v) => `<option value="${v}">${esc(T(NAMES[v]))}</option>`).join("")}</select>` : ""}</div>`;
  }

  /** One "add screen" list: every TV Home Assistant knows (integration chosen from it), and Raspberry Pi. */
  _addScreenHtml(list) {
    const TYPES = { webostv: ["webos", "LG webOS"], androidtv: ["android", "Android Debug Bridge"], androidtv_remote: ["android", "Android TV Remote"], samsungtv: ["samsung", "Samsung Smart TV"] };
    const used = new Set(list.map((x) => x.entity));
    const tvs = Object.values(this._hass.states).filter((x) => x.entity_id.startsWith("media_player.") && TYPES[this._hass.entities?.[x.entity_id]?.platform] && !used.has(x.entity_id))
      .map((x) => ({ id: x.entity_id, name: x.attributes.friendly_name || x.entity_id, platform: this._hass.entities[x.entity_id].platform,
        device: this._hass.entities[x.entity_id].device_id || x.entity_id }));
    // A TV that has more than one integration is listed once per integration, with its name after.
    const count = {};
    for (const t of tvs) { count[t.device] = (count[t.device] || 0) + 1; count[`n:${t.name}`] = (count[`n:${t.name}`] || 0) + 1; }
    const opts = tvs.sort((a, b) => a.name.localeCompare(b.name)).map((t) => {
      const twice = count[t.device] > 1 || count[`n:${t.name}`] > 1;
      return `<option value="tv:${esc(t.id)}">${esc(t.name)}${twice ? ` (${esc(TYPES[t.platform][1])})` : ""}</option>`;
    }).join("");
    return `<select data-addscreen="1" class="addscr">
      <option value="">+ ${esc(T("Lägg till skärm …"))}</option>
      ${opts ? `<optgroup label="${esc(T(this._standalone ? "Tv-apparater" : "Tv-apparater i Home Assistant"))}">${opts}</optgroup>` : ""}
      <optgroup label="${esc(T("Annat"))}">${this._standalone && !list.some((x) => x.type === "local") ? `<option value="local">${esc(T("HDMI ut (den här datorns skärm)"))}</option>` : ""}<option value="pi">Raspberry Pi (SSH)</option>
        <option value="web">${esc(T("Webbsida (öppnas i valfri webbläsare)"))}</option><option value="https">${esc(T("Https-sida (för inbäddning, t.ex. i DAKboard)"))}</option></optgroup>
    </select>
    ${opts ? "" : `<span class="muted">${esc(T(this._standalone ? "Inga fler tv-apparater. Lägg till tv:n under Inställningar → Enheter först." : "Inga fler tv-apparater hittades. Lägg till tv:n i Home Assistant först (LG webOS TV, Android TV Remote/Android Debug Bridge eller Samsung Smart TV)."))}</span>`}`;
  }

  _addScreen(value) {
    const TYPES = { webostv: "webos", androidtv: "android", androidtv_remote: "android", samsungtv: "samsung" };
    let sc;
    if (value === "local") sc = { id: uid(), type: "local", name: T("HDMI ut"), enabled: true, minutes_before: 2, turn_off: true };
    else if (value === "pi") sc = { id: uid(), type: "pi", name: "Raspberry Pi", enabled: true, minutes_before: 2, turn_off: true, host: "", port: 22, username: "pi", auth: "key", password: "", cec: true, screen_power: true };
    else if (PAGE_TYPES.includes(value)) sc = { id: uid(), type: value, name: T(SCREEN_NAMES[value]), enabled: true, minutes_before: 0, turn_off: false, clear: value === "https" };
    else {
      const entity = value.slice(3), st = this._hass.states[entity];
      sc = { id: uid(), type: TYPES[this._hass.entities?.[entity]?.platform] || "webos", name: st?.attributes.friendly_name || T("Tv"), enabled: true,
        minutes_before: 2, turn_off: true, entity, mac: "", press_ok: true, volume: null };
    }
    sc.views = [];
    (this._settings.screens ||= []).push(sc);
    (this._scrOpen ||= new Set()).add(sc.id);
    this._render();
  }

  /** What the page on the screen reported last: shown full screen or with the browser's bar, sound on. */
  _seenHtml(sc) {
    const d = this._data.screen_seen?.[sc.id];
    if (!d) return "";
    const age = Date.now() / 1000 - d.at;
    if (age > 600) return `<p class="muted" style="margin-bottom:0">${esc(T("Sidan på skärmen hördes senast av för {0} min sedan.", Math.round(age / 60)))}</p>`;
    const [ww, wh] = (d.window || "0x0").split("x").map(Number), [sw, sh] = (d.screen || "0x0").split("x").map(Number);
    const bar = sh && wh && sh - wh > 4 && !d.fullscreen ? sh - wh : 0;
    const fsText = d.fullscreen ? T("helskärm ✓") : bar ? T("inte helskärm – webbläsarens list tar ca {0} px", bar) : T("fyller skärmen");
    const tried = { "0": T("OK har inte tagits emot av sidan"), "1": T("helskärm begärd"), "2": T("webbläsaren nekade helskärm"), "3": T("webbläsaren saknar helskärm") }[d.fs_tried] || "";
    const sound = d.sound ? T("ljud på") : d.sound_blocked ? T("ljud blockerat tills OK/tryck") : T("ljud: inget spelat än");
    return `<p class="muted" style="margin-bottom:0">${esc(T("Sidan på skärmen just nu"))}: ${esc(`${ww}×${wh} ${T("av")} ${sw}×${sh}`)} · ${esc(fsText)}${tried && !d.fullscreen ? ` (${esc(tried)})` : ""} · ${esc(sound)}${d.key ? ` · ${esc(T("senaste knapp: {0}", d.key))}` : ""}</p>${d.error ? `<p class="muted" style="margin:2px 0 0">${esc(T("Senaste fel på sidan"))}: <code>${esc(d.error.replace(/^~/, ""))}</code>${d.error[0] === "~" ? ` ${esc(T("– utan detaljer, alltså inte i Bildschemas egna filer (troligen tv:ns webbläsare); sidan laddas inte om för det"))}` : ""}</p>` : ""}`;
  }

  async _loadKey() {
    this._keyLoading = true;
    try { const res = await this._ws("ssh_key"); this._data.ssh_public_key = res.key; }
    catch (err) { this._toast(errText(err), true); }
    if (this._settingsOpen) this._render();
  }

  _screenChange(t, rerender) {
    const sc = this._settings.screens[Number(t.dataset.scr)], k = t.dataset.k;
    if (!sc) return;
    if (k === "addview") {
      if (t.value) sc.views = [...(sc.views || []), t.value];
    } else if (k === "noclock") {
      const set = new Set(sc.no_clock || []);
      t.checked ? set.add(t.value) : set.delete(t.value);
      sc.no_clock = [...set];
      return;
    } else if (k === "board") {
      sc.board = t.value || null;
      if (!sc.board) sc.board_night = false;
    } else if (k === "volume_on") sc.volume = t.checked ? Math.round((this._hass.states[sc.entity]?.attributes.volume_level ?? 0.2) * 100) : null;
    else if (k === "volume") {
      sc.volume = Number(t.value);
      t.closest(".volrow")?.querySelector("output")?.replaceChildren(String(sc.volume));
      return;
    } else if (k === "off_source") sc.off_source = t.value === "__auto" ? null : t.value;
    else if (k === "theme") sc.theme = t.value || null;
    else if (t.type === "checkbox") sc[k] = t.checked;
    else sc[k] = t.value;
    if (rerender) this._render();
  }

  _screenAction(i, action) {
    const sc = this._settings.screens[i];
    if (!sc) return;
    const send = { ...sc, minutes_before: Number(sc.minutes_before) || 0, port: Number(sc.port) || 22 };
    this._toast(T("Arbetar … det kan ta upp till en minut."));
    this._ws("test_screen", { screen: send, action })
      .then((res) => this._toast(res.text || T("Klart.")))
      .catch((err) => this._toast(errText(err), true));
  }

  // ------------------------------------------------------------ actions
  _clean() {
    return this._routines.map((r) => ({
      id: r.id, name: (r.name || "").trim(), agenda: !!r.agenda,
      steps: r.steps.map((s) => ({
        id: s.id, title: s.title || "", minutes: Number(s.minutes) || 0, image: s.image || null,
        view: s.view && Object.keys(s.view).length ? s.view : null,
        ...(Number(s.still) > 0 ? { still: Number(s.still) } : {}),
        sound: this._hasOwnSound(s) ? {
          own_targets: !!s.sound.own_targets, players: s.sound.players || [], browser: !!s.sound.browser, volume: s.sound.volume ?? null,
          cues: Object.fromEntries(STEP_KINDS.map((k) => {
            const c = s.sound.cues?.[k] || { mode: "inherit" };
            return [k, { mode: c.mode || "inherit", sound: c.sound || null, text: c.text || "", seconds: Number(c.seconds) || 10 }];
          })),
        } : null,
      })),
      screens: Array.isArray(r.screens) ? r.screens : null,
      display: this._routineDisplay(r),
      ...(r.agenda ? { touch: !!r.touch, remote_users: r.remote_users || [] } : {}),
      scale: cleanScale(r.scale), scale_split: cleanScale(r.scale_split), clock_view: cleanClock(r.clock_view),
      light: r.light && (r.light.on || r.light.lights?.length || r.light.dim?.on) ? cleanRoutineLight(r.light) : null,
      sound: r.sound ? {
        players: r.sound.players || [], browser: !!r.sound.browser, volume: r.sound.volume ?? null,
        cues: Object.fromEntries(CUE_KINDS.map((k) => {
          const c = r.sound.cues?.[k] || { mode: "off" };
          return [k, { mode: c.mode || "off", sound: c.sound || null, text: c.text || "", seconds: Number(c.seconds) || 10 }];
        })),
      } : null,
    }));
  }

  async _saveRoutines() {
    if (this._routines.some((r) => !(r.name || "").trim())) { this._toast(T("Rutinen måste ha ett namn."), true); return false; }
    return this._do(async () => {
      this._apply(await this._ws("save_routines", { routines: this._clean() }), true);
      this._toast(T("Sparat.")); this._render();
      return true;
    });
  }

  /** Copies exactly the text. The clipboard API only exists on https (or localhost); on plain http
   *  (e.g. http://homeassistant.local:8123) a hidden text field is copied instead. */
  async _copy(text) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        this._toast(T("Kopierat."));
        return;
      }
    } catch (_e) { /* try the other way */ }
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.cssText = "position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;";
    document.body.appendChild(ta);
    const sel = document.getSelection();
    const before = sel && sel.rangeCount ? sel.getRangeAt(0) : null;
    ta.focus();
    ta.select();
    ta.setSelectionRange(0, text.length);  // iOS
    let ok = false;
    try { ok = document.execCommand("copy"); } catch (_e) { ok = false; }
    ta.remove();
    if (before && sel) { sel.removeAllRanges(); sel.addRange(before); }
    if (ok) this._toast(T("Kopierat."));
    else prompt(T("Kopiera adressen:"), text);
  }

  /** Unsaved, saved (when) – shown beside the button that stays at the bottom of the window. */
  _setStatusHtml() {
    if (this._savingSettings) return "";
    if (this._settingsDirty()) return `<span class="unsaved">● ${esc(T("Osparade ändringar"))}</span>`;
    return this._savedAt ? `<span class="saved">✓ ${esc(T("Sparat {0}", this._savedAt))}</span>` : `<span class="muted">${esc(T("Allt är sparat"))}</span>`;
  }

  _settingsDirty() {
    if (Object.keys(this._sysPending || {}).length || this._nightDirty) return true;
    if (!this._settings || !this._data?.settings) return false;
    try { return JSON.stringify(this._settingsPayload(this._settings)) !== JSON.stringify(this._settingsPayload(this._data.settings)); } catch (_e) { return false; }
  }

  _setStatusLater() {
    if (!this._settingsOpen) return;
    requestAnimationFrame(() => { const el = this.shadowRoot.getElementById("setstatus"); if (el) el.innerHTML = this._setStatusHtml(); });
  }

  async _saveSettings() {
    const send = this._settingsPayload(this._settings);
    this._savingSettings = true; this._render();
    await this._do(async () => {
      this._screensSaved = true;
      this._apply(await this._ws("save_settings", { settings: send }), false);
      await this._nightSave();
      await this._systemSave();
      this._savedAt = new Date().toLocaleTimeString(LANG === "sv" ? "sv-SE" : undefined, { hour: "2-digit", minute: "2-digit", second: "2-digit" });
      this._toast(T("Inställningarna är sparade."));
    });
    this._savingSettings = false; this._render();
  }

  _settingsPayload(s) {
    return { default_screens: s.default_screens ?? null, screens: (s.screens || []).map((x) => ({ ...x, minutes_before: Number(x.minutes_before) || 0, port: Number(x.port) || 22 })), idle_black: !!s.idle_black, tts_engine: s.tts_engine || null, theme: s.theme, show_seconds: !!s.show_seconds, text_size: Number(s.text_size) || 1, text_size_embedded: Number(s.text_size_embedded) || 1, text_sizes: s.text_sizes || {}, remote_pinned: s.remote_pinned || [], remote_admins: s.remote_admins || [], remote_tap_play: !!s.remote_tap_play, sound_delays: s.sound_delays || {}, show_total: !!s.show_total, dim_done: s.dim_done !== false, animate_row: s.animate_row !== false, blur_bg: s.blur_bg !== false, clock_view: cleanClock(s.clock_view), linger_minutes: Number(s.linger_minutes) || 0,
      port: Number(s.port), http: s.http !== false, https: !!s.https, https_port: Number(s.https_port) || 8125, cert_file: s.cert_file || "", key_file: s.key_file || "", require_key: !!s.require_key };
  }

  async _upload(files) {
    if (!files.length) return;
    this._uploading = true; this._render();
    let last = null;
    for (const file of files) {
      try {
        let shrunk = null;
        const moving = /^image\/(gif|webp|apng)$/i.test(file.type) || /\.(gif|webp|apng)$/i.test(file.name);
        if (!moving) shrunk = await shrink(file);
        // Home Assistant's websocket takes at most 4 MB per message: a big picture goes as a file upload instead.
        if (moving || shrunk.length > 3000000) {
          // Possibly moving: a canvas would keep only the first frame, so the file goes as it is
          // and Home Assistant keeps the animation (shrinking it only if it is very big).
          const body = new FormData();
          body.append("file", moving ? file : await (await fetch(shrunk)).blob(), file.name);
          const r = await this._hass.fetchWithAuth("/api/bildschema/upload_image", { method: "POST", body });
          let json = {};
          try { json = await r.json(); } catch (_e) { /* not json */ }
          if (!r.ok) throw new Error(json.message || `HTTP ${r.status}`);
          this._apply(await this._ws("get"), false);
          last = json.image.id;
        } else {
          const res = await this._ws("upload_image", { name: file.name.replace(/\.[^.]+$/, ""), data: shrunk });
          this._apply(res, false);
          last = res.image.id;
        }
      } catch (err) {
        this._toast(`${file.name}: ${errText(err) || T("Bilden kunde inte läsas.")}`, true);
      }
    }
    this._uploading = false;
    // A single upload goes straight onto the step.
    if (files.length === 1 && last && this._picker && this._routine) {
      setStepImage(this._routine.steps[this._picker.step], last); this._newImageView(this._routine.steps[this._picker.step]);
      this._picker = null; this._dirty = true;
    }
    this._render();
  }

  // ------------------------------------------------------------ calendar (week view of the synced calendar)
  _calEntity() { return this._settings?.calendar || ""; }
  _canWrite() { return ((this._hass.states[this._calEntity()]?.attributes.supported_features) || 0) & 1; }
  _canDelete() { return ((this._hass.states[this._calEntity()]?.attributes.supported_features) || 0) & 2; }

  /** What a click in the calendar puts in: a routine, or a board ({board} with its title as name). */
  _calRoutineObj() {
    const asItem = (b) => (b && (b.title || "").trim() ? { id: `b:${b.id}`, name: b.title.trim(), board: b } : null);
    // Beside the editor, the routine or board being edited is the one to put in the calendar.
    if (this._wide && this._tab === "routines") {
      if (this._kind === "board") return asItem(this._bdCur());
      if (this._routine && this._calOk(this._routine)) return this._routine;
    }
    const list = this._routines.filter((r) => this._calOk(r)).concat(this._bdData().boards.map(asItem).filter(Boolean));
    return list.find((r) => r.id === this._calRoutine) || list[0] || null;
  }

  /** Minutes an item lasts in the calendar: a routine its steps, a board what you choose (1 h). */
  _itemMinutes(x) { return x?.board || x?.agenda ? (this._draft?.minutes || 60) : this._total(x); }

  /** Can be put in the calendar: a routine with time, or an agenda with steps. */
  _calOk(r) { return r.agenda ? r.steps.length > 0 : this._total(r) > 0; }

  _bdMatch(summary) {
    const norm = (t) => String(t || "").trim().replace(/\s+/g, " ").toLocaleLowerCase();
    const t = norm(summary);
    if (!t) return null;
    const named = this._bdData().boards.filter((b) => norm(b.title));
    return named.find((b) => norm(b.title) === t) || named.filter((b) => t.includes(norm(b.title))).sort((a, c) => c.title.length - a.title.length)[0] || null;
  }

  /** Same rule as the display: same name, or the longest routine name found in the title.
      Uses the routines as edited (not yet saved), so the end times follow while you edit. */
  _match(summary) {
    const norm = (s) => String(s || "").trim().replace(/\s+/g, " ").toLocaleLowerCase();
    const t = norm(summary);
    if (!t) return null;
    const rs = this._routines.filter((r) => this._calOk(r));  // routines with time, and agendas with steps
    return rs.find((r) => norm(r.name) === t)
      || rs.filter((r) => norm(r.name) && t.includes(norm(r.name))).sort((a, b) => b.name.length - a.name.length)[0] || null;
  }

  _calEvent(e, cal) {
    const allDay = !e.start?.dateTime;
    const s = allDay ? dateOnly(e.start.date) : new Date(e.start.dateTime);
    const calEnd = allDay ? dateOnly(e.end?.date || e.start.date) : new Date(e.end?.dateTime || e.start.dateTime);
    const main = cal === this._calEntity();
    // Only the calendar Bildschema listens to starts routines; the others are just shown.
    const routine = allDay || !main ? null : this._match(e.summary);
    const board = allDay || !main || routine ? null : this._bdMatch(e.summary);
    // A routine lasts as long as its steps; an agenda (and a board) as long as the event.
    const end = routine && !routine.agenda ? new Date(s.getTime() + this._total(routine) * 60000) : calEnd;
    return { raw: e, cal, main, color: main ? null : this._calColor(cal), summary: e.summary || "", s, end, calEnd, allDay, routine, board, recurring: !!(e.rrule || e.recurrence_id) };
  }

  /** The events of the loaded period, worked out again on every draw (routine lengths may have changed). */
  _events() { return (this._cal || []).map((x) => this._calEvent(x.raw, x.cal)); }

  _calVisible() { return !this._settingsOpen && (this._tab === "calendar" || (this._wide && this._tab === "routines")); }
  /** Every calendar keeps its own colour, whether it is shown or not (remembered in the browser). */
  _calColor(cal) {
    const map = this._prefs.calColors;
    if (map[cal] === undefined) {
      const used = new Set(Object.values(map));
      let i = 0; while (used.has(i) && i < XCOLORS.length) i++;
      map[cal] = i < XCOLORS.length ? i : Object.keys(map).length % XCOLORS.length;
      savePrefs(this._prefs);
    }
    return XCOLORS[map[cal] % XCOLORS.length];
  }

  _extraCals() { const main = this._calEntity(); return this._prefs.calExtra.filter((c) => c !== main && this._hass.states[c]); }
  _monthDays() { const first = mondayOf(this._month); return [...Array(42)].map((_, i) => addDays(first, i)); }
  _calRange() {
    if (this._prefs.calView === "month") { const d = this._monthDays(); return [d[0], addDays(d[41], 1)]; }
    return [this._week, addDays(this._week, 7)];
  }
  _calKey() { const [a, b] = this._calRange(); return [this._calEntity(), ...this._extraCals(), a.getTime(), b.getTime()].join("|"); }

  /** Redraw only the calendar when it is beside the editor (keeps the cursor in the field you type in). */
  _refreshCal() {
    const wrap = this.shadowRoot.getElementById("calwrap");
    // Not on screen (e.g. the routines tab on a phone): it is drawn fresh when it is shown.
    if (!wrap) { if (this._draft || this._openEv) this._render(); return; }
    if (this._draft || this._openEv) { this._render(); return; }
    const sc = this._wkScroll();
    wrap.innerHTML = this._calInner();
    this._afterCal(sc);
  }

  _wkScroll() { const wk = this.shadowRoot?.querySelector(".wk"); return wk ? [wk.scrollLeft, wk.scrollTop] : null; }

  _afterCal(sc) {
    if (!this._calVisible() || !this._calEntity()) return;
    if (this._calLoaded !== this._calKey() && !this._calLoading) this._loadEvents();
    const wk = this.shadowRoot.querySelector(".wk");
    if (!wk) return;
    if (this._scrollToday && this._cal) {
      // After a reload or "Today": make sure today (and the morning) is in view, also on a narrow phone.
      this._scrollToday = false;
      const td = wk.querySelector(".dh.today");
      if (td) wk.scrollLeft = Math.max(0, td.offsetLeft - 48 - (wk.clientWidth - 48 - td.offsetWidth) / 2);
      const first = this._events().filter((e) => !e.allDay && dayKey(e.s) === dayKey(new Date())).sort((a, b) => a.s - b.s)[0];
      const h = first ? first.s.getHours() : Math.max(this._h0, new Date().getHours() - 1);
      wk.scrollTop = Math.max(0, (h - this._h0) * HOUR - 10);
    } else if (sc) { wk.scrollLeft = sc[0]; wk.scrollTop = sc[1]; }
  }

  _renderCalendar() { return `<div class="card calcard" id="calwrap">${this._calInner()}</div>`; }

  _calInner() {
    const cals = Object.values(this._hass.states).filter((s) => s.entity_id.startsWith("calendar."));
    const cur = this._calEntity();
    const name = (c) => this._hass.states[c]?.attributes.friendly_name || c;
    const opts = [`<option value="">${esc(T("– ingen –"))}</option>`]
      .concat(cals.map((c) => `<option value="${esc(c.entity_id)}" ${c.entity_id === cur ? "selected" : ""}>${esc(name(c.entity_id))}</option>`)).join("");
    const others = cur ? cals.filter((c) => c.entity_id !== cur) : [];
    const extras = others.length ? `<div class="xcals"><div class="sublabel" style="margin:0 0 2px">${esc(T("Visa även"))}</div>${others.map((c) => {
        const on = this._prefs.calExtra.includes(c.entity_id);
        return `<label class="xcal ${on ? "on" : ""}"><input type="checkbox" data-xcal="${esc(c.entity_id)}" ${on ? "checked" : ""}>${esc(name(c.entity_id))}<i style="background:${this._calColor(c.entity_id)}"></i></label>`;
      }).join("")}</div>` : "";
    const head = `<div class="calhead"><div><h2 style="margin:0 0 8px">${esc(T("Kalender"))}</h2>
        ${cals.length ? `<label class="field" style="margin:0">${esc(T("Styr skärmarna"))}<select data-f="calendar">${opts}</select></label>` : ""}
        ${cur ? `<div class="legend"><span><i class="lg yes"></i>${esc(T("startar en rutin"))}</span><span><i class="lg bd"></i>${esc(T("visar en tavla"))}</span><span><i class="lg no"></i>${esc(T("övriga händelser"))}</span></div>` : ""}</div>
        ${extras}</div>
        ${cals.length ? "" : `<p class="muted">${esc(T(this._standalone ? "Inga kalendrar ännu. Lägg till en under Inställningar → Kalendrar." : "Inga kalendrar hittades. Lägg till t.ex. Google Kalender under Inställningar → Enheter och tjänster."))}</p>`}`;
    const about = `<p class="muted" style="margin:6px 0 0">${esc(T("Händelser med samma namn som en rutin visar den rutinen. Rutinen startar när händelsen börjar och momentens längd bestämmer när den slutar. Heldagshändelser används inte."))}</p>`;
    if (!cur) return head + about;

    const loc = LANG === "sv" ? "sv-SE" : "en-GB";
    const month = this._prefs.calView === "month";
    const rsel = this._calRoutineObj();
    const bItems = this._bdData().boards.filter((b) => (b.title || "").trim());
    const routineOpts = this._wide && this._tab === "routines" ? "" : `<optgroup label="${esc(T("Rutiner"))}">${this._routines.filter((r) => !r.agenda && this._total(r) > 0)
      .map((r) => `<option value="${r.id}" ${rsel?.id === r.id ? "selected" : ""}>${esc(r.name)} (${esc(dur(this._total(r)))})</option>`).join("")}</optgroup>`
      + (this._routines.some((r) => r.agenda && r.steps.length) ? `<optgroup label="${esc(T("Rutiner utan tid"))}">${this._routines.filter((r) => r.agenda && r.steps.length)
      .map((r) => `<option value="${r.id}" ${rsel?.id === r.id ? "selected" : ""}>${esc(r.name)}</option>`).join("")}</optgroup>` : "")
      + (bItems.length ? `<optgroup label="${esc(T("Tavlor"))}">${bItems.map((b) => `<option value="b:${b.id}" ${rsel?.id === `b:${b.id}` ? "selected" : ""}>${esc(b.title)}</option>`).join("")}</optgroup>` : "");
    let range;
    if (month) range = this._month.toLocaleDateString(loc, { month: "long", year: "numeric" });
    else {
      const d6 = addDays(this._week, 6);
      range = `${this._week.toLocaleDateString(loc, { day: "numeric", month: "short" })} – ${d6.toLocaleDateString(loc, { day: "numeric", month: "short", year: "numeric" })} · ${T("v.")} ${isoWeek(this._week)}`;
    }
    const status = this._calErr ? `<p class="err">${esc(this._calErr)}</p>` : this._calXErr ? `<p class="err" style="font-size:13px">${esc(this._calXErr)}</p>` : "";
    const writeHint = !this._canWrite()
      ? `<p class="err">${esc(T("Kalendern går inte att lägga in händelser i från Home Assistant. För Google Kalender: ge integrationen läs- och skrivbehörighet."))}</p>`
      : rsel ? `<p class="muted" style="margin:6px 0 0">${esc(month ? T("Klicka på en dag för att lägga in {0}.", rsel.name) : rsel.board || rsel.agenda ? T("Klicka i kalendern för att lägga in {0} och välj hur länge den ska visas.", rsel.name) : T("Klicka i kalendern för att lägga in {0} – du ser direkt när den slutar.", rsel.name))}</p>`
      : `<p class="muted" style="margin:6px 0 0">${esc(this._kind === "board" ? T("Ge tavlan ett namn först.") : T("Skapa en rutin med moment först."))}</p>`;
    return `${head}
        <div class="row calbar">
          <button class="btn" data-act="wkprev" title="${esc(month ? T("Förra månaden") : T("Förra veckan"))}">◀</button>
          <button class="btn" data-act="wktoday">${esc(T("Idag"))}</button>
          <button class="btn" data-act="wknext" title="${esc(month ? T("Nästa månad") : T("Nästa vecka"))}">▶</button>
          <span class="wkname">${esc(range)}</span>
          <span style="flex:1"></span>
          <span class="seg"><button class="${month ? "" : "on"}" data-act="calview" data-v="week">${esc(T("Vecka"))}</button><button class="${month ? "on" : ""}" data-act="calview" data-v="month">${esc(T("Månad"))}</button></span>
          ${routineOpts ? `<label class="inl">${esc(T("Lägg in"))} <select data-c="routine">${routineOpts}</select></label>` : ""}
        </div>
        ${writeHint}${status}
        ${!this._cal ? `<p class="muted">…</p>` : month ? this._monthHtml(loc) : this._weekHtml(loc)}
        ${this._wide && this._tab === "routines" ? "" : about}`;
  }

  _evCls(e) {
    const sel = this._wide && this._tab === "routines" && (this._kind === "board" ? e.board && e.board.id === this._bdSel : e.routine && e.routine.id === this._sel);
    return `cev ${e.main ? (e.routine ? "yes" : e.board ? "bd" : "no") : "x"}${sel ? " sel" : ""}`;
  }
  _evStyle(e) { return e.color ? `--c:${e.color};` : ""; }

  _weekHtml(loc) {
    const days = [...Array(7)].map((_, i) => addDays(this._week, i));
    const evs = this._events();
    const timed = evs.filter((e) => !e.allDay);
    let h0 = 6, h1 = 22;
    for (const e of timed) { h0 = Math.min(h0, e.s.getHours()); h1 = Math.max(h1, Math.min(24, e.end.getHours() + (e.end.getMinutes() ? 1 : 0) + (dayKey(e.end) !== dayKey(e.s) ? 24 : 0))); }
    h1 = Math.min(24, h1);
    this._h0 = h0; this._h1 = h1;
    const today = dayKey(new Date());
    const hdr = days.map((d) => `<div class="dh ${dayKey(d) === today ? "today" : ""}">${esc(d.toLocaleDateString(loc, { weekday: "short" }))} <b>${d.getDate()}</b></div>`).join("");
    const allDayRow = evs.some((e) => e.allDay) ? `<div class="adrow"><div class="hl"></div>${days.map((d) => `<div class="ad">${
      evs.filter((e) => e.allDay && e.s <= d && e.calEnd > d).map((e) => `<div class="${e.main ? "cev no" : "cev x"}" style="${this._evStyle(e)}" data-act="openev" data-ev="${evs.indexOf(e)}">${esc(e.summary)}</div>`).join("")}</div>`).join("")}</div>` : "";
    const hours = [...Array(h1 - h0)].map((_, i) => `<div class="hr" style="top:${i * HOUR}px">${String(h0 + i).padStart(2, "0")}:00</div>`).join("");
    const cols = days.map((d, di) => {
      const mine = timed.filter((e) => dayKey(e.s) === dayKey(d)).sort((a, b) => a.s - b.s);
      layoutLanes(mine);
      const blocks = mine.map((e) => {
        const top = ((e.s.getHours() - h0) * 60 + e.s.getMinutes()) / 60 * HOUR;
        const mins = Math.max(15, (e.end - e.s) / 60000);
        const h = Math.min(mins / 60 * HOUR, (h1 - h0) * HOUR - top);
        const w = 100 / e.lanes;
        return `<div class="${this._evCls(e)}" data-act="openev" data-ev="${evs.indexOf(e)}"
          style="${this._evStyle(e)}top:${top}px;height:${h - 2}px;left:calc(${e.lane * w}% + 2px);width:calc(${w}% - 4px)">
          <b>${esc(hm(e.s))}–${esc(hm(e.end))}</b> ${e.recurring ? "↻ " : ""}${esc(e.summary)}</div>`;
      }).join("");
      const now = new Date();
      const nowLine = dayKey(d) === today && now.getHours() >= h0 && now.getHours() < h1
        ? `<div class="nowline" style="top:${((now.getHours() - h0) * 60 + now.getMinutes()) / 60 * HOUR}px"></div>` : "";
      return `<div class="day ${dayKey(d) === today ? "today" : ""}" data-day="${di}">${blocks}${nowLine}<div class="ghost"></div></div>`;
    }).join("");
    return `<div class="wk" style="--hour:${HOUR}px">
          <div class="wkhead"><div class="dhrow"><div class="hl"></div>${hdr}</div>
          ${allDayRow}</div>
          <div class="wkbody"><div class="hl" style="height:${(h1 - h0) * HOUR}px">${hours}</div>${cols}</div>
        </div>`;
  }

  _monthHtml(loc) {
    const days = this._monthDays(), evs = this._events(), today = dayKey(new Date());
    const MAX = this._mobile ? 2 : 4;
    const hdr = `<div class="mh mwn">${esc(T("v."))}</div>` + days.slice(0, 7).map((d) => `<div class="mh">${esc(d.toLocaleDateString(loc, { weekday: this._mobile ? "narrow" : "short" }))}</div>`).join("");
    const cells = days.map((d, i) => {
      const mine = evs.filter((e) => (e.allDay ? e.s <= d && e.calEnd > d : dayKey(e.s) === dayKey(d)))
        .sort((a, b) => (b.allDay - a.allDay) || (a.s - b.s));
      const shown = mine.slice(0, mine.length > MAX ? MAX - 1 : MAX);
      const more = mine.length - shown.length;
      const items = shown.map((e) => `<div class="m${this._evCls(e)}" style="${this._evStyle(e)}" data-act="openev" data-ev="${evs.indexOf(e)}" title="${esc(e.allDay ? e.summary : `${hm(e.s)}–${hm(e.end)} ${e.summary}`)}">${
          e.allDay ? "" : `<b>${esc(hm(e.s))}${e.routine ? `–${esc(hm(e.end))}` : ""}</b> `}${esc(e.summary)}</div>`).join("");
      const wn = i % 7 === 0 ? `<button class="mwn" data-act="mweek" data-i="${i}" title="${esc(T("Visa vecka {0}", isoWeek(d)))}">${isoWeek(d)}</button>` : "";
      return `${wn}<div class="mday ${sameMonth(d, this._month) ? "" : "out"} ${dayKey(d) === today ? "today" : ""}" data-i="${i}">
        <div class="mnum">${d.getDate() === 1 ? esc(d.toLocaleDateString(loc, { day: "numeric", month: "short" })) : d.getDate()}</div>${items}
        ${more > 0 ? `<button class="mmore" data-act="mweek" data-i="${i}">${esc(T("+{0} till", more))}</button>` : ""}</div>`;
    }).join("");
    return `<div class="mon"><div class="mgrid">${hdr}${cells}</div></div>`;
  }

  _renderCalModal() {
    if (this._draft) {
      const r = this._calRoutineObj();
      if (!r) return "";
      const s = this._draft.start, end = new Date(s.getTime() + this._itemMinutes(r) * 60000);
      const loc = LANG === "sv" ? "sv-SE" : "en-GB";
      return `<div class="modal" data-act="closecal"><div class="card" data-stop="1" style="width:min(460px,100%)">
        <h2>${esc(T("Lägg in i kalendern"))}</h2>
        <p style="font-size:18px;margin:4px 0"><b>${esc(r.name)}</b></p>
        <p class="muted" style="margin:0 0 12px">${esc(s.toLocaleDateString(loc, { weekday: "long", day: "numeric", month: "long" }))}</p>
        <div class="row">
          <label class="field">${esc(T("Starttid"))}<input type="time" data-c="dstart" value="${hm(s)}" step="300"></label>
          ${r.board || r.agenda ? `<label class="field">${esc(T("Sluttid"))}<input type="time" data-c="dendin" value="${hm(end)}" step="300"></label>`
            : `<div class="endbox"><div class="muted" style="font-size:13px">${esc(T("Slutar"))}</div><div id="dend">${esc(hm(end))}</div></div>`}
          <div class="muted" style="padding-top:14px" id="ddur">(${esc(dur(this._itemMinutes(r)))})</div>
        </div>
        ${this._repeatHtml(s)}
        ${!this._standalone && this._hass.entities?.[this._calEntity()]?.platform === "google" ? `<p class="muted" style="font-size:13px">${esc(T("Google lägger till kalenderns standardaviseringar (t.ex. 10 minuter innan) på nya händelser – Home Assistant kan inte välja bort dem. Vill du inte ha några: öppna Google Kalender → Inställningar → välj kalendern under \"Inställningar för mina kalendrar\" → ta bort aviseringarna under \"Händelseaviseringar\"."))}</p>` : ""}
        <div class="actions"><button class="btn primary" data-act="createev">${esc(T("Lägg in"))}</button><button class="btn" data-act="closecal">${esc(T("Avbryt"))}</button></div>
      </div></div>`;
    }
    if (this._openEv) {
      const e = this._openEv;
      const loc = LANG === "sv" ? "sv-SE" : "en-GB";
      const canDel = e.main && this._canDelete() && e.raw.uid;
      const diff = e.routine && Math.abs(e.calEnd - e.end) > 60000
        ? `<p class="muted">${esc(T("I kalendern slutar händelsen {0}, men skärmen följer rutinens längd.", hm(e.calEnd)))}</p>` : "";
      return `<div class="modal" data-act="closecal"><div class="card" data-stop="1" style="width:min(460px,100%)">
        <h2>${e.recurring ? "↻ " : ""}${esc(e.summary)}</h2>
        <p style="margin:4px 0">${esc(e.s.toLocaleDateString(loc, { weekday: "long", day: "numeric", month: "long" }))}${e.allDay ? "" : ` · <b>${esc(hm(e.s))}–${esc(hm(e.end))}</b>`}</p>
        <p>${e.board ? `<span class="badge ok" style="border-left:4px solid #00897b">${esc(T("Visar tavlan {0}", e.board.title))}</span>` : !e.main ? `<span class="badge no" style="border-left:4px solid ${e.color}">${esc(T("Från {0} – visas bara, styr inte skärmarna", this._hass.states[e.cal]?.attributes.friendly_name || e.cal))}</span>` : e.allDay ? `<span class="badge no">${esc(T("heldag – används inte"))}</span>` : e.routine
          ? `<span class="badge ok">✓ ${esc(e.routine.name)} · ${esc(e.routine.agenda ? T("rutin utan tid") : dur(this._total(e.routine)))}</span>` : `<span class="badge no">${esc(T("ingen rutin heter så"))}</span>`}</p>
        ${e.raw.rrule ? `<p class="muted">↻ ${esc(describeRrule(e.raw.rrule))}</p>` : ""}
        ${diff}
        ${canDel && !e.allDay ? this._moveHtml(e) : ""}
        <div class="actions">
          ${canDel ? (e.recurring
            ? `<button class="btn danger" data-act="delev" data-range="">${esc(T("Ta bort denna"))}</button><button class="btn danger" data-act="delev" data-range="THISANDFUTURE">${esc(T("Ta bort denna och kommande"))}</button>`
            : `<button class="btn danger" data-act="delev" data-range="">${esc(T("Ta bort"))}</button>`) : ""}
          <span style="flex:1"></span><button class="btn" data-act="closecal">${esc(T("Stäng"))}</button></div>
      </div></div>`;
    }
    return "";
  }

  /** Change the time of an event (Home Assistant's Google integration can't change one: it is created at the new
      time and the old one removed – the same in both versions). */
  _moveHtml(e) {
    const iso = `${e.s.getFullYear()}-${pad2(e.s.getMonth() + 1)}-${pad2(e.s.getDate())}`;
    const counted = /(^|;)COUNT=/.test(String(e.raw.rrule || ""));
    return `<div class="sublabel">${esc(T("Ändra tid"))}</div>
      <div class="row" style="align-items:flex-end">
        <label class="field">${esc(T("Datum"))}<input type="date" data-mv="date" value="${iso}"></label>
        <label class="field">${esc(T("Starttid"))}<input type="time" data-mv="time" value="${hm(e.s)}" step="300"></label>
      </div>
      <div class="actions" style="margin-top:0">${e.recurring
        ? `<button class="btn" data-act="moveev" data-range="">${esc(T("Flytta denna"))}</button>${counted ? "" : `<button class="btn" data-act="moveev" data-range="THISANDFUTURE">${esc(T("Flytta denna och kommande"))}</button>`}`
        : `<button class="btn" data-act="moveev" data-range="">${esc(T("Flytta"))}</button>`}</div>`;
  }

  async _moveEvent(range) {
    const e = this._openEv;
    if (!e?.raw.uid) return;
    const date = this.shadowRoot.querySelector('[data-mv="date"]')?.value, time = this.shadowRoot.querySelector('[data-mv="time"]')?.value;
    if (!date || !time) return;
    const start = new Date(`${date}T${time}`), length = Math.max(60000, e.calEnd - e.s);
    if (Number.isNaN(start.getTime())) return;
    const event = { summary: e.raw.summary || e.summary, dtstart: isoLocal(start), dtend: isoLocal(new Date(start.getTime() + length)) };
    if (e.raw.description) event.description = e.raw.description;
    if (e.raw.location) event.location = e.raw.location;
    if (range === "THISANDFUTURE" && e.raw.rrule) event.rrule = String(e.raw.rrule).replace(/^RRULE:/, "");
    const del = { type: "calendar/event/delete", entity_id: this._calEntity(), uid: e.raw.uid };
    if (e.raw.recurrence_id) del.recurrence_id = e.raw.recurrence_id;
    if (range) del.recurrence_range = range;
    this._do(async () => {
      // First the new one, then the old one goes: if something fails, nothing is lost.
      await this._hass.callWS({ type: "calendar/event/create", entity_id: this._calEntity(), event });
      await this._hass.callWS(del);
      this._openEv = null;
      this._toast(T("Flyttad."));
      this._cal = null; this._calLoaded = null;
      this._render();
    });
  }

  _repeatHtml(start) {
    const rep = this._rep;
    const day = DAYS[(start.getDay() + 6) % 7];
    const opts = [["none", T("Upprepas inte")], ["daily", T("Varje dag")], ["weekdays", T("Varje vardag (mån–fre)")],
      ["weekly", T("Varje vecka på {0}", dayName(day))], ["biweekly", T("Varannan vecka på {0}", dayName(day))],
      ["monthly", T("Varje månad den {0}", start.getDate())], ["custom", T("Anpassad …")]];
    let html = `<label class="field">${esc(T("Upprepa"))}<select data-r="mode">${opts.map(([v, l]) => `<option value="${v}" ${rep.mode === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></label>`;
    if (rep.mode === "custom") {
      html += `<div class="row" style="margin:-4px 0 10px">${esc(T("Var"))}
        <input type="number" min="1" max="99" data-r="interval" value="${rep.interval}" style="width:70px">${LANG === "sv" ? ":e" : ""}
        <select data-r="freq">${[["DAILY", T("dag ")], ["WEEKLY", T("vecka ")], ["MONTHLY", T("månad ")]].map(([v, l]) => `<option value="${v}" ${rep.freq === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select></div>`;
      if (rep.freq === "WEEKLY") {
        html += `<div class="row daypick">${DAYS.map((d) => `<label><input type="checkbox" data-r="day" value="${d}" ${rep.days.includes(d) ? "checked" : ""}>${esc(dayName(d))}</label>`).join("")}</div>`;
      }
    }
    if (rep.mode !== "none") {
      html += `<div class="row" style="margin-bottom:10px">${esc(T("Slutar"))}
        <select data-r="end">${[["never", T("aldrig")], ["until", T("ett visst datum")], ["count", T("efter antal gånger")]].map(([v, l]) => `<option value="${v}" ${rep.end === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>
        ${rep.end === "until" ? `<input type="date" data-r="until" value="${esc(rep.until)}">` : ""}
        ${rep.end === "count" ? `<input type="number" min="1" max="999" data-r="count" value="${rep.count}" style="width:80px">` : ""}</div>`;
    }
    return html;
  }

  /** The RRULE for the chosen repeat (empty = no repeat). */
  _rrule(start) {
    const rep = this._rep, day = DAYS[(start.getDay() + 6) % 7];
    let r = "";
    switch (rep.mode) {
      case "none": return "";
      case "daily": r = "FREQ=DAILY"; break;
      case "weekdays": r = "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR"; break;
      case "weekly": r = `FREQ=WEEKLY;BYDAY=${day}`; break;
      case "biweekly": r = `FREQ=WEEKLY;INTERVAL=2;BYDAY=${day}`; break;
      case "monthly": r = `FREQ=MONTHLY;BYMONTHDAY=${start.getDate()}`; break;
      case "custom":
        r = `FREQ=${rep.freq}` + (rep.interval > 1 ? `;INTERVAL=${rep.interval}` : "");
        if (rep.freq === "WEEKLY") r += `;BYDAY=${(rep.days.length ? rep.days : [day]).join(",")}`;
        if (rep.freq === "MONTHLY") r += `;BYMONTHDAY=${start.getDate()}`;
        break;
    }
    if (rep.end === "until" && rep.until) {
      const [y, m, d] = rep.until.split("-").map(Number);
      r += `;UNTIL=${new Date(y, m - 1, d, 23, 59, 59).toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "")}`;
    } else if (rep.end === "count") r += `;COUNT=${rep.count}`;
    return r;
  }

  /** Time under the pointer in a day column, snapped to 15 minutes. */
  _slot(dayEl, clientY) {
    const rect = dayEl.getBoundingClientRect();
    const mins = Math.max(0, Math.min((this._h1 - this._h0) * 60 - 15, Math.floor(((clientY - rect.top) / HOUR) * 60 / 15) * 15));
    const d = addDays(this._week, Number(dayEl.dataset.day));
    d.setHours(this._h0, 0, 0, 0);
    return { start: new Date(d.getTime() + mins * 60000), top: mins / 60 * HOUR };
  }

  _hover(e) {
    if (!e.target?.closest) return;  // e.g. the pointer left the window
    const day = e.target.closest(".day");
    for (const g of this.shadowRoot.querySelectorAll(".ghost.on")) if (!day || g.parentElement !== day) g.classList.remove("on");
    if (!day || e.target.closest(".cev") || !this._canWrite()) return;
    const r = this._calRoutineObj();
    if (!r) return;
    const { start, top } = this._slot(day, e.clientY);
    const end = new Date(start.getTime() + this._itemMinutes(r) * 60000);
    const g = day.querySelector(".ghost");
    g.classList.add("on");
    g.style.top = `${top}px`;
    g.style.height = `${Math.max(12, this._itemMinutes(r) / 60 * HOUR - 2)}px`;
    g.textContent = `${hm(start)}–${hm(end)} ${r.name}`;
  }

  async _loadEvents() {
    const cal = this._calEntity();
    if (!cal) return;
    const key = this._calKey();
    const [start, end] = this._calRange();
    const q = `?start=${encodeURIComponent(start.toISOString())}&end=${encodeURIComponent(end.toISOString())}`;
    const list = [cal, ...this._extraCals()];
    this._calLoading = true;
    const res = await Promise.allSettled(list.map((c) => this._hass.callApi("GET", `calendars/${c}${q}`)));
    this._calLoading = false;
    if (key !== this._calKey()) { if (this._calVisible()) this._afterCal(null); return; } // moved on meanwhile: fetch again
    const out = [], bad = [];
    res.forEach((r, i) => {
      if (r.status === "fulfilled") out.push(...r.value.map((raw) => ({ raw, cal: list[i] })));
      else if (i === 0) this._calErr = errText(r.reason);
      else bad.push(this._hass.states[list[i]]?.attributes.friendly_name || list[i]);
    });
    if (res[0].status === "fulfilled") this._calErr = null;
    this._calXErr = bad.length ? T("Kunde inte läsa: {0}", bad.join(", ")) : null;
    this._cal = out;
    this._calLoaded = key;
    if (this._calVisible() && !this._draft && !this._openEv) this._refreshCal();
  }

  async _createEvent() {
    const r = this._calRoutineObj();
    if (!r || !this._draft) return;
    const s = this._draft.start, end = new Date(s.getTime() + this._itemMinutes(r) * 60000);
    const event = { summary: r.name, dtstart: isoLocal(s), dtend: isoLocal(end) };
    const rrule = this._rrule(s);
    if (rrule) event.rrule = rrule;
    this._do(async () => {
      await this._hass.callWS({ type: "calendar/event/create", entity_id: this._calEntity(), event });
      this._draft = null;
      this._toast(T("Händelsen är inlagd."));
      this._cal = null; this._calLoaded = null;
      this._render();
    });
  }

  async _deleteEvent(range) {
    const e = this._openEv;
    if (!e?.raw.uid) return;
    const msg = { type: "calendar/event/delete", entity_id: this._calEntity(), uid: e.raw.uid };
    if (e.raw.recurrence_id) msg.recurrence_id = e.raw.recurrence_id;
    if (range) msg.recurrence_range = range;
    this._do(async () => {
      await this._hass.callWS(msg);
      this._openEv = null;
      this._toast(T("Borttagen."));
      this._cal = null; this._calLoaded = null;
      this._render();
    });
  }
}

/* ---------------------------------------------------------------- calendar helpers */
const DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];
const DAY_SV = { MO: "mån", TU: "tis", WE: "ons", TH: "tors", FR: "fre", SA: "lör", SU: "sön" };
const DAY_EN = { MO: "Mon", TU: "Tue", WE: "Wed", TH: "Thu", FR: "Fri", SA: "Sat", SU: "Sun" };
const dayName = (d) => (LANG === "sv" ? DAY_SV : DAY_EN)[d] || d;
/** A short human text for an RRULE, e.g. "varannan vecka på tis". */
function describeRrule(rule) {
  const p = Object.fromEntries(String(rule).replace(/^RRULE:/, "").split(";").map((x) => x.split("=")));
  const n = Number(p.INTERVAL || 1);
  const unit = { DAILY: ["dag", "dagar"], WEEKLY: ["vecka", "veckor"], MONTHLY: ["månad", "månader"], YEARLY: ["år", "år"] }[p.FREQ] || [p.FREQ, p.FREQ];
  let text;
  if (n === 1) text = T("varje {0}", T(unit[0]));
  else if (n === 2) text = T("varannan {0}", T(unit[0]));
  else text = T("var {0}:e {1}", n, T(unit[0]));
  if (p.BYDAY) text += " " + T("på {0}", p.BYDAY.split(",").map(dayName).join(", "));
  if (p.BYMONTHDAY) text += " " + T("den {0}", p.BYMONTHDAY);
  if (p.COUNT) text += ", " + T("{0} gånger", p.COUNT);
  if (p.UNTIL) {
    const u = p.UNTIL;
    text += ", " + T("till {0}", `${u.slice(0, 4)}-${u.slice(4, 6)}-${u.slice(6, 8)}`);
  }
  return text;
}
const HOUR = 54; // px per hour in the week view
const pad2 = (n) => String(n).padStart(2, "0");
const hm = (d) => `${pad2(d.getHours())}:${pad2(d.getMinutes())}`;
const dayKey = (d) => `${d.getFullYear()}-${d.getMonth()}-${d.getDate()}`;
const dateOnly = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
function addDays(d, n) { const x = new Date(d); x.setDate(x.getDate() + n); return x; }
function monthOf(d) { return new Date(d.getFullYear(), d.getMonth(), 1); }
const sameMonth = (a, b) => a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth();
/** Colours of the extra calendars, in the order they were turned on. */
const XCOLORS = ["#8e24aa", "#f4511e", "#0b8043", "#3f51b5", "#d81b60", "#795548", "#039be5", "#7cb342"];
// The calendar beside the routine editor only when both fit (list + editor ~1000 px, calendar ~700 px).
const EDITOR_PX = 380;  // the editor's least width beside the calendar
const CAL_PX = 290;  // the calendar's least width
/** Screen types (the server's SCREEN_TYPES): names. Pages ("web", "https") are only an address – nothing to turn on. */
const SCREEN_NAMES = { webos: "LG webOS", android: "Android TV", samsung: "Samsung", pi: "Raspberry Pi", local: "Den här datorn", web: "Webbsida", https: "Https-sida" };
const DOING = { on: "Slår på …", end: "Återställer …", off: "Stänger av …" };
const PAGE_TYPES = ["web", "https"];
const BOARD_NAMES = { highscore: "Highscore", checklist: "Checklista", progress: "Läxor", photos: "Fotovisare", web: "Webbsida", split: "Delad skärm", aquarium: "Akvarium" };
const BOARD_ICONS = { highscore: "🏆", checklist: "☑️", progress: "📚", photos: "🖼️", web: "🌐", split: "◫", aquarium: "🐠" };
const FISH_KINDS = [["tetra", "Stimfisk"], ["angel", "Skalär"], ["guppy", "Guppy"], ["discus", "Diskus"], ["sword", "Svärdbärare"], ["eel", "Ål"], ["catfish", "Mal"], ["crayfish", "Kräfta"]];
const FISH_PALETTE = ["#e53935", "#ff7043", "#ffa726", "#ffd54f", "#fff176", "#9ccc65", "#43a047", "#1b5e20", "#26a69a", "#4fc3f7", "#1e88e5", "#283593",
  "#7e57c2", "#ab47bc", "#ec407a", "#f8bbd0", "#a1887f", "#6d4c41", "#4a3322", "#241810", "#000000", "#616161", "#bdbdbd", "#ffffff"];
const FISH_PATTERNS = ["Enfärgad", "Ränder", "Längsrand", "Prickar", "Fläckar", "Toning", "Tigerränder", "Kantade fenor"];
const AQ_DEFAULTS = { feed: 20, chase: "some", pump: "left", pump_text: "date", pump_label: "", cap: true, shoe: true, castle: true, bun: true, diver: true, corals: true, stones: true, plants: "normal", water: 195, lamp: true, grow_weeks: 3, max_visible: 12, max_fish: 20, xmas: false, santa_hat: false, quality: "auto", eel_speed: "normal", catfish_speed: "normal", algae: "normal" };
/** Random looks for a fish (like the server's): body, pattern and fins that go together. */
function randomFishLooks() {
  const hex = (h, s, l) => { h = ((h % 1) + 1) % 1; const f = (n) => { const k = (n + h * 12) % 12, a = s * Math.min(l, 1 - l); return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, "0"); }; return `#${f(0)}${f(8)}${f(4)}`; };
  const r = Math.random, h = r(), pick = r();
  const c1 = hex(h, 0.55 + r() * 0.4, 0.42 + r() * 0.2);
  const c2 = pick < 0.15 ? (r() < 0.5 ? "#141414" : "#f2f2f2") : pick < 0.55 ? hex(h + 0.5 + (r() - 0.5) * 0.16, 0.6 + r() * 0.4, 0.35 + r() * 0.25) : hex(h + (r() < 0.5 ? -1 : 1) * (0.08 + r() * 0.12), 0.6 + r() * 0.4, 0.3 + r() * 0.35);
  const c3 = r() < 0.6 ? hex(h + (r() - 0.5) * 0.2, 0.5 + r() * 0.5, 0.5 + r() * 0.25) : c2;
  return { pattern: Math.floor(r() * 8), c1, c2, c3 };
}
/** The colour of a white of k kelvin (approximate), as CSS. */
function kelvinRgb(k) {
  const t = Math.max(1000, Math.min(40000, k)) / 100;
  const r = t <= 66 ? 255 : 329.698727446 * (t - 60) ** -0.1332047592;
  const g = t <= 66 ? 99.4708025861 * Math.log(t) - 161.1195681661 : 288.1221695283 * (t - 60) ** -0.0755148492;
  const b = t >= 66 ? 255 : t <= 19 ? 0 : 138.5177312231 * Math.log(t - 10) - 305.0447927307;
  return [r, g, b].map((x) => Math.round(Math.max(0, Math.min(255, x))));
}
function kelvinCss(k) { return `rgb(${kelvinRgb(k).join(",")})`; }
function lightLabel(k, v) {
  if (k === "k_from") return v == null ? T("varmast") : `${v} K`;
  if (k === "k_to") return `${v} K`;
  if (k === "bri_from" || k === "bri_to") return `${v} %`;
  return `${v} min`;
}
/** The sunrise from start to end: colour (red or warm white → end white) and brightness. */
function sunbarCss(l) {
  const kf = l.k_from ?? 2000, kt = l.k_to ?? 3000, bf = (l.bri_from ?? 0) / 100, bt = (l.bri_to ?? 100) / 100;
  const end = kelvinRgb(kt), start = l.color !== false ? [255, 0, 0] : kelvinRgb(kf);
  const stops = [];
  for (let n = 0; n <= 8; n++) {
    const p = n / 8, bri = 0.12 + 0.88 * (bf + (bt - bf) * p);
    const c = l.color !== false ? start.map((a, j) => a + (end[j] - a) * p) : kelvinRgb(kf + (kt - kf) * p);
    stops.push(`rgb(${c.map((x) => Math.round(x * bri)).join(",")}) ${Math.round(p * 100)}%`);
  }
  return `background: linear-gradient(90deg, ${stops.join(", ")})`;
}
/** A classic loudspeaker with sound waves (follows the text colour). */
/** Theme names; which themes exist (and their order) comes from the server (`lists.themes`). */
const THEME_NAMES = { dark: "Mörkt", light: "Ljust", rand: "80-tal: regnbågsrand", texttv: "80-tal: text-tv",
  win95: "90-tal: Windows 95", win98: "90-tal: Windows 98 mörk", pastel: "90-tal: pastellklotter", pasteldark: "90-tal: pastellklotter mörkt" };
const TEXT_SIZES = ["Normal (som förut)", "Större", "Stor", "Störst"];
/** The steps' title column: as wide as the longest title (at least room for "Rubrik"), so short names leave no gap. */
function titleWidth(r) {
  return `${Math.max(10, ...(r?.steps || []).map((x) => (x.title || "").length)) + 3}ch`;
}
function speakerSvg() {
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9h3l5-4v14l-5-4H4z" fill="currentColor"/><path d="M15.5 9a4 4 0 0 1 0 6"/><path d="M18.5 6a8 8 0 0 1 0 12"/></svg>`;
}
function cleanRoutineLight(l) {
  const d = l.dim || {};
  return { ...cleanLight(l), off: !!l.off, dim: d.on || d.lights?.length ? {
    on: !!d.on, lights: (d.lights || []).filter((x) => /^light\.[a-z0-9_]+$/.test(x)), step: d.step || null, when: d.when === "end" ? "end" : "start",
    bri: Math.min(100, Math.max(0, Number(d.bri) || 0)), minutes: Math.min(60, Math.max(0, Number(d.minutes) || 0)) } : null };
}
function cleanLight(l) {
  const n = (v, d, lo, hi) => Math.min(hi, Math.max(lo, Number.isFinite(Number(v)) && v !== "" && v != null ? Number(v) : d));
  return { on: !!l.on, lights: (l.lights || []).filter((x) => /^light\.[a-z0-9_]+$/.test(x)), duration: n(l.duration, 30, 0, 180), offset: n(l.offset, 0, -120, 120),
    bri_from: n(l.bri_from, 0, 0, 100), bri_to: n(l.bri_to, 100, 1, 100), k_from: l.k_from == null || l.k_from === "" ? null : n(l.k_from, 2200, 1000, 10000),
    k_to: n(l.k_to, 3000, 1000, 10000), color: l.color !== false, fade: n(l.fade, 2, 0, 60) };
}
/** The text size (1–4) for a kind of thing, on screens (e = 0) or embedded (e = 1): routines the old settings,
    agendas as routines unless set, boards normal unless set. */
function textSizeOf(s, kind, e) {
  const per = (s.text_sizes || {})[kind];
  if (per) return Number(per[e]) || 1;
  return kind === "routine" || kind === "agenda" ? Number(e ? s.text_size_embedded : s.text_size) || 1 : 1;
}
/** "klockren.nu" → "https://klockren.nu" (an address without a scheme isn't a web page). */
function webUrl(u) {
  u = (u || "").trim();
  return u && !/^[a-z][a-z0-9+.-]*:/i.test(u) && !u.startsWith("/") ? `https://${u}` : u;
}
/** How much of the screen something uses: {w, h} in % (null = all of it). 0.0.111 had three steps ("size"). */
function cleanScale(s) {
  if (!s || !s.w) return null;
  const c = (v) => Math.min(100, Math.max(30, Math.round(Number(v) || 100)));
  const out = { w: c(s.w), h: c(s.h) };
  return out.w === 100 && out.h === 100 ? null : out;
}
/** Width and height as two sliders with three steps each (50, 75, 100 %). */
const snapScale = (v) => (v >= 88 ? 100 : v >= 63 ? 75 : 50);
function scaleInputs(key, v, attrs, labels = ["Bredd", "Höjd"]) {
  const sl = (d, label) => {
    const val = snapScale(Number((v && v[d]) || 100));
    return `<label class="sclrow"><span class="scllab">${esc(T(label))}</span>
      <input type="range" min="50" max="100" step="25" data-scale="${key}:${d}" ${attrs} value="${val}"><b class="sclval">${val} %</b></label>`;
  };
  return `<div class="scl">${sl("w", labels[0])}${sl("h", labels[1])}</div>`;
}
/** The "Sound" section's summary: which sounds are on, and where they play. */
function soundSummary(snd, kinds, labels) {
  const on = kinds.filter((k) => ["sound", "tts"].includes(snd.cues[k].mode)).map((k) => T(labels[k]).toLowerCase());
  const where = [...(snd.browser ? [T("skärmarnas sidor")] : []), ...(snd.players.length ? [T("{0} högtalare", snd.players.length)] : [])];
  return on.length ? `${on.join(", ")}${where.length ? " · " + where.join(", ") : ""}` : T("av");
}
/** While a pop-up window is open (framing, pictures …), the page behind it can't scroll – else a finger on the
    window often scrolled the page instead. Every element that scrolls, from `el` up through Home Assistant's own
    pages (past shadow roots), is held still and let go again when it closes. (The remote control has the same.) */
function lockScroll(el, on) {
  const held = (lockScroll.held ||= []);
  if (!on) { for (const [x, o] of held.splice(0)) x.style.overflow = o; return; }
  if (held.length) return;
  for (let x = el; x; x = x.parentElement || x.getRootNode?.().host) {
    const cs = getComputedStyle(x);
    if (x === document.documentElement || x === document.body || (/(auto|scroll)/.test(cs.overflowY) && x.scrollHeight > x.clientHeight)) {
      held.push([x, x.style.overflow]);
      x.style.overflow = "hidden";
    }
  }
}
/** The clock and the routine's name (clock_view): shown, where, how large, on top of what is shown or in a band. */
const CLOCK_BASE = { on: true, pos: "tc", size: 100, mode: "room" };
const CLOCK_POS = [["tc", "Uppe i mitten"], ["tl", "Uppe till vänster"], ["tr", "Uppe till höger"], ["bl", "Nere till vänster"], ["br", "Nere till höger"]];
function cleanClock(cv, noTitle) {
  if (!cv) return null;
  const part = (p) => ({ on: p?.on !== false, pos: CLOCK_POS.some(([k]) => k === p?.pos) ? p.pos : "tc",
    size: Math.min(200, Math.max(50, Math.round((Number(p?.size) || 100) / 10) * 10)), mode: p?.mode === "overlay" ? "overlay" : "room" });
  return noTitle ? { clock: part(cv.clock) } : { clock: part(cv.clock), title: part(cv.title) };
}
function clockSummary(cv, title) {
  const one = (p) => (p.on === false ? T("av") : `${T(CLOCK_POS.find(([k]) => k === p.pos)?.[1] || "Uppe i mitten").toLowerCase()}${p.mode === "overlay" ? `, ${T("ovanpå")}` : ""}${Number(p.size) !== 100 ? `, ${p.size} %` : ""}`);
  return `${T("Klockan")}: ${one({ ...CLOCK_BASE, ...(cv.clock || {}) })}${title ? ` · ${T("Rubriken")}: ${one({ ...CLOCK_BASE, ...(cv.title || {}) })}` : ""}`;
}
/** The rows for the clock (and the name): "as the default" or own values; `opts.base` = the default itself. */
function clockRows(cv, attrs, opts) {
  const own = !!cv || opts.base;
  const v = cv || opts.dflt;
  const row = (part, label) => {
    const p = { ...CLOCK_BASE, ...(v[part] || {}) }, dis = own ? "" : "disabled";
    const sel = (field, list) => `<select data-ck="${part}:${field}" ${attrs} ${dis}>${list.map(([k, n]) => `<option value="${k}" ${p[field] === k ? "selected" : ""}>${esc(T(n))}</option>`).join("")}</select>`;
    return `<div class="row ckrow" style="flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0">
      <label class="check inl2" style="min-width:110px"><input type="checkbox" data-ck="${part}:on" ${attrs} ${p.on ? "checked" : ""} ${dis}>${esc(T(label))}</label>
      ${sel("pos", CLOCK_POS)}${sel("mode", [["room", "Egen plats (resten krymper)"], ["overlay", "Ovanpå"]])}
      <label class="inl">${esc(T("Storlek"))} <input type="range" min="50" max="200" step="10" data-ck="${part}:size" ${attrs} value="${p.size}" ${dis}><b class="sclval">${p.size} %</b></label></div>`;
  };
  return `${opts.base ? "" : `<select data-ck="own:own" ${attrs} style="margin:4px 0">
      <option value="" ${own ? "" : "selected"}>${esc(T("Som förvalet"))}${opts.full ? ` (${esc(T("för den här sortens tavla"))})` : ""}</option>
      <option value="own" ${own ? "selected" : ""}>${esc(T("Egen inställning"))}</option></select>`}
    ${row("clock", "Klockan")}${opts.title ? row("title", "Rubriken") : ""}`;
}
/** The head of a folded section: a button with the title and a short summary of what is inside. */
function foldHead(key, title, summary, open) {
  return `<button class="collapse" data-act="fold" data-key="${key}"><span class="chev">${open ? "▾" : "▸"}</span> <b>${esc(title)}</b> <span class="muted">${esc(summary)}</span></button>`;
}
/** The section "Size" (closed until opened): on its own and as half of a split screen. */
function scaleRows(item, attrs, open) {
  const a = (k) => item[k];
  const pct = (x) => (x && x.w ? `${snapScale(x.w)} × ${snapScale(x.h || 100)} %` : T("hela skärmen"));
  const summary = `${T("ensam")}: ${pct(a("scale"))} · ${T("delad")}: ${pct(a("scale_split"))}`;
  const head = foldHead("size", T("Storlek"), summary, open);
  if (!open) return head;
  return `${head}<div style="margin:6px 0 0 4px">
    ${scaleInputs("scale", a("scale"), attrs, ["Bredd ensam", "Höjd ensam"])}
    ${scaleInputs("scale_split", a("scale_split"), attrs, ["Bredd i delad skärm", "Höjd i delad skärm"])}
    <p class="muted" style="margin:4px 0">${esc(T("100 % = hela skärmen (som förut). Mindre blir centrerat. Gäller inte på mobiler och andra små skärmar."))}</p></div>`;
}

/** What is sent for a board (the panel's own helper fields left out). */
function cleanBoard(b) {
  const out = { id: b.id, type: b.type, title: b.title || "" };
  if (b.type !== "split") out.sound = cleanEvSound(b.sound, evKinds(b));
  if (b.type !== "split") Object.assign(out, { scale: cleanScale(b.scale), scale_split: cleanScale(b.scale_split) });
  out.clock_view = cleanClock(b.clock_view, true);
  out.screens = b.screens ?? null;  // by the calendar: on these screens (null = all)
  if (b.type === "highscore") Object.assign(out, { unit: b.unit || "", order: b.order || "desc", top: Number(b.top) || 10, sep: b.sep ?? ".",
    rows: (b.rows || []).filter((r) => (r.name || "").trim()).map((r) => ({ id: r.id, name: r.name.trim(), score: Number(r.score) || 0 })) });
  if (b.type === "checklist") Object.assign(out, { reset: b.reset || "daily", reset_time: b.reset_time || "03:00", touch: b.touch !== false, remote_users: b.remote_users || [],
    items: (b.items || []).filter((x) => (x.text || "").trim()).map((x) => ({ id: x.id, text: x.text.trim(), image: x.image || null })) });
  if (b.type === "photos") Object.assign(out, { images: b.images || [], folder: b.folder || null, subfolders: b.subfolders !== false,
    seconds: Math.max(4, Number(b.seconds) || 12), kenburns: b.kenburns !== false, shuffle: !!b.shuffle });
  if (b.type === "progress") Object.assign(out, { remote_users: b.remote_users || [],
    rows: (b.rows || []).filter((r) => (r.name || "").trim()).map((r) => ({ id: r.id, name: r.name.trim(), parts: Math.min(50, Math.max(1, Number(r.parts) || 1)),
      reset_day: r.reset_day == null ? null : Number(r.reset_day), reset_time: r.reset_time || "03:00" })) });
  if (b.type === "split") Object.assign(out, { left_scale: cleanScale(b.left_scale), right_scale: cleanScale(b.right_scale),
    left: b.left || null, right: b.right || null, ratio: [30, 40, 50, 60, 70].includes(Number(b.ratio)) ? Number(b.ratio) : 50 });
  if (b.type === "aquarium") for (const [k, v] of Object.entries(AQ_DEFAULTS)) out[k] = b[k] ?? v;
  if (b.type === "web") Object.assign(out, { url: webUrl(b.url) || null, zoom: Math.min(400, Math.max(25, Number(b.zoom) || 100)),
    reload: Math.min(1440, Math.max(0, Number(b.reload) || 0)), clock: !!b.clock });  // (clock: before 0.0.160 – the default)
  return out;
}
const PREFS_KEY = "bildschema.ui";
function loadPrefs() {
  let p = {};
  try { p = JSON.parse(localStorage.getItem(PREFS_KEY) || "{}") || {}; } catch (_e) { /* private mode etc. */ }
  const colors = p.calColors && typeof p.calColors === "object" ? p.calColors : {};
  // Calendars turned on before colours were kept per calendar keep the colour they had.
  const extra = Array.isArray(p.calExtra) ? p.calExtra.filter((x) => typeof x === "string") : [];
  extra.forEach((c, i) => { if (colors[c] === undefined) colors[c] = i; });
  return { calView: p.calView === "month" ? "month" : "week", calExtra: extra, calColors: colors };
}
function savePrefs(p) { try { localStorage.setItem(PREFS_KEY, JSON.stringify(p)); } catch (_e) { /* not kept, fine */ } }
function mondayOf(d) { const x = new Date(d); x.setHours(0, 0, 0, 0); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; }
function isoWeek(d) {
  const t = new Date(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()));
  t.setUTCDate(t.getUTCDate() + 4 - (t.getUTCDay() || 7));
  return Math.ceil(((t - Date.UTC(t.getUTCFullYear(), 0, 1)) / 864e5 + 1) / 7);
}
/** Local time with UTC offset, e.g. 2026-12-08T07:00:00+01:00. */
function isoLocal(d) {
  const o = -d.getTimezoneOffset(), a = Math.abs(o);
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}T${hm(d)}:00${o >= 0 ? "+" : "-"}${pad2(Math.floor(a / 60))}:${pad2(a % 60)}`;
}
/** Side by side lanes for overlapping events in one day. */
function layoutLanes(evs) {
  let group = [], groupEnd = 0;
  const flush = () => { const n = Math.max(1, ...group.map((e) => e.lane + 1)); for (const e of group) e.lanes = n; group = []; };
  for (const e of evs) {
    if (group.length && e.s >= groupEnd) flush();
    const used = new Set(group.filter((g) => g.end > e.s).map((g) => g.lane));
    let lane = 0; while (used.has(lane)) lane++;
    e.lane = lane; group.push(e); groupEnd = Math.max(groupEnd, e.end.getTime());
  }
  if (group.length) flush();
}

customElements.define("bildschema-panel", BildschemaPanel);
