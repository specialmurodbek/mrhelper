import os, json, hmac, hashlib, sqlite3, time, secrets, string
from urllib.parse import parse_qsl
from flask import Flask, request, jsonify, send_from_directory
import requests

app = Flask(__name__, static_folder="webapp", static_url_path="")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
BOT_USERNAME = os.environ.get("BOT_USERNAME", "").lstrip("@")
ADMIN_IDS = {int(x) for x in os.environ.get("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")
DB = os.environ.get("DB_PATH", "mrhelper.db")
API = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else ""

def db():
    c = sqlite3.connect(DB, timeout=20)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    with db() as c:
        # Keep the original MRHELPER tables intact for compatibility.
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, username TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, title TEXT, done INTEGER DEFAULT 0, created INTEGER);
        CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, title TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, title TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS finance(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, kind TEXT, amount REAL, note TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS wallets(user_id INTEGER PRIMARY KEY, coins INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, amount INTEGER NOT NULL, kind TEXT NOT NULL, description TEXT, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS promo_codes(code TEXT PRIMARY KEY, reward INTEGER NOT NULL, usage_limit INTEGER NOT NULL, expires INTEGER NOT NULL, created_by INTEGER NOT NULL, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS promo_redemptions(id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL, user_id INTEGER NOT NULL, created INTEGER NOT NULL, UNIQUE(code,user_id));
        CREATE TABLE IF NOT EXISTS referrals(inviter_id INTEGER NOT NULL, invitee_id INTEGER NOT NULL UNIQUE, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS user_themes(user_id INTEGER NOT NULL, theme_id TEXT NOT NULL, purchased INTEGER NOT NULL, PRIMARY KEY(user_id,theme_id));
        CREATE TABLE IF NOT EXISTS user_settings(user_id INTEGER PRIMARY KEY, active_theme TEXT NOT NULL DEFAULT 'midnight');
        """)
init_db()

def tg(method, data):
    if not BOT_TOKEN: return {}
    try:
        r = requests.post(f"{API}/{method}", json=data, timeout=15)
        return r.json()
    except Exception:
        return {}

def main_keyboard():
    return {"keyboard":[[{"text":"📋 Vazifalar"},{"text":"💰 Moliya"}],
        [{"text":"📅 Reja"},{"text":"📚 Study Center"}],
        [{"text":"🤖 UZNEXT AI"},{"text":"👤 Profil"}]],
        "resize_keyboard":True}

def send(chat_id, text, markup=None):
    payload={"chat_id":chat_id,"text":text}
    if markup: payload["reply_markup"]=markup
    tg("sendMessage",payload)

def handle_message(m):
    chat=m.get("chat",{}).get("id"); user=m.get("from",{}); uid=user.get("id")
    if not chat or not uid: return
    name=user.get("first_name","Do‘st")
    text=(m.get("text") or "").strip()
    with db() as c:
        c.execute("INSERT OR IGNORE INTO users(id,name,username,created) VALUES(?,?,?,?)",
                  (uid,name,user.get("username"),int(time.time())))
        c.execute("UPDATE users SET name=?,username=? WHERE id=?",(name,user.get("username"),uid))
    if text.startswith("/start"):
        parts=text.split(maxsplit=1)
        if len(parts)>1 and parts[1].startswith("ref_"):
            try:
                inviter=int(parts[1][4:])
                if inviter != uid:
                    with db() as c:
                        c.execute("INSERT OR IGNORE INTO referrals(inviter_id,invitee_id,created) VALUES(?,?,?)",(inviter,uid,int(time.time())))
            except ValueError: pass
        send(chat,f"Assalomu alaykum, {name}!\n\nUZNEXT — kundalik ishlaringiz, vazifalaringiz va moliyangizni bir joyda boshqarish platformasi.\nMini App'ni ochib boshlang.",main_keyboard())
    elif text in ("/help","❓ Yordam"):
        send(chat,"Buyruqlar: /start — bosh menyu\n📋 Vazifalar — vazifalaringiz\n💰 Moliya — balans\nMini App — ilovaning asosiy oynasi.")
    elif text == "📋 Vazifalar":
        with db() as c:
            rows=c.execute("SELECT title,done FROM tasks WHERE user_id=? ORDER BY id DESC LIMIT 10",(uid,)).fetchall()
        body="\n".join([f"{'✓' if x['done'] else '•'} {x['title']}" for x in rows]) or "Hozircha vazifa yo‘q."
        send(chat,"Vazifalaringiz:\n"+body+"\n\nYangi vazifa qo‘shish uchun Mini App'ni oching.")
    elif text == "💰 Moliya":
        with db() as c:
            total=c.execute("SELECT COALESCE(SUM(CASE WHEN kind='in' THEN amount ELSE -amount END),0) v FROM finance WHERE user_id=?",(uid,)).fetchone()["v"]
        send(chat,f"Hisoblangan balans: {total:,.0f} so‘m\nYozuvlarni Mini App orqali kiriting.")
    elif text == "📅 Reja":
        send(chat,"Kunlik rejangizni UZNEXT Mini App ichidagi Vazifalar bo‘limida boshqaring.")
    elif text == "📚 Study Center":
        send(chat,"Study Center — o‘qish va bilimlarni rivojlantirish bo‘limi. Yangi darslar bosqichma-bosqich qo‘shiladi.")
    elif text == "🤖 UZNEXT AI":
        send(chat,"UZNEXT AI bo‘limi tayyorlanmoqda. AI xizmatini yoqish uchun keyinchalik API kaliti ulanadi.")
    elif text == "👤 Profil":
        with db() as c:
            n=c.execute("SELECT COUNT(*) n FROM tasks WHERE user_id=?",(uid,)).fetchone()["n"]
            done=c.execute("SELECT COUNT(*) n FROM tasks WHERE user_id=? AND done=1",(uid,)).fetchone()["n"]
            coins=c.execute("SELECT coins FROM wallets WHERE user_id=?",(uid,)).fetchone()
        send(chat,f"{name}\nID: {uid}\nVazifalar: {n}\nBajarilgan: {done}\nMR Coins: {coins['coins'] if coins else 0}")
    else:
        send(chat,"Xabaringiz qabul qilindi. Menyudan bo‘lim tanlang yoki UZNEXT Mini App'ni oching.",main_keyboard())

def verify_init_data(init_data):
    if not BOT_TOKEN or not init_data: return None
    vals=dict(parse_qsl(init_data,keep_blank_values=True))
    received=vals.pop("hash",None)
    if not received: return None
    check="\n".join(f"{k}={v}" for k,v in sorted(vals.items()))
    secret=hmac.new(b"WebAppData",BOT_TOKEN.encode(),hashlib.sha256).digest()
    calc=hmac.new(secret,check.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc,received): return None
    try:
        if time.time()-int(vals.get("auth_date","0")) > 86400: return None
        return json.loads(vals["user"])
    except Exception: return None

def current_user():
    data=request.headers.get("X-Telegram-Init-Data","")
    if not data and request.is_json:
        data=(request.get_json(silent=True) or {}).get("initData","")
    return verify_init_data(data)

@app.before_request
def protect_api():
    if request.path.startswith("/api/") and request.path not in ("/api/health",):
        u=current_user()
        if not u: return jsonify({"error":"Ilovani Telegram ichidan oching."}),401
        request.telegram_user=u
        uid=int(u["id"])
        with db() as c:
            c.execute("INSERT OR IGNORE INTO users(id,name,username,created) VALUES(?,?,?,?)",
                      (uid,u.get("first_name","User"),u.get("username"),int(time.time())))
            c.execute("INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)",(uid,))

@app.get("/")
def index(): return send_from_directory("webapp","index.html")
@app.get("/health")
def health(): return {"ok":True,"service":"UZNEXT"}
@app.get("/api/health")
def api_health(): return {"ok":True}

@app.get("/api/data")
def data():
    uid=int(request.telegram_user["id"])
    with db() as c:
        tasks=[dict(x) for x in c.execute("SELECT * FROM tasks WHERE user_id=? ORDER BY id DESC",(uid,))]
        finance=[dict(x) for x in c.execute("SELECT * FROM finance WHERE user_id=? ORDER BY id DESC LIMIT 50",(uid,))]
        wallet=c.execute("SELECT coins FROM wallets WHERE user_id=?",(uid,)).fetchone()
        tx=[dict(x) for x in c.execute("SELECT * FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT 20",(uid,))]
    return jsonify({"tasks":tasks,"finance":finance,"coins":wallet["coins"] if wallet else 0,"transactions":tx})

@app.post("/api/task")
def add_task():
    uid=int(request.telegram_user["id"]); d=request.get_json(silent=True) or {}
    title=str(d.get("title","")).strip()
    if not title or len(title)>180: return jsonify({"error":"Vazifa nomi noto‘g‘ri"}),400
    with db() as c: c.execute("INSERT INTO tasks(user_id,title,done,created) VALUES(?,?,0,?)",(uid,title,int(time.time())))
    return jsonify({"ok":True})

@app.post("/api/task/toggle")
def toggle_task():
    uid=int(request.telegram_user["id"]); d=request.get_json(silent=True) or {}; task_id=int(d.get("id",0))
    with db() as c:
        row=c.execute("SELECT done FROM tasks WHERE id=? AND user_id=?",(task_id,uid)).fetchone()
        if not row: return jsonify({"error":"Vazifa topilmadi"}),404
        new_done=0 if row["done"] else 1
        c.execute("UPDATE tasks SET done=? WHERE id=? AND user_id=?",(new_done,task_id,uid))
        # Completing a task does not award currency; MC is reserved for cosmetic purchases.
    return jsonify({"ok":True,"done":bool(new_done)})

@app.post("/api/finance")
def add_finance():
    uid=int(request.telegram_user["id"]); d=request.get_json(silent=True) or {}
    try: amount=float(d.get("amount",0))
    except (TypeError,ValueError): return jsonify({"error":"Summa noto‘g‘ri"}),400
    if amount<=0 or amount>100000000000: return jsonify({"error":"Summa noto‘g‘ri"}),400
    kind=d.get("kind")
    if kind not in ("in","out"): return jsonify({"error":"Tur noto‘g‘ri"}),400
    with db() as c: c.execute("INSERT INTO finance(user_id,kind,amount,note,created) VALUES(?,?,?,?,?)",(uid,kind,amount,str(d.get("note",""))[:150],int(time.time())))
    return jsonify({"ok":True})

@app.post("/api/promo/redeem")
def redeem_promo():
    uid=int(request.telegram_user["id"]); d=request.get_json(silent=True) or {}
    code=str(d.get("code","")).strip().upper()
    if len(code)!=4 or not code.isdigit(): return jsonify({"error":"4 xonali kod kiriting"}),400
    now=int(time.time())
    with db() as c:
        promo=c.execute("SELECT * FROM promo_codes WHERE code=?",(code,)).fetchone()
        if not promo: return jsonify({"error":"Promo-kod topilmadi"}),404
        if promo["expires"]<now: return jsonify({"error":"Promo-kod muddati tugagan"}),400
        used=c.execute("SELECT COUNT(*) n FROM promo_redemptions WHERE code=?",(code,)).fetchone()["n"]
        if used>=promo["usage_limit"]: return jsonify({"error":"Promo-kod limiti tugagan"}),400
        try:
            c.execute("INSERT INTO promo_redemptions(code,user_id,created) VALUES(?,?,?)",(code,uid,now))
        except sqlite3.IntegrityError:
            return jsonify({"error":"Bu koddan avval foydalangansiz"}),409
        # Correct transaction insert: 5 columns and 5 values.
        c.execute("UPDATE wallets SET coins=coins+? WHERE user_id=?",(promo["reward"],uid))
        c.execute("INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)",
                  (uid,promo["reward"],"promo",f"Promo {code}",now))
    return jsonify({"ok":True,"reward":promo["reward"]})

@app.post("/api/admin/promo")
def create_promo():
    uid=int(request.telegram_user["id"])
    if uid not in ADMIN_IDS: return jsonify({"error":"Ruxsat yo‘q"}),403
    d=request.get_json(silent=True) or {}
    code=str(d.get("code","")).strip()
    try:
        reward=int(d.get("reward",0)); limit=int(d.get("limit",1)); minutes=int(d.get("minutes",10))
    except (TypeError,ValueError): return jsonify({"error":"Qiymatlar noto‘g‘ri"}),400
    if not code: code="".join(secrets.choice(string.digits) for _ in range(4))
    if len(code)!=4 or not code.isdigit() or not 1<=reward<=100000 or not 1<=limit<=100000 or not 1<=minutes<=1440:
        return jsonify({"error":"Kod 4 raqamli, mukofot/limit/muddat esa ruxsat etilgan oraliqda bo‘lsin"}),400
    now=int(time.time())
    with db() as c:
        try: c.execute("INSERT INTO promo_codes(code,reward,usage_limit,expires,created_by,created) VALUES(?,?,?,?,?,?)",
                       (code,reward,limit,now+minutes*60,uid,now))
        except sqlite3.IntegrityError: return jsonify({"error":"Bu kod allaqachon mavjud"}),409
    return jsonify({"ok":True,"code":code,"reward":reward,"limit":limit,"expires_in_minutes":minutes})

@app.get("/api/referral")
def referral():
    uid=int(request.telegram_user["id"])
    with db() as c: count=c.execute("SELECT COUNT(*) n FROM referrals WHERE inviter_id=?",(uid,)).fetchone()["n"]
    link=f"https://t.me/{BOT_USERNAME}?start=ref_{uid}" if BOT_USERNAME else ""
    return jsonify({"count":count,"link":link,"note":"Takliflar hozircha qayd etiladi; mukofot shartlari keyingi bosqichda faollashtiriladi."})

THEMES = {
    "midnight": {"name":"Midnight Purple", "price":0, "colors":["#090711","#8b5cf6","#c4b5fd"]},
    "ocean": {"name":"Deep Ocean", "price":80, "colors":["#07131e","#0ea5e9","#7dd3fc"]},
    "emerald": {"name":"Emerald Night", "price":120, "colors":["#071710","#10b981","#6ee7b7"]},
    "sunset": {"name":"Royal Sunset", "price":150, "colors":["#1b0c18","#ec4899","#f9a8d4"]},
    "gold": {"name":"Black Gold", "price":200, "colors":["#17130a","#d4a84f","#f5df9b"]}
}

@app.get("/api/studio")
def studio_data():
    uid=int(request.telegram_user["id"])
    with db() as c:
        c.execute("INSERT OR IGNORE INTO user_settings(user_id,active_theme) VALUES(?, 'midnight')",(uid,))
        owned=[x["theme_id"] for x in c.execute("SELECT theme_id FROM user_themes WHERE user_id=?",(uid,)).fetchall()]
        active=c.execute("SELECT active_theme FROM user_settings WHERE user_id=?",(uid,)).fetchone()["active_theme"]
        wallet=c.execute("SELECT coins FROM wallets WHERE user_id=?",(uid,)).fetchone()
    owned=list(set(owned+['midnight']))
    return jsonify({"themes":THEMES,"owned":owned,"active":active,"coins":wallet["coins"] if wallet else 0})

@app.post("/api/studio/buy")
def studio_buy():
    uid=int(request.telegram_user["id"]); d=request.get_json(silent=True) or {}; tid=str(d.get("theme_id",""))
    if tid not in THEMES: return jsonify({"error":"Dizayn topilmadi"}),404
    price=THEMES[tid]["price"]
    with db() as c:
        if c.execute("SELECT 1 FROM user_themes WHERE user_id=? AND theme_id=?",(uid,tid)).fetchone() or tid=="midnight":
            return jsonify({"error":"Bu dizayn sizda bor"}),409
        wallet=c.execute("SELECT coins FROM wallets WHERE user_id=?",(uid,)).fetchone()
        if not wallet or wallet["coins"]<price: return jsonify({"error":"MC yetarli emas"}),400
        now=int(time.time())
        c.execute("UPDATE wallets SET coins=coins-? WHERE user_id=?",(price,uid))
        c.execute("INSERT INTO user_themes(user_id,theme_id,purchased) VALUES(?,?,?)",(uid,tid,now))
        c.execute("INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)",(uid,-price,"cosmetic",f"{THEMES[tid]['name']} dizayni",now))
    return jsonify({"ok":True,"coins":wallet["coins"]-price})

@app.post("/api/studio/equip")
def studio_equip():
    uid=int(request.telegram_user["id"]); d=request.get_json(silent=True) or {}; tid=str(d.get("theme_id",""))
    if tid not in THEMES: return jsonify({"error":"Dizayn topilmadi"}),404
    with db() as c:
        if tid!="midnight" and not c.execute("SELECT 1 FROM user_themes WHERE user_id=? AND theme_id=?",(uid,tid)).fetchone():
            return jsonify({"error":"Avval dizaynni sotib oling"}),403
        c.execute("INSERT INTO user_settings(user_id,active_theme) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET active_theme=excluded.active_theme",(uid,tid))
    return jsonify({"ok":True,"active":tid})

@app.post("/telegram/webhook")
def webhook():
    if WEBHOOK_SECRET and request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        return "forbidden",403
    update=request.get_json(silent=True) or {}
    if "message" in update: handle_message(update["message"])
    return "ok"

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))
