import os, json, hmac, hashlib, sqlite3, time
from urllib.parse import parse_qsl
from flask import Flask, request, jsonify, send_from_directory
import requests

app = Flask(__name__, static_folder="webapp", static_url_path="")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_IDS = {int(x) for x in os.environ.get("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")
DB = os.environ.get("DB_PATH", "mrhelper.db")
API = f"https://api.telegram.org/bot{BOT_TOKEN}"

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, username TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, title TEXT, done INTEGER DEFAULT 0, created INTEGER);
        CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, title TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, title TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS finance(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, kind TEXT, amount REAL, note TEXT, created INTEGER);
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
    return {"keyboard":[[{"text":"📋 Vazifalar"},{"text":"📅 Kunlik reja"}],
        [{"text":"🎯 Maqsadlar"},{"text":"🔥 Odatlar"}],
        [{"text":"💰 Moliya"},{"text":"📚 Study Center"}],
        [{"text":"🤖 Life AI"},{"text":"📱 Ilovalarim"}],
        [{"text":"👤 Profil"}]],"resize_keyboard":True}

def send(chat_id, text, markup=None):
    payload={"chat_id":chat_id,"text":text}
    if markup: payload["reply_markup"]=markup
    tg("sendMessage",payload)

def handle_message(m):
    chat=m.get("chat",{}).get("id")
    user=m.get("from",{})
    uid=user.get("id")
    if not chat or not uid: return
    name=user.get("first_name","Do‘st")
    with db() as c:
        c.execute("INSERT OR REPLACE INTO users(id,name,username,created) VALUES(?,?,?,COALESCE((SELECT created FROM users WHERE id=?),?))",
                  (uid,name,user.get("username"),uid,int(time.time())))
    text=(m.get("text") or "").strip()
    if text.startswith("/start"):
        send(chat, f"Assalomu alaykum, {name}! 👋\n\nMRHELPER — UZNEXT LIFE'ning sodda Telegram yordamchisi.\nVazifalar, maqsadlar, odatlar va kundalik rejalaringizni boshqaring.", main_keyboard())
    elif text in ("/help","❓ Yordam"):
        send(chat,"Buyruqlar: /start — bosh menyu\nVazifalar — vazifalarni boshqarish\nMini App — pastdagi Web App tugmasi.")
    elif text == "📋 Vazifalar":
        with db() as c: rows=c.execute("SELECT id,title,done FROM tasks WHERE user_id=? ORDER BY id DESC LIMIT 10",(uid,)).fetchall()
        body="\n".join([f"{'✅' if x['done'] else '▫️'} {x['title']}" for x in rows]) or "Hozircha vazifalar yo‘q."
        send(chat,"📋 Vazifalaringiz:\n"+body+"\n\nYangi vazifa qo‘shish uchun Mini App'ni oching.")
    elif text == "🎯 Maqsadlar":
        with db() as c: rows=c.execute("SELECT title FROM goals WHERE user_id=? ORDER BY id DESC LIMIT 10",(uid,)).fetchall()
        send(chat,"🎯 Maqsadlar:\n"+("\n".join("• "+x["title"] for x in rows) or "Hozircha maqsad yo‘q.")+"\nMini App orqali qo‘shishingiz mumkin.")
    elif text == "🔥 Odatlar":
        with db() as c: rows=c.execute("SELECT title FROM habits WHERE user_id=? ORDER BY id DESC LIMIT 10",(uid,)).fetchall()
        send(chat,"🔥 Odatlar:\n"+("\n".join("• "+x["title"] for x in rows) or "Hozircha odat yo‘q.")+"\nMini App orqali qo‘shishingiz mumkin.")
    elif text == "💰 Moliya":
        with db() as c:
            total=c.execute("SELECT COALESCE(SUM(CASE WHEN kind='in' THEN amount ELSE -amount END),0) v FROM finance WHERE user_id=?",(uid,)).fetchone()["v"]
        send(chat,f"💰 Hisoblangan balans: {total:,.0f} so‘m\nYozuvlarni Mini App orqali kiriting.")
    elif text == "📅 Kunlik reja":
        send(chat,"📅 Kunlik reja\nBugungi rejangizni Mini App ichidagi Vazifalar bo‘limida tuzing.")
    elif text == "📚 Study Center":
        send(chat,"📚 Study Center\nIngliz tili: har kuni 5 ta yangi so‘z o‘rganing.\nMini App'ning keyingi yangilanishida testlar qo‘shiladi.")
    elif text == "🤖 Life AI":
        send(chat,"🤖 Life AI hozircha tayyorlanmoqda. AI funksiyasini ulash uchun keyin Gemini API kalitini Render'ga qo‘shamiz.")
    elif text == "📱 Ilovalarim":
        send(chat,"📱 Murodbek Apps\n• Murodbek School\n• Kimyouz\n• UZNEXT LIFE\n\nIlova havolalarini admin sozlamasidan qo‘shamiz.")
    elif text == "👤 Profil":
        with db() as c:
            n=c.execute("SELECT COUNT(*) n FROM tasks WHERE user_id=?",(uid,)).fetchone()["n"]
            done=c.execute("SELECT COUNT(*) n FROM tasks WHERE user_id=? AND done=1",(uid,)).fetchone()["n"]
        send(chat,f"👤 {name}\nID: {uid}\nVazifalar: {n}\nBajarilgan: {done}")
    else:
        send(chat,"Xabaringiz qabul qilindi. Menyudan bo‘lim tanlang yoki Mini App'ni oching.",main_keyboard())

