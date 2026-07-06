from flask import Flask, render_template_string, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json, os, calendar, random

app = Flask(__name__)
app.secret_key = "skift-denne-senere"
DATA_FILE = "data.json"


def load_data():
    if not os.path.exists(DATA_FILE):
        return {"users": {}}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def today():
    return datetime.now().strftime("%Y-%m-%d")


def get_user():
    data = load_data()
    username = session.get("username")
    if not username or username not in data["users"]:
        session.clear()
        return data, None
    return data, username


def ensure_user_fields(user):
    user.setdefault("habits", [])
    user.setdefault("partner", "")
    user.setdefault("notifications", [])


def due_today(h):
    now = datetime.now()
    if h["type"] == "daily":
        return True
    if h["type"] == "weekly":
        return now.weekday() == int(h.get("weekday", 0))
    if h["type"] == "monthly":
        last_day = calendar.monthrange(now.year, now.month)[1]
        return now.day == min(int(h.get("month_day", 1)), last_day)
    return False


def make_label(h):
    if h["type"] == "daily":
        return "Daglig"
    if h["type"] == "weekly":
        days = ["Mandag", "Tirsdag", "Onsdag", "Torsdag", "Fredag", "Lørdag", "Søndag"]
        return days[int(h.get("weekday", 0))]
    return "Den " + str(h.get("month_day", 1)) + ". eller sidste dag"


def missing_today(user):
    missing = []
    for i, h in enumerate(user["habits"]):
        h.setdefault("done_dates", [])
        h["label"] = make_label(h)
        if due_today(h) and today() not in h["done_dates"]:
            missing.append((i, h))
    return sorted(missing, key=lambda x: x[1]["deadline"])


def completed_today(user):
    completed = []
    for i, h in enumerate(user["habits"]):
        h.setdefault("done_dates", [])
        h["label"] = make_label(h)
        if due_today(h) and today() in h["done_dates"]:
            completed.append((i, h))
    return sorted(completed, key=lambda x: x[1]["deadline"])


def total_done(user):
    return sum(len(h.get("done_dates", [])) for h in user["habits"])


preset_habits = [
    ("🌅", "Morgen adhkar"),
    ("🌙", "Aften adhkar"),
    ("📖", "Læs Qur’an"),
    ("🤲", "Istighfar"),
    ("💰", "Sadaqah"),
    ("👨‍👩‍👧", "Kontakt forældre"),
    ("🕌", "Salah til tiden"),
]


verses = [
    "فَإِنَّ مَعَ الْعُسْرِ يُسْرًا — Med vanskelighed kommer lettelse. Qur'an 94:5",
    "وَاصْبِرْ وَمَا صَبْرُكَ إِلَّا بِاللَّهِ — Vær tålmodig. Qur'an 16:127",
    "إِنَّ اللَّهَ مَعَ الصَّابِرِينَ — Allah er med de tålmodige. Qur'an 2:153"
]

reflections = [
    "Hvad gjorde det lettere i dag?",
    "Hvilken lille handling vil du vende tilbage til i morgen?",
    "Hvad kan du gøre lettere, så du kan blive ved?"
]


