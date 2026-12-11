import os, json, hmac, hashlib, sqlite3, time, secrets, random
from urllib.parse import parse_qsl
from flask import Flask, request, jsonify, send_from_directory
import requests

app = Flask(__name__, static_folder="webapp", static_url_path="")
BOT_TOKEN=os.environ.get("BOT_TOKEN","")
ADMIN_IDS={int(x) for x in os.environ.get("ADMIN_IDS","").split(",") if x.strip().isdigit()}
WEBHOOK_SECRET=os.environ.get("WEBHOOK_SECRET","")
DB=os.environ.get("DB_PATH","mrhelper.db")
API=f"https://api.telegram.org/bot{BOT_TOKEN}"
app.config["JSON_AS_ASCII"]=False

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,username TEXT,created INTEGER,referred_by INTEGER);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,title TEXT,done INTEGER DEFAULT 0,created INTEGER, rewarded INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS finance(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,kind TEXT,amount REAL,note TEXT,created INTEGER);
        CREATE TABLE IF NOT EXISTS wallets(user_id INTEGER PRIMARY KEY,coins INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,amount INTEGER,kind TEXT,description TEXT,created INTEGER);
        CREATE TABLE IF NOT EXISTS promo_codes(code TEXT PRIMARY KEY,reward INTEGER NOT NULL,created_by INTEGER,created INTEGER,expires INTEGER,max_uses INTEGER,used_count INTEGER DEFAULT 0,active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS promo_redemptions(id INTEGER PRIMARY KEY AUTOINCREMENT,code TEXT,user_id INTEGER,created INTEGER,UNIQUE(code,user_id));
        CREATE TABLE IF NOT EXISTS referrals(inviter_id INTEGER,invitee_id INTEGER UNIQUE,created INTEGER,qualified INTEGER DEFAULT 0,PRIMARY KEY(inviter_id,invitee_id));
        """)
        # migrate existing starter DB safely
        user_cols=[r["name"] for r in c.execute("PRAGMA table_info(users)")]
        if "referred_by" not in user_cols: c.execute("ALTER TABLE users ADD COLUMN referred_by INTEGER")
        task_cols=[r["name"] for r in c.execute("PRAGMA table_info(tasks)")]
        if "rewarded" not in task_cols: c.execute("ALTER TABLE tasks ADD COLUMN rewarded INTEGER DEFAULT 0")
init_db()

def tg(method,data):
    if not BOT_TOKEN:return {}
    try:return requests.post(f"{API}/{method}",json=data,timeout=15).json()
    except Exception:return {}

def ensure_user(u,ref=None):
    uid=int(u["id"]); now=int(time.time())
    with db() as c:
        old=c.execute("SELECT id FROM users WHERE id=?",(uid,)).fetchone()
        if not old:
            inviter=int(ref) if ref and str(ref).isdigit() and int(ref)!=uid else None
            c.execute("INSERT INTO users(id,name,username,created,referred_by) VALUES(?,?,?,?,?)",
                (uid,u.get("first_name","User"),u.get("username"),now,inviter))
            c.execute("INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)",(uid,))
            if inviter:
                c.execute("INSERT OR IGNORE INTO referrals(inviter_id,invitee_id,created) VALUES(?,?,?)",(inviter,uid,now))
        else:
            c.execute("UPDATE users SET name=?,username=? WHERE id=?",(u.get("first_name","User"),u.get("username"),uid))
            c.execute("INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)",(uid,))

def credit(uid,amount,kind,desc):
    if amount<=0:return
    with db() as c:
        c.execute("INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)",(uid,))
        c.execute("UPDATE wallets SET coins=coins+? WHERE user_id=?",(amount,uid))
        c.execute("INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)",(uid,amount,kind,desc,int(time.time())))

def main_keyboard():
    return {"keyboard":[[{"text":"Vazifalar"},{"text":"Kunlik reja"}],[{"text":"Moliya"},{"text":"Study Center"}],[{"text":"MR Stars"},{"text":"Profil"}]],"resize_keyboard":True}

def send(chat,text,markup=None):
    p={"chat_id":chat,"text":text}
    if markup:p["reply_markup"]=markup
    tg("sendMessage",p)

def handle_message(m):
    chat=m.get("chat",{}).get("id"); u=m.get("from",{}); uid=u.get("id")
    if not chat or not uid:return
    txt=(m.get("text") or "").strip()
    ref=None
    if txt.startswith("/start"):
        bits=txt.split(maxsplit=1)
        if len(bits)>1 and bits[1].startswith("ref_"):ref=bits[1][4:]
    ensure_user(u,ref)
    if txt.startswith("/start"):
        send(chat,f"MRHELPER Workspace'ga xush kelibsiz, {u.get('first_name','')}.\nIshlaringiz, moliyangiz va MR Stars balansingizni boshqaring.",main_keyboard())
    elif txt=="Vazifalar":
        send(chat,"Vazifalaringizni Mini App ichidagi Smart Tasks bo‘limida boshqaring.")
    elif txt=="MR Stars":
        with db() as c:
            w=c.execute("SELECT coins FROM wallets WHERE user_id=?",(uid,)).fetchone()
        send(chat,f"MR Coins balansingiz: {w['coins'] if w else 0} MC\nMukofotlar va promo-kodlar Mini App ichida.")
    elif txt=="Profil":
        send(chat,f"Profil ID: {uid}\nMRHELPER hisobingiz faol.")
    else:send(chat,"Mini App orqali barcha imkoniyatlardan foydalaning.",main_keyboard())

@app.get("/")
def index():return send_from_directory("webapp","index.html")
@app.get("/health")
def health():return {"ok":True,"service":"MRHELPER","version":"2.0"}

def verify_init_data(raw):
    if not BOT_TOKEN or not raw:return None
    vals=dict(parse_qsl(raw,keep_blank_values=True)); received=vals.pop("hash",None)
    if not received:return None
    check="\n".join(f"{k}={v}" for k,v in sorted(vals.items()))
    secret=hmac.new(b"WebAppData",BOT_TOKEN.encode(),hashlib.sha256).digest()
    calc=hmac.new(secret,check.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc,received):return None
    try:
        auth=int(vals.get("auth_date","0"))
        if time.time()-auth>86400 or auth>time.time()+60:return None
        return json.loads(vals["user"])
    except Exception:return None

def current_user():
    raw=request.headers.get("X-Telegram-Init-Data","")
    if request.is_json:raw=raw or (request.json or {}).get("initData","")
    return verify_init_data(raw)

@app.before_request
def protect_api():
    if request.path.startswith("/api/") and request.path!="/api/health":
        u=current_user()
        if not u:return jsonify({"error":"Mini App'ni Telegram ichidan oching"}),401
        request.telegram_user=u
        ensure_user(u)

def uid():return int(request.telegram_user["id"])
def is_admin():return uid() in ADMIN_IDS

@app.get("/api/data")
def data():
    user=uid()
    with db() as c:
        tasks=[dict(x) for x in c.execute("SELECT id,title,done,created FROM tasks WHERE user_id=? ORDER BY id DESC",(user,))]
        wallet=c.execute("SELECT coins FROM wallets WHERE user_id=?",(user,)).fetchone()
        tx=[dict(x) for x in c.execute("SELECT amount,kind,description,created FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT 15",(user,))]
        refs=c.execute("SELECT COUNT(*) n FROM referrals WHERE inviter_id=?",(user,)).fetchone()["n"]
        fin=[dict(x) for x in c.execute("SELECT kind,amount,note,created FROM finance WHERE user_id=? ORDER BY id DESC LIMIT 20",(user,))]
    return jsonify({"tasks":tasks,"coins":wallet["coins"] if wallet else 0,"transactions":tx,"referrals":refs,"finance":fin,"is_admin":is_admin()})

@app.post("/api/tasks")
def add_task():
    d=request.json or {}; title=str(d.get("title","")).strip()
    if not title or len(title)>180:return jsonify(error="Vazifa nomi noto‘g‘ri"),400
    with db() as c:c.execute("INSERT INTO tasks(user_id,title,created) VALUES(?,?,?)",(uid(),title,int(time.time())))
    return jsonify(ok=True)

@app.post("/api/task/toggle")
def toggle_task():
    d=request.json or {}; user=uid()
    with db() as c:
        row=c.execute("SELECT done,rewarded FROM tasks WHERE id=? AND user_id=?",(int(d.get("id",0)),user)).fetchone()
        if not row:return jsonify(error="Vazifa topilmadi"),404
        if not row["done"]:
            c.execute("UPDATE tasks SET done=1 WHERE id=?",(int(d["id"]),))
            if not row["rewarded"]:
                c.execute("UPDATE tasks SET rewarded=1 WHERE id=?",(int(d["id"]),))
                c.execute("INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)",(user,))
                c.execute("UPDATE wallets SET coins=coins+5 WHERE user_id=?",(user,))
                c.execute("INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,5,'earn','Vazifa bajarildi',?)",(user,int(time.time())))
                referral=c.execute("SELECT inviter_id FROM referrals WHERE invitee_id=? AND qualified=0",(user,)).fetchone()
                if referral:
                    inviter=int(referral["inviter_id"])
                    c.execute("UPDATE referrals SET qualified=1 WHERE invitee_id=?",(user,))
                    c.execute("INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)",(inviter,))
                    c.execute("UPDATE wallets SET coins=coins+25 WHERE user_id=?",(inviter,))
                    c.execute("INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,25,'referral','Referral mukofoti',?)",(inviter,int(time.time())))
        else:c.execute("UPDATE tasks SET done=0 WHERE id=?",(int(d["id"]),))
    return jsonify(ok=True)

@app.post("/api/finance")
def add_finance():
    d=request.json or {}
    try:amount=float(d.get("amount",0))
    except:return jsonify(error="Summa noto‘g‘ri"),400
    if amount<=0 or amount>1e12 or d.get("kind") not in ("in","out"):return jsonify(error="Ma’lumot noto‘g‘ri"),400
    with db() as c:c.execute("INSERT INTO finance(user_id,kind,amount,note,created) VALUES(?,?,?,?,?)",(uid(),d["kind"],amount,str(d.get("note",""))[:150],int(time.time())))
    return jsonify(ok=True)

@app.post("/api/promo/redeem")
def redeem_promo():
    code=str((request.json or {}).get("code","")).strip()
    if not code.isdigit() or len(code)!=4:return jsonify(error="4 xonali kod kiriting"),400
    user=uid(); now=int(time.time())
    with db() as c:
        p=c.execute("SELECT * FROM promo_codes WHERE code=?",(code,)).fetchone()
        if not p or not p["active"]:return jsonify(error="Promo-kod topilmadi yoki faol emas"),404
        if now>p["expires"]:return jsonify(error="Promo-kod muddati tugagan"),410
        if p["used_count"]>=p["max_uses"]:return jsonify(error="Promo-kod limiti tugagan"),409
        try:c.execute("INSERT INTO promo_redemptions(code,user_id,created) VALUES(?,?,?)",(code,user,now))
        except sqlite3.IntegrityError:return jsonify(error="Bu kodni avval ishlatgansiz"),409
        c.execute("UPDATE promo_codes SET used_count=used_count+1 WHERE code=?",(code,))
        c.execute("INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)",(user,))
        c.execute("UPDATE wallets SET coins=coins+? WHERE user_id=?",(p["reward"],user))
        c.execute("INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,'promo',?,?)",(user,p["reward"],"Promo-kod "+code,now))
    return jsonify(ok=True,reward=p["reward"],message=f"+{p['reward']} MC hisobingizga qo‘shildi")

@app.get("/api/referral")
def referral():
    user=uid()
    with db() as c:
        n=c.execute("SELECT COUNT(*) n FROM referrals WHERE inviter_id=?",(user,)).fetchone()["n"]
    return jsonify(count=n,link=f"https://t.me/{os.environ.get('BOT_USERNAME','MrHelperBot')}?start=ref_{user}",reward_per_friend=25)

@app.post("/api/admin/promo")
def create_promo():
    if not is_admin():return jsonify(error="Admin ruxsati kerak"),403
    d=request.json or {}
    try:reward=max(1,min(100000,int(d.get("reward",100))));minutes=max(1,min(60,int(d.get("minutes",10))));limit=max(1,min(10000,int(d.get("limit",10))))
    except:return jsonify(error="Qiymatlar noto‘g‘ri"),400
    now=int(time.time())
    with db() as c:
        code=None
        for _ in range(100):
            candidate=f"{secrets.randbelow(10000):04d}"
            if not c.execute("SELECT 1 FROM promo_codes WHERE code=?",(candidate,)).fetchone():code=candidate;break
        if code is None:return jsonify(error="Kod yaratilmadi, qayta urinib ko‘ring"),500
        c.execute("INSERT INTO promo_codes(code,reward,created_by,created,expires,max_uses) VALUES(?,?,?,?,?,?)",(code,reward,uid(),now,now+minutes*60,limit))
    return jsonify(ok=True,code=code,reward=reward,minutes=minutes,limit=limit,expires=now+minutes*60)

@app.post("/telegram/webhook")
def webhook():
    if WEBHOOK_SECRET and request.headers.get("X-Telegram-Bot-Api-Secret-Token")!=WEBHOOK_SECRET:return "forbidden",403
    u=request.get_json(silent=True) or {}
    if "message" in u:handle_message(u["message"])
    return "ok"

if __name__=="__main__":app.run(host="0.0.0.0",port=int(os.environ.get("PORT",10000)))
