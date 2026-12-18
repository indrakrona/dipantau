# diPantau.com — website uptime monitoring

A multi-client website monitoring platform. Clients sign up, add their websites and alert contacts, and get Telegram or email alerts when a site goes down or recovers, in English or Bahasa Indonesia.

The brand name, company name and contact details are settings in `.env` (`APP_NAME`, `COMPANY_NAME`, `CONTACT_EMAIL`, `CONTACT_WHATSAPP`). Change them any time.

## What's included

**Public pages**
- Landing page with features, how it works, pricing (prices are `Rp [PRICE]` placeholders in `monitor/i18n.py`)
- Sign-up and login, EN/ID language switch on every page

**Client dashboard**
- Overview: down-site banners, summary numbers, websites table (status, 30-day uptime, response, SSL expiry, last check), 24-hour response chart, recent incidents
- Add website (URL, name, optional keyword, check interval); check now, pause, resume, delete
- Incidents history
- Alert contacts (email, Telegram) with a "send test" button
- Settings: name, company, alert language, password

**Monitoring engine**
- Checks every site on its own interval, retries once before declaring it down
- One alert when a site goes down, one when it recovers (with outage duration), in the client's chosen language
- Keyword check (catches defacement and blank pages)
- SSL expiry warning 14 days ahead, at most once a day
- Telegram bot replies to `/start` with the chat ID, so clients can add themselves

**Security**
- Passwords hashed with scrypt; sessions in HttpOnly, SameSite cookies (Secure when `BASE_URL` is https)
- CSRF token on every form; login rate limit (5 failures per 15 minutes per IP and email)
- Each client sees and changes only their own sites and contacts
- Monitored URLs can't point at private or internal addresses (localhost, 10.x, 192.168.x, cloud metadata), checked by name, by IP and on every redirect
- Content-Security-Policy, X-Frame-Options and other security headers

## Deploy on the Hostinger VPS

```bash
# 1. Copy this folder to the VPS, e.g. /opt/uptime-platform
cd /opt/uptime-platform
cp .env.example .env          # fill in brand, Telegram and/or SMTP

# 2. Build and start
docker compose up -d --build
docker compose logs -f
```

The container is capped at 384 MB RAM and 0.75 CPU.

Open the site through an SSH tunnel until a domain is connected:

```bash
ssh -L 8080:127.0.0.1:8080 root@<vps-ip>     # then open http://localhost:8080
```

To put it on a domain, follow the comments in `docker-compose.yml`, then set `BASE_URL=https://your-domain` and `TRUST_PROXY=true` in `.env` and run `docker compose up -d`.

### Invite-only mode

Set `ALLOW_SIGNUP=false`, then create accounts yourself:

```bash
docker compose exec web python -m monitor create-user client@company.co.id "Client Name" --company "PT Client"
```

## Alert senders

- **WhatsApp (Api.co.id):** alerts use three Meta-approved Utility templates, `dipantau_site_down`, `dipantau_site_up` and `dipantau_ssl_expiry`, each in `id` and `en_US`. Set `APICOID_API_KEY`, and for delivery tracking create a webhook to `https://<domain>/webhooks/apicoid` and set `APICOID_WEBHOOK_SECRET`. Webhooks are verified with HMAC-SHA256 (`X-Webhook-Signature`). Clients add their number under Alert contacts; the "Send test" button sends the "back online" template with test values. Delivery status (sent, delivered, read, failed) shows next to each contact.

- **Telegram:** create a bot with `@BotFather`, put its token in `TELEGRAM_BOT_TOKEN` and its username in `TELEGRAM_BOT_USERNAME`. Clients message the bot `/start`, it replies with their chat ID, and they paste it into Alert contacts.
- **Email:** any SMTP mailbox. Port 465 uses SSL; other ports use STARTTLS.

## Alert escalation

Alerts escalate with how long a site has been down, counted from the first failed check (`monitor/escalation.py`):
dashboard notification at once, Telegram after 1 min, e-mail after 3, WhatsApp after 5, AI phone call after 10
(coming soon). While a site is down it is re-checked every 30 s on every plan so the steps fire on time. The "back
online" message goes only to channels that got the down alert; a site that fails again within 5 min of recovering
reopens the same incident (no repeat alerts). Admins tune all values under Admin → Settings → Alert timing.

