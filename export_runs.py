"""Save your Strava runs to CSV: one row per run, and optionally one row per lap.

Untested against the live API (it needs Strava Premium); written from the
public API reference at https://developers.strava.com/docs/reference/.
"""

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

import strava

RUN_TYPES = {"Run", "TrailRun", "VirtualRun"}

RUN_COLUMNS = [
    "id", "date", "name", "sport_type", "workout_type",
    "distance_km", "moving_time", "elapsed_time", "pace_per_km",
    "average_speed_ms", "max_speed_ms", "elevation_gain_m",
    "average_heartrate", "max_heartrate", "average_cadence",
    "trainer", "manual", "gear_id", "url",
]

LAP_COLUMNS = [
    "activity_id", "activity_date", "lap_index", "name",
    "distance_m", "moving_time", "elapsed_time", "pace_per_km",
    "average_speed_ms", "max_speed_ms", "elevation_gain_m",
    "average_heartrate", "max_heartrate", "average_cadence", "pace_zone",
]


def clock(seconds):
    """Seconds as h:mm:ss (or m:ss under an hour)."""
    if seconds is None:
        return ""
    m, s = divmod(int(round(seconds)), 60)
    h, m = divmod(m, 60)
    return "{}:{:02d}:{:02d}".format(h, m, s) if h else "{}:{:02d}".format(m, s)


def pace(seconds, meters):
    """Minutes per km as m:ss, or blank if there's no distance."""
    if not seconds or not meters:
        return ""
    return clock(seconds / (meters / 1000))


def local_date(a):
    # start_date_local looks like "2024-05-01T07:12:00Z"; the Z is misleading,
    # the time is already local to where the run happened.
    return (a.get("start_date_local") or "")[:16].replace("T", " ")


def is_run(a):
    return (a.get("sport_type") or a.get("type")) in RUN_TYPES


def run_row(a):
    return {
        "id": a["id"],
        "date": local_date(a),
        "name": a.get("name"),
        "sport_type": a.get("sport_type") or a.get("type"),
        "workout_type": a.get("workout_type"),
        "distance_km": round(a.get("distance", 0) / 1000, 3),
        "moving_time": clock(a.get("moving_time")),
        "elapsed_time": clock(a.get("elapsed_time")),
        "pace_per_km": pace(a.get("moving_time"), a.get("distance")),
        "average_speed_ms": a.get("average_speed"),
        "max_speed_ms": a.get("max_speed"),
        "elevation_gain_m": a.get("total_elevation_gain"),
        "average_heartrate": a.get("average_heartrate"),
        "max_heartrate": a.get("max_heartrate"),
        "average_cadence": a.get("average_cadence"),
        "trainer": a.get("trainer"),
        "manual": a.get("manual"),
        "gear_id": a.get("gear_id"),
        "url": "https://www.strava.com/activities/{}".format(a["id"]),
    }


def lap_rows(run, detail):
    for lap in detail.get("laps") or []:
        yield {
            "activity_id": run["id"],
            "activity_date": local_date(run),
            "lap_index": lap.get("lap_index"),
            "name": lap.get("name"),
            "distance_m": lap.get("distance"),
            "moving_time": clock(lap.get("moving_time")),
            "elapsed_time": clock(lap.get("elapsed_time")),
            "pace_per_km": pace(lap.get("moving_time"), lap.get("distance")),
            "average_speed_ms": lap.get("average_speed"),
            "max_speed_ms": lap.get("max_speed"),
            "elevation_gain_m": lap.get("total_elevation_gain"),
            "average_heartrate": lap.get("average_heartrate"),
            "max_heartrate": lap.get("max_heartrate"),
            "average_cadence": lap.get("average_cadence"),
            "pace_zone": lap.get("pace_zone"),
        }


def write_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def epoch(day):
    return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--since", metavar="ÅÅÅÅ-MM-DD",
                        help="bara löpturer från och med detta datum (standard: alla)")
    parser.add_argument("--laps", action="store_true",
                        help="spara även varv i laps.csv (ett extra anrop per löptur)")
    parser.add_argument("-o", "--out", default="data", type=Path,
                        help="mapp för CSV-filerna (standard: data)")
    args = parser.parse_args()

    client = strava.Strava()
    after = epoch(args.since) if args.since else None

    try:
        runs = [a for a in client.all_activities(after=after) if is_run(a)]
    except strava.StravaError as e:
        sys.exit(str(e))
    runs.sort(key=lambda a: a.get("start_date") or "", reverse=True)

    runs_path = args.out / "runs.csv"
    write_csv(runs_path, RUN_COLUMNS, [run_row(a) for a in runs])
    print("{} löpturer sparade i {}".format(len(runs), runs_path))

    if not args.laps:
        return

    laps = []
    for i, run in enumerate(runs, 1):
        try:
            detail = client.activity(run["id"])
        except strava.StravaError as e:
            if e.status == 429:
                print("Strava säger stopp (för många anrop) efter {} av {} löpturer. "
                      "Sparar det som hunnit hämtas; försök igen om 15 minuter, "
                      "gärna med --since.".format(i - 1, len(runs)))
                break
            sys.exit(str(e))
        laps.extend(lap_rows(run, detail))

    laps_path = args.out / "laps.csv"
    write_csv(laps_path, LAP_COLUMNS, laps)
    print("{} varv sparade i {}".format(len(laps), laps_path))


if __name__ == "__main__":
    main()