@app.get("/")
def index():
    return send_from_directory("webapp","index.html")

@app.get("/health")
def health():
    return {"ok":True,"service":"MRHELPER"}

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
    data=request.headers.get("X-Telegram-Init-Data") or request.json.get("initData","") if request.is_json else request.headers.get("X-Telegram-Init-Data","")
    return verify_init_data(data)

@app.before_request
def protect_api():
    if request.path.startswith("/api/") and request.path not in ("/api/health",):
        u=current_user()
        if not u:
            return jsonify({"error":"Telegram Mini App orqali oching"}),401
        request.telegram_user=u
        uid=int(u["id"])
        with db() as c:
            c.execute("INSERT OR IGNORE INTO users(id,name,username,created) VALUES(?,?,?,?)",
                      (uid,u.get("first_name","User"),u.get("username"),int(time.time())))

@app.get("/api/data")
def data():
    uid=int(request.telegram_user["id"])
    with db() as c:
        def all_rows(table):
            return [dict(x) for x in c.execute(f"SELECT * FROM {table} WHERE user_id=? ORDER BY id DESC",(uid,)).fetchall()]
        tasks=all_rows("tasks"); habits=all_rows("habits"); goals=all_rows("goals"); finance=all_rows("finance")
    return jsonify({"tasks":tasks,"habits":habits,"goals":goals,"finance":finance})

@app.post("/api/item")
def add_item():
    uid=int(request.telegram_user["id"]); d=request.json or {}
    typ=d.get("type"); title=str(d.get("title","")).strip()
    if typ not in ("tasks","habits","goals") or not title or len(title)>180: return jsonify({"error":"Ma’lumot noto‘g‘ri"}),400
    with db() as c: c.execute(f"INSERT INTO {typ}(user_id,title,created) VALUES(?,?,?)",(uid,title,int(time.time())))
    return jsonify({"ok":True})

@app.post("/api/task/toggle")
def toggle_task():
    uid=int(request.telegram_user["id"]); d=request.json or {}
    with db() as c:
        c.execute("UPDATE tasks SET done=CASE WHEN done=0 THEN 1 ELSE 0 END WHERE id=? AND user_id=?",(int(d.get("id",0)),uid))
    return jsonify({"ok":True})

@app.post("/api/finance")
def add_finance():
    uid=int(request.telegram_user["id"]); d=request.json or {}
    try: amount=float(d.get("amount",0))
    except: return jsonify({"error":"Summa noto‘g‘ri"}),400
    if amount<=0 or amount>100000000000: return jsonify({"error":"Summa noto‘g‘ri"}),400
    kind=d.get("kind")
    if kind not in ("in","out"): return jsonify({"error":"Tur noto‘g‘ri"}),400
    with db() as c: c.execute("INSERT INTO finance(user_id,kind,amount,note,created) VALUES(?,?,?,?,?)",(uid,kind,amount,str(d.get("note",""))[:150],int(time.time())))
    return jsonify({"ok":True})

@app.post("/telegram/webhook")
def webhook():
    if WEBHOOK_SECRET and request.headers.get("X-Telegram-Bot-Api-Secret-Token") != WEBHOOK_SECRET:
        return "forbidden",403
    update=request.get_json(silent=True) or {}
    if "message" in update: handle_message(update["message"])
    return "ok"

if __name__=="__main__":
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))