html = """
<!DOCTYPE html>
<html>
<head>
<title>Adwam</title>

<style>
@import url('https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Montserrat:wght@300;400;500;600;700;800;900&display=swap');

*{box-sizing:border-box}

body{
    margin:0;
    font-family:'Montserrat',Arial,sans-serif;
    color:white;
    background:radial-gradient(circle at top,#1e40af,#020617 45%),#020617;
}

a{text-decoration:none;color:inherit}

.page{
    min-height:100vh;
    display:flex;
    justify-content:center;
    align-items:center;
    padding:24px;
}

.card{
    width:100%;
    max-width:720px;
    background:rgba(15,23,42,.78);
    border:1px solid rgba(148,163,184,.22);
    border-radius:34px;
    padding:38px;
    box-shadow:0 30px 90px rgba(0,0,0,.45);
}

.center{text-align:center}

h1{
    font-size:46px;
    margin:0 0 14px;
    letter-spacing:-2px;
    font-weight:900;
}

h2{
    font-size:25px;
    margin:26px 0 12px;
}

p{
    font-size:17px;
    line-height:1.7;
    color:#cbd5e1;
}

strong{color:white}
em{color:#dbeafe}

input,select{
    width:100%;
    padding:17px;
    margin:10px 0;
    border:0;
    border-radius:16px;
    font-size:17px;
    font-family:'Montserrat';
}

button{
    width:100%;
    border:0;
    border-radius:16px;
    padding:17px;
    font-size:18px;
    font-weight:800;
    font-family:'Montserrat';
    cursor:pointer;
    margin-top:10px;
}

.primary{background:linear-gradient(135deg,#2563eb,#22c55e);color:white}
.secondary{background:rgba(51,65,85,.9);color:white}
.danger{background:linear-gradient(135deg,#991b1b,#dc2626);color:white}

.small{font-size:14px;color:#94a3b8}

.brand{
    font-size:82px;
    font-weight:900;
    letter-spacing:-5px;
    margin:0;
}

.ar{
    font-family:'Amiri',serif;
    font-size:34px;
    color:#22c55e;
    margin:0 0 8px;
}

.tagline{
    margin:0 auto 28px;
    max-width:520px;
}

.box,.item,.notice{
    background:rgba(255,255,255,.06);
    border:1px solid rgba(148,163,184,.18);
    border-radius:22px;
    padding:20px;
    margin:16px 0;
}

.notice{border-left:5px solid #facc15}

.soft{
    background:rgba(59,130,246,.12);
    border-left:5px solid #60a5fa;
    border-radius:22px;
    padding:20px;
    margin:18px 0;
}

.soft p,.box p,.item p{margin:0}

.settings{
    position:fixed;
    top:22px;
    right:22px;
    z-index:20;
}

.settings-btn{
    width:52px;
    height:52px;
    border-radius:50%;
    padding:0;
    margin:0;
    background:rgba(255,255,255,.13);
    color:white;
    font-size:22px;
}

.dropdown{
    display:none;
    position:absolute;
    right:0;
    margin-top:12px;
    width:270px;
    background:rgba(15,23,42,.98);
    border:1px solid rgba(148,163,184,.25);
    border-radius:22px;
    padding:10px;
}

.dropdown.show{display:block}

.dropdown a{
    display:block;
    padding:14px;
    border-radius:14px;
    font-weight:700;
}

.dropdown a:hover{background:rgba(255,255,255,.08)}

.hidden-form{display:none;margin-top:15px}
.hidden-form.show{display:block}

.stats{
    display:grid;
    grid-template-columns:repeat(3,1fr);
    gap:12px;
    margin:24px 0;
}

.stat{
    background:rgba(255,255,255,.06);
    border-radius:22px;
    padding:20px;
    text-align:center;
}

.stat b{
    display:block;
    font-size:32px;
}

.stat span{
    display:block;
    font-size:13px;
    color:#94a3b8;
    margin-top:6px;
}

.choice-grid{
    display:grid;
    gap:12px;
    margin-top:22px;
}

.choice-card{
    text-align:left;
    background:rgba(255,255,255,.06);
    color:white;
    border:1px solid rgba(148,163,184,.18);
    border-radius:22px;
    padding:22px;
}

.choice-card span{
    display:block;
    font-size:23px;
    font-weight:900;
}

.choice-card small{
    display:block;
    color:#cbd5e1;
    margin-top:6px;
    line-height:1.5;
}

.day-grid{
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:12px;
}

.month-grid{
    display:grid;
    grid-template-columns:repeat(7,1fr);
    gap:9px;
}

.month-btn{
    padding:13px;
    border-radius:14px;
}

.row{
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:12px;
}

.action-list{
    display:grid;
    gap:14px;
    margin-top:24px;
}

.action-card{
    width:100%;
    text-align:left;
    background:rgba(255,255,255,.07);
    border:1px solid rgba(148,163,184,.18);
    border-radius:24px;
    padding:22px;
    color:white;
    transition:.2s;
}

.action-card:hover{
    background:rgba(34,197,94,.16);
    transform:translateY(-2px);
}

.action-title{
    font-size:23px;
    font-weight:900;
    display:block;
}

.action-meta{
    font-size:14px;
    color:#94a3b8;
    margin-top:6px;
    display:block;
}

.done{opacity:.7}

@media(max-width:700px){
    .stats,.row,.day-grid{grid-template-columns:1fr}
    .month-grid{grid-template-columns:repeat(4,1fr)}
    .brand{font-size:64px}
    h1{font-size:38px}
}
</style>
</head>

<body>

{% if page in ["home","today","manage","partner","overview"] %}
<div class="settings">
<button class="settings-btn" onclick="toggleMenu()">⚙</button>
<div class="dropdown" id="menu">
<a href="/overview">Mit overblik</a>
<a href="/new">＋ Tilføj handling</a>
<a href="/manage">Handlinger</a>
<a href="/partner">Partner</a>
<a href="/logout">Log ud</a>
<form method="POST" action="/reset-all" onsubmit="return confirm('Alt data slettes. Er du sikker?')">
<button class="danger">Reset alt</button>
</form>
</div>
</div>
{% endif %}

{% if page == "intro" %}
<div class="page"><div class="card center">
<h1>Er du klar til at forøge din imān?</h1>
<p><em>Ved gode handlinger stiger ens imān.</em></p>
<div class="ar">الإيمان يزيد بالطاعة</div>
<div class="soft"><p>Start småt. Hold fast. Vend tilbage.</p></div>
<a href="/login-page"><button class="primary">Begynd rejsen</button></a>
</div></div>

{% elif page == "login" %}
<div class="page"><div class="card">
<h1>Hvordan vil du starte?</h1>
<p>Opret en bruger for at gemme dine handlinger. Har du allerede en bruger, kan du logge ind.</p>

<a href="/register"><button class="primary">Opret bruger</button></a>
<button class="secondary" type="button" onclick="showLogin()">Jeg har allerede en bruger</button>

<form method="POST" action="/login" id="loginForm" class="hidden-form">
<input name="username" placeholder="Brugernavn" required>
<input name="password" type="password" placeholder="Kodeord" required>
<button class="primary">Fortsæt</button>
</form>

<p class="small">{{ msg }}</p>
</div></div>

{% elif page == "register" %}
<div class="page"><div class="card">
<h1>Opret bruger</h1>
<p>Lav en simpel bruger, så du kan vende tilbage til dine handlinger.</p>
<form method="POST">
<input name="username" placeholder="Brugernavn" required>
<input name="password" type="password" placeholder="Kodeord" required>
<button class="primary">Opret</button>
</form>
<a href="/login-page"><button class="secondary">Til login</button></a>
<p class="small">{{ msg }}</p>
</div></div>

{% elif page == "home" %}
<div class="page"><div class="card center">
<div class="brand">Adwam</div>
<div class="ar">الدوام</div>
<p class="tagline">Kontinuitet i små handlinger.</p>

{% for n in notifications %}
<div class="notice">
<p><strong>Påmindelse:</strong> {{ n["message"] }}</p>
<p class="small">Fra {{ n["from"] }}</p>
</div>
{% endfor %}

<div class="stats">
<div class="stat"><b>{{ missing_count }}</b><span>mangler</span></div>
<div class="stat"><b>{{ completed_count }}</b><span>fuldført</span></div>
<div class="stat"><b>{{ active_count }}</b><span>aktive</span></div>
</div>

<a href="/today"><button class="primary">Dagens handlinger</button></a>
<a href="/overview"><button class="secondary">Mit overblik</button></a>
</div></div>

{% elif page == "overview" %}
<div class="page"><div class="card">
<h1>Mit overblik</h1>

<div class="stats">
<div class="stat"><b>{{ missing|length }}</b><span>mangler i dag</span></div>
<div class="stat"><b>{{ completed|length }}</b><span>fuldført i dag</span></div>
<div class="stat"><b>{{ total_done }}</b><span>i alt</span></div>
</div>

<h2>Mangler</h2>
{% if missing %}
{% for item in missing %}
<div class="item">
<h3>{{ item[1]["name"] }}</h3>
<p>{{ item[1]["label"] }} · {{ item[1]["deadline"] }}</p>
</div>
{% endfor %}
{% else %}
<div class="soft"><p>Du mangler ikke flere handlinger i dag.</p></div>
{% endif %}

<h2>Fuldført</h2>
{% if completed %}
{% for item in completed %}
<div class="item done">
<h3>✓ {{ item[1]["name"] }}</h3>
<p>{{ item[1]["label"] }}</p>
</div>
{% endfor %}
{% else %}
<div class="soft"><p>Du har endnu ikke fuldført noget i dag.</p></div>
{% endif %}

<a href="/today"><button class="primary">Fortsæt</button></a>
<a href="/home"><button class="secondary">Til Adwam</button></a>
</div></div>

{% elif page == "partner" %}
<div class="page"><div class="card">
<h1>Partner</h1>
<p>En ven kan se, hvad du mangler, og prikke dig venligt.</p>

<form method="POST" action="/partner/set">
<input name="partner" placeholder="Vens brugernavn" value="{{ partner }}">
<button class="primary">Gem partner</button>
</form>

{% if msg %}<p class="warning">{{ msg }}</p>{% endif %}

{% if partner %}
<div class="soft"><p>Din partner: <strong>{{ partner }}</strong></p></div>

<h2>Mangler hos din partner</h2>
{% if partner_missing %}
{% for item in partner_missing %}
<div class="item">
<h3>{{ item[1]["name"] }}</h3>
<p>{{ item[1]["label"] }} · {{ item[1]["deadline"] }}</p>
<form method="POST" action="/partner/poke/{{ item[0] }}">
<button class="primary">Prik venligt</button>
</form>
</div>
{% endfor %}
{% else %}
<div class="soft"><p>Din partner mangler ikke noget lige nu.</p></div>
{% endif %}
{% endif %}

<a href="/home"><button class="secondary">Til Adwam</button></a>
</div></div>

{% elif page == "new_name" %}
<div class="page"><div class="card">
<h1>{{ title }}</h1>
<p>Vælg en handling — eller skriv din egen.</p>

<div class="choice-grid">
{% for icon, name in presets %}
<form method="POST">
<input type="hidden" name="name" value="{{ name }}">
<button class="choice-card">
<span>{{ icon }} {{ name }}</span>
<small>Tilføj denne handling</small>
</button>
</form>
{% endfor %}
</div>

<form method="POST">
<p class="small" style="margin-top:24px;">Eller skriv din egen:</p>
<input name="name" placeholder="Skriv min egen handling">
<button class="secondary">Fortsæt med egen handling</button>
</form>
</div></div>

{% elif page == "new_type" %}
<div class="page"><div class="card">
<h1>Hvor ofte?</h1>
<p>Vælg en rytme, du kan holde fast i.</p>

<div class="choice-grid">
<form method="POST"><input type="hidden" name="type" value="daily"><button class="choice-card"><span>Dagligt</span><small>Hver dag.</small></button></form>
<form method="POST"><input type="hidden" name="type" value="weekly"><button class="choice-card"><span>Ugentligt</span><small>Én bestemt dag om ugen.</small></button></form>
<form method="POST"><input type="hidden" name="type" value="monthly"><button class="choice-card"><span>Månedligt</span><small>Én gang om måneden.</small></button></form>
</div>
</div></div>

{% elif page == "new_weekday" %}
<div class="page"><div class="card">
<h1>Hvilken dag?</h1>
<div class="day-grid">
{% for day in [("0","Mandag"),("1","Tirsdag"),("2","Onsdag"),("3","Torsdag"),("4","Fredag"),("5","Lørdag"),("6","Søndag")] %}
<form method="POST"><input type="hidden" name="weekday" value="{{ day[0] }}"><button class="choice-card"><span>{{ day[1] }}</span></button></form>
{% endfor %}
</div>
</div></div>

{% elif page == "new_monthday" %}
<div class="page"><div class="card">
<h1>Hvilken dato?</h1>
<p class="small">29–31 bliver månedens sidste dag, hvis datoen ikke findes.</p>
<div class="month-grid">
{% for d in range(1,32) %}
<form method="POST"><input type="hidden" name="month_day" value="{{ d }}"><button class="secondary month-btn">{{ d }}</button></form>
{% endfor %}
</div>
</div></div>

{% elif page == "new_time" %}
<div class="page"><div class="card">
<h1>Hvornår på dagen?</h1>
<p>Det hjælper appen med at vise handlingerne i rækkefølge.</p>

<div class="choice-grid">
<form method="POST"><input type="hidden" name="deadline" value="06:00"><button class="choice-card"><span>Morgen</span><small>06:00</small></button></form>
<form method="POST"><input type="hidden" name="deadline" value="10:00"><button class="choice-card"><span>Formiddag</span><small>10:00</small></button></form>
<form method="POST"><input type="hidden" name="deadline" value="15:00"><button class="choice-card"><span>Eftermiddag</span><small>15:00</small></button></form>
<form method="POST"><input type="hidden" name="deadline" value="20:00"><button class="choice-card"><span>Aften</span><small>20:00</small></button></form>
</div>

<form method="POST">
<p class="small">Eller vælg selv:</p>
<input type="time" name="deadline" required>
<button class="primary">Gem</button>
</form>
</div></div>

{% elif page == "manage" %}
<div class="page"><div class="card">
<h1>Handlinger</h1>

{% for h in habits %}
<div class="item">
<h3>{{ h["name"] }}</h3>
<p>{{ h["label"] }} · {{ h["deadline"] }}</p>
<div class="row">
<a href="/edit/{{ loop.index0 }}"><button class="secondary">Redigér</button></a>
<form method="POST" action="/delete/{{ loop.index0 }}" onsubmit="return confirm('Slet handling?')">
<button class="danger">Slet</button>
</form>
</div>
</div>
{% endfor %}

<a href="/new"><button class="secondary">＋ Tilføj en mere</button></a>
<a href="/home"><button class="primary">Fortsæt</button></a>
</div></div>

{% elif page == "edit" %}
<div class="page"><div class="card">
<h1>Redigér</h1>

<form method="POST">
<input name="name" value="{{ habit['name'] }}" required>

<select name="type" id="type" onchange="showFields()" required>
<option value="daily" {% if habit["type"] == "daily" %}selected{% endif %}>Dagligt</option>
<option value="weekly" {% if habit["type"] == "weekly" %}selected{% endif %}>Ugentligt</option>
<option value="monthly" {% if habit["type"] == "monthly" %}selected{% endif %}>Månedligt</option>
</select>

<div id="weekly">
<select name="weekday">
<option value="0" {% if habit.get("weekday") == "0" %}selected{% endif %}>Mandag</option>
<option value="1" {% if habit.get("weekday") == "1" %}selected{% endif %}>Tirsdag</option>
<option value="2" {% if habit.get("weekday") == "2" %}selected{% endif %}>Onsdag</option>
<option value="3" {% if habit.get("weekday") == "3" %}selected{% endif %}>Torsdag</option>
<option value="4" {% if habit.get("weekday") == "4" %}selected{% endif %}>Fredag</option>
<option value="5" {% if habit.get("weekday") == "5" %}selected{% endif %}>Lørdag</option>
<option value="6" {% if habit.get("weekday") == "6" %}selected{% endif %}>Søndag</option>
</select>
</div>

<div id="monthly">
<input type="number" name="month_day" min="1" max="31" value="{{ habit.get('month_day', 1) }}">
</div>

<input type="time" name="deadline" value="{{ habit['deadline'] }}" required>
<button class="primary">Gem</button>
</form>

<a href="/manage"><button class="secondary">Annullér</button></a>
</div></div>

{% elif page == "today" %}
<div class="page"><div class="card">
{% if due %}
<h1>Dagens handlinger</h1>
<p>{{ due|length }} handlinger tilbage.</p>

<div class="action-list">
{% for item in due %}
<form method="POST" action="/done/{{ item[0] }}">
<button class="action-card">
<span class="action-title">{{ item[1]["name"] }}</span>
<span class="action-meta">{{ item[1]["label"] }} · {{ item[1]["deadline"] }}</span>
</button>
</form>
{% endfor %}
</div>

<a href="/overview"><button class="secondary">Mit overblik</button></a>

{% else %}
<div class="center">
<h1>Alhamdulillah</h1>
<p>Dagens handlinger er fuldført.</p>
<div class="box"><p>{{ verse }}</p></div>
<div class="soft"><p><em>{{ reflection }}</em></p></div>
<a href="/home"><button class="primary">Til Adwam</button></a>
</div>
{% endif %}
</div></div>
{% endif %}

<script>
function toggleMenu(){
    document.getElementById("menu").classList.toggle("show");
}

function showLogin(){
    document.getElementById("loginForm").classList.add("show");
}

function showFields(){
    let t=document.getElementById("type");
    let w=document.getElementById("weekly");
    let m=document.getElementById("monthly");

    if(!t || !w || !m){return;}

    w.style.display = t.value === "weekly" ? "block" : "none";
    m.style.display = t.value === "monthly" ? "block" : "none";
}

document.addEventListener("click", function(e){
    const settings=document.querySelector(".settings");
    const menu=document.getElementById("menu");

    if(settings && menu && !settings.contains(e.target)){
        menu.classList.remove("show");
    }
});

showFields();
</script>

</body>
</html>
"""


