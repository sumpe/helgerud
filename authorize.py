"""One-time OAuth setup: opens Strava in the browser and stores tokens in .env.

Run again any time you need to re-authorize (e.g. after revoking access).
"""

import http.server
import sys
import urllib.parse
import webbrowser

import strava

PORT = 8765
REDIRECT_URI = "http://localhost:{}/exchange_token".format(PORT)
# All read-only. activity:read_all includes private activities.
SCOPES = "read,read_all,profile:read_all,activity:read_all"


def wait_for_code():
    result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" in query or "error" in query:
                result.update({k: v[0] for k, v in query.items()})
                msg = "Klart! Du kan stänga den här fliken." if "code" in query \
                    else "Auktoriseringen avbröts: " + query["error"][0]
                self.send_response(200)
            else:
                msg = "Väntar på Strava..."
                self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(msg.encode())

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("localhost", PORT), Handler)
    while not result:
        server.handle_request()
    server.server_close()
    return result


def main():
    env = strava.load_env()
    try:
        strava.require(env, "STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET")
    except strava.StravaError as e:
        sys.exit(str(e))

    url = "https://www.strava.com/oauth/authorize?" + urllib.parse.urlencode({
        "client_id": env["STRAVA_CLIENT_ID"],
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "approval_prompt": "force",
        "scope": SCOPES,
    })
    print("Öppnar Strava i webbläsaren. Om inget händer, gå till:\n\n" + url + "\n")
    webbrowser.open(url)

    result = wait_for_code()
    if "error" in result:
        sys.exit("Strava svarade: " + result["error"])

    granted = result.get("scope", "")
    if "activity:read" not in granted:
        print("Varning: aktivitetsbehörighet beviljades inte (fick: {}).".format(granted))
        print("Kör skriptet igen och låt rutorna för aktiviteter vara ikryssade.")

    tokens = strava.exchange_code(env, result["code"])
    athlete = tokens.get("athlete", {})
    print("Inloggad som {} {}. Tokens sparade i {}.".format(
        athlete.get("firstname", "?"), athlete.get("lastname", ""), strava.ENV_PATH))
    print("Beviljade scopes: " + granted)


if __name__ == "__main__":
    main()
