# Going live: step by step

Expect about 1–2 hours the first time. You need a domain, a server, and a Claude API key. Everything else is in this repository.

## What to buy

| Item | Recommendation | Rough cost |
|------|----------------|-----------|
| **Domain** | Any registrar (Namecheap, Cloudflare, Porkbun). For a `.com.np` domain, register through Mercantile (register.com.np). It's free, but takes a few days and needs documents. | ~$10–15/year (.com) |
| **Server (VPS)** | Ubuntu 24.04, **2 GB RAM**, 1–2 CPU, 50 GB disk. Choose a **Singapore or Mumbai** data centre: fastest for readers in Nepal. Providers: DigitalOcean, Hetzner (Singapore), Vultr, Linode. | ~$6–15/month |
| **Claude API key** | console.anthropic.com → API keys. Add a monthly spending limit. | a few $/day at ~100 stories/day; measure in week 1 |

Don't use shared hosting (cPanel). The site needs a real server that runs Docker.

## 1. Point the domain at the server

In your domain registrar's DNS settings, add two **A records** pointing to your server's IP address:

| Type | Name | Value |
|------|------|-------|
| A | `@` | your server IP |
| A | `www` | your server IP |

DNS can take from a few minutes up to a few hours to take effect.

## 2. Install Docker on the server

Log in with `ssh root@YOUR_SERVER_IP`, then:

```bash
curl -fsSL https://get.docker.com | sh
```

## 3. Get the code onto the server

```bash
git clone https://github.com/udeep-dotcom/power.git portal
cd portal
git checkout ccr-88f9cb05-om386m   # or main, once merged
sudo chown -R 1000:1000 config     # lets the app save verified feed URLs
```

If the repository is private, GitHub will ask for a username and a **personal access token**, not your password. Create one at GitHub → Settings → Developer settings → Fine-grained tokens, with read-only access to this repository.

## 4. Fill in your settings

```bash
cp .env.example .env
nano .env
```

- `DOMAIN` / `PORTAL_BASE_URL`: your domain.
- `SECRET_KEY`: generate one with `python3 -c "import secrets; print(secrets.token_hex(32))"`.
- `EDITORS`: one `name:password` pair per editor, separated by commas. Use long passwords. The name is shown as "Approved by" on stories.
- `ANTHROPIC_API_KEY`: your Claude API key.

Then edit `config/site.json` (portal name in Nepali and English, domain, contact email). Edit `docs/EDITORIAL_CHARTER.md` and `.ne.md` to fill in every `[ ]` blank.

## 5. Check the news feeds

```bash
docker compose run --rm worker python -m portal check-feeds          # see what works
docker compose run --rm worker python -m portal check-feeds --save   # save working URLs
```

For any outlet still marked FAIL, find its RSS link on the outlet's website (often in the footer) and put it in `config/sources.json`, or remove the outlet. Then write each outlet's ownership and editorial leaning in `about_en` / `about_ne`. These appear on the public "Our sources" page.

## 6. Run the launch checklist

```bash
docker compose run --rm web python -m portal check
```

Every line should show `[x]`. Don't go public until it does.

## 7. Start

```bash
docker compose up -d --build
```

This starts three things:
- **web**: the website.
- **worker**: collects news every 15 minutes, groups it, drafts summaries, and takes a daily backup.
- **caddy**: gets and renews the free HTTPS certificate automatically.

Open `https://your-domain` for the site and `https://your-domain/admin` for the editor queue.

**Recommended:** keep the site private for the first two weeks. Run the trial with only editors looking, as described in the product spec. Nothing reaches the homepage until an editor approves it, so the site simply looks empty to the public.

## Everyday operations

| Task | Command |
|------|---------|
| See what the worker is doing | `docker compose logs -f worker` |
| Restart everything | `docker compose restart` |
| Update to new code | `git pull && docker compose up -d --build` |
| Copy backups off the server | `docker compose cp worker:/data/backups ./backups` then download them to another computer |

**Backups:** the worker saves one copy a day and keeps 14 days, **on the same server**. Copy them off the server regularly, at least weekly. If the server dies, backups on it die with it.

## If something goes wrong

- **Site doesn't load:** check that DNS points to the server (`ping your-domain`), then run `docker compose logs caddy`.
- **No stories in the editor queue:** run `docker compose logs worker`. The usual causes are no verified feeds or a missing or invalid API key. A story also needs at least 2 outlets covering it.
- **"Set EDITORS" message on /admin:** `EDITORS` is missing from `.env`. Fix it, then run `docker compose up -d`.
