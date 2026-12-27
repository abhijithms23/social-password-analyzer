# Social Password Security Analyzer

An independent educational tool that estimates password strength in the browser.
Not affiliated with Meta, Facebook, Instagram or TikTok.

## Run it (Windows, PowerShell)

Needs Python 3.10 or newer. Open a terminal in this folder.

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    copy .env.example .env
    .venv\Scripts\python manage.py migrate
    .venv\Scripts\python manage.py createsuperuser
    .venv\Scripts\python manage.py runserver

On macOS or Linux use `python3 -m venv .venv`, `.venv/bin/python` and `cp`.

Open http://127.0.0.1:8000 (admin at http://127.0.0.1:8000/admin/).
The admin password must be at least 12 characters.

## Pages and endpoints

| URL | What it does |
|---|---|
| `/` | Landing page |
| `/analyzer/` | Password analyzer and report |
| `/dashboard/` | Public anonymous statistics |
| `/api/health/` | Health check |
| `/api/platforms/` | Active platforms |
| `/api/stats/` | Aggregate statistics |
| `/api/analytics/` | POST platform, strength_category, weaknesses (codes only) |

## Admin and roles

`migrate` creates two groups. To use one, add a user in the admin, tick
**Staff status** and choose the group.

- **Analytics Viewer**: view statistics and platforms.
- **Site Manager**: also edit platforms and settings.
- Superusers also see users and the admin activity log.

Settings: `site_announcement` (banner text) and `analytics_enabled` (`true`/`false`).
The front end has icons and wording for the three built-in platforms. Deactivate
platforms rather than adding new ones unless you also extend `analyzer/constants.py`.

## Privacy design

- Analysis runs in `static/js/analyzer.js`; the password field is not part of any form.
- The only data sent is platform, strength category, weakness codes (and only if the box is ticked).
- The server rejects any other field. No table holds usernames or passwords.
- The database keeps daily totals, not one record per visitor.
- Rate limiting keeps a hashed IP in memory for a few minutes. Your web server or host
  may keep its own access logs with IP addresses.
- All scripts and styles are served locally, with a strict Content-Security-Policy.

## Limitations

- zxcvbn gives an estimate. It mainly knows English words and names and cannot tell
  whether a password has appeared in a specific data breach.
- Guess times depend on assumptions about the attacker.
- Anyone can send fake counts to the public statistics endpoint (within the rate limit),
  so treat the dashboard as indicative.
- Browser extensions or malware on a visitor's device are outside the site's control.

## Tests

    .venv\Scripts\python manage.py test analyzer

Browser tests are skipped unless you also run:

    .venv\Scripts\python -m pip install playwright
    .venv\Scripts\python -m playwright install chromium

## Changing styles

`static/css/style.css` is already built. After editing classes or `assets/input.css`
(needs Node.js):

    npm install
    npm run build:css

## Deployment

1. In `.env` set `DEBUG=False`, a new `SECRET_KEY`, `ALLOWED_HOSTS=yourdomain.com`,
   `CSRF_TRUSTED_ORIGINS=https://yourdomain.com` and `USE_HTTPS=True`.
2. Run:

       python manage.py migrate
       python manage.py collectstatic --noinput
       python manage.py check --deploy
       waitress-serve --listen=127.0.0.1:8000 config.wsgi:application

3. Put an HTTPS reverse proxy (Caddy, Nginx) or your host's HTTPS in front.
   - If it sends `X-Forwarded-Proto`, set `TRUST_PROXY_HEADER=True`.
   - Behind a proxy all visitors can appear as one IP and share the rate limit.
     Configure waitress `--trusted-proxy` settings, or limit at the proxy.
4. Back up `db.sqlite3`. SQLite suits a single small server; hosts with temporary
   disks will lose it on redeploy.

## Third-party code

zxcvbn (MIT) and Lucide (ISC), licences in `static/js/vendor/`.
