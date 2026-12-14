# Bildschema – rutiner som bild-tidslinje för Home Assistant

🇸🇪 Svenska · 🇬🇧 [English](README.md)

Gör händelserna i en kalender (t.ex. Google Kalender) till en bild-tidslinje som visas på helskärm på en surfplatta, mobil eller tv.

## Så fungerar det

1. **Rutiner** (fliken *Bildschema* i sidomenyn): skapa en rutin, t.ex. *Morgonrutin*, och lägg till moment med rubrik, längd i minuter och bild. Bilder laddas upp direkt i panelen eller väljs ur HA:s mediebibliotek, och sparas i ett eget bildbibliotek. Rörliga GIF:ar behåller sin animering, men rör sig bara när deras moment är aktivt. Övrig tid visas en stillbild, och med ⛶ väljer du vilken bildruta. Med ⛶ vid ett moment väljer du bildutsnitt för raden och för den stora bilden var för sig: hela bilden eller fyll rutan, zoom och vilken del som ska synas.
2. **Kalender**: välj vilken kalender som styr (t.ex. Google Kalender, synkad via Home Assistant). Fliken visar en veckokalender där varje rutin ritas ut med den **sluttid den faktiskt får**. En händelse som **heter samma sak som en rutin** visar den rutinen. Rutinen startar när händelsen börjar, och momentens längd bestämmer när den slutar. Välj en rutin och klicka i kalendern: du ser direkt när den slutar och kan lägga in den, en gång eller upprepat: varje dag, varje vardag, varje vecka, varannan vecka, varje månad eller anpassat (var N:e dag/vecka/månad, valda veckodagar, slutdatum eller antal gånger). Klicka på en händelse för att ta bort den.
   - **Vecka eller månad** (med veckonummer – klicka på ett för att öppna veckan), och **andra kalendrar** (jobb, helgdagar …) kan visas bredvid i egna färger. De visas bara – det är bara den valda kalendern som styr skärmarna. Valen kommer ihåg, men kalendern öppnar alltid på idag.
   - På en **mycket bred skärm** (t.ex. ultrawide) ligger kalendern bredvid rutineditorn i stället för på en egen flik: ändra ett moments minuter så följer sluttiderna i kalendern med direkt.
   - På **mobilen** ligger flikarna längst ner på skärmen.
3. **Förhandsvisning**: se exakt vad en skärms sida visar just nu (även när tv:n är avstängd), eller spela upp en rutin eller tavla på den skärmen i valfritt skärmformat utan att skärmarna påverkas.
4. **Inställningar** (⚙ uppe till höger): varje **skärm** har en egen sida i Bildschemas **egna lilla webbserver** (standard `http://<HA-adress>:8124/`), som inte kräver någon inloggning i Home Assistant. HTTPS (för https-sidor, ställs in automatiskt) och åtkomstnyckel är valbart. Här finns också ljud, utseende och skärmar.

## Skärmens sida

- Stor digital klocka överst.
- En ruta per moment, bredd i proportion till tiden (20 min = 4 × bredden av 5 min). Halvblekt bild som bakgrund och total tid nedtill.
- Under varje ruta: rubrik i fetstil, en stapel som fylls från vänster till höger, och tid som gått. Färdiga staplar förblir fyllda, så raden blir en lång tidsstapel.
- Underst, centrerat och större: momentet som gäller just nu, med sin stapel och tid kvar.
- Före start visas rutinen med nedräkning, efter slut med ✓ Klart (tider ställs in under *Inställningar*). Annars visas klockan och nästa rutin.
- Allt skalas efter fönstret – fungerar från liggande mobil till 720p/1080p-tv, och håller sig undan mobilens notch. Tryck en gång för helskärm.
- **iPhone/iPad** (Safari, och Firefox/Chrome där): webbsidor kan inte visas i helskärm, så lägg till sidan på hemskärmen (*Dela → Lägg till på hemskärmen*). Öppnad därifrån visas den utan webbläsarens fält. Android kan göra likadant.

## Rutiner utan tid: moment utan tid som bockas av

