# strava-mcp-server

Hämtar data från ditt Strava-konto via Strava API. Målet är en MCP-server; just nu finns ett skript som skriver ut dina senaste aktiviteter.

Kräver bara Python 3.9+ (inga externa paket).

## Filer

| Fil | Vad den gör |
| --- | --- |
| `strava.py` | Liten API-klient: läser `.env`, förnyar tokens automatiskt, gör anrop |
| `authorize.py` | Engångs-inloggning via OAuth, sparar tokens i `.env` |
| `recent_activities.py` | Skriver ut de senaste aktiviteterna med alla fält |

## Kom igång

### 1. Skapa en API-applikation på Strava

Gå till <https://www.strava.com/settings/api> och fyll i:

- **Application Name**: valfritt, t.ex. `Min MCP`
- **Category**: valfri
- **Website**: `http://localhost` fungerar
- **Authorization Callback Domain**: `localhost` ← viktigt

Du får då ett **Client ID** och ett **Client Secret**.

> Varför inte bara använda "Your Access Token" på samma sida? Den har bara behörigheten `read` (räcker inte för aktiviteter) och slutar gälla efter 6 timmar. Därför behövs OAuth-steget nedan, som ger en *refresh token* som skriptet använder för att hämta nya access tokens automatiskt.

### 2. Lägg in nycklarna i `.env`

```sh
cp .env.example .env
```

Öppna `.env` och fyll i `STRAVA_CLIENT_ID` och `STRAVA_CLIENT_SECRET`. Filen är med i `.gitignore` och checkas aldrig in.

### 3. Logga in (en gång)

```sh
python3 authorize.py
```

Webbläsaren öppnas, du godkänner appen och tokens sparas i `.env`. Begärda behörigheter är bara läsrättigheter: `read`, `read_all`, `profile:read_all` och `activity:read_all` (inkl. privata aktiviteter).

### 4. Hämta aktiviteter

```sh
python3 recent_activities.py            # 5 senaste, sammanfattningsformat
python3 recent_activities.py -n 10      # 10 senaste
python3 recent_activities.py --detail   # fullständig data per aktivitet
```

## Vilken data finns?

- **Listan** (`GET /athlete/activities`) ger en sammanfattning per aktivitet: namn, sport, start­tid, distans, rörelse-/total­tid, höjdmeter, medel-/maxfart, puls och watt (om det finns), kudos, kartans polyline m.m.
- **Detaljvyn** (`GET /activities/{id}`, flaggan `--detail`) ger dessutom bl.a. beskrivning, kalorier, utrustning, kilometer­splits, varv, segmentinsatser och best efforts.
- **Streams** (`GET /activities/{id}/streams`) ger sekund-för-sekund-data (puls, GPS, fart, kadens …). Inte implementerat än.

Man väljer inte fält i anropet – Strava skickar alltid allt som finns. Det man styr är vilka aktiviteter (`per_page`, `page`, `before`, `after`).

API-referens: <https://developers.strava.com/docs/reference/>

## Gränser

Strava begränsar antalet anrop (för nya appar ungefär 100 läsanrop per 15 minuter och 1 000 per dag). `--detail` kostar ett extra anrop per aktivitet.
