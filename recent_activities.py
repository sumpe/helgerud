"""Print your most recent Strava activities, with every field the API returns."""

import argparse
import json
import sys

import strava


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-n", "--count", type=int, default=5,
                        help="antal aktiviteter (standard 5)")
    parser.add_argument("--detail", action="store_true",
                        help="hämta fullständig aktivitet (fler fält, ett anrop per aktivitet)")
    args = parser.parse_args()

    client = strava.Strava()
    try:
        activities = client.recent_activities(args.count)
        if args.detail:
            activities = [client.activity(a["id"]) for a in activities]
    except strava.StravaError as e:
        sys.exit(str(e))

    for i, a in enumerate(activities, 1):
        print("=" * 72)
        print("#{} {} | {} | {} | {:.2f} km | {} min".format(
            i, a.get("name"), a.get("sport_type"), a.get("start_date_local"),
            a.get("distance", 0) / 1000, round(a.get("moving_time", 0) / 60)))
        print("=" * 72)
        print(json.dumps(a, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