@app.route("/")
def intro():
    return render_template_string(html, page="intro")


@app.route("/login-page")
def login_page():
    if "username" in session:
        return redirect("/home")
    return render_template_string(html, page="login", msg="")


@app.route("/register", methods=["GET", "POST"])
def register():
    data = load_data()

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if username in data["users"]:
            return render_template_string(html, page="register", msg="Brugeren findes allerede.")

        data["users"][username] = {
            "password": generate_password_hash(password),
            "habits": [],
            "partner": "",
            "notifications": []
        }

        save_data(data)
        session["username"] = username
        return redirect("/new")

    return render_template_string(html, page="register", msg="")


@app.route("/login", methods=["POST"])
def login():
    data = load_data()
    username = request.form["username"].strip()
    password = request.form["password"]
    user = data["users"].get(username)

    if not user or not check_password_hash(user["password"], password):
        return render_template_string(html, page="login", msg="Forkert brugernavn eller kodeord.")

    ensure_user_fields(user)
    save_data(data)
    session["username"] = username
    return redirect("/home")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/home")
def home():
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    user = data["users"][username]
    ensure_user_fields(user)

    if len(user["habits"]) == 0:
        save_data(data)
        return redirect("/new")

    for h in user["habits"]:
        h.setdefault("done_dates", [])
        h["label"] = make_label(h)

    notifications = user["notifications"]
    user["notifications"] = []

    missing = missing_today(user)
    completed = completed_today(user)

    save_data(data)

    return render_template_string(
        html,
        page="home",
        notifications=notifications,
        missing_count=len(missing),
        completed_count=len(completed),
        active_count=len(user["habits"])
    )


