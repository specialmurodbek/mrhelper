# UZNEXT 2.1 — Telegram Mini App

## Included
- Flask Telegram webhook and Telegram Mini App authentication (`initData` HMAC verification).
- Tasks with internal MR Coins rewards.
- Income/expense records.
- 4-digit promo codes with expiry, usage limit and one redemption per user.
- Referral tracking (tracking only; reward qualification/payout is intentionally not enabled).
- Existing `users`, `tasks`, `habits`, `goals`, and `finance` tables are retained for compatibility.

## Render environment variables
- `BOT_TOKEN`: Telegram bot token (secret; never commit it).
- `WEBHOOK_SECRET`: secret token used by Telegram webhook.
- `ADMIN_IDS`: numeric Telegram user ID(s), comma-separated.
- `BOT_USERNAME`: bot username without `@`.

## Deploy
1. Back up the existing GitHub repository before replacing anything.
2. Upload the CONTENTS of this project folder to the repository root, not the enclosing folder.
3. On Render, check the service root directory is blank and the build/start commands match this README.
4. Keep the existing environment variables exactly as they are. Add `BOT_USERNAME` if referral links are needed. Do not change `DB_PATH` during this update.
5. Set the Telegram Mini App menu button URL to your Render service URL.
6. Set webhook only if needed: `https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://<SERVICE>.onrender.com/telegram/webhook&secret_token=<WEBHOOK_SECRET>`.
7. Verify `/health`.

## Important
- Database: the app keeps the original default SQLite filename `mrhelper.db` to avoid switching to a new empty database. Render free storage may be temporary; configure persistent storage only after backing up and deliberately migrating the existing database.
- This code preserves the old table names, but it does not automatically migrate a different schema.
- Referral links are recorded, but rewards are not paid until qualification and anti-abuse rules are implemented.
- MR Coins are internal app points, not Telegram Stars or cash. No conversion/cashout is implemented.
- Promo rewards are internal points. Admin creation endpoint is protected by `ADMIN_IDS`.
- The admin panel may appear in the interface for logged-in users, but server-side admin authorization is enforced.
- AI integration is not included yet; do not expect AI replies until a provider key and safe backend integration are added.
