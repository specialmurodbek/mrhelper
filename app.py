import os, json, hmac, hashlib, sqlite3, time, secrets, string, base64
from urllib.parse import parse_qsl, urlparse
from flask import Flask, request, jsonify, send_from_directory
import requests

app = Flask(__name__, static_folder='webapp', static_url_path='')
BOT_TOKEN=os.environ.get('BOT_TOKEN','')
BOT_USERNAME=os.environ.get('BOT_USERNAME','uznextlifebot').lstrip('@') or 'uznextlifebot'
WEBAPP_URL=os.environ.get('WEBAPP_URL',os.environ.get('RENDER_EXTERNAL_URL','')).rstrip('/')
ADMIN_IDS={int(x) for x in os.environ.get('ADMIN_IDS','').split(',') if x.strip().isdigit()}
ADMIN_USERNAME=os.environ.get('ADMIN_USERNAME','ikhtiyorov_M').lstrip('@').lower()
WEBHOOK_SECRET=os.environ.get('WEBHOOK_SECRET','')
CRON_SECRET=os.environ.get('CRON_SECRET','')
REQUIRED_CHANNELS=[x.strip() for x in os.environ.get('REQUIRED_CHANNELS','').split(',') if x.strip()]
DB=os.environ.get('DB_PATH','mrhelper.db')
API=f'https://api.telegram.org/bot{BOT_TOKEN}' if BOT_TOKEN else ''
NOW=lambda:int(time.time())

def db():
    c=sqlite3.connect(DB,timeout=25)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def tg(method,data):
    if not BOT_TOKEN:return {}
    try:
        r=requests.post(f'{API}/{method}',json=data,timeout=15); return r.json()
    except Exception:return {}

GIFT_NAMES=[
('🍬 Konfet',5),('🍭 Lollipop',7),('🍫 Shokolad',10),('🍊 Mandarin',8),('🍎 Olma',8),('🌷 Lola',15),('🌹 Atirgul',20),('🌻 Kungaboqar',18),('💐 Guldasta',35),('🎈 Shar',12),
('🧸 Ayiqcha',45),('🐱 Mushukcha',40),('🐶 Kuchukcha',40),('🐰 Quyoncha',38),('🐼 Panda',55),('🦊 Tulki',50),('🐥 Jo‘ja',25),('🦋 Kapalak',22),('🐬 Delfin',60),('🦄 Unicorn',75),
('🍰 Tort',35),('🧁 Keks',18),('🍩 Ponchik',15),('🍓 Qulupnay',12),('🍉 Tarvuz',15),('🍇 Uzum',14),('🍒 Gilos',14),('🍍 Ananas',20),('🥝 Kivi',12),('🍯 Asal',18),
('☕ Qahva',15),('🧋 Bubble tea',25),('🥤 Ichimlik',12),('🍕 Pitsa',30),('🍔 Burger',30),('🍟 Fri',18),('🍿 Popkorn',20),('🍪 Pechenye',15),('🥨 Pretzel',16),('🍦 Muzqaymoq',18),
('🎁 Sovg‘a qutisi',40),('🎀 Bant',20),('💌 Xat',12),('📚 Kitob',35),('✏️ Qalam',10),('🎨 Palitra',45),('🎧 Quloqchin',100),('🎮 Gamepad',120),('⌚ Soat',150),('📷 Kamera',180),
('🌙 Oy',80),('⭐ Yulduz',90),('🌈 Kamalak',70),('☀️ Quyosh',75),('🌌 Galaktika',250),('🪐 Saturn',220),('☄️ Kometa',190),('🌟 Sehrli yulduz',160),('🧿 Tumor',100),('🔮 Kristall shar',180),
('💎 Olmos',500),('💠 Safir',420),('❤️ Yoqut',400),('💚 Zumrad',450),('🪙 Oltin tanga',300),('🏅 Medal',350),('🏆 Kubok',600),('👑 Toj',900),('💍 Uzuk',550),('📿 Marvarid',480),
('🏰 Saroy',1500),('🏯 Qasr',1300),('🏡 Orzu uyi',1000),('🚀 Raketa',750),('🛸 UFO',850),('🚗 Sport avtomobil',1200),('🛥️ Yaxta',1800),('✈️ Shaxsiy samolyot',2200),('🏝️ Orol',2500),('🌋 Vulkan',900),
('🎄 Yangi yil archasi',300),('⛄ Qorbobo',250),('🎅 Santa',350),('🦌 Bug‘u',280),('❄️ Qor parchasi',80),('🧦 Sovg‘a paypoq',100),('🔔 Qo‘ng‘iroq',90),('🕯️ Sham',70),('🎆 Feyerverk',400),('🥂 Bayram',350),
('🪽 Farishta qanoti',700),('🐉 Ajdarho',1100),('🦁 Sher',800),('🦚 Tovus',650),('🗝️ Oltin kalit',500),('🛡️ Qalqon',450),('⚔️ Afsonaviy qilich',1000),('🧙 Sehrgar shlyapasi',750),('🏆 Afsona kubogi',2000),('🌠 Orzular yulduzi',3000)
]

