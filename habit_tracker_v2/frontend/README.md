# Habit Tracker v2 — Nuxt frontend

Run from Ubuntu/WSL with Node.js 22.12+ and an existing Frappe site with
`habit_tracker_v2` installed:

```sh
cd ~/frappe-bench
bench --site habit-tracker.localhost migrate
cd apps/habit_tracker_v2/habit_tracker_v2/frontend
npm ci
cp -n .env.example .env
```

In Frappe Desk, create an **OAuth Client** named **Habit Tracker v2**:

| Field | Value |
| --- | --- |
| Redirect URIs and Default Redirect URI | `http://localhost:3000/api/auth/callback` |
| Grant Type / Response Type | Authorization Code / Code |
| Token Endpoint Auth Method | None (public client with PKCE) |
| Scopes | `all` |
| Allowed Roles | `All` to include Website Users, or your own dedicated app role |
| Skip Authorization | Off |

Copy only the client ID into `NUXT_OAUTH_CLIENT_ID` in `.env`. Set
`NUXT_FRAPPE_URL` to the browser-reachable Frappe site, and
`NUXT_FRAPPE_INTERNAL_URL` to the upstream reachable by Nuxt. Use the exact
frontend origin in `NUXT_APP_URL` and the matching OAuth callback. Keep the
Frappe server running and start Nuxt with:

```sh
npm run dev
```

Open `http://localhost:3000`. Registration follows the site's Website Settings.
The Login form accepts your Frappe username or email and password. Nuxt signs in
through Frappe and exchanges the OAuth code with PKCE after you select Allow.
Start and finish this short authorization step on the same Nuxt instance.
When Frappe requires a
second factor or a password reset, use the link to continue on its login page.
Habit requests use a Bearer access token kept in an HttpOnly cookie with the
same lifetime as the access token. Logout revokes the app token; the Frappe
browser login session is separate. The app asks users to sign in again after expiry.

Each habit can be checked once per scheduled day. Daily habits can be checked
from their configured time until midnight in the Frappe site's time zone.
Weekly and monthly habits can be checked throughout each selected day. Progress
is grouped by day, Monday-based week, or calendar month. Paused habits cannot
receive new completions. Deleting a habit also removes its history.
Data from the original app stays in its own DocTypes.

For production use HTTPS on both public origins, update the OAuth callback,
run `npm run build`, export the environment variables for the runtime, and start
`node .output/server/index.mjs` behind your reverse proxy. The production server
does not load the development `.env` file automatically.
