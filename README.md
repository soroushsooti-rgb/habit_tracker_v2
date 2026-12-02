# Habit Tracker V2

Habit Tracker V2 is a Persian, right-to-left web app for creating habits,
checking them off on scheduled days, and tracking progress. The frontend uses
Nuxt and Vue. Frappe handles accounts, schedules, and completion history.

## How scheduling works

| Schedule | When you can check it off | Progress period |
| --- | --- | --- |
| Daily | From the selected 24-hour time (for example, `18:30`) until midnight | Today |
| Weekly | Throughout each selected weekday | Monday through Sunday |
| Monthly | Throughout each selected date in the calendar month | First through last day of the month |

All dates and times follow the **Frappe site's time zone**. A habit can be
checked once per scheduled day, and you can undo today's check. If the app is
open when a daily habit becomes due, it refreshes its status automatically.
When you create a habit whose scheduled time has already passed today, you
can check it as soon as the app receives the updated status.

The dashboard shows how many active habits you've checked today. Each habit
also shows completions against its schedule for the current period. Deleting
a habit also deletes its completion history.

## Local setup

You'll need Ubuntu (or Ubuntu in WSL), a working Frappe Bench and site, Python
3.14 or newer for the backend, and Node.js 22.12 or newer with npm for Nuxt.

### Install the backend

From your Bench directory, get the app and install it on your site. Replace
`<repository-url>` and `habit-tracker.localhost` as appropriate:

```sh
cd ~/frappe-bench
bench get-app habit_tracker_v2 '<repository-url>'
bench --site habit-tracker.localhost install-app habit_tracker_v2
bench --site habit-tracker.localhost migrate
```

If the app is already in `apps/habit_tracker_v2`, skip `get-app`. If it is
already installed on the site, run only `migrate` after updating the code.
Keep the Frappe web service running before starting the frontend.

### Configure and run the frontend

In Frappe Desk, create an OAuth Client for the app. Use **Authorization Code**
with **PKCE**, set **Token Endpoint Auth Method** to **None**, and configure the
redirect URI and default redirect URI as
`http://localhost:3000/api/auth/callback`. The
[frontend guide](habit_tracker_v2/frontend/README.md) lists the remaining
OAuth settings, including the scope and allowed roles.

From the Bench directory:

```sh
cd apps/habit_tracker_v2/habit_tracker_v2/frontend
npm ci
cp -n .env.example .env
```

Configure these values in `.env`:

| Variable | Purpose | Local example |
| --- | --- | --- |
| `NUXT_APP_URL` | Exact origin of the frontend in your browser | `http://localhost:3000` |
| `NUXT_FRAPPE_URL` | Frappe site URL reachable from your browser | `http://habit-tracker.localhost:8001` |
| `NUXT_FRAPPE_INTERNAL_URL` | Frappe upstream reachable from the Nuxt server | `http://127.0.0.1:8001` |
| `NUXT_OAUTH_CLIENT_ID` | Client ID from the Frappe OAuth Client | Use your own client ID |

The example uses Frappe on port 8001. Change both Frappe URLs if your Bench
uses a different port. The OAuth callback must match the frontend origin
exactly, including the scheme, host, and port.

Run `npm run dev` and open `http://localhost:3000`. Sign in with your Frappe
username or email. Registration is available when the site's Website Settings
allow it.

## Project layout

| Path | Responsibility |
| --- | --- |
| [`habit_tracker_v2/frontend/app/app.vue`](habit_tracker_v2/frontend/app/app.vue) | Login, habit form, schedule controls, and progress dashboard |
| [`habit_tracker_v2/frontend/server/`](habit_tracker_v2/frontend/server/) | Nuxt routes for authentication and forwarding habit requests to Frappe |
| [`habit_tracker_v2/api.py`](habit_tracker_v2/api.py) | Account registration, habit creation, and ownership checks |
| [`habit_tracker_v2/tracking.py`](habit_tracker_v2/tracking.py) | Determines when a habit is due, records completions, and calculates progress |
| [`habit_tracker_v2/habit_tracker_v2/doctype/`](habit_tracker_v2/habit_tracker_v2/doctype/) | `Habit` and `Habit Completion` schema |

## Tests and build

Run the backend tests from the Bench directory against a **test site** with
the app installed:

```sh
bench --site test_site set-config allow_tests true
bench --site test_site run-tests --app habit_tracker_v2
```

Run `npm run build` from the frontend directory to build the Nuxt app.
For production, configure HTTPS on both public origins and update the OAuth
callback and runtime environment variables. See the
[frontend deployment notes](habit_tracker_v2/frontend/README.md) for the
start command.

For local lint checks, run `pre-commit install` from the repository root if
you use pre-commit. The [CI workflow](.github/workflows/ci.yml) runs the
backend tests on pushes to `develop` and on pull requests.

## Troubleshooting

- **Unknown column `weekly_days` or `monthly_days`:** Run
  `bench --site habit-tracker.localhost migrate` from the Bench directory.
  If Frappe runs as a production service, reload its web workers after
  updating backend code so they serve the new version.
- **The checkbox is disabled:** Check the site's time zone and today's
  schedule. Daily habits become available at the configured hour; weekly
  and monthly habits must match today's date. Inactive habits cannot receive
  new completions.
- **Login or OAuth callback fails:** Confirm the Frappe web service is
  reachable, the client ID is set, and the configured redirect URI exactly
  matches the frontend callback.

## License

[MIT](license.txt)