| | Basic | Business | Managed |
|---|---|---|---|
| Standard ladder | ✓ | ✓ | ✓ |
| Own minutes per channel (Settings → Alert timing) | – | ✓ | ✓ |
| Critical sites (every channel at once) | – | ✓ | ✓ |
| "Still down" reminders on Telegram + e-mail | – | ✓ | ✓ |
| Per-person channel routing (Contacts → Edit) | – | – | ✓ |
| AI phone call (coming soon) | – | add-on | ✓ |

Every outage, recovery, reminder and SSL warning is also stored as an in-app notification (`/app/notifications`,
unread count in the sidebar).

## AI agents (MCP)

`/mcp` is a remote MCP server (Streamable HTTP, JSON responses, stateless) so customers can connect Claude, ChatGPT,
Cursor and other agents to their account. It serves both modern clients (protocol 2026-07-28: per-request `_meta`,
`server/discover`, mirrored `Mcp-Method`/`Mcp-Name` headers) and legacy `initialize` clients (2025-03-26 to 2025-11-25).

- **Tools** (all plans; plan limits apply): `get_account`, `list_monitors`, `get_monitor`, `list_incidents`,
  `list_contacts` (scope `read`); `add_monitor`, `update_monitor`, `pause_monitor`, `resume_monitor`, `check_now`,
  `delete_monitor` (needs `confirm: true`), `send_test_alert` (scope `write`).
- **API keys:** Settings → AI agents (`/app/mcp`), read-only or read & change, shown once, stored as SHA-256 hashes.
  Send as `Authorization: Bearer dpk_...`.
- **OAuth 2.1** (built in, for Claude.ai / ChatGPT connectors): protected-resource metadata at
  `/.well-known/oauth-protected-resource[/mcp]`, server metadata at `/.well-known/oauth-authorization-server`,
  `/oauth/authorize` (consent page; the user can leave out write access), `/oauth/token`, `/oauth/register` (dynamic
  registration), `/oauth/revoke`. PKCE S256 required, Client ID Metadata Documents supported, tokens bound to the
  `/mcp` resource (RFC 8707), `iss` in the redirect (RFC 9207), 1-hour access tokens, 60-day rotating refresh tokens
  (reuse of an old refresh token revokes the connection). Users disconnect apps on the same page.
- Limits: 120 MCP requests per minute per key or connection, 20 client registrations per IP per hour.

## Run locally

```bash
pip install -r requirements.txt
set -a && . ./.env && set +a
python -m monitor                 # http://localhost:8080
```

To test against sites on your own machine, set `ALLOW_PRIVATE_TARGETS=true` (never in production).

## Not built yet

- Billing and plan limits per tier (today every account gets `MAX_SITES_PER_USER`)
- Public status pages, monthly reports, multi-region checks, domain expiry
- Admin panel (use `create-user` and the SQLite database for now)
- Password reset by email

## Billing

Plans: Trial (14 days, Business features) → Basic Rp 50.000 / Business Rp 200.000 per month, or Managed (set by an admin).

1. The customer picks a plan on **Tagihan / Billing**. An invoice is created with a 3-digit unique code added to the total.
2. They transfer the exact total to an account listed on the invoice and upload the receipt (JPG/PNG/WEBP/PDF, max 5 MB; stored in `data/proofs`, served only to the owner and admins).
3. An admin confirms it on **Admin · Pembayaran** (`/app/admin/billing`); the plan activates. "Not found" sends it back with a reason.
4. Renewal invoices are issued 7 days before the period ends. Paying during the trial keeps the remaining trial days.
   Basic → Business is an immediate upgrade with credit for unused days; Business → Basic applies at renewal.
5. After the period ends, monitoring continues for `GRACE_DAYS` (3), then pauses until payment. Settings and history are kept.

Admins: set `ADMIN_EMAILS`, or, when no admin exists, open the one-time link printed in the server log
(`No admin yet. Log in as the owner, then open …/app/admin/claim?token=…`). Admins run on Managed with no expiry.
Reminders go to the account e-mail when SMTP is configured, and new receipts to the admins (plus `ADMIN_TELEGRAM_CHAT_ID`).

