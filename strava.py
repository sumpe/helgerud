"""Minimal Strava API client. Standard library only, Python 3.9+."""

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parent / ".env"
API_BASE = "https://www.strava.com/api/v3"
TOKEN_URL = "https://www.strava.com/oauth/token"


class StravaError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status  # HTTP status code, if the error came from the API


# --- .env handling ---------------------------------------------------------

def load_env(path=ENV_PATH):
    """Read KEY=VALUE pairs from .env. Real environment variables win."""
    values = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip("\"'")
    for key, value in os.environ.items():
        if key.startswith("STRAVA_"):
            values[key] = value
    return values


def save_env(updates, path=ENV_PATH):
    """Update (or append) keys in .env, keeping comments and other lines."""
    lines = path.read_text().splitlines() if path.exists() else []
    remaining = dict(updates)
    for i, line in enumerate(lines):
        key = line.split("=", 1)[0].strip()
        if "=" in line and not line.lstrip().startswith("#") and key in remaining:
            lines[i] = "{}={}".format(key, remaining.pop(key))
    lines += ["{}={}".format(k, v) for k, v in remaining.items()]
    path.write_text("\n".join(lines) + "\n")
    path.chmod(0o600)


def require(env, *keys):
    missing = [k for k in keys if not env.get(k)]
    if missing:
        raise StravaError(
            "Saknar {} i .env (se README.md)".format(", ".join(missing))
        )


# --- HTTP ------------------------------------------------------------------

def _request(req):
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise StravaError(
            "HTTP {} från {}: {}".format(e.code, req.full_url, body), status=e.code
        )


def post_form(url, data):
    body = urllib.parse.urlencode(data).encode()
    return _request(urllib.request.Request(url, data=body, method="POST"))


def exchange_code(env, code):
    """Trade a one-time OAuth code for tokens and store them in .env."""
    require(env, "STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET")
    tokens = post_form(TOKEN_URL, {
        "client_id": env["STRAVA_CLIENT_ID"],
        "client_secret": env["STRAVA_CLIENT_SECRET"],
        "code": code,
        "grant_type": "authorization_code",
    })
    _store_tokens(tokens)
    return tokens


def _store_tokens(tokens):
    save_env({
        "STRAVA_REFRESH_TOKEN": tokens["refresh_token"],
        "STRAVA_ACCESS_TOKEN": tokens["access_token"],
        "STRAVA_TOKEN_EXPIRES_AT": tokens["expires_at"],
    })


def get_access_token(env):
    """Return a valid access token, refreshing it (and updating .env) if needed."""
    expires_at = int(env.get("STRAVA_TOKEN_EXPIRES_AT") or 0)
    if env.get("STRAVA_ACCESS_TOKEN") and expires_at - time.time() > 60:
        return env["STRAVA_ACCESS_TOKEN"]

    require(env, "STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET", "STRAVA_REFRESH_TOKEN")
    tokens = post_form(TOKEN_URL, {
        "client_id": env["STRAVA_CLIENT_ID"],
        "client_secret": env["STRAVA_CLIENT_SECRET"],
        "grant_type": "refresh_token",
        "refresh_token": env["STRAVA_REFRESH_TOKEN"],
    })
    _store_tokens(tokens)
    env.update({
        "STRAVA_REFRESH_TOKEN": tokens["refresh_token"],
        "STRAVA_ACCESS_TOKEN": tokens["access_token"],
        "STRAVA_TOKEN_EXPIRES_AT": str(tokens["expires_at"]),
    })
    return tokens["access_token"]


class Strava:
    def __init__(self, env=None):
        self.env = env if env is not None else load_env()

    def get(self, path, **params):
        url = API_BASE + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={
            "Authorization": "Bearer " + get_access_token(self.env),
        })
        return _request(req)

    def recent_activities(self, count=5):
        return self.get("/athlete/activities", per_page=count, page=1)

    def all_activities(self, after=None, before=None, per_page=200):
        """Yield every activity, one page at a time (order depends on the filters).

        after/before are epoch seconds. One request per page of per_page.
        """
        params = {"per_page": per_page}
        if after is not None:
            params["after"] = int(after)
        if before is not None:
            params["before"] = int(before)
        page = 1
        while True:
            batch = self.get("/athlete/activities", page=page, **params)
            if not batch:
                return
            yield from batch
            page += 1

    def activity(self, activity_id):
        return self.get("/activities/{}".format(activity_id))
