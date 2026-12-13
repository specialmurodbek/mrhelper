# UZNEXT 1.2 — Premium Telegram Mini App

Incremental upgrade of the supplied UZNEXT 1.1.1.1 project. Existing Flask webhook, Telegram Mini App `initData` verification, personal tasks, finance records, MC wallet, promo history and MC Design Studio are retained. Database changes are additive; existing balances are not overwritten.

## Added in 1.2
- 100 seeded digital gifts with MC prices, private wishes, registered-user lookup, gift history and future delivery queue.
- Telegram share text for sending the ready-made gift greeting to a chat; the share URL includes the sender's referral deep link.
- News feed, admin news publishing and event feed; a New Year 2027 event is seeded.
- Admin-created campaign tasks, optional required-channel membership checks, claim queue and admin approval/rejection.
- Referral bonus: 50 MC for a newly registered user arriving through `?start=ref_<telegram_user_id>`. Duplicate/self referrals are prevented by unique constraints and first-registration checks.
- MC transfer by registered Telegram username, promo codes, admin wallet adjustments and transaction history.
- Three-language onboarding greeting (Uzbek/Russian/English), language preference, optional required-channel gate and admin panel.
- One-time 10,000,000 MC admin grant, recorded as a transaction so it is not repeated on restarts.
- Existing MC cosmetic theme store retained.

## Required Render environment variables
- `BOT_TOKEN`: Telegram bot token (secret; never commit it).
- `WEBHOOK_SECRET`: Telegram webhook secret token.
- `ADMIN_IDS`: numeric Telegram user ID(s), comma-separated. Must include the owner's Telegram ID.
- `BOT_USERNAME`: bot username without `@` (for referral links).
- `WEBAPP_URL`: optional public HTTPS Mini App URL; Render falls back to `RENDER_EXTERNAL_URL` for the bot launch button.
- `DB_PATH`: keep the existing database path / `mrhelper.db`; do not switch it during an upgrade.
- `REQUIRED_CHANNELS`: optional comma-separated public channel usernames, e.g. `@uznext_news,@uznext_updates`. The bot must be an administrator in each channel so `getChatMember` can verify subscriptions. Leave blank to disable global forced subscription.
- `CRON_SECRET`: a long random secret used by the scheduled-gift delivery endpoint.

## Deploy safely
1. Back up the existing GitHub repository and the existing `mrhelper.db` database before replacing files.
2. Upload the CONTENTS of this ZIP to the repository root, not the enclosing folder.
3. Keep the existing Render environment variables and `DB_PATH`. Add `BOT_USERNAME`, `REQUIRED_CHANNELS` (optional), and `CRON_SECRET` if missing.
4. Ensure the bot is admin in any channel used for forced subscription or campaign-task membership verification.
5. Keep the current webhook URL and secret. The webhook path remains `/telegram/webhook`.
6. Confirm `https://YOUR-SERVICE.onrender.com/health` returns `{"ok":true,"service":"UZNEXT 1.2"}`.
7. Keep the Telegram Mini App menu button pointed at the same service URL.

## Scheduled gift delivery
Future gifts are queued in SQLite. To deliver them close to the selected time, configure an external cron service to call this URL every minute:

`https://YOUR-SERVICE.onrender.com/api/cron/deliver-gifts?key=YOUR_CRON_SECRET`

The endpoint returns 403 unless `CRON_SECRET` matches. The Telegram webhook also checks for due gifts whenever an update arrives, but the external cron is what provides regular timing while the bot is otherwise idle.

## Important behavior and limitations
- MC are internal virtual points only; they are not cash and are not Telegram Stars.
- Gifts and MC transfers require the recipient to have registered/opened the bot. Telegram may prevent direct bot messages to users who have not started the bot; the in-app notification remains stored.
- The ready-made greeting is shared to a Telegram chat through Telegram's share interface. The user confirms the chat and sends it.
- Scheduled Telegram delivery requires the external cron above and the recipient to have started the bot.
- Campaign tasks without a channel are manually reviewed by an admin. For a channel task, the bot must be an admin in that channel.
- Referral reward is issued only once for a genuinely new user who starts the bot with the referral deep link. Existing users do not generate repeat rewards.
- Render free filesystem storage can be ephemeral. Use a persistent disk or managed database for production, after backing up and deliberately migrating the current SQLite data.
- Static checks passed: Python compilation, JavaScript syntax, SQLite schema creation, legacy `lang` migration, UI element references and 100-gift catalogue count. Flask/Telegram/Render live integration was not run in this environment. Configure secrets and test in a private Telegram environment before announcing it publicly.