En rutin utan tid (under *Rutiner → Rutiner utan tid*) ser ut som en rutin på skärmen, men utan tider – bara klockan visas. Den visas när en kalenderhändelse med dess namn börjar och ligger kvar tills händelsen slutar (eller med *Visa på skärmen nu* tills den stängs). Moment bockas av i panelen eller med kortet **Bildschema – rutin utan tid** (`type: custom:bildschema-agenda-card`, valfritt `agenda: <namn>`) på valfri instrumentpanel – alla användare kan använda det. Ett avbockat moment försvinner från skärmen och de som är kvar centreras; tryck igen för att ångra. Rutan undertill visar första momentet som inte är avbockat. När allt är avbockat dyker *✕ Stäng rutinen utan tid* upp. Rutiner utan tid har inga ljud eller väckningsljus, och inbränningsskyddet körs inte medan de visas.

## Fjärrkontroll: bocka av från vilken enhet som helst

Fliken **Fjärrkontroll** i panelen visar rutiner utan tid som pågår och alla checklistetavlor, för avbockning. Alla Home Assistant-användare kan öppna panelen; den som inte är administratör ser bara den här fliken (servern nekar allt annat).

Samma sida finns också som webbsida i Bildschemas egen server: `http://<HA-adress>:8124/fjarrkontroll` (och `https://…:8125/fjarrkontroll` med HTTPS påslaget) – för mobiler och plattor utan Home Assistant-konto. Man loggar in med Bildschemas egna konton, som skapas under *Inställningar → Fjärrkontroll – användare* (namn, användarnamn och lösenord). Lösenorden sparas hashade, en inloggning gäller 90 dagar på varje enhet och efter upprepade felaktiga lösenord pausas inloggningen en stund. Byter man lösenord loggas användaren ut överallt. Liksom allt annat nås sidan bara i hemnätverket (eller via Tailscale).

## Tavlor: highscore, checklista, fotovisare och webbsida

Under **Rutiner**, nedanför rutinerna, gör du **tavlor** – saker att visa när ingen rutin pågår:

- **Highscore**: namn och poäng, sorterade, med enhet (poäng, sidor, minuter …). Högst eller lägst först. Poäng ges i panelen (+1/−1) eller från automationer.
- **Checklista**, t.ex. "När vi kommer hem": punkterna bockas av genom att trycka på skärmen (pekskärmar), i panelen eller från automationer. De bockas ur varje dag vid vald tid, eller bara för hand.
- **Fotovisare**: bilderna tonar över i varandra med långsam zoom och panorering (Ken Burns). Ladda upp bilder och/eller välj en mapp i HA:s *Media* (även undermappar; bilderna förminskas automatiskt för skärmen).
- **Webbsida**: valfri webbsida i helskärm, med förstoring, omladdning och klocka i hörnet om du vill. Vissa webbplatser tillåter inte att de visas inuti en annan sida; på https-sidor fungerar bara webbsidor med https.

Varje skärm har **en tavla för när inget annat visas** (*Inställningar → Skärmar*, förval ingen; på natten släcks den om inte *Även på natten* är ikryssat). En tv eller Raspberry Pi med tavla hålls på. Tavlor kan också gå **enligt kalendern**: medan en händelse med tavlans namn pågår visas tavlan på skärmarna som är valda under tavlan, precis som en rutin (skärmen slås på, och pågår en rutin samtidigt delas skärmen). Tavlor kan också läggas in i kalendern från panelen, med valfri sluttid.

**Visa nu**: på en tavlas sida väljer du skärm och trycker *Visa nu* (en avstängd skärm slås på). Den visas tills du trycker *Sluta visa* eller en rutin börjar på skärmen – varje skärm för sig. **På natten** kan tavlorna släckas (svart, eller genomskinligt på en sida med genomskinlig bakgrund); rutiner visas alltid. Ändringar syns på skärmarna direkt. Ordningen på en skärm: *Visa nu* → delad skärm → rutin → tavla enligt kalendern → skärmens egen tavla → natt.

**Från resten av Home Assistant**: varje skärm får en väljare (`select.bildschema_tavla_pa_…`) för vilken tavla som visas nu, och varje tv/Pi en strömbrytare (`switch.bildschema_…`): på = sidan öppnas (tv:n slås på), av = skärmen återställs. De kan läggas på instrumentpaneler och användas i automationer.

