# Bildschema – rutiner som bild-tidslinje för Home Assistant

🇸🇪 Svenska · 🇬🇧 [English](README.md)

Gör händelserna i en kalender (t.ex. Google Kalender) till en bild-tidslinje som visas på helskärm på en surfplatta, mobil eller tv.

## Så fungerar det

1. **Rutiner** (fliken *Bildschema* i sidomenyn): skapa en rutin, t.ex. *Morgonrutin*, och lägg till moment med rubrik, längd i minuter och bild. Bilder laddas upp direkt i panelen och sparas i ett bildbibliotek.
2. **Kalender**: välj vilken kalender som styr (t.ex. Google Kalender, synkad via Home Assistant). Fliken visar en veckokalender där varje rutin ritas ut med den **sluttid den faktiskt får**. En händelse som **heter samma sak som en rutin** visar den rutinen. Rutinen startar när händelsen börjar, och momentens längd bestämmer när den slutar. Välj en rutin och klicka i kalendern: du ser direkt när den slutar och kan lägga in den, en gång eller upprepat: varje dag, varje vardag, varje vecka, varannan vecka, varje månad eller anpassat (var N:e dag/vecka/månad, valda veckodagar, slutdatum eller antal gånger). Klicka på en händelse för att ta bort den.
3. **Visning**: helskärmssidan har en **egen liten webbserver** (standard `http://<HA-adress>:8124/`) och kräver ingen inloggning i Home Assistant. HTTPS och åtkomstnyckel är valbart.

## Helskärmssidan

- Stor digital klocka överst.
- En ruta per moment, bredd i proportion till tiden (20 min = 4 × bredden av 5 min). Halvblekt bild som bakgrund och total tid nedtill.
- Under varje ruta: rubrik i fetstil, en stapel som fylls från vänster till höger, och tid som gått. Färdiga staplar förblir fyllda, så raden blir en lång tidsstapel.
- Underst, centrerat och större: momentet som gäller just nu, med sin stapel och tid kvar.
- Före start visas rutinen med nedräkning, efter slut med ✓ Klart (tider ställs in under *Visning*). Annars visas klockan och nästa rutin.
- Allt skalas efter fönstret – fungerar från liggande mobil till 720p/1080p-tv. Tryck en gång för helskärm.

## Installation

Lägg till förrådet `https://github.com/karlandreasa/ha-bildschema` i Home Assistants marknadsplats (eller kopiera `custom_components/bildschema` till `config/custom_components/`), starta om och lägg till integrationen **Bildschema** under *Inställningar → Enheter och tjänster*.

Google Kalender läggs till med Home Assistants egen integration *Google Calendar*. För att kunna lägga in och ta bort händelser från panelen måste den ha läs- och skrivbehörighet.

## Tjänster

- `bildschema.start_routine` – visar en rutin direkt med start nu (`routine: Morgonrutin`).
- `bildschema.stop_routine` – avbryter en rutin som startats för hand.

## Bra att veta

- Porten (standard 8124) måste vara nåbar från skärmen. Använd HA-datorns adress i det lokala nätverket.
- För HTTPS används som standard `/ssl/fullchain.pem` och `/ssl/privkey.pem`.
- Bilder förminskas till max 1024 px vid uppladdning och sparas i `config/bildschema_images/`.

[SERVAND.se](https://servand.se) · Licens: Apache 2.0