@app.route("/overview")
def overview():
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    user = data["users"][username]
    ensure_user_fields(user)

    if len(user["habits"]) == 0:
        save_data(data)
        return redirect("/new")

    missing = missing_today(user)
    completed = completed_today(user)
    done_total = total_done(user)

    save_data(data)

    return render_template_string(
        html,
        page="overview",
        missing=missing,
        completed=completed,
        total_done=done_total
    )


@app.route("/new", methods=["GET", "POST"])
def new_name():
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    user = data["users"][username]
    ensure_user_fields(user)
    habits = user["habits"]

    if len(habits) >= 7:
        return "<h1>Maks 7 aktive handlinger</h1><p>Fokusér roligt på dem først.</p><a href='/home'>Tilbage</a>"

    if request.method == "POST":
        name = request.form["name"].strip()
        if not name:
            return redirect("/new")
        session["new_habit"] = {"name": name}
        return redirect("/new/type")

    title = "Vælg din første handling" if len(habits) == 0 else "Vælg en handling"

    return render_template_string(
        html,
        page="new_name",
        title=title,
        presets=preset_habits
    )


@app.route("/new/type", methods=["GET", "POST"])
def new_type():
    if request.method == "POST":
        habit = session["new_habit"]
        habit["type"] = request.form["type"]
        session["new_habit"] = habit

        if habit["type"] == "weekly":
            return redirect("/new/weekday")
        if habit["type"] == "monthly":
            return redirect("/new/monthday")
        return redirect("/new/time")

    return render_template_string(html, page="new_type")