def init_db():
  with db() as c:
    c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,username TEXT,created INTEGER);
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,title TEXT,done INTEGER DEFAULT 0,created INTEGER);
    CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,title TEXT,created INTEGER);
    CREATE TABLE IF NOT EXISTS habit_logs(id INTEGER PRIMARY KEY AUTOINCREMENT,habit_id INTEGER NOT NULL,user_id INTEGER NOT NULL,day TEXT NOT NULL,created INTEGER NOT NULL,UNIQUE(habit_id,user_id,day));
    CREATE TABLE IF NOT EXISTS wellness_logs(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,day TEXT NOT NULL,water INTEGER NOT NULL DEFAULT 0,sleep REAL NOT NULL DEFAULT 0,mood TEXT NOT NULL DEFAULT '',activity INTEGER NOT NULL DEFAULT 0,note TEXT NOT NULL DEFAULT '',UNIQUE(user_id,day));
    CREATE TABLE IF NOT EXISTS trips(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,title TEXT NOT NULL,destination TEXT NOT NULL DEFAULT '',start_date TEXT NOT NULL DEFAULT '',end_date TEXT NOT NULL DEFAULT '',budget REAL NOT NULL DEFAULT 0,note TEXT NOT NULL DEFAULT '',created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS vault_notes(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL DEFAULT '',created INTEGER NOT NULL,updated INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS creator_ideas(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,title TEXT NOT NULL,kind TEXT NOT NULL DEFAULT 'idea',body TEXT NOT NULL DEFAULT '',created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS arena_challenges(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,title TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',completed INTEGER NOT NULL DEFAULT 0,created INTEGER NOT NULL,completed_at INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS edu_profiles(user_id INTEGER PRIMARY KEY,role TEXT NOT NULL,child_username TEXT NOT NULL DEFAULT '',updated INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS edu_links(id INTEGER PRIMARY KEY AUTOINCREMENT,parent_id INTEGER NOT NULL,student_id INTEGER NOT NULL,status TEXT NOT NULL DEFAULT 'pending',created INTEGER NOT NULL,UNIQUE(parent_id,student_id));
    CREATE TABLE IF NOT EXISTS edu_schedule(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,weekday INTEGER NOT NULL,subject TEXT NOT NULL,start_time TEXT NOT NULL,end_time TEXT NOT NULL DEFAULT '',room TEXT NOT NULL DEFAULT '',teacher TEXT NOT NULL DEFAULT '');
    CREATE TABLE IF NOT EXISTS edu_homework(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,subject TEXT NOT NULL,title TEXT NOT NULL,due TEXT NOT NULL DEFAULT '',done INTEGER NOT NULL DEFAULT 0,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS edu_grades(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,subject TEXT NOT NULL,score REAL NOT NULL,term TEXT NOT NULL DEFAULT '',note TEXT NOT NULL DEFAULT '',created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,title TEXT,created INTEGER);
    CREATE TABLE IF NOT EXISTS finance(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,kind TEXT,amount REAL,note TEXT,created INTEGER);
    CREATE TABLE IF NOT EXISTS wallets(user_id INTEGER PRIMARY KEY,coins INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,amount INTEGER NOT NULL,kind TEXT NOT NULL,description TEXT,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS promo_codes(code TEXT PRIMARY KEY,reward INTEGER NOT NULL,usage_limit INTEGER NOT NULL,expires INTEGER NOT NULL,created_by INTEGER NOT NULL,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS promo_redemptions(id INTEGER PRIMARY KEY AUTOINCREMENT,code TEXT NOT NULL,user_id INTEGER NOT NULL,created INTEGER NOT NULL,UNIQUE(code,user_id));
    CREATE TABLE IF NOT EXISTS referrals(inviter_id INTEGER NOT NULL,invitee_id INTEGER NOT NULL UNIQUE,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS referral_activity_bonus(invitee_id INTEGER PRIMARY KEY,inviter_id INTEGER NOT NULL,paid INTEGER NOT NULL DEFAULT 0,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS referral_avatar_cache(user_id INTEGER PRIMARY KEY,avatar TEXT NOT NULL,updated INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS puzzle_scores(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,score INTEGER NOT NULL,moves INTEGER NOT NULL,seconds INTEGER NOT NULL,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS daily_claims(user_id INTEGER NOT NULL,day TEXT NOT NULL,amount INTEGER NOT NULL,created INTEGER NOT NULL,PRIMARY KEY(user_id,day));
    CREATE TABLE IF NOT EXISTS daily_quiz_attempts(user_id INTEGER NOT NULL,day TEXT NOT NULL,score INTEGER NOT NULL,reward INTEGER NOT NULL,created INTEGER NOT NULL,PRIMARY KEY(user_id,day));
    CREATE TABLE IF NOT EXISTS puzzle_daily_bonus(user_id INTEGER NOT NULL,day TEXT NOT NULL,created INTEGER NOT NULL,PRIMARY KEY(user_id,day));
    CREATE TABLE IF NOT EXISTS user_themes(user_id INTEGER NOT NULL,theme_id TEXT NOT NULL,purchased INTEGER NOT NULL,PRIMARY KEY(user_id,theme_id));
    CREATE TABLE IF NOT EXISTS user_settings(user_id INTEGER PRIMARY KEY,active_theme TEXT NOT NULL DEFAULT 'midnight',lang TEXT NOT NULL DEFAULT 'uz');
    CREATE TABLE IF NOT EXISTS gifts(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,price INTEGER NOT NULL,active INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS sent_gifts(id INTEGER PRIMARY KEY AUTOINCREMENT,sender_id INTEGER NOT NULL,receiver_id INTEGER NOT NULL,gift_id INTEGER NOT NULL,message TEXT DEFAULT '',send_at INTEGER NOT NULL,status TEXT NOT NULL DEFAULT 'pending',created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS news(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,body TEXT NOT NULL,image TEXT DEFAULT '',url TEXT DEFAULT '',created_by INTEGER NOT NULL,created INTEGER NOT NULL,published INTEGER NOT NULL DEFAULT 1);
    CREATE TABLE IF NOT EXISTS campaign_tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,description TEXT NOT NULL,link TEXT DEFAULT '',reward INTEGER NOT NULL,channel TEXT DEFAULT '',expires INTEGER DEFAULT 0,active INTEGER NOT NULL DEFAULT 1,created_by INTEGER NOT NULL,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS task_claims(id INTEGER PRIMARY KEY AUTOINCREMENT,task_id INTEGER NOT NULL,user_id INTEGER NOT NULL,status TEXT NOT NULL DEFAULT 'pending',created INTEGER NOT NULL,reviewed INTEGER DEFAULT 0,UNIQUE(task_id,user_id));
    CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,description TEXT NOT NULL,starts INTEGER NOT NULL,ends INTEGER NOT NULL,active INTEGER NOT NULL DEFAULT 1,created_by INTEGER NOT NULL,created INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,created INTEGER NOT NULL,seen INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS user_access(user_id INTEGER PRIMARY KEY,checked INTEGER NOT NULL DEFAULT 0,allowed INTEGER NOT NULL DEFAULT 0);
    ''')
    if c.execute('SELECT COUNT(*) n FROM gifts').fetchone()['n']==0:
      c.executemany('INSERT INTO gifts(name,price,active) VALUES(?,?,1)',GIFT_NAMES)
    # Additive migration for installations created by earlier 1.x builds.
    cols={r['name'] for r in c.execute('PRAGMA table_info(user_settings)')}
    if 'lang' not in cols:c.execute("ALTER TABLE user_settings ADD COLUMN lang TEXT NOT NULL DEFAULT 'uz'")
    # Ensure all legacy registered users have wallets; never overwrite existing balances.
    c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) SELECT id,0 FROM users')
    # One-time 10,000,000 MC admin grant; transaction marker prevents re-granting.
    for admin_id in ADMIN_IDS:
      c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(admin_id,))
      if not c.execute("SELECT 1 FROM transactions WHERE user_id=? AND kind='admin_seed'",(admin_id,)).fetchone():
        c.execute('UPDATE wallets SET coins=coins+10000000 WHERE user_id=?',(admin_id,))
        c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(admin_id,10000000,'admin_seed','Boshlang‘ich admin balansi',NOW()))
    # Built-in New Year event for the current season, only if no active one exists.
    if not c.execute('SELECT 1 FROM events WHERE title=? AND ends>? LIMIT 1',('UZNEXT New Year 2027',NOW())).fetchone():
      c.execute('INSERT INTO events(title,description,starts,ends,created_by,created) VALUES(?,?,?,?,?,?)',('UZNEXT New Year 2027','🎄 Yangi yil archasini bezang, do‘stlaringizga sovg‘a yuboring va maxsus event yangiliklarini kuzating!',int(time.mktime((2026,12,20,0,0,0,0,0,-1))),int(time.mktime((2027,1,10,23,59,0,0,0,-1))),0,NOW()))
init_db()

def verify_init_data(raw):
  if not BOT_TOKEN or not raw:return None
  vals=dict(parse_qsl(raw,keep_blank_values=True)); received=vals.pop('hash',None)
  if not received:return None
  check='\n'.join(f'{k}={v}' for k,v in sorted(vals.items()))
  secret=hmac.new(b'WebAppData',BOT_TOKEN.encode(),hashlib.sha256).digest()
  calc=hmac.new(secret,check.encode(),hashlib.sha256).hexdigest()
  if not hmac.compare_digest(calc,received):return None
  try:
    if NOW()-int(vals.get('auth_date','0'))>86400:return None
    return json.loads(vals['user'])
  except Exception:return None

def current_user():
  raw=request.headers.get('X-Telegram-Init-Data','')
  if not raw and request.is_json:raw=(request.get_json(silent=True) or {}).get('initData','')
  return verify_init_data(raw)

def is_admin(uid):
    if int(uid) in ADMIN_IDS:return True
    user=getattr(request,'telegram_user',{}) or {}
    return str(user.get('username') or '').lstrip('@').lower()==ADMIN_USERNAME
def valid_http_url(value):
  value=str(value or '').strip()
  if not value:return True
  return urlparse(value).scheme in ('http','https') and bool(urlparse(value).netloc)

def notify(uid,title,body):
  with db() as c:c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(uid,title,body,NOW()))

def main_keyboard():
  if WEBAPP_URL:return {'inline_keyboard':[[{'text':'🚀 Open UZNEXT','web_app':{'url':WEBAPP_URL}}]]}
  return None

def send(chat_id,text,markup=None):
  payload={'chat_id':chat_id,'text':text}
  if markup:payload['reply_markup']=markup
  return tg('sendMessage',payload)

def send_telegram(uid,text):
  if not BOT_TOKEN:return False
  r=tg('sendMessage',{'chat_id':uid,'text':text})
  return bool(r.get('ok'))

def deliver_due_gifts():
  now=NOW(); sent=0
  with db() as c:
    c.execute('BEGIN IMMEDIATE')
    rows=c.execute("SELECT sg.*,g.name gift_name,u.name sender_name FROM sent_gifts sg JOIN gifts g ON g.id=sg.gift_id LEFT JOIN users u ON u.id=sg.sender_id WHERE sg.status='scheduled' AND sg.send_at<=?",(now,)).fetchall()
    for row in rows:
      body=f"🎁 Sizga {row['sender_name'] or 'Do‘stingiz'} sovg‘a yubordi: {row['gift_name']}\n"
      if row['message']:body+='💌 Tilak: '+row['message']
      c.execute("UPDATE sent_gifts SET status='sent' WHERE id=?",(row['id'],))
      c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(row['receiver_id'],'Yangi sovg‘a!',body,now))
      send_telegram(row['receiver_id'],body);sent+=1
  return sent

def check_required_subscriptions(uid):
  if not REQUIRED_CHANNELS:return True,[]
  missing=[]
  for channel in REQUIRED_CHANNELS:
    r=tg('getChatMember',{'chat_id':channel,'user_id':uid})
    status=(r.get('result') or {}).get('status')
    if not r.get('ok') or status not in ('member','administrator','creator'):missing.append(channel)
  return not missing,missing

@app.before_request
def auth():
  if request.path.startswith('/api/') and request.path not in ('/api/health','/api/cron/deliver-gifts'):
    u=current_user()
    if not u:return jsonify({'error':'Ilovani Telegram ichidan oching.'}),401
    request.telegram_user=u;uid=int(u['id']);now=NOW()
    with db() as c:
      c.execute('INSERT OR IGNORE INTO users(id,name,username,created) VALUES(?,?,?,?)',(uid,u.get('first_name','User'),u.get('username'),now))
      c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(uid,))
      # Verified Telegram username admin grant; transaction marker prevents repeat grants.
      if ADMIN_USERNAME and str(u.get('username') or '').lstrip('@').lower()==ADMIN_USERNAME:
        if not c.execute("SELECT 1 FROM transactions WHERE user_id=? AND kind='admin_seed'",(uid,)).fetchone():
          c.execute('UPDATE wallets SET coins=coins+10000000 WHERE user_id=?',(uid,))
          c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,10000000,'admin_seed','Boshlang‘ich admin balansi',NOW()))
      c.execute('INSERT OR IGNORE INTO user_settings(user_id,active_theme,lang) VALUES(? ,\'midnight\',\'uz\')',(uid,))
    if REQUIRED_CHANNELS and request.path not in ('/api/onboarding','/api/onboarding/check','/api/settings/language'):
      ok,missing=check_required_subscriptions(uid)
      if not ok:return jsonify({'error':'Davom etish uchun majburiy kanallarga obuna bo‘ling.','subscription_required':True,'channels':missing}),403

@app.get('/')
def index():return send_from_directory('webapp','index.html')
@app.get('/health')
def health():return {'ok':True,'service':'UZNEXT 2.0 WINTER'}
@app.get('/api/health')
def api_health():return {'ok':True,'version':'2.0'}

@app.get('/api/onboarding')
def onboarding():
 uid=int(request.telegram_user['id']);ok,missing=check_required_subscriptions(uid)
 with db() as c:
  lang=c.execute('SELECT lang FROM user_settings WHERE user_id=?',(uid,)).fetchone()['lang']
  access=c.execute('SELECT allowed FROM user_access WHERE user_id=?',(uid,)).fetchone()
 completed=bool(access and access['allowed'] and ok)
 return jsonify({'ok':ok,'completed':completed,'lang':lang,'required':[{'name':x,'url':('https://t.me/'+x.lstrip('@')) if x.startswith('@') else ''} for x in REQUIRED_CHANNELS],'missing':missing,'user':request.telegram_user})
@app.post('/api/onboarding/check')
def onboarding_check():
 uid=int(request.telegram_user['id']);ok,missing=check_required_subscriptions(uid)
 if ok:
  with db() as c:c.execute('INSERT INTO user_access(user_id,checked,allowed) VALUES(?,?,1) ON CONFLICT(user_id) DO UPDATE SET checked=excluded.checked,allowed=1',(uid,NOW()))
 return jsonify({'ok':ok,'missing':missing})

@app.get('/api/data')
def data():
 uid=int(request.telegram_user['id'])
 with db() as c:
  tasks=[dict(x) for x in c.execute('SELECT * FROM tasks WHERE user_id=? ORDER BY id DESC',(uid,))]
  finance=[dict(x) for x in c.execute('SELECT * FROM finance WHERE user_id=? ORDER BY id DESC LIMIT 50',(uid,))]
  coins=c.execute('SELECT coins FROM wallets WHERE user_id=?',(uid,)).fetchone()['coins']
  tx=[dict(x) for x in c.execute('SELECT * FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT 20',(uid,))]
  settings=dict(c.execute('SELECT * FROM user_settings WHERE user_id=?',(uid,)).fetchone())
  referral=c.execute('SELECT inviter_id FROM referrals WHERE invitee_id=?',(uid,)).fetchone()
  if referral:
   earned=c.execute("SELECT COALESCE(SUM(amount),0) n FROM transactions WHERE user_id=? AND amount>0 AND kind NOT IN ('referral','referral_welcome','admin_seed')",(uid,)).fetchone()['n']
   if earned>=10:
    inviter=int(referral['inviter_id'])
    try:
     c.execute('INSERT INTO referral_activity_bonus(invitee_id,inviter_id,paid,created) VALUES(?,?,1,?)',(uid,inviter,NOW()))
     c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(inviter,))
     c.execute('UPDATE wallets SET coins=coins+5 WHERE user_id=?',(inviter,))
     c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(inviter,5,'referral_activity','Taklif qilgan do‘stingiz 10 MC ishlab oldi',NOW()))
     c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(inviter,'Referral faollik bonusi','Do‘stingiz faolligi uchun yana 5 MC oldingiz!',NOW()))
    except sqlite3.IntegrityError:pass
 return jsonify({'tasks':tasks,'finance':finance,'coins':coins,'transactions':tx,'is_admin':is_admin(uid),'settings':settings})

@app.post('/api/task')
def add_task():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip()
 if not title or len(title)>180:return jsonify({'error':'Vazifa nomi noto‘g‘ri'}),400
 with db() as c:c.execute('INSERT INTO tasks(user_id,title,done,created) VALUES(?,?,0,?)',(uid,title,NOW()))
 return {'ok':True}
@app.post('/api/task/toggle')
def toggle_task():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};tid=int(d.get('id',0))
 with db() as c:
  row=c.execute('SELECT done FROM tasks WHERE id=? AND user_id=?',(tid,uid)).fetchone()
  if not row:return jsonify({'error':'Vazifa topilmadi'}),404
  done=0 if row['done'] else 1;c.execute('UPDATE tasks SET done=? WHERE id=? AND user_id=?',(done,tid,uid))
 return {'ok':True,'done':bool(done)}
@app.get('/api/life')
def life_data():
 uid=int(request.telegram_user['id']);today=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600))
 with db() as c:
  goals=[dict(x) for x in c.execute('SELECT id,title,created FROM goals WHERE user_id=? ORDER BY id DESC',(uid,))]
  habits=[dict(x) for x in c.execute('SELECT id,title,created FROM habits WHERE user_id=? ORDER BY id DESC',(uid,))]
  done={int(x['habit_id']) for x in c.execute('SELECT habit_id FROM habit_logs WHERE user_id=? AND day=?',(uid,today))}
 return jsonify({'goals':goals,'habits':habits,'habit_done':list(done),'day':today})

@app.post('/api/goals')
def create_goal():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip()
 if not title or len(title)>120:return jsonify({'error':'Maqsad nomi 1–120 belgi bo‘lsin'}),400
 with db() as c:c.execute('INSERT INTO goals(user_id,title,created) VALUES(?,?,?)',(uid,title,NOW()))
 return {'ok':True}

@app.post('/api/goals/delete')
def delete_goal():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 try:gid=int(d.get('id',0))
 except (TypeError,ValueError):return jsonify({'error':'Maqsad ID noto‘g‘ri'}),400
 with db() as c:
  cur=c.execute('DELETE FROM goals WHERE id=? AND user_id=?',(gid,uid))
  if not cur.rowcount:return jsonify({'error':'Maqsad topilmadi'}),404
 return {'ok':True}

@app.post('/api/habits')
def create_habit():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip()
 if not title or len(title)>100:return jsonify({'error':'Odat nomi 1–100 belgi bo‘lsin'}),400
 with db() as c:c.execute('INSERT INTO habits(user_id,title,created) VALUES(?,?,?)',(uid,title,NOW()))
 return {'ok':True}

@app.post('/api/habits/toggle')
def toggle_habit():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 try:hid=int(d.get('id',0))
 except (TypeError,ValueError):return jsonify({'error':'Odat ID noto‘g‘ri'}),400
 day=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600))
 with db() as c:
  if not c.execute('SELECT 1 FROM habits WHERE id=? AND user_id=?',(hid,uid)).fetchone():return jsonify({'error':'Odat topilmadi'}),404
  exists=c.execute('SELECT 1 FROM habit_logs WHERE habit_id=? AND user_id=? AND day=?',(hid,uid,day)).fetchone()
  if exists:c.execute('DELETE FROM habit_logs WHERE habit_id=? AND user_id=? AND day=?',(hid,uid,day))
  else:c.execute('INSERT INTO habit_logs(habit_id,user_id,day,created) VALUES(?,?,?,?)',(hid,uid,day,NOW()))
 return {'ok':True,'done':not bool(exists)}

@app.post('/api/habits/delete')
def delete_habit():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 try:hid=int(d.get('id',0))
 except (TypeError,ValueError):return jsonify({'error':'Odat ID noto‘g‘ri'}),400
 with db() as c:
  cur=c.execute('DELETE FROM habits WHERE id=? AND user_id=?',(hid,uid))
  if not cur.rowcount:return jsonify({'error':'Odat topilmadi'}),404
  c.execute('DELETE FROM habit_logs WHERE habit_id=? AND user_id=?',(hid,uid))
 return {'ok':True}


@app.get('/api/wellness')
def wellness_data():
 uid=int(request.telegram_user['id']);day=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600))
 with db() as c:
  row=c.execute('SELECT * FROM wellness_logs WHERE user_id=? AND day=?',(uid,day)).fetchone()
  history=[dict(x) for x in c.execute('SELECT day,water,sleep,mood,activity FROM wellness_logs WHERE user_id=? ORDER BY day DESC LIMIT 7',(uid,))]
 return jsonify({'today':dict(row) if row else {'day':day,'water':0,'sleep':0,'mood':'','activity':0,'note':''},'history':history})
@app.post('/api/wellness')
def wellness_save():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};day=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600))
 try:
  water=max(0,min(30,int(d.get('water',0))));sleep=max(0,min(24,float(d.get('sleep',0))));activity=max(0,min(1440,int(d.get('activity',0))))
 except (TypeError,ValueError):return jsonify({'error':'Kiritilgan qiymat noto‘g‘ri'}),400
 mood=str(d.get('mood',''))[:20];note=str(d.get('note','')).strip()[:250]
 with db() as c:c.execute('INSERT INTO wellness_logs(user_id,day,water,sleep,mood,activity,note) VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id,day) DO UPDATE SET water=excluded.water,sleep=excluded.sleep,mood=excluded.mood,activity=excluded.activity,note=excluded.note',(uid,day,water,sleep,mood,activity,note))
 return {'ok':True,'day':day}

@app.get('/api/trips')
def trips_list():
 uid=int(request.telegram_user['id'])
 with db() as c:rows=[dict(x) for x in c.execute('SELECT * FROM trips WHERE user_id=? ORDER BY start_date,id DESC',(uid,))]
 return jsonify({'trips':rows})
@app.post('/api/trips')
def trips_add():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip();dest=str(d.get('destination','')).strip()
 if not title or len(title)>100 or len(dest)>120:return jsonify({'error':'Safar nomi va manzilni tekshiring'}),400
 try:budget=max(0,min(1e12,float(d.get('budget',0))))
 except (TypeError,ValueError):return jsonify({'error':'Budjet noto‘g‘ri'}),400
 start=str(d.get('start_date',''))[:10];end=str(d.get('end_date',''))[:10]
 if start and end and end<start:return jsonify({'error':'Tugash sanasi boshlanishidan oldin bo‘lmasin'}),400
 with db() as c:c.execute('INSERT INTO trips(user_id,title,destination,start_date,end_date,budget,note,created) VALUES(?,?,?,?,?,?,?,?)',(uid,title,dest,start,end,budget,str(d.get('note',''))[:500],NOW()))
 return {'ok':True}
@app.post('/api/trips/delete')
def trips_delete():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 with db() as c:cur=c.execute('DELETE FROM trips WHERE id=? AND user_id=?',(int(d.get('id',0)),uid))
 if not cur.rowcount:return jsonify({'error':'Safar topilmadi'}),404
 return {'ok':True}

@app.get('/api/vault')
def vault_list():
 uid=int(request.telegram_user['id'])
 with db() as c:rows=[dict(x) for x in c.execute('SELECT id,title,body,created,updated FROM vault_notes WHERE user_id=? ORDER BY updated DESC',(uid,))]
 return jsonify({'notes':rows})
@app.post('/api/vault')
def vault_add():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip();body=str(d.get('body','')).strip()
 if not title or len(title)>100 or len(body)>5000:return jsonify({'error':'Sarlavha yoki matn hajmini tekshiring'}),400
 with db() as c:c.execute('INSERT INTO vault_notes(user_id,title,body,created,updated) VALUES(?,?,?,?,?)',(uid,title,body,NOW(),NOW()))
 return {'ok':True}
@app.post('/api/vault/delete')
def vault_delete():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 with db() as c:cur=c.execute('DELETE FROM vault_notes WHERE id=? AND user_id=?',(int(d.get('id',0)),uid))
 if not cur.rowcount:return jsonify({'error':'Yozuv topilmadi'}),404
 return {'ok':True}

@app.get('/api/creator')
def creator_list():
 uid=int(request.telegram_user['id'])
 with db() as c:rows=[dict(x) for x in c.execute('SELECT * FROM creator_ideas WHERE user_id=? ORDER BY id DESC',(uid,))]
 return jsonify({'ideas':rows})
@app.post('/api/creator')
def creator_add():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip();body=str(d.get('body','')).strip();kind=str(d.get('kind','idea'))[:20]
 if not title or len(title)>120 or len(body)>3000:return jsonify({'error':'Sarlavha yoki matn hajmini tekshiring'}),400
 with db() as c:c.execute('INSERT INTO creator_ideas(user_id,title,kind,body,created) VALUES(?,?,?,?,?)',(uid,title,kind,body,NOW()))
 return {'ok':True}
@app.post('/api/creator/delete')
def creator_delete():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 with db() as c:cur=c.execute('DELETE FROM creator_ideas WHERE id=? AND user_id=?',(int(d.get('id',0)),uid))
 if not cur.rowcount:return jsonify({'error':'G‘oya topilmadi'}),404
 return {'ok':True}

@app.get('/api/arena')
def arena_list():
 uid=int(request.telegram_user['id'])
 with db() as c:rows=[dict(x) for x in c.execute('SELECT * FROM arena_challenges WHERE user_id=? ORDER BY completed,id DESC',(uid,))]
 return jsonify({'challenges':rows,'completed':sum(x['completed'] for x in rows),'total':len(rows)})
@app.post('/api/arena')
def arena_add():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip()
 if not title or len(title)>100:return jsonify({'error':'Challenge nomini kiriting'}),400
 with db() as c:c.execute('INSERT INTO arena_challenges(user_id,title,description,created) VALUES(?,?,?,?)',(uid,title,str(d.get('description',''))[:250],NOW()))
 return {'ok':True}
@app.post('/api/arena/toggle')
def arena_toggle():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};cid=int(d.get('id',0))
 with db() as c:
  row=c.execute('SELECT completed FROM arena_challenges WHERE id=? AND user_id=?',(cid,uid)).fetchone()
  if not row:return jsonify({'error':'Challenge topilmadi'}),404
  done=not bool(row['completed']);c.execute('UPDATE arena_challenges SET completed=?,completed_at=? WHERE id=? AND user_id=?',(int(done),NOW() if done else 0,cid,uid))
 return {'ok':True,'completed':done}
@app.post('/api/arena/delete')
def arena_delete():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 with db() as c:cur=c.execute('DELETE FROM arena_challenges WHERE id=? AND user_id=?',(int(d.get('id',0)),uid))
 if not cur.rowcount:return jsonify({'error':'Challenge topilmadi'}),404
 return {'ok':True}

@app.get('/api/edu')
def edu_data():
 uid=int(request.telegram_user['id'])
 with db() as c:
  profile=c.execute('SELECT * FROM edu_profiles WHERE user_id=?',(uid,)).fetchone()
  links=[dict(x) for x in c.execute("SELECT l.id,l.status,u.username,u.name FROM edu_links l JOIN users u ON u.id=l.student_id WHERE l.parent_id=? AND l.status='accepted'",(uid,))]
  pending=[dict(x) for x in c.execute("SELECT l.id,l.status,u.username,u.name FROM edu_links l JOIN users u ON u.id=l.parent_id WHERE l.student_id=? AND l.status='pending'",(uid,))]
  students=[uid]+[x['student_id'] for x in c.execute("SELECT student_id FROM edu_links WHERE parent_id=? AND status='accepted'",(uid,))]
  schedules=[];homework=[];grades=[]
  if profile and profile['role']=='student':
   schedules=[dict(x) for x in c.execute('SELECT * FROM edu_schedule WHERE user_id=? ORDER BY weekday,start_time',(uid,))]
   homework=[dict(x) for x in c.execute('SELECT * FROM edu_homework WHERE user_id=? ORDER BY done,due',(uid,))]
   grades=[dict(x) for x in c.execute('SELECT * FROM edu_grades WHERE user_id=? ORDER BY id DESC',(uid,))]
  elif profile and profile['role']=='parent':
   for sid in students[1:]:
    schedules += [dict(x) for x in c.execute('SELECT * FROM edu_schedule WHERE user_id=? ORDER BY weekday,start_time',(sid,))]
    homework += [dict(x) for x in c.execute('SELECT * FROM edu_homework WHERE user_id=? ORDER BY done,due',(sid,))]
    grades += [dict(x) for x in c.execute('SELECT * FROM edu_grades WHERE user_id=? ORDER BY id DESC',(sid,))]
 return jsonify({'profile':dict(profile) if profile else None,'links':links,'pending':pending,'schedule':schedules,'homework':homework,'grades':grades})
@app.post('/api/edu/profile')
def edu_profile_save():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};role=str(d.get('role',''))
 if role not in ('student','parent','guest','regular'):return jsonify({'error':'Rol noto‘g‘ri'}),400
 with db() as c:c.execute('INSERT INTO edu_profiles(user_id,role,updated) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET role=excluded.role,updated=excluded.updated',(uid,role,NOW()))
 return {'ok':True}
@app.post('/api/edu/link')
def edu_link_request():
 uid=int(request.telegram_user['id']);username=str((request.get_json(silent=True) or {}).get('username','')).strip().lstrip('@').lower()
 if not username or len(username)>64:return jsonify({'error':'Farzandingiz Telegram usernameini kiriting'}),400
 with db() as c:
  profile=c.execute('SELECT role FROM edu_profiles WHERE user_id=?',(uid,)).fetchone()
  if not profile or profile['role']!='parent':return jsonify({'error':'Avval EDU profilida Ota-ona rolini tanlang'}),403
  target=c.execute('SELECT id FROM users WHERE lower(username)=?',(username,)).fetchone()
  if not target:return jsonify({'error':'Bu foydalanuvchi hali UZNEXT botini ochmagan. Avval botni ishga tushirsin.'}),404
  if int(target['id'])==uid:return jsonify({'error':'O‘zingizni bog‘lay olmaysiz'}),400
  try:c.execute("INSERT INTO edu_links(parent_id,student_id,status,created) VALUES(?,?,'pending',?)",(uid,int(target['id']),NOW()))
  except sqlite3.IntegrityError:
   c.execute("UPDATE edu_links SET status='pending',created=? WHERE parent_id=? AND student_id=?",(NOW(),uid,int(target['id'])))
  c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(int(target['id']),'Ota-ona bog‘lanish so‘rovi','Telegramdagi UZNEXT EDU bo‘limida so‘rovni tasdiqlang yoki rad eting.',NOW()))
 return {'ok':True}
@app.post('/api/edu/link/respond')
def edu_link_respond():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};lid=int(d.get('id',0));approve=bool(d.get('approve'))
 with db() as c:
  profile=c.execute('SELECT role FROM edu_profiles WHERE user_id=?',(uid,)).fetchone()
  if not profile or profile['role']!='student':return jsonify({'error':'Bog‘lanish so‘rovini faqat o‘quvchi tasdiqlaydi'}),403
  row=c.execute("SELECT parent_id FROM edu_links WHERE id=? AND student_id=? AND status='pending'",(lid,uid)).fetchone()
  if not row:return jsonify({'error':'So‘rov topilmadi'}),404
  c.execute('UPDATE edu_links SET status=? WHERE id=?',('accepted' if approve else 'rejected',lid))
  c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(row['parent_id'],'EDU bog‘lanish javobi','Farzand so‘rovni '+('tasdiqladi.' if approve else 'rad etdi.'),NOW()))
 return {'ok':True}
@app.post('/api/edu/schedule')
def edu_schedule_add():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 with db() as c:
  profile=c.execute('SELECT role FROM edu_profiles WHERE user_id=?',(uid,)).fetchone()
  if not profile or profile['role']!='student':return jsonify({'error':'Dars jadvalini faqat o‘quvchi o‘z profiliga qo‘sha oladi'}),403
  try:weekday=int(d.get('weekday',0))
  except (TypeError,ValueError):return jsonify({'error':'Hafta kuni noto‘g‘ri'}),400
  subject=str(d.get('subject','')).strip();start=str(d.get('start_time',''))[:5];end=str(d.get('end_time',''))[:5]
  if weekday not in range(7) or not subject or len(subject)>80 or len(start)!=5:return jsonify({'error':'Fan yoki vaqt noto‘g‘ri'}),400
  c.execute('INSERT INTO edu_schedule(user_id,weekday,subject,start_time,end_time,room,teacher) VALUES(?,?,?,?,?,?,?)',(uid,weekday,subject,start,end,str(d.get('room',''))[:40],str(d.get('teacher',''))[:80]))
 return {'ok':True}
@app.post('/api/edu/homework')
def edu_homework_add():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 with db() as c:
  profile=c.execute('SELECT role FROM edu_profiles WHERE user_id=?',(uid,)).fetchone()
  if not profile or profile['role']!='student':return jsonify({'error':'Uy vazifasini faqat o‘quvchi o‘z profiliga qo‘sha oladi'}),403
  subject=str(d.get('subject','')).strip();title=str(d.get('title','')).strip()
  if not subject or not title or len(subject)>80 or len(title)>200:return jsonify({'error':'Fan va vazifani kiriting'}),400
  c.execute('INSERT INTO edu_homework(user_id,subject,title,due,created) VALUES(?,?,?,?,?)',(uid,subject,title,str(d.get('due',''))[:20],NOW()))
 return {'ok':True}

@app.post('/api/edu/grades')
def edu_grade_add():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 with db() as c:
  profile=c.execute('SELECT role FROM edu_profiles WHERE user_id=?',(uid,)).fetchone()
  if not profile or profile['role']!='student':return jsonify({'error':'Bahoni faqat o‘quvchi o‘z profiliga qo‘sha oladi'}),403
  subject=str(d.get('subject','')).strip();term=str(d.get('term','')).strip()
  try:score=float(d.get('score',-1))
  except (TypeError,ValueError):return jsonify({'error':'Baho noto‘g‘ri'}),400
  if not subject or len(subject)>80 or score<0 or score>100:return jsonify({'error':'Fan yoki baho noto‘g‘ri (0–100)'}),400
  c.execute('INSERT INTO edu_grades(user_id,subject,score,term,note,created) VALUES(?,?,?,?,?,?)',(uid,subject,score,term[:40],str(d.get('note',''))[:150],NOW()))
 return {'ok':True}

@app.post('/api/edu/homework/toggle')
def edu_homework_toggle():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};hid=int(d.get('id',0))
 with db() as c:
  row=c.execute('SELECT done FROM edu_homework WHERE id=? AND user_id=?',(hid,uid)).fetchone()
  if not row:return jsonify({'error':'Vazifa topilmadi'}),404
  c.execute('UPDATE edu_homework SET done=? WHERE id=? AND user_id=?',(0 if row['done'] else 1,hid,uid))
 return {'ok':True}

@app.post('/api/finance')
def add_finance():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 try:amount=float(d.get('amount',0))
 except (TypeError,ValueError):return jsonify({'error':'Summa noto‘g‘ri'}),400
 if amount<=0 or amount>1e11:return jsonify({'error':'Summa noto‘g‘ri'}),400
 if d.get('kind') not in ('in','out'):return jsonify({'error':'Tur noto‘g‘ri'}),400
 with db() as c:c.execute('INSERT INTO finance(user_id,kind,amount,note,created) VALUES(?,?,?,?,?)',(uid,d['kind'],amount,str(d.get('note',''))[:150],NOW()))
 return {'ok':True}

@app.get('/api/gifts')
def gifts():
 with db() as c:
  if c.execute('SELECT COUNT(*) n FROM gifts WHERE active=1').fetchone()['n']==0:
   c.executemany('INSERT INTO gifts(name,price,active) VALUES(?,?,1)',GIFT_NAMES)
  rows=[dict(x) for x in c.execute('SELECT id,name,price FROM gifts WHERE active=1 ORDER BY id')]
 return jsonify({'gifts':rows})
@app.post('/api/gifts/send')
def gift_send():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};username=str(d.get('username','')).strip().lstrip('@');message=str(d.get('message','')).strip();when=d.get('send_at',NOW())
 if not username or len(username)>64:return jsonify({'error':'Do‘stingiz usernameini kiriting'}),400
 if len(message)>300:return jsonify({'error':'Tilak 300 belgidan oshmasin'}),400
 try:when=int(when)
 except (TypeError,ValueError):return jsonify({'error':'Yuborish vaqti noto‘g‘ri'}),400
 now=NOW()
 if when<now-30 or when>now+90*86400:return jsonify({'error':'Yuborish vaqti hozirdan 90 kun ichida bo‘lishi kerak'}),400
 with db() as c:
  receiver=c.execute('SELECT id,name FROM users WHERE lower(username)=lower(?)',(username,)).fetchone()
  if not receiver:return jsonify({'error':'Bu username bilan ro‘yxatdan o‘tgan foydalanuvchi topilmadi'}),404
  if receiver['id']==uid:return jsonify({'error':'O‘zingizga sovg‘a yubora olmaysiz'}),400
  gift=c.execute('SELECT * FROM gifts WHERE id=? AND active=1',(int(d.get('gift_id',0)),)).fetchone()
  if not gift:return jsonify({'error':'Sovg‘a topilmadi'}),404
  wallet=c.execute('SELECT coins FROM wallets WHERE user_id=?',(uid,)).fetchone()
  if not wallet or wallet['coins']<gift['price']:return jsonify({'error':'MC yetarli emas'}),400
  c.execute('UPDATE wallets SET coins=coins-? WHERE user_id=?',(gift['price'],uid))
  c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,-gift['price'],'gift_sent',f'{gift["name"]} → @{username}',now))
  status='sent' if when<=now else 'scheduled'
  c.execute('INSERT INTO sent_gifts(sender_id,receiver_id,gift_id,message,send_at,status,created) VALUES(?,?,?,?,?,?,?)',(uid,receiver['id'],gift['id'],message,when,status,now))
  gid=c.execute('SELECT last_insert_rowid()').fetchone()[0]
  if status=='sent':
   body=f"🎁 Sizga sovg‘a keldi: {gift['name']}\n"
   if message:body+='💌 Tilak: '+message
   c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(receiver['id'],'Yangi sovg‘a!',body,now))
   # Best-effort Telegram delivery; in-app inbox remains available either way.
   send_telegram(receiver['id'],body)
 return jsonify({'ok':True,'gift_id':gid,'status':status,'referral_link':(f'https://t.me/{BOT_USERNAME}?start=ref_{uid}' if BOT_USERNAME else ''),'share_text':f"🎁 Men sizga UZNEXT orqali {gift['name']} yubordim! 💜"+(f"\n💌 {message}" if message else '')})
@app.get('/api/trees')
def trees():
 uid=int(request.telegram_user['id']);now=NOW();day_start=now-((now+5*3600)%86400);local=time.gmtime(now+5*3600);month_start=int(time.mktime((local.tm_year,local.tm_mon,1,0,0,0,0,0,-1)))-5*3600
 with db() as c:
  def top(where,params=()):
   return [dict(x) for x in c.execute(f"SELECT u.id,u.name,u.username,COUNT(sg.id) gifts FROM sent_gifts sg JOIN users u ON u.id=sg.receiver_id WHERE sg.status='sent' AND {where} GROUP BY u.id ORDER BY gifts DESC,MAX(sg.send_at) DESC LIMIT 10",params)]
  daily=top('sg.send_at>=?',(day_start,));season=top('sg.send_at>=?',(month_start,));alltime=top('1=1')
  friends=[dict(x) for x in c.execute("SELECT u.id,u.name,u.username,COUNT(sg.id) gifts FROM sent_gifts sg JOIN users u ON u.id=CASE WHEN sg.sender_id=? THEN sg.receiver_id ELSE sg.sender_id END WHERE sg.sender_id=? OR sg.receiver_id=? GROUP BY u.id ORDER BY MAX(sg.send_at) DESC LIMIT 30",(uid,uid,uid))]
 return jsonify({'daily':daily,'season':season,'all':alltime,'friends':friends})

@app.get('/api/gifts/mine')
def my_gifts():
 uid=int(request.telegram_user['id'])
 with db() as c:
  sent=[dict(x) for x in c.execute('SELECT sg.*,g.name gift_name,u.username receiver_username FROM sent_gifts sg JOIN gifts g ON g.id=sg.gift_id LEFT JOIN users u ON u.id=sg.receiver_id WHERE sg.sender_id=? ORDER BY sg.id DESC LIMIT 50',(uid,))]
  received=[dict(x) for x in c.execute('SELECT sg.*,g.name gift_name,u.username sender_username FROM sent_gifts sg JOIN gifts g ON g.id=sg.gift_id LEFT JOIN users u ON u.id=sg.sender_id WHERE sg.receiver_id=? ORDER BY sg.id DESC LIMIT 50',(uid,))]
 return jsonify({'sent':sent,'received':received})

@app.post('/api/admin/gifts/price')
def admin_gift_price():
 uid=int(request.telegram_user['id'])
 if not is_admin(uid):return jsonify({'error':'Faqat admin uchun'}),403
 d=request.get_json(silent=True) or {}
 try:gid=int(d.get('gift_id',0));price=int(d.get('price',-1))
 except (TypeError,ValueError):return jsonify({'error':'Qiymat noto‘g‘ri'}),400
 if price<0 or price>10000000:return jsonify({'error':'Narx 0 dan 10 000 000 MC gacha bo‘lishi kerak'}),400
 with db() as c:
  if not c.execute('SELECT 1 FROM gifts WHERE id=?',(gid,)).fetchone():return jsonify({'error':'Sovg‘a topilmadi'}),404
  c.execute('UPDATE gifts SET price=? WHERE id=?',(price,gid))
 return {'ok':True}

@app.get('/api/news')
def news_list():
 with db() as c:rows=[dict(x) for x in c.execute('SELECT id,title,body,image,url,created FROM news WHERE published=1 ORDER BY id DESC LIMIT 50')]
 return jsonify({'news':rows})
@app.post('/api/admin/news')
def news_create():
 uid=int(request.telegram_user['id'])
 if not is_admin(uid):return jsonify({'error':'Faqat admin uchun'}),403
 d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip();body=str(d.get('body','')).strip();url=str(d.get('url','')).strip()
 if not title or not body or len(title)>140 or len(body)>5000 or not valid_http_url(url):return jsonify({'error':'Sarlavha, matn yoki havola noto‘g‘ri'}),400
 with db() as c:c.execute('INSERT INTO news(title,body,image,url,created_by,created) VALUES(?,?,?,?,?,?)',(title,body,str(d.get('image',''))[:500],url[:500],uid,NOW()))
 return {'ok':True}

@app.get('/api/campaign-tasks')
def campaign_tasks():
 uid=int(request.telegram_user['id'])
 with db() as c:
  rows=[dict(x) for x in c.execute('SELECT t.*,tc.status claim_status FROM campaign_tasks t LEFT JOIN task_claims tc ON tc.task_id=t.id AND tc.user_id=? WHERE t.active=1 AND (t.expires=0 OR t.expires>?) ORDER BY t.id DESC',(uid,NOW()))]
 return jsonify({'tasks':rows})
@app.post('/api/campaign-tasks/claim')
def claim_task():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};tid=int(d.get('task_id',0))
 with db() as c:
  t=c.execute('SELECT * FROM campaign_tasks WHERE id=? AND active=1',(tid,)).fetchone()
  if not t:return jsonify({'error':'Vazifa topilmadi'}),404
  if t['expires'] and t['expires']<NOW():return jsonify({'error':'Vazifa muddati tugagan'}),400
  if t['channel']:
   member=tg('getChatMember',{'chat_id':t['channel'],'user_id':uid})
   status=(member.get('result') or {}).get('status')
   if not member.get('ok') or status not in ('member','administrator','creator'):return jsonify({'error':'Avval ko‘rsatilgan kanalga obuna bo‘ling. Bot kanal admini bo‘lishi kerak.'}),403
  try:c.execute('INSERT INTO task_claims(task_id,user_id,status,created) VALUES(?,?,?,?)',(tid,uid,'pending',NOW()))
  except sqlite3.IntegrityError:return jsonify({'error':'Bu vazifa uchun avval so‘rov yuborgansiz'}),409
 return {'ok':True,'message':'So‘rovingiz adminga yuborildi'}
@app.post('/api/admin/tasks')
def admin_task_create():
 uid=int(request.telegram_user['id'])
 if not is_admin(uid):return jsonify({'error':'Faqat admin uchun'}),403
 d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip();desc=str(d.get('description','')).strip();link=str(d.get('link','')).strip();channel=str(d.get('channel','')).strip()
 try:reward=int(d.get('reward',0));expires=int(d.get('expires',0))
 except (TypeError,ValueError):return jsonify({'error':'Mukofot yoki sana noto‘g‘ri'}),400
 if not title or not desc or len(title)>140 or reward<0 or reward>1000000 or not valid_http_url(link):return jsonify({'error':'Vazifa ma’lumotlari noto‘g‘ri'}),400
 with db() as c:c.execute('INSERT INTO campaign_tasks(title,description,link,reward,channel,expires,created_by,created) VALUES(?,?,?,?,?,?,?,?)',(title,desc,link, reward,channel,expires,uid,NOW()))
 return {'ok':True}
@app.get('/api/admin/claims')
def admin_claims():
 uid=int(request.telegram_user['id'])
 if not is_admin(uid):return jsonify({'error':'Faqat admin uchun'}),403
 with db() as c:rows=[dict(x) for x in c.execute("SELECT tc.*,t.title,u.name,u.username FROM task_claims tc JOIN campaign_tasks t ON t.id=tc.task_id JOIN users u ON u.id=tc.user_id WHERE tc.status='pending' ORDER BY tc.id")]
 return jsonify({'claims':rows})
@app.post('/api/admin/claims/review')
def review_claim():
 uid=int(request.telegram_user['id'])
 if not is_admin(uid):return jsonify({'error':'Faqat admin uchun'}),403
 d=request.get_json(silent=True) or {};cid=int(d.get('claim_id',0));approve=bool(d.get('approve'))
 with db() as c:
  row=c.execute("SELECT tc.*,t.reward,t.title FROM task_claims tc JOIN campaign_tasks t ON t.id=tc.task_id WHERE tc.id=? AND tc.status='pending'",(cid,)).fetchone()
  if not row:return jsonify({'error':'So‘rov topilmadi'}),404
  status='approved' if approve else 'rejected';c.execute('UPDATE task_claims SET status=?,reviewed=? WHERE id=?',(status,NOW(),cid))
  if approve and row['reward']>0:
   c.execute('UPDATE wallets SET coins=coins+? WHERE user_id=?',(row['reward'],row['user_id']))
   c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(row['user_id'],row['reward'],'task_reward',row['title'],NOW()))
  c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(row['user_id'],'Vazifa tekshirildi',('Tasdiqlandi: ' if approve else 'Rad etildi: ')+row['title'],NOW()))
 return {'ok':True}

@app.get('/api/events')
def events():
 with db() as c:rows=[dict(x) for x in c.execute('SELECT * FROM events WHERE active=1 AND ends>? ORDER BY starts',(NOW(),))]
 return jsonify({'events':rows})
@app.post('/api/admin/events')
def event_create():
 uid=int(request.telegram_user['id'])
 if not is_admin(uid):return jsonify({'error':'Faqat admin uchun'}),403
 d=request.get_json(silent=True) or {};title=str(d.get('title','')).strip();desc=str(d.get('description','')).strip()
 try:starts=int(d.get('starts',NOW()));ends=int(d.get('ends',starts+7*86400))
 except (TypeError,ValueError):return jsonify({'error':'Sana noto‘g‘ri'}),400
 if not title or not desc or ends<=starts:return jsonify({'error':'Event ma’lumotlari noto‘g‘ri'}),400
 with db() as c:c.execute('INSERT INTO events(title,description,starts,ends,created_by,created) VALUES(?,?,?,?,?,?)',(title,desc,starts,ends,uid,NOW()))
 return {'ok':True}

@app.get('/api/notifications')
def notifications():
 uid=int(request.telegram_user['id'])
 with db() as c:
  rows=[dict(x) for x in c.execute('SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 50',(uid,))]
  c.execute('UPDATE notifications SET seen=1 WHERE user_id=?',(uid,))
 return jsonify({'notifications':rows})

@app.get('/api/referral')
def referral():
 uid=int(request.telegram_user['id'])
 with db() as c:
  invitees=[dict(x) for x in c.execute('SELECT u.id,u.name,u.username,r.created FROM referrals r JOIN users u ON u.id=r.invitee_id WHERE r.inviter_id=? ORDER BY r.created DESC',(uid,))]
  for friend in invitees:
   earned=c.execute("SELECT COALESCE(SUM(amount),0) n FROM transactions WHERE user_id=? AND amount>0 AND kind NOT IN ('referral','referral_welcome','admin_seed')",(friend['id'],)).fetchone()['n']
   if earned>=10 and not c.execute('SELECT 1 FROM referral_activity_bonus WHERE invitee_id=?',(friend['id'],)).fetchone():
    c.execute('INSERT INTO referral_activity_bonus(invitee_id,inviter_id,paid,created) VALUES(?,?,1,?)',(friend['id'],uid,NOW()))
    c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(uid,))
    c.execute('UPDATE wallets SET coins=coins+5 WHERE user_id=?',(uid,))
    c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,5,'referral_activity','Taklif qilgan do‘stingiz 10 MC ishlab oldi',NOW()))
    c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(uid,'Referral faollik bonusi','Do‘stingiz faolligi uchun yana 5 MC oldingiz!',NOW()))
  count=len(invitees)
  reward=c.execute("SELECT COALESCE(SUM(amount),0) n FROM transactions WHERE user_id=? AND kind IN ('referral','referral_activity')",(uid,)).fetchone()['n']
  for friend in invitees:
   friend['avatar_url']=f"/api/referral/avatar/{friend['id']}"
 link=f'https://t.me/{BOT_USERNAME}?start=ref_{uid}' if BOT_USERNAME else ''
 return jsonify({'count':count,'reward':reward,'link':link,'bonus_per_friend':50,'activity_bonus':5,'friends':invitees})

@app.get('/api/referral/avatar/<int:friend_id>')
def referral_avatar(friend_id):
 uid=int(request.telegram_user['id'])
 with db() as c:
  allowed=c.execute('SELECT 1 FROM referrals WHERE inviter_id=? AND invitee_id=?',(uid,friend_id)).fetchone()
  if not allowed:return jsonify({'error':'Ruxsat yo‘q'}),403
  cached=c.execute('SELECT avatar FROM referral_avatar_cache WHERE user_id=?',(friend_id,)).fetchone()
  if cached:return jsonify({'avatar':cached['avatar']})
 if not BOT_TOKEN:return jsonify({'avatar':''})
 try:
  p=requests.post(f'{API}/getUserProfilePhotos',json={'user_id':friend_id,'limit':1},timeout=4).json()
  photos=(p.get('result') or {}).get('photos') or []
  if not photos:return jsonify({'avatar':''})
  meta=requests.post(f'{API}/getFile',json={'file_id':photos[0][-1]['file_id']},timeout=4).json()
  path=(meta.get('result') or {}).get('file_path')
  if not path:return jsonify({'avatar':''})
  img=requests.get(f'https://api.telegram.org/file/bot{BOT_TOKEN}/{path}',timeout=4)
  if not img.ok:return jsonify({'avatar':''})
  avatar='data:'+img.headers.get('Content-Type','image/jpeg')+';base64,'+base64.b64encode(img.content).decode('ascii')
  with db() as c:c.execute('INSERT OR REPLACE INTO referral_avatar_cache(user_id,avatar,updated) VALUES(?,?,?)',(friend_id,avatar,NOW()))
  return jsonify({'avatar':avatar})
 except Exception:return jsonify({'avatar':''})

@app.post('/api/daily-reward')
def daily_reward():
 uid=int(request.telegram_user['id']);day=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600));amount=5
 with db() as c:
  try:c.execute('INSERT INTO daily_claims(user_id,day,amount,created) VALUES(?,?,?,?)',(uid,day,amount,NOW()))
  except sqlite3.IntegrityError:return jsonify({'error':'Bugungi sovg‘ani allaqachon oldingiz.'}),409
  c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(uid,))
  c.execute('UPDATE wallets SET coins=coins+? WHERE user_id=?',(amount,uid))
  c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,amount,'daily_gift','Kunlik sovg‘a',NOW()))
 return jsonify({'ok':True,'reward':amount})

QUIZ_BANK=[
 {'q':'“Improve” so‘zining ma’nosi qaysi?','o':['Yaxshilamoq','Unutmoq','Kutmoq','Yugurmoq'],'a':0},
 {'q':'Yer Quyosh atrofini taxminan qancha vaqtda aylanadi?','o':['24 soat','30 kun','365 kun','7 kun'],'a':2},
 {'q':'“Borrow” nimani anglatadi?','o':['Sotmoq','Qarzga olmoq','Yasamoq','Yubormoq'],'a':1},
 {'q':'Eng katta okean qaysi?','o':['Atlantika','Hind','Shimoliy Muz','Tinch'],'a':3},
 {'q':'3, 6, 12, 24, ... keyingi son?','o':['30','36','48','42'],'a':2},
 {'q':'“Journey” so‘zining ma’nosi?','o':['Sayohat','Do‘stlik','Maktab','Savol'],'a':0},
 {'q':'Suvning kimyoviy formulasi qaysi?','o':['CO2','H2O','O2','NaCl'],'a':1},
 {'q':'Bir soatda necha daqiqa bor?','o':['30','45','60','90'],'a':2},
 {'q':'“Careful” so‘zining ma’nosi?','o':['Ehtiyotkor','Tezkor','Charchagan','Xursand'],'a':0},
 {'q':'O‘simliklar fotosintezda asosan nimani yutadi?','o':['Kislorod','Azot','Karbonat angidrid','Vodorod'],'a':2}
]
def daily_quiz_questions(day):
 seed=int(day.replace('-',''))%len(QUIZ_BANK)
 return [{'id':str((seed+i)%len(QUIZ_BANK)),'question':QUIZ_BANK[(seed+i)%len(QUIZ_BANK)]['q'],'options':QUIZ_BANK[(seed+i)%len(QUIZ_BANK)]['o']} for i in range(5)]

@app.get('/api/quiz/today')
def quiz_today():
 uid=int(request.telegram_user['id']);day=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600))
 with db() as c:attempt=c.execute('SELECT score,reward FROM daily_quiz_attempts WHERE user_id=? AND day=?',(uid,day)).fetchone()
 return jsonify({'day':day,'questions':daily_quiz_questions(day),'completed':bool(attempt),'score':attempt['score'] if attempt else 0,'reward':attempt['reward'] if attempt else 0})

@app.post('/api/quiz/submit')
def quiz_submit():
 uid=int(request.telegram_user['id']);day=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600));d=request.get_json(silent=True) or {};answers=d.get('answers') or {}
 if not isinstance(answers,dict):return jsonify({'error':'Javoblar formati noto‘g‘ri'}),400
 questions=daily_quiz_questions(day);score=0
 for q in questions:
  try:choice=int(answers.get(q['id'],-1))
  except (TypeError,ValueError):choice=-1
  if choice==QUIZ_BANK[int(q['id'])]['a']:score+=1
 reward=3 if score>=3 else 0
 with db() as c:
  old=c.execute('SELECT score,reward FROM daily_quiz_attempts WHERE user_id=? AND day=?',(uid,day)).fetchone()
  if old:return jsonify({'ok':True,'already_completed':True,'score':old['score'],'reward':old['reward']})
  c.execute('INSERT INTO daily_quiz_attempts(user_id,day,score,reward,created) VALUES(?,?,?,?,?)',(uid,day,score,reward,NOW()))
  if reward:
   c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(uid,))
   c.execute('UPDATE wallets SET coins=coins+? WHERE user_id=?',(reward,uid))
   c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,reward,'daily_quiz','Kunlik bilim testi mukofoti',NOW()))
 return jsonify({'ok':True,'score':score,'total':len(questions),'reward':reward})

@app.get('/api/puzzle')
def puzzle_data():
 uid=int(request.telegram_user['id'])
 with db() as c:
  today=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600))
  mine=c.execute("SELECT COUNT(*) n,COALESCE(SUM(score),0) score FROM puzzle_scores WHERE user_id=? AND date(created,'unixepoch','+5 hours')=?",(uid,today)).fetchone()
  daily=[dict(x) for x in c.execute("SELECT u.id,u.name,u.username,SUM(p.score) score,COUNT(p.id) puzzles FROM puzzle_scores p JOIN users u ON u.id=p.user_id WHERE date(p.created,'unixepoch','+5 hours')=? GROUP BY u.id ORDER BY score DESC LIMIT 10",(today,))]
  season=[dict(x) for x in c.execute("SELECT u.id,u.name,u.username,SUM(p.score) score,COUNT(p.id) puzzles FROM puzzle_scores p JOIN users u ON u.id=p.user_id WHERE p.created>=? GROUP BY u.id ORDER BY score DESC LIMIT 10",(NOW()-30*86400,))]
 return jsonify({'today':dict(mine),'daily':daily,'season':season})
@app.post('/api/puzzle/score')
def puzzle_score():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {}
 try:
  moves=max(1,min(500,int(d.get('moves',1))));seconds=max(1,min(3600,int(d.get('seconds',1))))
 except (TypeError,ValueError):return jsonify({'error':'Puzzle natijalari noto‘g‘ri'}),400
 score=max(10,1000-moves*5-seconds*2)
 with db() as c:
  day=time.strftime('%Y-%m-%d',time.gmtime(NOW()+5*3600))
  played=c.execute("SELECT COUNT(*) n FROM puzzle_scores WHERE user_id=? AND date(created,'unixepoch','+5 hours')=?",(uid,day)).fetchone()['n']
  reward=1 if played<10 else 0
  c.execute('INSERT INTO puzzle_scores(user_id,score,moves,seconds,created) VALUES(?,?,?,?,?)',(uid,score,moves,seconds,NOW()))
  if reward:
   c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(uid,))
   c.execute('UPDATE wallets SET coins=coins+1 WHERE user_id=?',(uid,))
   c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,1,'puzzle_reward','Puzzle yig‘ish bonusi',NOW()))
  task_reward=0
  if played>=2:
   try:
    c.execute('INSERT INTO puzzle_daily_bonus(user_id,day,created) VALUES(?,?,?)',(uid,day,NOW()))
    c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(uid,))
    c.execute('UPDATE wallets SET coins=coins+5 WHERE user_id=?',(uid,))
    c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,5,'puzzle_daily_task','Kunlik 3 ta puzzle vazifasi',NOW()))
    task_reward=5
   except sqlite3.IntegrityError:pass
 return jsonify({'ok':True,'score':score,'reward':reward,'daily_task_reward':task_reward})

@app.post('/api/transfer')
def transfer():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};username=str(d.get('username','')).strip().lstrip('@')
 try:amount=int(d.get('amount',0))
 except (TypeError,ValueError):return jsonify({'error':'MC miqdori noto‘g‘ri'}),400
 if not username or amount<1 or amount>1000000:return jsonify({'error':'Username yoki MC miqdori noto‘g‘ri'}),400
 with db() as c:
  to=c.execute('SELECT id FROM users WHERE lower(username)=lower(?)',(username,)).fetchone()
  if not to:return jsonify({'error':'Foydalanuvchi ro‘yxatdan o‘tmagan'}),404
  if to['id']==uid:return jsonify({'error':'O‘zingizga MC yubora olmaysiz'}),400
  sender=c.execute('SELECT coins FROM wallets WHERE user_id=?',(uid,)).fetchone()
  if not sender or sender['coins']<amount:return jsonify({'error':'MC yetarli emas'}),400
  c.execute('UPDATE wallets SET coins=coins-? WHERE user_id=?',(amount,uid));c.execute('UPDATE wallets SET coins=coins+? WHERE user_id=?',(amount,to['id']))
  now=NOW();c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,-amount,'transfer_out','@'+username,now));c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(to['id'],amount,'transfer_in','@'+(request.telegram_user.get('username') or str(uid)),now))
  c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(to['id'],'MC qabul qilindi',f'Sizga {amount} MC yuborildi.',now))
 return {'ok':True}
@app.post('/api/promo/redeem')
def redeem_promo():
 uid=int(request.telegram_user['id']);d=request.get_json(silent=True) or {};code=str(d.get('code','')).strip().upper();now=NOW()
 if not code or len(code)>32:return jsonify({'error':'Promo kod noto‘g‘ri'}),400
 with db() as c:
  p=c.execute('SELECT * FROM promo_codes WHERE code=?',(code,)).fetchone()
  if not p:return jsonify({'error':'Promo-kod topilmadi'}),404
  if p['expires']<now:return jsonify({'error':'Promo-kod muddati tugagan'}),400
  used=c.execute('SELECT COUNT(*) n FROM promo_redemptions WHERE code=?',(code,)).fetchone()['n']
  if used>=p['usage_limit']:return jsonify({'error':'Promo-kod limiti tugagan'}),400
  try:c.execute('INSERT INTO promo_redemptions(code,user_id,created) VALUES(?,?,?)',(code,uid,now))
  except sqlite3.IntegrityError:return jsonify({'error':'Bu koddan avval foydalangansiz'}),409
  c.execute('UPDATE wallets SET coins=coins+? WHERE user_id=?',(p['reward'],uid));c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,p['reward'],'promo',f'Promo {code}',now))
 return {'ok':True,'reward':p['reward']}
@app.post('/api/admin/promo')
def create_promo():
 uid=int(request.telegram_user['id'])
 if not is_admin(uid):return jsonify({'error':'Ruxsat yo‘q'}),403
 d=request.get_json(silent=True) or {};code=str(d.get('code','')).strip().upper()
 try:reward=int(d.get('reward',0));limit=int(d.get('limit',1));minutes=int(d.get('minutes',10))
 except (TypeError,ValueError):return jsonify({'error':'Qiymatlar noto‘g‘ri'}),400
 if not code:code=''.join(secrets.choice(string.digits) for _ in range(4))
 if len(code)>32 or not 1<=reward<=1000000 or not 1<=limit<=100000 or not 1<=minutes<=525600:return jsonify({'error':'Kod, mukofot, limit yoki muddat noto‘g‘ri'}),400
 now=NOW()
 with db() as c:
  try:c.execute('INSERT INTO promo_codes(code,reward,usage_limit,expires,created_by,created) VALUES(?,?,?,?,?,?)',(code,reward,limit,now+minutes*60,uid,now))
  except sqlite3.IntegrityError:return jsonify({'error':'Bu kod allaqachon mavjud'}),409
 return {'ok':True,'code':code,'reward':reward,'limit':limit,'expires_in_minutes':minutes}
@app.post('/api/admin/wallet')
def admin_wallet():
 uid=int(request.telegram_user['id'])
 if not is_admin(uid):return jsonify({'error':'Faqat admin uchun'}),403
 d=request.get_json(silent=True) or {};username=str(d.get('username','')).strip().lstrip('@')
 try:amount=int(d.get('amount',0))
 except (TypeError,ValueError):return jsonify({'error':'MC miqdori noto‘g‘ri'}),400
 if not username or amount==0 or abs(amount)>10000000:return jsonify({'error':'Username yoki miqdor noto‘g‘ri'}),400
 with db() as c:
  target=c.execute('SELECT id FROM users WHERE lower(username)=lower(?)',(username,)).fetchone()
  if not target:return jsonify({'error':'Foydalanuvchi topilmadi'}),404
  w=c.execute('SELECT coins FROM wallets WHERE user_id=?',(target['id'],)).fetchone()
  if amount<0 and w['coins']<abs(amount):return jsonify({'error':'Foydalanuvchida buncha MC yo‘q'}),400
  c.execute('UPDATE wallets SET coins=coins+? WHERE user_id=?',(amount,target['id']))
  c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(target['id'],amount,'admin_adjust','Admin tomonidan',NOW()))
 return {'ok':True}
@app.post('/api/settings/language')
def set_language():
 uid=int(request.telegram_user['id']);lang=(request.get_json(silent=True) or {}).get('lang')
 if lang not in ('uz','ru','en'):return jsonify({'error':'Til tanlanmadi'}),400
 with db() as c:
  c.execute('UPDATE user_settings SET lang=? WHERE user_id=?',(lang,uid))
  if not REQUIRED_CHANNELS:c.execute('INSERT INTO user_access(user_id,checked,allowed) VALUES(?,?,1) ON CONFLICT(user_id) DO UPDATE SET checked=excluded.checked,allowed=1',(uid,NOW()))
 return {'ok':True}

THEMES={'midnight':{'name':'Midnight Purple','price':0,'colors':['#090711','#8b5cf6','#c4b5fd']},'ocean':{'name':'Deep Ocean','price':80,'colors':['#07131e','#0ea5e9','#7dd3fc']},'emerald':{'name':'Emerald Night','price':120,'colors':['#071710','#10b981','#6ee7b7']},'sunset':{'name':'Royal Sunset','price':150,'colors':['#1b0c18','#ec4899','#f9a8d4']},'gold':{'name':'Black Gold','price':200,'colors':['#17130a','#d4a84f','#f5df9b']}}
@app.get('/api/studio')
def studio_data():
 uid=int(request.telegram_user['id'])
 with db() as c:
  owned=[x['theme_id'] for x in c.execute('SELECT theme_id FROM user_themes WHERE user_id=?',(uid,))];active=c.execute('SELECT active_theme FROM user_settings WHERE user_id=?',(uid,)).fetchone()['active_theme'];coins=c.execute('SELECT coins FROM wallets WHERE user_id=?',(uid,)).fetchone()['coins']
 return jsonify({'themes':THEMES,'owned':list(set(owned+['midnight'])),'active':active,'coins':coins})
@app.post('/api/studio/buy')
def studio_buy():
 uid=int(request.telegram_user['id']);tid=str((request.get_json(silent=True) or {}).get('theme_id',''))
 if tid not in THEMES:return jsonify({'error':'Dizayn topilmadi'}),404
 price=THEMES[tid]['price']
 with db() as c:
  if tid=='midnight' or c.execute('SELECT 1 FROM user_themes WHERE user_id=? AND theme_id=?',(uid,tid)).fetchone():return jsonify({'error':'Bu dizayn sizda bor'}),409
  w=c.execute('SELECT coins FROM wallets WHERE user_id=?',(uid,)).fetchone()
  if w['coins']<price:return jsonify({'error':'MC yetarli emas'}),400
  now=NOW();c.execute('UPDATE wallets SET coins=coins-? WHERE user_id=?',(price,uid));c.execute('INSERT INTO user_themes(user_id,theme_id,purchased) VALUES(?,?,?)',(uid,tid,now));c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,-price,'cosmetic',THEMES[tid]['name'],now))
 return {'ok':True}
@app.post('/api/studio/equip')
def studio_equip():
 uid=int(request.telegram_user['id']);tid=str((request.get_json(silent=True) or {}).get('theme_id',''))
 if tid not in THEMES:return jsonify({'error':'Dizayn topilmadi'}),404
 with db() as c:
  if tid!='midnight' and not c.execute('SELECT 1 FROM user_themes WHERE user_id=? AND theme_id=?',(uid,tid)).fetchone():return jsonify({'error':'Avval sotib oling'}),403
  c.execute('UPDATE user_settings SET active_theme=? WHERE user_id=?',(tid,uid))
 return {'ok':True}

@app.get('/api/cron/deliver-gifts')
def cron_gifts():
 if not CRON_SECRET or request.args.get('key')!=CRON_SECRET:return 'forbidden',403
 return jsonify({'ok':True,'delivered':deliver_due_gifts()})

@app.post('/telegram/webhook')
def webhook():
 if WEBHOOK_SECRET and request.headers.get('X-Telegram-Bot-Api-Secret-Token')!=WEBHOOK_SECRET:return 'forbidden',403
 update=request.get_json(silent=True) or {}
 if 'message' in update:
  m=update['message'];chat=m.get('chat',{}).get('id');u=m.get('from',{});uid=u.get('id');name=u.get('first_name','Do‘st');text=(m.get('text') or '').strip()
  if chat and uid:
   with db() as c:
    is_new=not c.execute('SELECT 1 FROM users WHERE id=?',(uid,)).fetchone()
    c.execute('INSERT OR IGNORE INTO users(id,name,username,created) VALUES(?,?,?,?)',(uid,name,u.get('username'),NOW()))
    c.execute('UPDATE users SET name=?,username=? WHERE id=?',(name,u.get('username'),uid))
    c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(uid,))
   if text.startswith('/start'):
    parts=text.split(maxsplit=1)
    if len(parts)>1 and parts[1].startswith('ref_'):
     try:
      inviter=int(parts[1][4:])
      if inviter!=uid:
       with db() as c:
        c.execute('INSERT OR IGNORE INTO referrals(inviter_id,invitee_id,created) VALUES(?,?,?)',(inviter,uid,NOW()))
        if c.execute('SELECT changes()').fetchone()[0]:
         c.execute('INSERT OR IGNORE INTO wallets(user_id,coins) VALUES(?,0)',(inviter,))
         c.execute('UPDATE wallets SET coins=coins+50 WHERE user_id=?',(inviter,))
         c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(inviter,50,'referral','Do‘st taklif qilgani uchun 50 MC',NOW()))
         c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(inviter,'Referral bonusi','Yangi do‘stingiz uchun 50 MC oldingiz!',NOW()))
         c.execute('UPDATE wallets SET coins=coins+10 WHERE user_id=?',(uid,))
         c.execute('INSERT INTO transactions(user_id,amount,kind,description,created) VALUES(?,?,?,?,?)',(uid,10,'referral_welcome','Referral orqali kirish bonusi',NOW()))
         c.execute('INSERT INTO notifications(user_id,title,body,created) VALUES(?,?,?,?)',(uid,'Xush kelibsiz!','Do‘stingiz havolasi orqali kirganingiz uchun 10 MC oldingiz.',NOW()))
     except ValueError:pass
    send(chat,f"Assalomu alaykum, {name}! 💜\n\nUZNEXT 2.0 WINTER EVENT 2027 — sovg‘alar, do‘stlar, MC hamyon, yangiliklar va foydali imkoniyatlar bir joyda.\n\nTilni tanlang va boshlang!",main_keyboard())
   elif text in ('/help','❓ Yordam'):send(chat,'UZNEXT yordam: Mini App orqali sovg‘a yuboring, MC boshqaring, yangiliklarni o‘qing va vazifalarda qatnashing.')
 deliver_due_gifts()
 return 'ok'

if __name__=='__main__':app.run(host='0.0.0.0',port=int(os.environ.get('PORT',10000)))