Highscore-listor med många namn läggs i två kolumner, och blir de ändå för långa rullar listan långsamt.

## Väckningsljus

Kryssa i 🌅 på ett moment så tänds valda lampor långsamt och lyser fullt när momentet börjar (eller ett valt antal minuter före/efter). I rutan bakom 🌅 väljer du lampor, hur lång tid det tar, ljusstyrka från–till (förval 0–100 %) och vitt från–till (förval varmaste vitt till 3000 K). Färglampor börjar i rött och går via orange till samma vita ljus. Flera moment i rad med 🌅: ljuset lyser vidare. Vid första momentet utan 🌅, eller när rutinen slutar eller stoppas, släcks lamporna mjukt – om inte *Behåll morgonljuset tänt efter att rutinen är klar* är ikryssat. Släcker någon lampan under tiden får den vara släckt. *Prova* kör en soluppgång på 30 sekunder och ställer sedan tillbaka lamporna.

## Ljud

Varje rutin kan spela ljud eller läsa upp text **när ett moment börjar**, **ett valfritt antal sekunder innan ett moment slutar**, **när ett moment slutar** och **när rutinen är klar**. Inställningarna för rutinen gäller alla moment. Med **högtalarsymbolen** vid ett moment väljer du andra ljud, texter och högtalare för just det momentet.

Det finns inbyggda ljud, och du kan ladda upp egna klipp, även ur videofiler. Med ffmpeg (finns i Home Assistant OS) konverteras de till mp3 med jämn ljudnivå. Klippen sparas i `config/bildschema_sounds/` och syns alltså inte bland din musik i HA:s mediabibliotek.

- **Högtalare i Home Assistant**: Sonos fungerar direkt. AirPlay 2 fungerar via Music Assistant (öppen källkod) eller Apple TV-integrationen (HomePod). Music Assistant hanterar även Chromecast, Snapcast och Squeezebox. Högtalare med stöd för *utrop* (t.ex. Sonos och Music Assistant) pausar musiken och fortsätter efter ljudet. Ljuden spelas av HA, så de hörs även när ingen skärm är på. Uppläsning på högtalare kräver en TTS-tjänst (väljs under *Inställningar*).
- **I webbläsaren**: ljuden kan också spelas på skärmarnas sidor, och uppläsning görs då av webbläsarens egen talsyntes. Webbläsare spelar bara ljud efter ett tryck på skärmen. Chromium i kioskläge kan startas med `--autoplay-policy=no-user-gesture-required`.

## Webbsidor och https-sidor (t.ex. för DAKboard)

Förutom tv-apparater och Raspberry Pi finns två sorters skärmar under *Inställningar → Skärmar* som bara är en sida:

- **Webbsida**: öppnas i valfri webbläsare (surfplatta, mobil, tv). Den första heter *Helskärmssidan* och har kvar den gamla adressen `http://<HA-adress>:8124/`.
- **Https-sida**: samma sida över https, för tjänster som bara bäddar in https-sidor (t.ex. DAKboard: lägg till ett block av typen *Website* och klistra in adressen). Med *Genomskinlig bakgrund* syns tjänstens egen bakgrund igenom.

Varje skärm har hela sidan som adress; med *+ Lägg till adress* får den också *Bara tidslinjen* (`view=timeline`, utan klocka och stor ruta) och *Bara aktuellt moment* (`view=now`). Alla adresser finns färdiga att kopiera under skärmen.

## HTTPS med DuckDNS, utan att något syns från internet