@app.route("/new/weekday", methods=["GET", "POST"])
def new_weekday():
    if request.method == "POST":
        habit = session["new_habit"]
        habit["weekday"] = request.form["weekday"]
        session["new_habit"] = habit
        return redirect("/new/time")

    return render_template_string(html, page="new_weekday")


@app.route("/new/monthday", methods=["GET", "POST"])
def new_monthday():
    if request.method == "POST":
        habit = session["new_habit"]
        habit["month_day"] = request.form["month_day"]
        session["new_habit"] = habit
        return redirect("/new/time")

    return render_template_string(html, page="new_monthday")


@app.route("/new/time", methods=["GET", "POST"])
def new_time():
    if request.method == "POST":
        data, username = get_user()

        if not username:
            return redirect("/login-page")

        habit = session["new_habit"]
        habit["deadline"] = request.form["deadline"]
        habit["done_dates"] = []
        habit["label"] = make_label(habit)

        data["users"][username]["habits"].append(habit)
        save_data(data)

        session.pop("new_habit", None)
        return redirect("/manage")

    return render_template_string(html, page="new_time")


@app.route("/manage")
def manage():
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    habits = data["users"][username]["habits"]

    for h in habits:
        h.setdefault("done_dates", [])
        h["label"] = make_label(h)

    save_data(data)

    return render_template_string(html, page="manage", habits=habits)


