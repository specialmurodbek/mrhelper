# MRHELPER — UZNEXT LIFE Mini

## Render Environment Variables
- `BOT_TOKEN`: BotFather token (secret)
- `WEBHOOK_SECRET`: Render'da yarating yoki uzun tasodifiy qiymat kiriting
- `ADMIN_IDS`: admin Telegram numeric ID'lari, vergul bilan

## Deploy
1. GitHub'da yangi repository ochib, ushbu papka fayllarini yuklang.
2. Render → New → Web Service → GitHub repository'ni ulang.
3. Environment variables'ni kiriting.
4. Deploy tugagach, `https://YOUR-SERVICE.onrender.com/health` ni tekshiring.
5. Telegram webhook'ni bir marta sozlang:
   `https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://YOUR-SERVICE.onrender.com/telegram/webhook&secret_token=YOUR_WEBHOOK_SECRET`
   URL ichidagi token/secret'ni hech kimga yubormang yoki ommaga joylamang.

## Telegram Mini App ulash
1. BotFather → /mybots → MRHELPER → Bot Settings → Menu Button.
2. Web App URL sifatida Render URL'ini kiriting.
3. Mini App Telegram ichida ochilganda Telegram initData orqali tekshiriladi.

## Eslatma
Bu boshlang'ich MVP. SQLite Render free instance'da doimiy disk bo'lmasa deploy/restart paytida yo'qolishi mumkin. Ishonchli production uchun Render Persistent Disk yoki PostgreSQL ulang. AI hozircha placeholder; Gemini API key qo'shilgach ulanadi.
