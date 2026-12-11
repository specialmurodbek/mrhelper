# MRHELPER 2.0

Premium Telegram Mini App MVP: professional dashboard, Smart Tasks, MR Coins, 4-digit promo codes (10-minute expiry configurable by admin), referral links, finance ledger.

## Render environment variables
- `BOT_TOKEN`: Telegram bot token (secret)
- `WEBHOOK_SECRET`: Telegram webhook secret token
- `ADMIN_IDS`: comma-separated Telegram numeric IDs
- `BOT_USERNAME`: bot username without @ (optional)
- `DB_PATH`: optional database path

## Deploy
Keep the existing Render service and environment variables. Upload the extracted project files to the existing GitHub repository root, replacing matching files. Render redeploys automatically.

## Important
- MR Coins are internal app reward points, not Telegram Stars.
- Direct user-to-user conversion or cash-out into Telegram Stars is not implemented; Telegram's official payment rules and eligible Stars mechanisms must be followed.
- Free Render filesystem storage may be ephemeral. Configure a persistent disk or managed PostgreSQL before relying on balances in production.
- Admin promo creation requires the Telegram user ID to be present in `ADMIN_IDS`.
- Promo codes are unique, 4 digits, expire after the configured duration (10 minutes by default), and enforce per-code use limits and one redemption per user.