Adding Midtrans later: invoices already carry `method` and `gateway_ref`; a webhook handler only needs to verify the
notification and call `billing.apply_payment(store, invoice)`, the same function the admin approval uses.

## Plans (since Dec 2026)

Customers choose Basic or Business and monthly or yearly at sign-up, then get a 14-day trial on that plan.
Basic: 5 websites, 1 alert contact (WhatsApp/Telegram/e-mail), 5-minute checks. Business: 25 websites, 3 contacts,
1-minute checks, keyword checks. Yearly = 10× monthly by default. Managed: price, website and contact limits set
per client on the admin user page. Alerts only go to as many contacts as the plan allows (oldest first).

## Public website

- `/insight` and `/insight/<slug>`: articles written in Markdown in Admin → Artikel Insight (cover image, key points,
  category, tags, scheduling, per-article SEO, Google snippet preview). Raw HTML is escaped.
  Each article has a Bahasa Indonesia and an English version (tabs in the editor; either may be left out). Visitors get
  their language; a missing translation falls back to the other with a note. English lives at `?lang=en` with
  hreflang alternates and its own sitemap entry.
- Media library (Admin → Pustaka media): drag-and-drop multi-upload, images resized to 2000 px with EXIF/GPS removed,
  WebP thumbnails, alt text per language, usage tracking ("used in"), unused/no-alt filters, and a picker inside the
  article editor for inline images and covers. Files: `data/media/`, thumbnails `data/media/thumbs/`.
- Language: visitors from Indonesian IP addresses see Bahasa Indonesia, others English (offline GeoLite2 lookup,
  switchable in Admin → Pengaturan platform); their own EN/ID choice always wins.
- `/privasi` and `/cookie`: Privacy Policy and Cookie Policy (ID/EN), edited in Admin → Privasi & cookie. Templates
  follow UU 27/2022 (PDP); placeholders fill in company details, data retention and the live cookie list.
- Cookie banner + settings dialog on every page (works without JavaScript). Optional Google Analytics 4 / Meta Pixel
  load only after consent for that category; CSP widens automatically for the enabled tools. Choices are logged with a
  monthly pseudonymous visitor code (kept two years) and changing tools asks everyone again.
- `/kontak`: company details from Admin → Profil perusahaan, and a contact form (honeypot, minimum time on page,
  5 messages/hour per IP) that lands in Admin → Pesan masuk.
- SEO & GEO (Admin → SEO & GEO): titles/descriptions per page (ID/EN), title template, social image,
  Google/Bing verification, robots rules, AI-crawler access, FAQ (also FAQPage schema), llms.txt intro.
  Generated: `/sitemap.xml`, `/robots.txt`, `/llms.txt`, JSON-LD (Organization, WebSite, SoftwareApplication with
  prices, FAQPage, BlogPosting, BreadcrumbList, ContactPage), canonical and Open Graph tags.


## Free plan, referrals and onboarding e-mails

- **Free plan** (default at sign-up): `FREE_SITES` websites (10), 5-minute checks, Telegram and e-mail only, no expiry.
  A Free account can start one 14-day trial of Basic or Business from Billing. A paid plan or trial that is not paid
  (grace included) falls back to Free instead of pausing: checks slow to 5 minutes, sites over the limit are paused.
- **Referrals** (`monitor/referral.py`, page `/app/referral`, admin `/app/admin/referrals`): every account has a link
  `/r/CODE`. The new account gets +2 Free websites or a 30-day paid trial; the inviter gets +2 Free websites when the
  friend's first site answers a check (max +15) and Rp 50.000 credit when the friend pays. Credit comes off the
  inviter's next invoices automatically (and goes back if that invoice is voided). All values are set on the admin page.
- **Onboarding e-mails** (`monitor/lifecycle.py`, copy in `monitor/lifecycle_content.py`, template
  `templates/email/lifecycle.html`, admin `/app/admin/emails`): 9 e-mails over 21 days, EN/ID, sent through SMTP (SES)
  08:00–20:00 WIB, max one a day, only to accounts created after the series was switched on. One-click unsubscribe
  (`List-Unsubscribe`), clicks tracked through `/e/{id}`, previews and test sends on the admin page.