*Inställningar → HTTPS med DuckDNS* ställer in allt med ett gratis namn från [DuckDNS](https://www.duckdns.org) som pekar på Home Assistants **lokala** adress. Du loggar in hos DuckDNS, lägger till ett namn och klistrar in namnet och din token i Bildschema. Sedan gör Bildschema själv följande:

1. kontrollerar namn och token och pekar namnet på HA:s lokala adress (t.ex. `192.168.1.50`),
2. installerar och ställer in den officiella appen **Duck DNS**, som hämtar ett certifikat från Let's Encrypt via DNS (inga öppna portar) till `/ssl/bildschema-fullchain.pem` / `bildschema-privkey.pem`, så att filer som HA själv kan använda lämnas orörda,
3. startar HTTPS på port **8125** bredvid vanlig http på 8124 (adresserna finns under *Inställningar → Skärmar* → din https-sida),
4. håller det igång: förnyade certifikat läses in utan omstart, och om HA:s lokala adress ändras uppdateras DuckDNS.

En checklista visar att appen är igång, att namnet pekar på HA, när certifikatet går ut, att HTTPS är igång och att din webbläsare når adressen.

- **Ingenting går att nå utifrån**: inga portar öppnas. Det enda som syns offentligt är att namnet finns och att det pekar på en lokal adress.
- **Bara https-sidorna är beroende av DuckDNS**: tv:n, Raspberry Pi:n och allt annat fortsätter använda vanlig http. Om DuckDNS ligger nere håller en lokal DNS-post i routern (`<namn>.duckdns.org → <HA-adress>`) även https-sidorna igång.
- Vissa routrar spärrar namn som pekar på lokala adresser ("DNS rebind-skydd"). Lägg då till namnet som undantag, eller lägg in den lokala DNS-posten ovan.
- Kräver Home Assistant OS (eller Supervised). På andra installationer kan du peka *Inställningar → Webbserver → HTTPS* på egna certifikatfiler.

## Skärmar: tv-apparater och Raspberry Pi

Under *Inställningar → Skärmar* lägger du till tv-apparater och Raspberry Pi, som slås på och får sin sida ett valfritt antal minuter före en rutin (eller medan deras tavla eller en tavla enligt kalendern visas), och som kan stängas av när rutinen är klar. Vilka skärmar som visar en rutin väljer du under rutinen (*Rutiner → Skärmar*). Förvalet ställer du in under *Inställningar*, och från början gäller alla skärmar.

- **Smart-tv**: tv:n väcks (även med Wake-on-LAN om du fyller i MAC-adressen) och sidan öppnas i tv:ns webbläsare. När den har öppnats trycker HA på OK, så att sidan går till helskärm utan webbläsarens list (och ljud tillåts i webbläsaren).
  - **Innan tv:n byter** noteras ingång och volym. Volymen kan också ställas in med ett reglage för rutinen.
  - **När rutinen är klar** stängs webbläsaren och ingång och volym ställs tillbaka. En tv som var avstängd stängs av (om *Stäng av när rutinen är klar* är ikryssat). En tv som redan var på lämnas på och visar det den visade innan.
  - **LG (webOS)**: HA:s integration *LG webOS TV*. Slå på *Quick Start+* och *Slå på via Wi-Fi* i tv:n.
  - **Android TV / Google TV / Fire TV** (även Sony, Philips, TCL …): HA:s integration *Android Debug Bridge* (rekommenderas: kan ställa volymen och stänga webbläsaren) eller *Android TV Remote*. Tv:n behöver en webbläsare som öppnar webblänkar, t.ex. TV Bro eller Chrome (Fire TV har Silk).
  - **Samsung (Tizen)**: HA:s integration *Samsung Smart TV*. HA kan starta webbläsaren men inte ge den en adress, så ställ in webbläsarens startsida på tv:n en gång till adressen som visas i panelen.
  - **En tv som också är högtalare**: medan sidan visas på den spelas dess ljud upp av sidan i tv:ns webbläsare i stället för via HA (annars skulle tv:ns mediaspelare lägga sig över sidan).
- **Raspberry Pi**: HA loggar in via SSH (med en egen nyckel som du lägger in på Pi:n med ett kommando som visas i panelen, eller med lösenord) och startar Chromium i kioskläge. Den kan också väcka skärmen och slå på eller stänga av tv:n via HDMI-CEC (paketet `cec-utils`). Fungerar med Raspberry Pi OS med skrivbord, både Wayland och X11.

När ingen rutin visas är sidan helt svart (kan stängas av under *Inställningar → Utseende*).

## Tålig för att stå på dygnet runt

Skärmarnas sidor fungerar i gamla smart-tv-apparater, telefoner och Raspberry Pi i kioskläge. Den laddar om sig själv när HA eller integrationen startats om, efter ett längre avbrott, var sjätte timme när ingen rutin visas och om något gått fel i sidan. Den laddar bara om när servern svarar, så den fastnar aldrig på en felsida. Exempel för Raspberry Pi:

```
chromium-browser --kiosk --noerrdialogs --autoplay-policy=no-user-gesture-required http://<HA-adress>:8124/
```

## Säkerhetskopia

*Inställningar → Säkerhetskopia*: **Ladda ner** sparar rutiner (med och utan tid), tavlor (med poäng och avbockningar), inställningar, uppladdade bilder och ljudklipp i en zip-fil. Med **Inkludera användarkonton och inloggningar** (och ett lösenord, skrivet två gånger) krypteras filen (AES-256) och innehåller också fjärrkontrollens konton, nyckeln i visningsadresserna, SSH-nyckeln för Raspberry Pi och, i den fristående versionen, inloggningarna till kalendrarna och parkopplade enheter; lösenordet behövs vid återställning och går inte att få tillbaka. **Återställ från fil** ersätter rutiner, tavlor, inställningar, bilder och ljud; konton, inloggningar och nycklar som redan finns behålls (samma namn: det som finns vinner) och nya i filen läggs till. Det som fanns innan sparas först (de tre senaste i `config/bildschema_backups/`) så att **Ångra senaste återställning** kan ta tillbaka exakt det. Https-certifikatet och DuckDNS-token ingår inte – de ägs av DuckDNS-appen.

## Installation

Lägg till förrådet `https://github.com/karlandreasa/ha-bildschema` i Home Assistants marknadsplats (eller kopiera `custom_components/bildschema` till `config/custom_components/`), starta om och lägg till integrationen **Bildschema** under *Inställningar → Enheter och tjänster*.

Google Kalender läggs till med Home Assistants egen integration *Google Calendar*. För att kunna lägga in och ta bort händelser från panelen måste den ha läs- och skrivbehörighet.

**Blir du utloggad från Google efter några dagar?** Då står Google-projektet i läget *Testing*, och då går inloggningen ut efter 7 dagar. Öppna Google Cloud Console → *APIs & Services* → *OAuth consent screen* → *Audience* och välj **Publish app** (ingen granskning behövs för eget bruk). Logga sedan in en gång till i HA. Bildschema visar en avisering i HA om kalendern slutar svara, och skärmen fortsätter med de händelser den redan hämtat (upp till 3 dygn framåt).

## Utan Home Assistant (testversion)

Bildschema kan också köras fristående på en Raspberry Pi (Raspberry Pi OS Lite 64-bit, Trixie) eller en dator med Debian 13 – utan Docker. I en terminal på den datorn:

```
curl -fsSL https://raw.githubusercontent.com/karlandreasa/ha-bildschema/main/standalone/install.sh | sudo bash
```

Det kan vara det första du kör efter första starten. Skriptet frågar efter den första administratören, väntar på att klockan ställs, uppdaterar hela systemet, installerar det som behövs, väljer lokal tidszon (om datorn har kvar standardvärdet – slås upp utifrån den publika IP-adressen) och visar till sist adressen med en QR-kod. Behöver uppdateringen det startar datorn om en minut senare, och Bildschema startar av sig självt. Öppna den och logga in: administratörer ser hela panelen, användare bara fjärrkontrollen. Användare och deras behörighet (**Användare** eller **Administratör**) skapas under *Inställningar*, liksom språk, tidszon och tangentbordslayout (de två sista ändrar datorns egna). Visningssidan har samma adresser som i Home Assistant (`http://<dator>:8124/?k=…`). Uppdatera med `sudo bildschema update` (bara Bildschema, inte resten av systemet).

Väckningsljus och uppläsning (TTS) finns bara i Home Assistant.

### Tv och högtalare utan Home Assistant

Under *Inställningar → Enheter* hittar **Sök i hemnätverket** tv-apparater från LG (webOS), Samsung och Android TV / Google TV, Chromecast- och Google-högtalare, Sonos och AirPlay-högtalare (HomePod, Apple TV, AirPlay 2-högtalare); en tv kan också läggas till med sin adress. Godkänn anslutningen på tv:n (LG, Samsung) eller skriv in koden den visar (Android TV); en Apple TV kan behöva *Parkoppla med PIN*. Tillagda tv-apparater väljs sedan som skärmar och högtalarna för ljud, som i Home Assistant – med samma bibliotek som Home Assistant använder, och AirPlay 1 och 2 via Music Assistants [cliairplay](https://github.com/music-assistant/airplay-cli) (GPL-3.0, byggt av dem för 64-bitars ARM och x86-64; hämtas och kontrolleras av installationsskriptet). Fyll i tv:ns MAC-adress om den inte vaknar av sig själv.

**Fjärråtkomst:** *Inställningar → Fjärråtkomst (Tailscale)* installerar Tailscale och ansluter datorn till ditt eget Tailscale-nätverk (logga in med länken eller QR-koden som visas). Inget öppnas mot internet. Raspberry Pi som skärm fungerar via SSH som i Home Assistant.

### Kalendrar utan Home Assistant

Under *Inställningar → Kalendrar* lägger du till **Google** eller **CalDAV** (iCloud, Fastmail, Nextcloud och andra CalDAV-servrar). Ibockade kalendrar syns i kalenderfliken och kan väljas för att styra skärmarna, som i Home Assistant; händelser kan läggas in och tas bort från panelen.

- **CalDAV:** välj tjänst, fyll i användarnamn och lösenord, så hittar Bildschema kalendrarna. iCloud kräver ett *appspecifikt lösenord* (account.apple.com → Inloggning och säkerhet); Fastmail ett applösenord med CalDAV-åtkomst.
- **Google** kräver ett eget projekt i Google Cloud (som i Home Assistant):
  1. Skapa ett projekt i [Google Cloud Console](https://console.cloud.google.com/) och slå på **Google Calendar API** (APIs & Services → Library).
  2. Under *Google Auth Platform*: fyll i appens namn (t.ex. Bildschema) och din e-post; under *Audience* välj **External** och sedan **Publish app** (annars går inloggningen ut efter 7 dagar; ingen granskning behövs för eget bruk).
  3. Under *Clients*: skapa en klient av typen **TVs and Limited Input devices** och kopiera dess Client ID och Client secret.
  4. I Bildschema: *+ Google*, klistra in dem, *Fortsätt* – öppna sedan adressen som visas på mobilen eller datorn, skriv in koden och godkänn. Google kan varna för att appen inte är verifierad: välj *Avancerat → Gå till …* (det är ditt eget projekt). Säkerhetskopior går att flytta mellan Home Assistant och den fristående versionen. Programmet ligger i `/opt/bildschema`, datan i `/var/lib/bildschema`, och tjänsten `bildschema` körs som en egen användare (inte root) som bara får ändra tidszon och tangentbordslayout som root.

## Tjänster

- `bildschema.start_routine` – visar en rutin direkt med start nu (`routine: Morgonrutin`).
- `bildschema.stop_routine` – avbryter en rutin som startats för hand.
- `bildschema.check_item` – bockar av en punkt i en checklista (`board: När vi kommer hem`, `item: Häng av jackan`, `done: true`).
- `bildschema.reset_checklist` – bockar ur alla punkter.
- `bildschema.add_points` – ger poäng i en highscore-lista (`board: Läsning`, `name: Elsa`, `points: 10`; minus drar av). `bildschema.set_score` sätter poängen.
- `bildschema.show_board` – visar en tavla nu (`board: Läsning`, `place: Kök-tv` eller en adress som `http:full`). `bildschema.stop_board` slutar visa den (`place: Kök-tv`).
- `bildschema.screen_on` / `bildschema.screen_off` – slår på en skärm med sidan, eller återställer den (`screen: Kök-tv`).

## Bra att veta

- Porten (standard 8124) måste vara nåbar från skärmen. Använd HA-datorns adress i det lokala nätverket.
- Vanlig http (8124) och HTTPS (8125) kan slås på var för sig under *Inställningar → Webbserver*.
- Bilder förminskas till max 1024 px vid uppladdning och sparas i `config/bildschema_images/`.

[SERVAND.se](https://servand.se) · Licens: Apache 2.0
