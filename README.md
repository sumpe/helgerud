# helgerud

A Strava MCP server named after the inventor of my favourite workout (norska intervaller, the Norwegian 4×4 intervals). I got tired of manually sending screenshots of my runs to Claude for feedback. But only Strava Premium users are allowed to use the API and I don't want to pay for that because it sucks. So I stopped working on this.

What exists so far is a small Strava API client, a script that prints your latest activities and a script that saves your runs to CSV. There is no MCP server yet.

Needs only Python 3.9+ (no external packages).

## Files

| File | What it does |
| --- | --- |
| `strava.py` | Small API client: reads `.env`, refreshes tokens automatically, makes requests |
| `authorize.py` | One-time OAuth login, stores tokens in `.env` |
| `recent_activities.py` | Prints your latest activities with every field |
| `export_runs.py` | Saves your runs (and optionally their laps) to CSV |

## Getting started

### 1. Create an API application on Strava

Go to <https://www.strava.com/settings/api> and fill in:

- **Application Name**: anything, e.g. `My MCP`
- **Category**: any
- **Website**: `http://localhost` works
- **Authorization Callback Domain**: `localhost` ← important

You then get a **Client ID** and a **Client Secret**.

> Why not just use "Your Access Token" on the same page? It only has the `read` scope (not enough for activities) and expires after 6 hours. That is why the OAuth step below is needed: it gives a *refresh token* that the script uses to get new access tokens automatically.

### 2. Put the keys in `.env`

```sh
cp .env.example .env
```

Open `.env` and fill in `STRAVA_CLIENT_ID` and `STRAVA_CLIENT_SECRET`. The file is in `.gitignore` and is never committed.

### 3. Log in (once)

```sh
python3 authorize.py
```

Your browser opens, you approve the app and the tokens are saved in `.env`. Only read scopes are requested: `read`, `read_all`, `profile:read_all` and `activity:read_all` (includes private activities).

### 4. Fetch activities

```sh
python3 recent_activities.py            # latest 5, summary format
python3 recent_activities.py -n 10      # latest 10
python3 recent_activities.py --detail   # full data per activity
```

### 5. Save runs to CSV

```sh
python3 export_runs.py                      # all runs → data/runs.csv
python3 export_runs.py --since 2026-01-01   # only runs from this date on
python3 export_runs.py --laps               # also data/laps.csv, one row per lap
```

Runs are activities with the sport type `Run`, `TrailRun` or `VirtualRun`. `runs.csv` has one row per run: date, name, distance, moving and elapsed time, pace per km, heart rate, cadence, elevation gain and a link to the activity. `laps.csv` has one row per lap, which is where 4×4 intervals show up if you press the lap button (or your watch does it for you).

The list costs one request per 200 activities. `--laps` costs one more request per run, so on a long history it will hit the rate limit. The script then saves the laps it has so far; use `--since` to fetch fewer runs. The `data/` folder is in `.gitignore`.

This script has not been tested against the real API (no Premium); it is written from the API reference.

## What data is there?

- **The list** (`GET /athlete/activities`) gives a summary per activity: name, sport, start time, distance, moving/elapsed time, elevation gain, average/max speed, heart rate and power (if recorded), kudos, the map polyline and more.
- **The detail view** (`GET /activities/{id}`, the `--detail` flag) adds description, calories, gear, per-kilometre splits, laps, segment efforts and best efforts, among others.
- **Streams** (`GET /activities/{id}/streams`) give second-by-second data (heart rate, GPS, speed, cadence …). Not implemented yet.

You don't choose fields in the request: Strava always sends everything it has. What you control is which activities (`per_page`, `page`, `before`, `after`).

API reference: <https://developers.strava.com/docs/reference/>

## Limits

Strava limits the number of requests (for new apps, 100 read requests per 15 minutes and 1,000 per day). `--detail` costs one extra request per activity.