@app.route("/edit/<int:index>", methods=["GET", "POST"])
def edit(index):
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    habits = data["users"][username]["habits"]

    if index < 0 or index >= len(habits):
        return redirect("/manage")

    if request.method == "POST":
        h = habits[index]
        h["name"] = request.form["name"]
        h["type"] = request.form["type"]
        h["deadline"] = request.form["deadline"]

        if h["type"] == "weekly":
            h["weekday"] = request.form["weekday"]
            h.pop("month_day", None)
        elif h["type"] == "monthly":
            h["month_day"] = request.form["month_day"]
            h.pop("weekday", None)
        else:
            h.pop("weekday", None)
            h.pop("month_day", None)

        h["label"] = make_label(h)
        h.setdefault("done_dates", [])

        save_data(data)
        return redirect("/manage")

    habit = habits[index]
    habit.setdefault("done_dates", [])

    return render_template_string(html, page="edit", habit=habit)


@app.route("/delete/<int:index>", methods=["POST"])
def delete(index):
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    habits = data["users"][username]["habits"]

    if 0 <= index < len(habits):
        habits.pop(index)
        save_data(data)

    return redirect("/home")


@app.route("/partner")
def partner():
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    user = data["users"][username]
    ensure_user_fields(user)

    partner_name = user["partner"]
    partner_missing = []

    if partner_name and partner_name in data["users"]:
        partner_user = data["users"][partner_name]
        ensure_user_fields(partner_user)
        partner_missing = missing_today(partner_user)

    save_data(data)

    return render_template_string(
        html,
        page="partner",
        partner=partner_name,
        partner_missing=partner_missing,
        msg=session.pop("msg", "")
    )


