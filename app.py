import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (Flask, abort, flash, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from jinja2 import DictLoader

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev_secret_change_me")
DB = "/data/mvp.db"

# ---------- База данных ----------
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT NOT NULL,
        country TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        is_admin INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS listings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        culture TEXT NOT NULL,
        grade TEXT,
        moisture TEXT,
        volume TEXT NOT NULL,
        price TEXT NOT NULL,
        region TEXT NOT NULL,
        description TEXT,
        company TEXT NOT NULL,
        contact TEXT NOT NULL,
        user_id INTEGER NOT NULL,
        views INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS market_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type TEXT NOT NULL,
        name TEXT NOT NULL,
        price TEXT NOT NULL,
        change_val TEXT,
        trend TEXT
    );
    CREATE TABLE IF NOT EXISTS news (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    
    if not conn.execute("SELECT * FROM users WHERE is_admin=1").fetchone():
        conn.execute("INSERT INTO users (company, country, email, password_hash, is_admin) VALUES (?, ?, ?, ?, ?)",
                     ("Администрация", "Россия", "admin@tradeboard.ru", generate_password_hash("admin"), 1))
    if not conn.execute("SELECT * FROM market_data").fetchone():
        conn.execute("INSERT INTO market_data (type, name, price, change_val, trend) VALUES (?, ?, ?, ?, ?)", ('currency', 'Доллар (USD)', '90,45', '+0,15', 'up'))
        conn.execute("INSERT INTO market_data (type, name, price, change_val, trend) VALUES (?, ?, ?, ?, ?)", ('currency', 'Евро (EUR)', '98,20', '-0,30', 'down'))
        conn.execute("INSERT INTO market_data (type, name, price, change_val, trend) VALUES (?, ?, ?, ?, ?)", ('currency', 'Юань (CNY)', '12,48', '+0,05', 'up'))
        conn.execute("INSERT INTO market_data (type, name, price, change_val, trend) VALUES (?, ?, ?, ?, ?)", ('grain', 'Пшеница 3 кл.', '15 200 ₽/т', '+1,2%', 'up'))
        conn.execute("INSERT INTO market_data (type, name, price, change_val, trend) VALUES (?, ?, ?, ?, ?)", ('grain', 'Пшеница 4 кл.', '13 800 ₽/т', '-0,5%', 'down'))
        conn.execute("INSERT INTO market_data (type, name, price, change_val, trend) VALUES (?, ?, ?, ?, ?)", ('grain', 'Кукуруза', '12 800 ₽/т', '0,0%', 'flat'))
    if not conn.execute("SELECT * FROM news").fetchone():
        conn.execute("INSERT INTO news (title, content) VALUES (?, ?)", 
                     ("Добро пожаловать на TradeBoard", "Наша площадка запущена в тестовом режиме. Размещайте объявления, находите партнеров и следите за ценами!"))
    conn.commit()
    conn.close()

# ---------- Хелперы ----------
def get_current_user():
    uid = session.get("user_id")
    if not uid: return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    conn.close()
    return user

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = get_current_user()
        if not user or not user["is_admin"]:
            flash("Доступ запрещен. Требуются права администратора.", "error")
            return redirect("/")
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def inject_globals():
    return dict(current_user=get_current_user())

# ---------- СЛОВАРЬ ШАБЛОНОВ ----------
TEMPLATES = {
"base.html": """
<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{% block title %}TradeBoard{% endblock %}</title>
<style>
:root{
  --bg:#f7f8fa; --surface:#ffffff; --ink:#0f172a; --muted:#64748b;
  --line:#e5e7eb; --accent:#059669; --accent-dark:#047857;
  --accent-soft:#d1fae5; --danger:#dc2626; --warning:#d97706;
  --radius:14px; --shadow-sm:0 1px 2px rgba(15,23,42,.05);
  --shadow-md:0 4px 16px rgba(15,23,42,.08); --shadow-lg:0 20px 40px rgba(15,23,42,.10);
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;line-height:1.55;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-decoration:none} a:hover{text-decoration:underline}
.container{max-width:1080px;margin:0 auto;padding:0 20px}

/* Header */
.site-header{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:50}
.header-inner{display:flex;align-items:center;justify-content:space-between;padding:14px 20px;gap:20px;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;font-size:20px;font-weight:800;color:var(--ink)}
.brand:hover{text-decoration:none}
.brand-mark{display:inline-flex;width:36px;height:36px;background:var(--accent);color:#fff;border-radius:10px;align-items:center;justify-content:center;font-size:18px}
.main-nav{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.main-nav a{color:var(--ink);font-weight:600;padding:8px 14px;border-radius:10px;font-size:15px}
.main-nav a:hover{background:var(--bg);text-decoration:none}
.nav-cta{background:var(--accent);color:#fff!important}
.nav-cta:hover{background:var(--accent-dark)!important}
.nav-user{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--muted);padding-left:8px;border-left:1px solid var(--line);margin-left:8px}
.nav-user a{color:var(--muted);padding:6px 10px}
.nav-logout:hover{color:var(--danger)!important}
.admin-link { color: var(--warning) !important; font-weight: 800 !important; }

/* Hero */
.hero{background:linear-gradient(135deg,#065f46 0%,#059669 100%);border-radius:22px;padding:48px 40px;margin:32px 0 20px;color:#fff;box-shadow:var(--shadow-lg);position:relative;overflow:hidden}
.hero::after{content:"";position:absolute;right:-80px;top:-80px;width:320px;height:320px;background:rgba(255,255,255,.06);border-radius:50%}
.hero h1{margin:0 0 8px;font-size:34px;letter-spacing:-.5px;position:relative}
.hero p{margin:0 0 24px;font-size:16px;opacity:.9;position:relative;max-width:600px}
.hero-search{display:flex;gap:8px;flex-wrap:wrap;position:relative;max-width:720px}
.hero-search select,.hero-search input{flex:1;min-width:180px;padding:14px 16px;border-radius:12px;border:0;font-size:15px;background:#fff;color:var(--ink)}
.hero-search button{padding:14px 28px;border-radius:12px;border:0;background:#0f172a;color:#fff;font-size:15px;font-weight:700;cursor:pointer}
.hero-search button:hover{background:#1e293b}

/* Market Widget */
.market-widget { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }
@media(max-width: 768px) { .market-widget { grid-template-columns: 1fr; } }
.market-card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 20px; box-shadow: var(--shadow-sm); }
.market-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; border-bottom: 1px solid var(--line); padding-bottom: 10px; }
.market-header h3 { margin: 0; font-size: 16px; color: var(--ink); }
.market-date { font-size: 13px; color: var(--muted); background: var(--bg); padding: 4px 10px; border-radius: 12px; font-weight: 600; }
.market-list { display: flex; flex-direction: column; gap: 12px; }
.market-item { display: flex; justify-content: space-between; align-items: center; font-size: 15px; }
.market-item .name { font-weight: 600; color: var(--ink); }
.market-item .price-val { font-weight: 700; color: var(--ink); }
.market-item .change { font-size: 13px; font-weight: 700; margin-left: 8px; padding: 2px 8px; border-radius: 6px; }
.change.up { color: #047857; background: #d1fae5; }
.change.down { color: #b91c1c; background: #fee2e2; }
.change.flat { color: #475569; background: #f1f5f9; }

/* News Widget */
.news-section { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 24px; margin-bottom: 32px; box-shadow: var(--shadow-sm); }
.news-section h3 { margin: 0 0 16px; font-size: 18px; border-bottom: 1px solid var(--line); padding-bottom: 10px; }
.news-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
.news-item { background: var(--bg); padding: 16px; border-radius: 10px; border-left: 4px solid var(--accent); }
.news-item h4 { margin: 0 0 6px; font-size: 15px; }
.news-item p { margin: 0 0 8px; font-size: 14px; color: #334155; }
.news-item .date { font-size: 12px; color: var(--muted); }

/* Section */
.section-head{display:flex;align-items:baseline;justify-content:space-between;margin:24px 0 16px;gap:12px;flex-wrap:wrap}
.section-head h2{margin:0;font-size:22px}
.section-head .count{color:var(--muted);font-size:14px}

/* Grid of cards */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:16px;margin-bottom:48px}
.listing-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:20px;box-shadow:var(--shadow-sm);transition:transform .15s ease,box-shadow .15s ease;display:flex;flex-direction:column}
.listing-card:hover{transform:translateY(-2px);box-shadow:var(--shadow-md)}
.card-top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:10px}
.culture-badge{background:var(--accent-soft);color:var(--accent-dark);padding:4px 12px;border-radius:20px;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.3px}
.card-title{font-size:18px;font-weight:700;margin:0 0 6px;color:var(--ink);line-height:1.3}
.card-title a{color:var(--ink)}
.card-title a:hover{color:var(--accent);text-decoration:none}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}
.chip{background:#f1f5f9;color:#334155;padding:3px 10px;border-radius:20px;font-size:12px;font-weight:600}
.chip.gold{background:#fef3c7;color:#92400e}
.chip.blue{background:#dbeafe;color:#1e40af}
.card-meta{color:var(--muted);font-size:13px;margin:4px 0}
.card-meta strong{color:var(--ink);font-weight:600}
.price-row{margin:14px 0;display:flex;align-items:baseline;justify-content:space-between;}
.price-row .price{font-size:22px;font-weight:800;color:var(--accent-dark)}
.views-count { font-size: 13px; color: var(--muted); }
.card-actions{margin-top:auto;display:flex;gap:8px;flex-wrap:wrap;padding-top:14px;border-top:1px solid var(--line)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;padding:10px 18px;border-radius:10px;font-size:14px;font-weight:700;border:0;cursor:pointer;text-decoration:none;transition:filter .1s ease}
.btn:hover{filter:brightness(1.05);text-decoration:none}
.btn-primary{background:var(--accent);color:#fff}
.btn-primary:hover{background:var(--accent-dark)}
.btn-outline{background:#fff;color:var(--ink);border:1px solid var(--line)}
.btn-outline:hover{background:var(--bg)}
.btn-danger{background:#fee2e2;color:var(--danger)}
.btn-danger:hover{background:#fecaca}
.btn-warning{background:#fef3c7;color:var(--warning)}
.btn-warning:hover{background:#fde68a}
.btn-sm{padding:7px 12px;font-size:13px}

/* Forms */
.form-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:32px;box-shadow:var(--shadow-md);max-width:520px;margin:40px auto}
.form-card h1{margin:0 0 6px;font-size:24px}
.form-card .subtitle{color:var(--muted);margin:0 0 24px;font-size:14px}
label{display:block;font-size:14px;font-weight:600;margin:16px 0 6px;color:var(--ink)}
input[type=text],input[type=email],input[type=password],input[type=tel],textarea,select{width:100%;padding:11px 14px;border:1px solid var(--line);border-radius:10px;font-size:15px;font-family:inherit;background:#fff;color:var(--ink);transition:border-color .15s ease,box-shadow .15s ease}
input:focus,textarea:focus,select:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px rgba(5,150,105,.15)}
textarea{resize:vertical;min-height:90px}
.form-actions{margin-top:24px;display:flex;gap:10px;flex-wrap:wrap}
.form-actions button,.form-actions a{flex:1}
.form-row{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media(max-width:520px){.form-row{grid-template-columns:1fr}}
.hint{font-size:12px;color:var(--muted);margin-top:4px}

/* Flash messages */
.flashes{position:fixed;top:80px;right:20px;z-index:100;display:flex;flex-direction:column;gap:8px}
.flash{padding:14px 20px;border-radius:12px;box-shadow:var(--shadow-lg);font-weight:600;font-size:14px;animation:slideIn .3s ease;min-width:260px}
.flash-success{background:#ecfdf5;color:#065f46;border-left:4px solid var(--accent)}
.flash-error{background:#fef2f2;color:#991b1b;border-left:4px solid var(--danger)}
.flash-info{background:#eff6ff;color:#1e40af;border-left:4px solid #3b82f6}
@keyframes slideIn{from{transform:translateX(20px);opacity:0}to{transform:translateX(0);opacity:1}}

/* Detail page */
.detail-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:36px;box-shadow:var(--shadow-md);margin:32px 0}
.detail-card h1{margin:0 0 20px;font-size:28px}
.detail-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin:20px 0}
.detail-item{padding:14px 16px;background:var(--bg);border-radius:10px}
.detail-item .label{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.5px;margin-bottom:4px;font-weight:600}
.detail-item .value{font-size:16px;font-weight:700;color:var(--ink)}
.detail-description{margin:24px 0;padding:18px;background:var(--bg);border-radius:10px;white-space:pre-wrap;font-size:15px;color:#334155}
.contact-box{margin-top:24px;padding:20px;background:linear-gradient(135deg,#ecfdf5 0%,#d1fae5 100%);border-radius:12px;border:1px solid #a7f3d0}
.contact-box .label{font-size:13px;color:var(--accent-dark);font-weight:700;margin-bottom:8px;text-transform:uppercase}
.contact-box .value{font-size:20px;font-weight:800;color:var(--ink)}

/* Incoterms page */
.incoterms-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 40px; }
@media(max-width: 768px) { .incoterms-grid { grid-template-columns: 1fr; } }
.term-card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 20px; box-shadow: var(--shadow-sm); }
.term-card h4 { margin: 0 0 8px; font-size: 18px; color: var(--accent-dark); display: flex; align-items: center; gap: 8px;}
.term-card p { margin: 0 0 10px; font-size: 14px; color: var(--ink); }
.term-card .risk { font-size: 13px; background: var(--bg); padding: 8px 12px; border-radius: 8px; color: var(--muted); }
.term-card .risk strong { color: var(--danger); }

/* Empty state */
.empty{text-align:center;padding:64px 24px;background:var(--surface);border:1px dashed var(--line);border-radius:var(--radius);margin-bottom:32px}
.empty-icon{font-size:48px;margin-bottom:12px}
.empty h3{margin:0 0 8px;font-size:20px}
.empty p{color:var(--muted);margin:0 0 20px}

/* Footer */
footer{margin-top:64px;padding:32px 20px;border-top:1px solid var(--line);text-align:center;color:var(--muted);font-size:13px}
footer strong{color:var(--ink)}
</style>
</head>
<body>
<header class="site-header">
  <div class="container header-inner">
    <a href="/" class="brand">
      <span class="brand-mark">🌾</span>
      <span>TradeBoard</span>
    </a>
    <nav class="main-nav">
      <a href="/">Витрина</a>
      <a href="/incoterms">Incoterms</a>
      {% if current_user %}
        {% if current_user['is_admin'] %}
          <a href="/admin" class="admin-link">⚙️ Админка</a>
        {% endif %}
        <a href="/dashboard">Кабинет</a>
        <a href="/add_listing" class="nav-cta">+ Объявление</a>
        <div class="nav-user">
          {{ current_user['company'] }}
          <a href="/logout" class="nav-logout">Выйти</a>
        </div>
      {% else %}
        <a href="/login">Вход</a>
        <a href="/register" class="nav-cta">Регистрация</a>
      {% endif %}
    </nav>
  </div>
</header>

{% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
    <div class="flashes">
    {% for cat, msg in messages %}
      <div class="flash flash-{{ cat }}">{{ msg }}</div>
    {% endfor %}
    </div>
  {% endif %}
{% endwith %}

<main class="container">
{% block content %}{% endblock %}
</main>

<footer>
  <strong>TradeBoard</strong> — доска объявлений для торговли зерном. Площадка не участвует в сделках и не хранит средства сторон.
</footer>
</body></html>
""",

"index.html": """
{% extends "base.html" %}
{% block title %}Витрина — TradeBoard{% endblock %}
{% block content %}
<section class="hero">
  <h1>Найдите покупателя или продавца зерна</h1>
  <p>Тысячи актуальных лотов от проверенных компаний. Прямые контакты, никаких посредников.</p>
  <form method="get" class="hero-search">
    <select name="culture">
      <option value="">Все культуры</option>
      {% for c in ['Пшеница','Кукуруза','Ячмень','Подсолнечник','Овёс','Рожь'] %}
        <option value="{{ c }}" {% if current_filter == c %}selected{% endif %}>{{ c }}</option>
      {% endfor %}
    </select>
    <input name="q" placeholder="Регион или компания…" value="{{ search_q }}">
    <button type="submit">Найти</button>
  </form>
</section>

<div class="market-widget">
  <div class="market-card">
    <div class="market-header">
      <h3>💱 Курсы валют</h3>
      <span class="market-date">Сегодня: {{ today }}</span>
    </div>
    <div class="market-list">
      {% for c in currencies %}
        <div class="market-item">
          <span class="name">{{ c['name'] }}</span>
          <span><span class="price-val">{{ c['price'] }}</span><span class="change {{ c['trend'] }}">{{ c['change_val'] }}</span></span>
        </div>
      {% endfor %}
    </div>
  </div>

  <div class="market-card">
    <div class="market-header">
      <h3>🌾 Индексы цен на зерно</h3>
      <span class="market-date">Экспорт (FOB)</span>
    </div>
    <div class="market-list">
      {% for g in grains %}
        <div class="market-item">
          <span class="name">{{ g['name'] }}</span>
          <span><span class="price-val">{{ g['price'] }}</span><span class="change {{ g['trend'] }}">{{ g['change_val'] }}</span></span>
        </div>
      {% endfor %}
    </div>
  </div>
</div>

{% if news %}
<div class="news-section">
  <h3>📰 Новости рынка</h3>
  <div class="news-grid">
    {% for n in news %}
      <div class="news-item">
        <h4>{{ n['title'] }}</h4>
        <p>{{ n['content'] }}</p>
        <div class="date">{{ n['created_at'][:10] }}</div>
      </div>
    {% endfor %}
  </div>
</div>
{% endif %}

<div class="section-head">
  <h2>{% if current_filter or search_q %}Результаты поиска{% else %}Актуальные предложения{% endif %}</h2>
  <span class="count">Найдено: {{ listings|length }}</span>
</div>

{% if listings %}
  <div class="grid">
    {% for l in listings %}
      <article class="listing-card">
        <div class="card-top"><span class="culture-badge">{{ l['culture'] }}</span></div>
        <h3 class="card-title"><a href="{{ url_for('listing_detail', listing_id=l['id']) }}">{{ l['culture'] }} — {{ l['volume'] }}</a></h3>
        {% if l['grade'] or l['moisture'] %}
          <div class="chips">
            {% if l['grade'] %}<span class="chip gold">Класс: {{ l['grade'] }}</span>{% endif %}
            {% if l['moisture'] %}<span class="chip blue">Влажность: {{ l['moisture'] }}</span>{% endif %}
          </div>
        {% endif %}
        <div class="card-meta">📍 {{ l['region'] }}</div>
        <div class="card-meta">🏢 {{ l['company'] }}</div>
        <div class="price-row">
          <span class="price">{{ l['price'] }}</span>
          <span class="views-count">👁️ {{ l['views'] }}</span>
        </div>
        <div class="card-actions">
          <a href="{{ url_for('listing_detail', listing_id=l['id']) }}" class="btn btn-outline btn-sm">Подробнее</a>
          <a href="tel:{{ l['contact'] }}" class="btn btn-primary btn-sm">📞 Связаться</a>
        </div>
      </article>
    {% endfor %}
  </div>
{% else %}
  <div class="empty">
    <div class="empty-icon">🌾</div>
    <h3>Ничего не найдено</h3>
    <p>Попробуйте изменить параметры поиска или станьте первым, кто разместит объявление.</p>
    {% if current_user %}
      <a href="/add_listing" class="btn btn-primary">+ Разместить объявление</a>
    {% else %}
      <a href="/register" class="btn btn-primary">Зарегистрироваться</a>
    {% endif %}
  </div>
{% endif %}
{% endblock %}
""",

"incoterms.html": """
{% extends "base.html" %}
{% block title %}Инкотермс 2020 — TradeBoard{% endblock %}
{% block content %}
<div style="margin-top:32px"></div>
<h1>Справочник Инкотермс 2020</h1>
<p style="color:var(--muted); margin-bottom: 32px;">Базисные условия поставки, определяющие обязанности продавца и покупателя по доставке товара. Красным выделен момент перехода риска случайной гибели товара.</p>

<h2 style="border-bottom: 2px solid var(--accent); padding-bottom: 8px; display:inline-block">🚛 Для любого вида транспорта</h2>
<div class="incoterms-grid" style="margin-top: 20px;">
  <div class="term-card">
    <h4>EXW — Ex Works (Франко-завод)</h4>
    <p>Продавец считается выполнившим обязательства, когда предоставил товар в распоряжение покупателя на своем предприятии (складе).</p>
    <div class="risk"><strong>Риск переходит:</strong> на складе продавца.</div>
  </div>
  <div class="term-card">
    <h4>FCA — Free Carrier (Франко-перевозчик)</h4>
    <p>Продавец передает товар, прошедший таможенную очистку, указанному покупателем перевозчику.</p>
    <div class="risk"><strong>Риск переходит:</strong> при передаче перевозчику.</div>
  </div>
  <div class="term-card">
    <h4>CPT — Carriage Paid To (Перевозка оплачена до)</h4>
    <p>Продавец оплачивает перевозку до указанного места назначения, но риск переходит раньше.</p>
    <div class="risk"><strong>Риск переходит:</strong> при передаче первому перевозчику.</div>
  </div>
  <div class="term-card">
    <h4>CIP — Carriage & Insurance Paid To (Перевозка и страхование оплачены до)</h4>
    <p>То же, что CPT, но продавец также оплачивает страхование груза (покрытие до 110% стоимости).</p>
    <div class="risk"><strong>Риск переходит:</strong> при передаче первому перевозчику.</div>
  </div>
  <div class="term-card">
    <h4>DAP — Delivered at Place (Поставка в месте назначения)</h4>
    <p>Продавец доставляет товар в указанное место, готовым к выгрузке. Пошлины оплачивает покупатель.</p>
    <div class="risk"><strong>Риск переходит:</strong> в месте назначения (до разгрузки).</div>
  </div>
  <div class="term-card">
    <h4>DPU — Delivered at Place Unloaded (Поставка с разгрузкой)</h4>
    <p>Продавец доставляет и разгружает товар в указанном месте. (Заменил DAT в 2020 году).</p>
    <div class="risk"><strong>Риск переходит:</strong> после разгрузки в месте назначения.</div>
  </div>
  <div class="term-card">
    <h4>DDP — Delivered Duty Paid (Поставка с оплатой пошлин)</h4>
    <p>Максимальные обязательства продавца. Продавец несет все расходы, включая импортные пошлины и налоги.</p>
    <div class="risk"><strong>Риск переходит:</strong> в месте назначения (без разгрузки).</div>
  </div>
</div>

<h2 style="border-bottom: 2px solid #0b6bcb; padding-bottom: 8px; display:inline-block; margin-top:20px">🚢 Для морского и внутреннего водного транспорта</h2>
<div class="incoterms-grid" style="margin-top: 20px;">
  <div class="term-card">
    <h4>FAS — Free Alongside Ship (Свободно вдоль борта судна)</h4>
    <p>Продавец размещает товар вдоль борта судна в порту отправки.</p>
    <div class="risk"><strong>Риск переходит:</strong> вдоль борта судна.</div>
  </div>
  <div class="term-card">
    <h4>FOB — Free On Board (Свободно на борту)</h4>
    <p>Самый популярный термин. Продавец доставляет товар на борт судна, указанного покупателем.</p>
    <div class="risk"><strong>Риск переходит:</strong> когда груз на борту судна.</div>
  </div>
  <div class="term-card">
    <h4>CFR — Cost and Freight (Стоимость и фрахт)</h4>
    <p>Продавец оплачивает фрахт до порта назначения, но риск переходит раньше (при погрузке).</p>
    <div class="risk"><strong>Риск переходит:</strong> когда груз на борту в порту отправки.</div>
  </div>
  <div class="term-card">
    <h4>CIF — Cost, Insurance and Freight (Стоимость, страхование и фрахт)</h4>
    <p>То же, что CFR, но продавец дополнительно оплачивает морское страхование груза.</p>
    <div class="risk"><strong>Риск переходит:</strong> когда груз на борту в порту отправки.</div>
  </div>
</div>
{% endblock %}
""",

"admin.html": """
{% extends "base.html" %}
{% block title %}Админ-панель — TradeBoard{% endblock %}
{% block content %}
<div style="margin-top:32px"></div>
<h1 style="margin-bottom:24px">⚙️ Админ-панель</h1>
<div style="display:grid; grid-template-columns: 1fr 1fr; gap:20px; margin-bottom:20px;">
  <div class="form-card" style="max-width:100%; margin:0;">
    <h2>Добавить новость</h2>
    <form method="post" action="/admin/add_news">
      <label>Заголовок</label><input name="title" required>
      <label>Текст</label><textarea name="content" required></textarea>
      <button type="submit" class="btn btn-primary" style="margin-top:16px; width:100%">Опубликовать</button>
    </form>
  </div>
  <div class="form-card" style="max-width:100%; margin:0;">
    <h2>Добавить котировку</h2>
    <form method="post" action="/admin/add_market">
      <label>Тип</label><select name="type"><option value="currency">Валюта</option><option value="grain">Зерно</option></select>
      <label>Название</label><input name="name" required>
      <div class="form-row">
        <div><label>Цена</label><input name="price" required></div>
        <div><label>Изменение</label><input name="change_val"></div>
      </div>
      <label>Тренд</label><select name="trend"><option value="up">Рост</option><option value="down">Падение</option><option value="flat">Без изменений</option></select>
      <button type="submit" class="btn btn-primary" style="margin-top:16px; width:100%">Добавить</button>
    </form>
  </div>
</div>
<div style="display:grid; grid-template-columns: 1fr 1fr; gap:20px;">
  <div class="news-section">
    <h3>Новости</h3>
    {% for n in news %}
      <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #eee; padding:8px 0;">
        <span>{{ n['title'] }}</span>
        <a href="/admin/delete_news/{{ n['id'] }}" class="btn btn-danger btn-sm">Удалить</a>
      </div>
    {% endfor %}
  </div>
  <div class="news-section">
    <h3>Котировки</h3>
    {% for m in market_data %}
      <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #eee; padding:8px 0;">
        <span>{{ m['name'] }} ({{ m['price'] }})</span>
        <a href="/admin/delete_market/{{ m['id'] }}" class="btn btn-danger btn-sm">Удалить</a>
      </div>
    {% endfor %}
  </div>
</div>
{% endblock %}
""",

"detail.html": """
{% extends "base.html" %}
{% block title %}{{ listing['culture'] }} {{ listing['volume'] }} — TradeBoard{% endblock %}
{% block content %}
<div style="margin-top:24px"><a href="/">← Назад к витрине</a></div>
<article class="detail-card">
  <span class="culture-badge">{{ listing['culture'] }}</span>
  <h1 style="margin-top:14px">{{ listing['culture'] }} — {{ listing['volume'] }}</h1>
  <div class="card-meta">🏢 {{ listing['company'] }} · 📍 {{ listing['region'] }} · 👁️ {{ listing['views'] }} просмотров</div>
  <div class="detail-grid">
    <div class="detail-item"><div class="label">Объём</div><div class="value">{{ listing['volume'] }}</div></div>
    <div class="detail-item"><div class="label">Цена</div><div class="value" style="color:#047857">{{ listing['price'] }}</div></div>
    {% if listing['grade'] %}<div class="detail-item"><div class="label">Класс</div><div class="value">{{ listing['grade'] }}</div></div>{% endif %}
    {% if listing['moisture'] %}<div class="detail-item"><div class="label">Влажность</div><div class="value">{{ listing['moisture'] }}</div></div>{% endif %}
  </div>
  {% if listing['description'] %}
    <h3 style="margin:0 0 8px">Описание</h3>
    <div class="detail-description">{{ listing['description'] }}</div>
  {% endif %}
  <div class="contact-box">
    <div class="label">Контакт для связи</div>
    <div class="value">{{ listing['contact'] }}</div>
  </div>
  {% if current_user and current_user['id'] == listing['user_id'] %}
    <div style="margin-top:24px;padding-top:24px;border-top:1px solid #e5e7eb;display:flex;gap:10px">
      <a href="{{ url_for('edit_listing', listing_id=listing['id']) }}" class="btn btn-warning">✏️ Редактировать</a>
      <a href="{{ url_for('delete_listing', listing_id=listing['id']) }}" onclick="return confirm('Удалить?');" class="btn btn-danger">🗑️ Удалить</a>
    </div>
  {% endif %}
</article>
{% endblock %}
""",

"dashboard.html": """
{% extends "base.html" %}
{% block title %}Кабинет — TradeBoard{% endblock %}
{% block content %}
<div style="margin-top:40px"></div>
<div class="section-head" style="margin-top:0">
  <div>
    <h1 style="margin:0 0 4px">Кабинет: {{ current_user['company'] }}</h1>
    <span class="count">Всего активных лотов: {{ listings|length }}</span>
  </div>
  <a href="/add_listing" class="btn btn-primary">+ Новое объявление</a>
</div>
{% if listings %}
  <div class="grid">
    {% for l in listings %}
      <article class="listing-card">
        <div class="card-top"><span class="culture-badge">{{ l['culture'] }}</span></div>
        <h3 class="card-title"><a href="{{ url_for('listing_detail', listing_id=l['id']) }}">{{ l['culture'] }} — {{ l['volume'] }}</a></h3>
        <div class="card-meta">📍 {{ l['region'] }} · 👁️ {{ l['views'] }} просмотров</div>
        <div class="price-row"><span class="price">{{ l['price'] }}</span></div>
        <div class="card-actions">
          <a href="{{ url_for('edit_listing', listing_id=l['id']) }}" class="btn btn-warning btn-sm">✏️ Изменить</a>
          <a href="{{ url_for('delete_listing', listing_id=l['id']) }}" onclick="return confirm('Удалить?');" class="btn btn-danger btn-sm">🗑️ Удалить</a>
        </div>
      </article>
    {% endfor %}
  </div>
{% else %}
  <div class="empty">
    <div class="empty-icon">📦</div>
    <h3>Пока нет объявлений</h3>
    <a href="/add_listing" class="btn btn-primary">+ Разместить объявление</a>
  </div>
{% endif %}
{% endblock %}
""",

"register.html": """
{% extends "base.html" %}
{% block title %}Регистрация — TradeBoard{% endblock %}
{% block content %}
<div class="form-card">
  <h1>Регистрация</h1>
  <form method="post">
    <label>Компания</label><input name="company" required value="{{ form.company or '' }}">
    <label>Страна</label><input name="country" required value="{{ form.country or '' }}">
    <label>Email</label><input name="email" type="email" required value="{{ form.email or '' }}">
    <label>Пароль</label><input name="password" type="password" required minlength="6">
    <div class="form-actions">
      <button type="submit" class="btn btn-primary">Создать аккаунт</button>
      <a href="/login" class="btn btn-outline">Войти</a>
    </div>
  </form>
</div>
{% endblock %}
""",

"login.html": """
{% extends "base.html" %}
{% block title %}Вход — TradeBoard{% endblock %}
{% block content %}
<div class="form-card">
  <h1>Вход</h1>
  <form method="post">
    <label>Email</label><input name="email" type="email" required value="{{ form.email or '' }}">
    <label>Пароль</label><input name="password" type="password" required>
    <div class="form-actions">
      <button type="submit" class="btn btn-primary">Войти</button>
      <a href="/register" class="btn btn-outline">Регистрация</a>
    </div>
  </form>
</div>
{% endblock %}
""",

"add_listing.html": """
{% extends "base.html" %}
{% block title %}Новое объявление — TradeBoard{% endblock %}
{% block content %}
<div class="form-card">
  <h1>Новое объявление</h1>
  <form method="post">
    <div class="form-row">
      <div><label>Культура</label><select name="culture">{% for c in ['Пшеница','Кукуруза','Ячмень','Подсолнечник','Овёс','Рожь'] %}<option value="{{ c }}">{{ c }}</option>{% endfor %}</select></div>
      <div><label>Класс / Сорт</label><input name="grade" placeholder="3 класс"></div>
    </div>
    <div class="form-row">
      <div><label>Влажность</label><input name="moisture" placeholder="12%"></div>
      <div><label>Объём</label><input name="volume" placeholder="500 тонн" required></div>
    </div>
    <div class="form-row">
      <div><label>Цена</label><input name="price" placeholder="15 000 ₽/т" required></div>
      <div><label>Регион</label><input name="region" placeholder="Липецк" required></div>
    </div>
    <label>Описание</label><textarea name="description"></textarea>
    <label>Контакт</label><input name="contact" required>
    <div class="form-actions">
      <button type="submit" class="btn btn-primary">Опубликовать</button>
      <a href="/dashboard" class="btn btn-outline">Отмена</a>
    </div>
  </form>
</div>
{% endblock %}
""",

"edit_listing.html": """
{% extends "base.html" %}
{% block title %}Редактирование — TradeBoard{% endblock %}
{% block content %}
<div class="form-card">
  <h1>Редактирование</h1>
  <form method="post">
    <div class="form-row">
      <div><label>Культура</label><select name="culture">{% for c in ['Пшеница','Кукуруза','Ячмень','Подсолнечник','Овёс','Рожь'] %}<option value="{{ c }}" {% if listing['culture'] == c %}selected{% endif %}>{{ c }}</option>{% endfor %}</select></div>
      <div><label>Класс</label><input name="grade" value="{{ listing['grade'] or '' }}"></div>
    </div>
    <div class="form-row">
      <div><label>Влажность</label><input name="moisture" value="{{ listing['moisture'] or '' }}"></div>
      <div><label>Объём</label><input name="volume" required value="{{ listing['volume'] }}"></div>
    </div>
    <div class="form-row">
      <div><label>Цена</label><input name="price" required value="{{ listing['price'] }}"></div>
      <div><label>Регион</label><input name="region" required value="{{ listing['region'] }}"></div>
    </div>
    <label>Описание</label><textarea name="description">{{ listing['description'] or '' }}</textarea>
    <label>Контакт</label><input name="contact" required value="{{ listing['contact'] }}">
    <div class="form-actions">
      <button type="submit" class="btn btn-primary">Сохранить</button>
      <a href="/dashboard" class="btn btn-outline">Отмена</a>
    </div>
  </form>
</div>
{% endblock %}
"""
}
app.jinja_loader = DictLoader(TEMPLATES)

# ---------- Маршруты ----------
@app.route("/")
def index():
    filter_culture = request.args.get("culture", "").strip()
    search_q = request.args.get("q", "").strip()

    conn = get_db()
    query = "SELECT * FROM listings WHERE 1=1"
    params = []
    if filter_culture:
        query += " AND culture = ?"
        params.append(filter_culture)
    if search_q:
        query += " AND (region LIKE ? OR company LIKE ? OR description LIKE ?)"
        like = f"%{search_q}%"
        params.extend([like, like, like])
    query += " ORDER BY id DESC"
    listings = conn.execute(query, params).fetchall()
    
    currencies = conn.execute("SELECT * FROM market_data WHERE type = 'currency'").fetchall()
    grains = conn.execute("SELECT * FROM market_data WHERE type = 'grain'").fetchall()
    news = conn.execute("SELECT * FROM news ORDER BY id DESC LIMIT 3").fetchall()
    conn.close()

    today = datetime.now().strftime("%d.%m.%Y")
    return render_template("index.html", listings=listings,
                           current_filter=filter_culture, search_q=search_q,
                           today=today, currencies=currencies, grains=grains, news=news)

@app.route("/incoterms")
def incoterms():
    return render_template("incoterms.html")

@app.route("/listing/<int:listing_id>")
def listing_detail(listing_id):
    conn = get_db()
    conn.execute("UPDATE listings SET views = views + 1 WHERE id = ?", (listing_id,))
    conn.commit()
    listing = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
    conn.close()
    if not listing: abort(404)
    return render_template("detail.html", listing=listing)

@app.route("/dashboard")
def dashboard():
    user = get_current_user()
    if not user: return redirect("/login")
    conn = get_db()
    listings = conn.execute("SELECT * FROM listings WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    conn.close()
    return render_template("dashboard.html", listings=listings)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        form = request.form
        email = (form.get("email") or "").strip().lower()
        password = form.get("password") or ""
        if len(password) < 6:
            flash("Пароль должен быть не короче 6 символов", "error")
            return render_template("register.html", form=form)
        try:
            conn = get_db()
            conn.execute("INSERT INTO users (company, country, email, password_hash) VALUES (?, ?, ?, ?)",
                (form.get("company"), form.get("country"), email, generate_password_hash(password)))
            conn.commit()
            conn.close()
            flash("Аккаунт создан. Войдите.", "success")
            return redirect("/login")
        except sqlite3.IntegrityError:
            flash("Этот email уже зарегистрирован", "error")
            return render_template("register.html", form=form)
    return render_template("register.html", form={})

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            flash(f"Добро пожаловать, {user['company']}!", "success")
            return redirect("/dashboard")
        flash("Неверный email или пароль", "error")
        return render_template("login.html", form=request.form)
    return render_template("login.html", form={})

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("Вы вышли из системы", "info")
    return redirect("/")

@app.route("/add_listing", methods=["GET", "POST"])
def add_listing():
    user = get_current_user()
    if not user: return redirect("/login")
    if request.method == "POST":
        form = request.form
        conn = get_db()
        conn.execute("""INSERT INTO listings (culture, grade, moisture, volume, price, region, description, company, contact, user_id) 
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (form["culture"], form.get("grade"), form.get("moisture"), form["volume"], form["price"], form["region"], form.get("description"), user["company"], form["contact"], user["id"]))
        conn.commit()
        conn.close()
        flash("Объявление опубликовано!", "success")
        return redirect("/dashboard")
    return render_template("add_listing.html", form={})

@app.route("/edit/<int:listing_id>", methods=["GET", "POST"])
def edit_listing(listing_id):
    user = get_current_user()
    if not user: return redirect("/login")
    conn = get_db()
    listing = conn.execute("SELECT * FROM listings WHERE id = ? AND user_id = ?", (listing_id, user["id"])).fetchone()
    if not listing:
        conn.close()
        flash("Объявление не найдено или у вас нет прав", "error")
        return redirect("/dashboard")
    if request.method == "POST":
        form = request.form
        conn.execute("""UPDATE listings SET culture=?, grade=?, moisture=?, volume=?, price=?, region=?, description=?, contact=? WHERE id=?""",
            (form["culture"], form.get("grade"), form.get("moisture"), form["volume"], form["price"], form["region"], form.get("description"), form["contact"], listing_id))
        conn.commit()
        conn.close()
        flash("Изменения сохранены", "success")
        return redirect("/dashboard")
    conn.close()
    return render_template("edit_listing.html", listing=listing)

@app.route("/delete/<int:listing_id>")
def delete_listing(listing_id):
    user = get_current_user()
    if not user: return redirect("/login")
    conn = get_db()
    conn.execute("DELETE FROM listings WHERE id = ? AND user_id = ?", (listing_id, user["id"]))
    conn.commit()
    conn.close()
    flash("Объявление удалено", "info")
    return redirect("/dashboard")

@app.route("/admin")
@admin_required
def admin():
    conn = get_db()
    news = conn.execute("SELECT * FROM news ORDER BY id DESC").fetchall()
    market_data = conn.execute("SELECT * FROM market_data ORDER BY type, id").fetchall()
    conn.close()
    return render_template("admin.html", news=news, market_data=market_data)

@app.route("/admin/add_news", methods=["POST"])
@admin_required
def admin_add_news():
    title = request.form.get("title")
    content = request.form.get("content")
    if title and content:
        conn = get_db()
        conn.execute("INSERT INTO news (title, content) VALUES (?, ?)", (title, content))
        conn.commit()
        conn.close()
        flash("Новость добавлена", "success")
    return redirect("/admin")

@app.route("/admin/delete_news/<int:id>")
@admin_required
def admin_delete_news(id):
    conn = get_db()
    conn.execute("DELETE FROM news WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Новость удалена", "info")
    return redirect("/admin")

@app.route("/admin/add_market", methods=["POST"])
@admin_required
def admin_add_market():
    type_ = request.form.get("type")
    name = request.form.get("name")
    price = request.form.get("price")
    change_val = request.form.get("change_val")
    trend = request.form.get("trend")
    if name and price:
        conn = get_db()
        conn.execute("INSERT INTO market_data (type, name, price, change_val, trend) VALUES (?, ?, ?, ?, ?)",
                     (type_, name, price, change_val, trend))
        conn.commit()
        conn.close()
        flash("Котировка добавлена", "success")
    return redirect("/admin")

@app.route("/admin/delete_market/<int:id>")
@admin_required
def admin_delete_market(id):
    conn = get_db()
    conn.execute("DELETE FROM market_data WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Котировка удалена", "info")
    return redirect("/admin")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