@app.route("/partner/set", methods=["POST"])
def set_partner():
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    partner_name = request.form["partner"].strip()

    if partner_name == username:
        session["msg"] = "Du kan ikke vælge dig selv som partner."
        return redirect("/partner")

    if partner_name and partner_name not in data["users"]:
        session["msg"] = "Brugeren findes ikke endnu."
        return redirect("/partner")

    data["users"][username]["partner"] = partner_name
    save_data(data)

    return redirect("/partner")


@app.route("/partner/poke/<int:index>", methods=["POST"])
def poke_partner(index):
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    user = data["users"][username]
    partner_name = user.get("partner", "")

    if not partner_name or partner_name not in data["users"]:
        return redirect("/partner")

    partner_user = data["users"][partner_name]

    if 0 <= index < len(partner_user["habits"]):
        habit_name = partner_user["habits"][index]["name"]

        partner_user.setdefault("notifications", [])
        partner_user["notifications"].append({
            "from": username,
            "message": f"Din partner minder dig om: {habit_name}."
        })

    save_data(data)

    session["msg"] = "Du har sendt en venlig påmindelse."
    return redirect("/partner")


@app.route("/today")
def today_page():
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    user = data["users"][username]
    ensure_user_fields(user)

    if len(user["habits"]) == 0:
        return redirect("/new")

    due = missing_today(user)

    save_data(data)

    return render_template_string(
        html,
        page="today",
        due=due,
        verse=random.choice(verses),
        reflection=random.choice(reflections)
    )


@app.route("/done/<int:index>", methods=["POST"])
def done(index):
    data, username = get_user()

    if not username:
        return redirect("/login-page")

    habits = data["users"][username]["habits"]

    if 0 <= index < len(habits):
        habits[index].setdefault("done_dates", [])
        if today() not in habits[index]["done_dates"]:
            habits[index]["done_dates"].append(today())

    save_data(data)
    return redirect("/today")


@app.route("/reset-all", methods=["POST"])
def reset_all():
    save_data({"users": {}})
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=False, port=8888)