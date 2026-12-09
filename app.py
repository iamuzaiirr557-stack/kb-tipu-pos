import os
import sqlite3
from datetime import date, datetime
from functools import wraps
from flask import Flask, g, jsonify, redirect, render_template_string, request, session, url_for, flash
from werkzeug.security import check_password_hash, generate_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(APP_DIR, "restaurant_pos.db")
GST_RATE = 15
COMMISSION_RATE = 15
ORDER_TYPES = ("Dine In", "Takeaway")
CATEGORY_GROUP = {
    "Starters": "STARTERS",
    "Soups": "SOUPS",
    "Chinese": "CHINESE",
    "Pasta": "PASTA",
    "Burgers": "BURGERS & SANDWICHES",
    "Sandwiches": "BURGERS & SANDWICHES",
    "Tandoor": "TANDOOR, BROAST & BARBECUE",
    "Broast": "TANDOOR, BROAST & BARBECUE",
    "Barbecue": "TANDOOR, BROAST & BARBECUE",
    "Platter": "TANDOOR, BROAST & BARBECUE",
    "Handi": "HANDI, PARATHA & ROLLS",
    "Paratha": "HANDI, PARATHA & ROLLS",
    "Chicken Rolls": "HANDI, PARATHA & ROLLS",
    "Beverages": "BEVERAGES & CHAI",
    "Chai": "BEVERAGES & CHAI",
    "Ice Cream": "DESSERTS, JUICES & SHAKES",
    "Juices / Shakes": "DESSERTS, JUICES & SHAKES",
    "Sheesha": "SHEESHA",
}
app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-before-delivery"

MENU_SEED = [
    ("Starters", "Chicken Nuggets (6 Pcs)", 450), ("Starters", "Chicken Wings (6 Pcs)", 450), ("Starters", "Chicken Drumsticks (4 Pcs)", 500), ("Starters", "Chicken Popcorn", 450), ("Starters", "French Fries", 400), ("Starters", "Loaded Fries", 450), ("Starters", "Masala Fries", 450), ("Starters", "Cheese Fries", 550), ("Starters", "Chicken Cheese Balls (6 Pcs)", 550), ("Starters", "Jalapeno Poppers (6 Pcs)", 550), ("Starters", "Mix Platter (12 Pcs)", 850),
    ("Chinese", "Chicken Chilli Dry", 450), ("Chinese", "Chicken Manchurian", 500), ("Chinese", "Chicken Fried Rice", 500), ("Chinese", "Chicken Chowmein", 500), ("Chinese", "Vegetable Fried Rice", 450), ("Chinese", "Vegetable Chowmein", 450), ("Chinese", "Chicken Hot & Sour Soup", 550), ("Chinese", "Chicken Corn Soup", 550), ("Chinese", "Hot Pot (Chicken)", 1000), ("Chinese", "Kung Pao Chicken", 550), ("Chinese", "Schewan Chicken", 550), ("Chinese", "Sweet & Sour Chicken", 550), ("Chinese", "Chicken Garlic Sauce", 550), ("Chinese", "Chicken Oyster Sauce", 550),
    ("Tandoor", "Chicken Tikka (6 Pcs)", 400), ("Tandoor", "Chicken Malai Tikka (6 Pcs)", 450), ("Tandoor", "Chicken Reshmi Tikka (6 Pcs)", 450), ("Tandoor", "Chicken Seekh Kabab (2 Pcs)", 400), ("Tandoor", "Beef Seekh Kabab (2 Pcs)", 400), ("Tandoor", "Tandoori Naan", 200), ("Tandoor", "Roghni Naan", 200), ("Tandoor", "Garlic Naan", 220),
    ("Broast", "Chicken Broast (Full)", 800), ("Broast", "Chicken Broast (Half)", 550), ("Broast", "Chicken Chest Broast", 550), ("Broast", "Chicken Leg Broast (2 Pcs)", 500), ("Broast", "Beef Broast (Full)", 900),
    ("Soups", "Chicken Corn Soup", 550), ("Soups", "Hot & Sour Soup", 550), ("Soups", "Chicken Noodle Soup", 550), ("Soups", "Mushroom Soup", 550),
    ("Pasta", "Chicken Fettuccine Alfredo", 850), ("Pasta", "Penne Arrabbiata", 850), ("Pasta", "Mac & Cheese Pasta", 800), ("Pasta", "Lasagna (Chicken)", 950),
    ("Burgers", "Zinger Burger", 650), ("Burgers", "Chicken Cheese Burger", 750), ("Burgers", "Beef Burger", 750), ("Burgers", "Double Patty Burger", 850),
    ("Beverages", "Mint Margarita Small", 250), ("Beverages", "Mint Margarita Large", 350), ("Beverages", "Lemon Mint", 300), ("Beverages", "Blue Lagoon", 300), ("Beverages", "Pina Colada", 350), ("Beverages", "Strawberry Milkshake", 500), ("Beverages", "Chocolate Milkshake", 500), ("Beverages", "Mango Milkshake", 500), ("Beverages", "Cold Coffee", 550), ("Beverages", "Fresh Lime Water", 250), ("Beverages", "Mineral Water (Small)", 80), ("Beverages", "Mineral Water (Large)", 160), ("Beverages", "Tin Bottle", 150), ("Beverages", "Red Bull", 550),
    ("Sandwiches", "Club Sandwich", 600), ("Sandwiches", "Chicken Sandwich", 550), ("Sandwiches", "Grilled Chicken Sandwich", 600), ("Sandwiches", "Cheese Sandwich", 500), ("Sandwiches", "Tuna Sandwich", 550),
    ("Handi", "Chicken White Handi", 650), ("Handi", "Chicken Shinwari Handi", 650), ("Handi", "Chicken Malai Handi", 700), ("Handi", "Beef White Handi", 800), ("Handi", "Mutton Handi", 850),
    ("Paratha", "Aloo Paratha", 350), ("Paratha", "Cheese Paratha", 450), ("Paratha", "Chicken Paratha", 550), ("Paratha", "Keema Paratha", 600),
    ("Chai", "Special Chai", 350), ("Chai", "Karak Chai", 350), ("Chai", "Kashmiri Chai", 400), ("Chai", "Doodh Patti Chai", 350), ("Chai", "Green Tea", 350), ("Chai", "Lemon Tea", 350),
    ("Ice Cream", "Single Scoop", 350), ("Ice Cream", "Double Scoop", 450), ("Ice Cream", "Kulfi (2 Scoops)", 500), ("Ice Cream", "Sundae", 550),
    ("Barbecue", "Chicken Tikka (6 Pcs)", 800), ("Barbecue", "Chicken Boti (12 Pcs)", 850), ("Barbecue", "Chicken Malai Boti (12 Pcs)", 850), ("Barbecue", "Afghani Boti (12 Pcs)", 900), ("Barbecue", "Reshmi Kabab (6 Pcs)", 800), ("Barbecue", "Seekh Kabab (6 Pcs)", 800), ("Barbecue", "Special BBQ Platter (24 Pcs)", 2050),
    ("Chicken Rolls", "Chicken Cheese Roll", 550), ("Chicken Rolls", "Chicken Mayo Roll", 550), ("Chicken Rolls", "Chicken Malai Roll", 600), ("Chicken Rolls", "Chicken Garlic Roll", 600), ("Chicken Rolls", "Zinger Roll", 650), ("Chicken Rolls", "Beef Roll", 650),
    ("Juices / Shakes", "Fresh Orange Juice", 450), ("Juices / Shakes", "Fresh Mango Juice", 450), ("Juices / Shakes", "Fresh Apple Juice", 450), ("Juices / Shakes", "Watermelon Juice", 450), ("Juices / Shakes", "Pineapple Juice", 500), ("Juices / Shakes", "Strawberry Shake", 500), ("Juices / Shakes", "Mango Shake", 550), ("Juices / Shakes", "Banana Shake", 500), ("Juices / Shakes", "Vanilla Shake", 500), ("Juices / Shakes", "Chocolate Shake", 550),
    ("Platter", "Platter (4 Persons)", 2899), ("Platter", "Platter (8 Persons)", 5399),
    ("Sheesha", "Sheesha", 1790),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS menu_items (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL, price INTEGER NOT NULL, is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS waiters (id INTEGER PRIMARY KEY AUTOINCREMENT, waiter_code TEXT UNIQUE NOT NULL, name TEXT NOT NULL, is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS business_days (id INTEGER PRIMARY KEY AUTOINCREMENT, day_number INTEGER UNIQUE NOT NULL, business_date TEXT NOT NULL, started_at TEXT NOT NULL, closed_at TEXT, status TEXT NOT NULL DEFAULT 'open');
CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, waiter_id INTEGER NOT NULL, subtotal INTEGER NOT NULL, tax INTEGER NOT NULL, total INTEGER NOT NULL, order_type TEXT NOT NULL DEFAULT 'Dine In', business_day_id INTEGER, printed_at TEXT, created_at TEXT NOT NULL, FOREIGN KEY(waiter_id) REFERENCES waiters(id), FOREIGN KEY(business_day_id) REFERENCES business_days(id));
CREATE TABLE IF NOT EXISTS order_items (id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL, menu_item_id INTEGER, item_name TEXT NOT NULL, quantity INTEGER NOT NULL, unit_price INTEGER NOT NULL, line_total INTEGER NOT NULL, FOREIGN KEY(order_id) REFERENCES orders(id));
"""

CSS = """
<style>
body{margin:0;background:#f5f7fb;color:#202938;font-family:Arial,sans-serif}.nav{height:58px;background:#172033;color:#fff;display:flex;align-items:center;justify-content:space-between;padding:0 24px}.nav a{color:#fff;text-decoration:none}.brand{font-size:20px;font-weight:bold}.layout{display:flex;min-height:calc(100vh - 58px)}.side{width:220px;background:#fff;border-right:1px solid #ddd;padding:18px}.side a{display:block;padding:12px;color:#374151;text-decoration:none;border-radius:8px;margin-bottom:4px}.side a:hover{background:#eef2ff}.main{padding:28px;flex:1;max-width:1250px}.btn{border:0;border-radius:7px;padding:10px 15px;background:#2563eb;color:#fff;text-decoration:none;cursor:pointer;display:inline-block}.btn.gray{background:#6b7280}.btn.green{background:#16a34a}.btn.red{background:#dc2626}.btn.small{padding:7px 10px;font-size:13px}.card{background:#fff;border:1px solid #e2e6ed;border-radius:10px;padding:20px;margin-bottom:20px;box-shadow:0 2px 8px #0000000a}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.stat{background:#fff;border-radius:10px;padding:18px;border:1px solid #e2e6ed}.stat small{color:#6b7280}.stat h2{margin:8px 0}.row{display:flex;justify-content:space-between;align-items:center;gap:12px}.table{width:100%;border-collapse:collapse}.table th,.table td{padding:11px 9px;border-bottom:1px solid #eee;text-align:left;vertical-align:top}.form-control,.select{width:100%;box-sizing:border-box;padding:10px;border:1px solid #cbd5e1;border-radius:6px;margin:5px 0 13px}.form-inline{display:grid;grid-template-columns:1fr 1fr auto;gap:10px;align-items:end}.alert{padding:12px;border-radius:7px;background:#fee2e2;color:#991b1b;margin-bottom:15px}.success{background:#dcfce7;color:#166534}.menu-section{margin-bottom:22px}.section-title{font-size:20px;color:#172033;border-left:5px solid #d49b24;padding:8px 12px;background:#fff8e6;border-radius:6px}.menu-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.item{background:#fff;border:1px solid #dbe1ea;border-radius:9px;padding:13px;text-align:left;cursor:pointer}.item:hover{border-color:#2563eb;background:#eff6ff}.item b,.item small{display:block}.item b{color:#2563eb;margin-top:5px}.item small{color:#6b7280;margin-top:5px}.order-layout{display:grid;grid-template-columns:1.4fr 1fr;gap:20px;align-items:start}.order-layout>.card:first-child{position:sticky;top:15px;max-height:calc(100vh - 90px);overflow-y:auto}.order-layout>.card:last-child{position:sticky;top:15px;max-height:calc(100vh - 90px);overflow-y:auto}.cart-line{display:flex;justify-content:space-between;border-bottom:1px solid #eee;padding:10px 0}.remove{border:0;border-radius:50%;background:#fee2e2;color:#b91c1c;cursor:pointer}.badge{border-radius:20px;padding:4px 9px;background:#dcfce7;color:#166534;font-size:12px}.badge.off{background:#e5e7eb;color:#4b5563}.receipt{width:300px;margin:30px auto;font-family:monospace;font-size:13px}.receipt h2,.center{text-align:center}.receipt-line{display:flex;justify-content:space-between;margin:6px 0}.print-btn{display:inline-block;padding:9px 12px;margin-top:15px;background:#fff;border:1px solid #333;text-decoration:none;color:#111;font-family:Arial}.no-print{font-family:Arial}.login{max-width:400px;margin:12vh auto}@media(max-width:800px){.side{width:150px}.grid{grid-template-columns:1fr}.order-layout{grid-template-columns:1fr}.order-layout>.card{position:static;max-height:none;overflow:visible}.form-inline{grid-template-columns:1fr}.main{padding:15px}}@media print{@page{size:80mm auto;margin:0}.no-print{display:none}.receipt{margin:0;width:72mm;max-width:72mm;box-sizing:border-box}.receipt-page{background:#fff}}
</style>
"""

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE, timeout=30)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA synchronous=FULL")
        g.db.execute("PRAGMA busy_timeout=5000")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    conn = g.pop("db", None)
    if conn: conn.close()

def init_db():
    conn = sqlite3.connect(DATABASE, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=FULL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    for migration in (
        "ALTER TABLE orders ADD COLUMN order_type TEXT NOT NULL DEFAULT 'Dine In'",
        "ALTER TABLE orders ADD COLUMN business_day_id INTEGER",
    ):
        try:
            conn.execute(migration)
        except sqlite3.OperationalError:
            pass
    now = datetime.now().isoformat(timespec="seconds")
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.execute("INSERT INTO users(username,password_hash,created_at) VALUES (?,?,?)", ("admin", generate_password_hash("admin123"), now))
    if conn.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0] == 0:
        conn.executemany("INSERT INTO menu_items(category,name,price,created_at) VALUES (?,?,?,?)", [(c,n,p,now) for c,n,p in MENU_SEED])
    else:
        for category,name,price in MENU_SEED:
            existing = conn.execute("SELECT id FROM menu_items WHERE category=? AND name=?", (category,name)).fetchone()
            if not existing:
                conn.execute("INSERT INTO menu_items(category,name,price,created_at) VALUES (?,?,?,?)", (category,name,price,now))
    if conn.execute("SELECT COUNT(*) FROM business_days").fetchone()[0] == 0:
        conn.execute("INSERT INTO business_days(day_number,business_date,started_at,status) VALUES (?,?,?,'open')", (1, date.today().isoformat(), now))
    current = conn.execute("SELECT id FROM business_days WHERE status='open' ORDER BY id DESC LIMIT 1").fetchone()
    if current:
        conn.execute("UPDATE orders SET business_day_id=? WHERE business_day_id IS NULL", (current[0],))
    conn.execute("UPDATE orders SET order_type='Dine In' WHERE order_type IS NULL OR order_type=''")
    conn.commit(); conn.close()

def current_business_day(d=None):
    d = d or get_db()
    row = d.execute("SELECT * FROM business_days WHERE status='open' ORDER BY id DESC LIMIT 1").fetchone()
    if not row:
        now = datetime.now().isoformat(timespec="seconds")
        number = d.execute("SELECT COALESCE(MAX(day_number),0)+1 FROM business_days").fetchone()[0]
        d.execute("INSERT INTO business_days(day_number,business_date,started_at,status) VALUES (?,?,?,'open')", (number,date.today().isoformat(),now))
        d.commit()
        row = d.execute("SELECT * FROM business_days WHERE id=last_insert_rowid()").fetchone()
    return row

def protected(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session: return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

def page(title, body, **ctx):
    inner = render_template_string(body, **ctx)
    if session.get("user_id"):
        shell = "<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{{title}}</title>"+CSS+"</head><body><nav class='nav'><a class='brand' href='{{url_for(\"dashboard\")}}'>KB Tipu POS</a><span>{{session['username']}} &nbsp; <a href='{{url_for(\"logout\")}}'>Logout</a></span></nav><div class='layout'><aside class='side'><a href='{{url_for(\"dashboard\")}}'>Dashboard</a><a href='{{url_for(\"new_order\")}}'>New Order</a><a href='{{url_for(\"orders\")}}'>Orders / Collection</a><a href='{{url_for(\"history\")}}'>History</a><a href='{{url_for(\"menu\")}}'>Menu</a><a href='{{url_for(\"waiters\")}}'>Waiters</a></aside><main class='main'>{% with messages=get_flashed_messages(with_categories=true) %}{% for cat,msg in messages %}<div class='alert {{'success' if cat=='success' else ''}}'>{{msg}}</div>{% endfor %}{% endwith %}{{content|safe}}</main></div></body></html>"
        return render_template_string(shell, title=title, content=inner, session=session)
    return render_template_string("<!doctype html><html><head><title>{{title}}</title>"+CSS+"</head><body><main class='main'>{{content|safe}}</main></body></html>", title=title, content=inner)

@app.route("/", methods=["GET","POST"])
def login():
    init_db()
    if request.method == "POST":
        u = get_db().execute("SELECT * FROM users WHERE username=?", (request.form.get("username", "").strip(),)).fetchone()
        if u and check_password_hash(u["password_hash"], request.form.get("password", "")):
            session.clear(); session["user_id"] = u["id"]; session["username"] = u["username"]; return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")
    if session.get("user_id"): return redirect(url_for("dashboard"))
    return page("Login", "<div class='card login'><h1>KB Tipu POS</h1><p>Offline order and waiter collection system</p><form method='post'><label>Username</label><input class='form-control' name='username' required><label>Password</label><input class='form-control' type='password' name='password' required><button class='btn' style='width:100%'>Login</button></form><p style='color:#6b7280;font-size:13px'>Initial login: admin / admin123</p></div>")

@app.get("/logout")
def logout(): session.clear(); return redirect(url_for("login"))

@app.get("/dashboard")
@protected
def dashboard():
    d=get_db(); day=current_business_day(d)
    orders=d.execute("SELECT COUNT(*) n FROM orders WHERE business_day_id=?",(day["id"],)).fetchone()["n"]
    waiters=d.execute("SELECT COUNT(*) n FROM waiters WHERE is_active=1").fetchone()["n"]
    summary=d.execute("SELECT COALESCE(SUM(total),0) gross,COALESCE(SUM(subtotal*? / 100),0) commission,COALESCE(SUM(total-(subtotal*? / 100)),0) net FROM orders WHERE business_day_id=?",(COMMISSION_RATE,COMMISSION_RATE,day["id"])).fetchone()
    recent=d.execute("SELECT o.id,o.subtotal,o.tax,o.total,o.order_type,o.created_at,w.name waiter FROM orders o JOIN waiters w ON w.id=o.waiter_id WHERE o.business_day_id=? ORDER BY o.id DESC LIMIT 8",(day["id"],)).fetchall()
    body="""<div class='row'><div><h1>Dashboard</h1><p>Business date: {{day['business_date']}}</p></div><div><form method='post' action='{{url_for("new_day")}}' style='display:inline' onsubmit="return confirm('Close today and start a new business date?')"><button class='btn gray'>+ New Day</button></form> <a class='btn' href='{{url_for("new_order")}}'>+ New Order</a></div></div><div class='grid'><div class='stat'><small>Orders This Day</small><h2>{{orders}}</h2></div><div class='stat'><small>Active Waiters</small><h2>{{waiters}}</h2></div><div class='stat'><small>Gross Total</small><h2>Rs. {{'{:,}'.format(summary['gross'])}}</h2></div><div class='stat'><small>Commission 15%</small><h2>Rs. {{'{:,}'.format(summary['commission'])}}</h2></div><div class='stat'><small>Amount to Collect</small><h2>Rs. {{'{:,}'.format(summary['net'])}}</h2></div><div class='stat'><small>GST Rate</small><h2>{{gst}}%</h2></div></div><div class='card'><h3>Today's Orders</h3><p>Saved orders remain safe if the laptop is accidentally turned off. An order is saved after clicking Save Order.</p><table class='table'><tr><th>Order</th><th>Waiter</th><th>Type</th><th>Grand Total</th><th>Time</th><th></th></tr>{%for x in recent%}<tr><td><a href='{{url_for("view_order",order_id=x["id"])}}'>#{{'%05d'|format(x['id'])}}</a></td><td>{{x['waiter']}}</td><td>{{x['order_type']}}</td><td>Rs. {{'{:,}'.format(x['total'])}}</td><td>{{x['created_at']}}</td><td><a href='{{url_for("edit_order",order_id=x["id"])}}'>Edit</a> <form method='post' action='/orders/{{x["id"]}}/delete' style='display:inline' onsubmit="return confirm('Delete this order permanently?')"><button class='btn red small'>Delete</button></form></td></tr>{%else%}<tr><td colspan='6'>No orders for this day yet.</td></tr>{%endfor%}</table></div>"""
    return page("Dashboard",body,day=day,orders=orders,waiters=waiters,gst=GST_RATE,summary=summary,recent=recent)

@app.post("/new-day")
@protected
def new_day():
    d=get_db(); old=current_business_day(d); now=datetime.now().isoformat(timespec="seconds")
    d.execute("UPDATE business_days SET status='closed',closed_at=? WHERE id=? AND status='open'",(now,old["id"]))
    number=d.execute("SELECT COALESCE(MAX(day_number),0)+1 FROM business_days").fetchone()[0]
    d.execute("INSERT INTO business_days(day_number,business_date,started_at,status) VALUES (?,?,?,'open')",(number,date.today().isoformat(),now))
    d.commit(); flash("Previous business date closed. New business date started.","success")
    return redirect(url_for("dashboard"))

@app.get("/menu")
@protected
def menu():
    items=get_db().execute("SELECT * FROM menu_items ORDER BY is_active DESC,category,name").fetchall()
    categories={}
    for item in items: categories.setdefault(CATEGORY_GROUP.get(item["category"], item["category"]), []).append(item)
    sections=[]
    for category, category_items in categories.items():
        rows=[]
        for item in category_items:
            status="Active" if item["is_active"] else "Disabled"
            action="Disable" if item["is_active"] else "Enable"
            rows.append("<tr class='menu-row' data-name='"+str(item["name"]).lower()+"'><td>"+str(item["name"])+"</td><td><form method='post' action='"+url_for("update_price",item_id=item["id"])+"' style='display:flex;gap:6px;align-items:center'><input type='number' min='0' name='price' value='"+str(item["price"])+"' style='width:95px;padding:7px;border:1px solid #cbd5e1;border-radius:6px'><button class='btn small'>Save</button></form></td><td>"+status+"</td><td><form method='post' action='"+url_for("toggle_menu",item_id=item["id"])+"'><button class='btn gray small'>"+action+"</button></form></td></tr>")
        sections.append("<section class='menu-section' data-category='"+category.lower()+"'><h2 class='section-title'>"+category+"</h2><div class='card'><table class='table'><tr><th>Item</th><th>Price</th><th>Status</th><th></th></tr>"+"".join(rows)+"</table></div></section>")
    menu_categories=sorted({item["category"] for item in items})
    body="<div class='row'><h1>Actual Menu</h1><span class='badge'>"+str(len(items))+" items loaded</span></div><div class='card'><h3>Add New Menu Item</h3><form method='post' action='"+url_for("add_menu_item")+"' class='form-inline'><div><label>Item Name</label><input class='form-control' name='name' placeholder='e.g. Chicken Burger' required></div><div><label>Category</label><select class='select' name='category' required>{%for category in menu_categories%}<option value='{{category}}'>{{category}}</option>{%endfor%}</select></div><div><label>Price (Rs.)</label><input class='form-control' type='number' min='0' name='price' placeholder='0' required></div><button class='btn'>Add Item</button></form></div><div class='card'><p>Actual KB Tipu Café & Restaurant menu. Demo menu items have been removed.</p><input id='menuPageSearch' class='form-control' placeholder='Search menu item or category'></div><div id='menuSections'>"+"".join(sections)+"</div><script>document.getElementById('menuPageSearch').oninput=e=>{const q=e.target.value.toLowerCase();document.querySelectorAll('.menu-section').forEach(section=>{let visible=0;section.querySelectorAll('.menu-row').forEach(row=>{const show=!q||row.dataset.name.includes(q)||section.dataset.category.includes(q);row.style.display=show?'table-row':'none';if(show)visible++});section.style.display=visible?'block':'none'})};</script>"
    return page("Menu",body,menu_categories=menu_categories)

@app.post("/menu/add")
@protected
def add_menu_item():
    name=request.form.get("name","").strip()
    category=request.form.get("category","").strip()
    try:
        price=int(request.form.get("price",""))
        if not name or not category or price<0: raise ValueError
        d=get_db()
        if d.execute("SELECT id FROM menu_items WHERE lower(name)=lower(?) AND lower(category)=lower(?)",(name,category)).fetchone():
            flash("That item already exists in this category.","danger")
        else:
            d.execute("INSERT INTO menu_items(category,name,price,created_at) VALUES (?,?,?,?)",(category,name,price,datetime.now().isoformat(timespec="seconds"))); d.commit(); flash("Menu item added.","success")
    except (ValueError,TypeError):
        flash("Enter a valid item name, category, and price.","danger")
    return redirect(url_for("menu"))

@app.post("/menu/<int:item_id>/price")
@protected
def update_price(item_id):
    try:
        price=int(request.form.get("price",""))
        if price<0: raise ValueError
        d=get_db()
        if not d.execute("SELECT id FROM menu_items WHERE id=?",(item_id,)).fetchone():
            flash("Menu item not found.","danger")
        else:
            d.execute("UPDATE menu_items SET price=? WHERE id=?",(price,item_id)); d.commit(); flash("Price updated.","success")
    except (ValueError,TypeError):
        flash("Enter a valid price.","danger")
    return redirect(url_for("menu"))

@app.post("/menu/<int:item_id>/toggle")
@protected
def toggle_menu(item_id):
    d=get_db(); d.execute("UPDATE menu_items SET is_active=CASE is_active WHEN 1 THEN 0 ELSE 1 END WHERE id=?",(item_id,)); d.commit(); return redirect(url_for("menu"))

@app.route("/waiters",methods=["GET","POST"])
@protected
def waiters():
    d=get_db()
    if request.method=="POST":
        try:
            d.execute("INSERT INTO waiters(waiter_code,name,created_at) VALUES (?,?,?)",(request.form["code"].strip().upper(),request.form["name"].strip(),datetime.now().isoformat(timespec="seconds"))); d.commit(); flash("Waiter added.","success")
        except sqlite3.IntegrityError: flash("That waiter code already exists.","danger")
        return redirect(url_for("waiters"))
    rows=d.execute("SELECT * FROM waiters ORDER BY is_active DESC,name").fetchall()
    body="""<h1>Waiters</h1><div class='card'><form method='post' class='form-inline'><div><label>Waiter ID</label><input class='form-control' name='code' placeholder='W001' required></div><div><label>Name</label><input class='form-control' name='name' required></div><button class='btn'>Add Waiter</button></form></div><div class='card'><table class='table'><tr><th>ID</th><th>Name</th><th>Status</th><th></th></tr>{%for x in rows%}<tr><td>{{x['waiter_code']}}</td><td>{{x['name']}}</td><td>{{'Active' if x['is_active'] else 'Disabled'}}</td><td><form method='post' action='{{url_for("toggle_waiter",waiter_id=x["id"])}}'><button class='btn gray small'>{{'Disable' if x['is_active'] else 'Enable'}}</button></form></td></tr>{%else%}<tr><td colspan='4'>No waiters added yet. Add the restaurant's real waiters here.</td></tr>{%endfor%}</table></div>"""
    return page("Waiters",body,rows=rows)

@app.post("/waiters/<int:waiter_id>/toggle")
@protected
def toggle_waiter(waiter_id):
    d=get_db(); d.execute("UPDATE waiters SET is_active=CASE is_active WHEN 1 THEN 0 ELSE 1 END WHERE id=?",(waiter_id,)); d.commit(); return redirect(url_for("waiters"))

@app.get("/orders/new")
@protected
def new_order():
    d=get_db(); items=d.execute("SELECT * FROM menu_items WHERE is_active=1 ORDER BY category,name").fetchall(); waiters=d.execute("SELECT * FROM waiters WHERE is_active=1 ORDER BY name").fetchall()
    current_business_day(d)
    return order_editor("New Order",None,items,waiters)

def order_editor(title,order,items,waiters):
    initial=[]
    if order:
        initial=[dict(x) for x in get_db().execute("SELECT menu_item_id id,item_name name,quantity,unit_price price FROM order_items WHERE order_id=?",(order["id"],)).fetchall()]
    categories={}
    for item in items: categories.setdefault(CATEGORY_GROUP.get(item["category"], item["category"]), []).append(item)
    body="""<h1>{{editor_title}}</h1><p class='badge'>Business date: {{day['business_date']}}</p><div id='message'></div><div class='order-layout'><div class='card'><div class='row'><h3>Menu</h3><span class='badge'>{{items|length}} items</span></div><input id='menuSearch' class='form-control' placeholder='Search item or category'><div id='menuSections'>{%for category,category_items in categories.items()%}<section class='menu-section' data-category='{{category|lower}}'><h2 class='section-title'>{{category}}</h2><div class='menu-grid'>{%for x in category_items%}<button class='item' data-id='{{x["id"]}}' data-name='{{x["name"]}}' data-category='{{x["category"]}}' data-price='{{x["price"]}}'><span>{{x['name']}}</span><b>Rs. {{x['price']}}</b></button>{%endfor%}</div></section>{%endfor%}</div></div><div class='card'><h3>Editable Order</h3><label>Waiter</label><select id='waiter' class='select'><option value=''>Select waiter</option>{%for w in waiters%}<option value='{{w["id"]}}' {%if order and order['waiter_id']==w['id']%}selected{%endif%}>{{w['waiter_code']}} - {{w['name']}}</option>{%endfor%}</select><label>Order Type</label><select id='orderType' class='select'><option value='Dine In' {%if not order or order['order_type']=='Dine In'%}selected{%endif%}>Dine In</option><option value='Takeaway' {%if order and order['order_type']=='Takeaway'%}selected{%endif%}>Takeaway</option></select><div id='cart'></div><hr><div class='row'><b>Subtotal</b><b>Rs. <span id='subtotal'>0</span></b></div><div class='row'><span>GST {{gst}}%</span><span>Rs. <span id='tax'>0</span></span></div><div class='row' style='font-size:20px;margin-top:8px'><b>Grand Total</b><b>Rs. <span id='total'>0</span></b></div><button class='btn green' style='width:100%;margin-top:16px' id='save'>{{'Save Changes' if order else 'Save Order'}}</button>{%if order%}<a class='print-btn' style='width:100%;box-sizing:border-box;text-align:center' href='{{url_for("receipt",order_id=order["id"])}}'>Print Bill</a><form method='post' action='{{url_for(\"delete_order\",order_id=order[\"id\"])}}' onsubmit=\"return confirm('Delete this order permanently?')\"><button type='submit' class='btn red' style='width:100%;margin-top:10px'>Delete Order</button></form>{%endif%}</div></div><script>const TAX={{gst}};const existing={{initial|tojson}};const orderId={{order['id'] if order else 'null'}};const cart={};const money=n=>Number(n||0).toLocaleString();existing.forEach(x=>cart[x.id]={id:Number(x.id),name:x.name,price:Number(x.price),quantity:Number(x.quantity)});function filterMenu(){let q=document.getElementById('menuSearch').value.toLowerCase();document.querySelectorAll('.menu-section').forEach(section=>{let visible=0;section.querySelectorAll('.item').forEach(b=>{let show=!q||b.dataset.name.toLowerCase().includes(q)||b.dataset.category.toLowerCase().includes(q);b.style.display=show?'block':'none';if(show)visible++});section.style.display=visible?'block':'none'})}function render(){let ids=Object.keys(cart),sub=0,c=document.getElementById('cart');if(!ids.length)c.innerHTML='<p>No items added yet.</p>';else c.innerHTML=ids.map(id=>{let x=cart[id],line=x.price*x.quantity;sub+=line;return '<div class="cart-line"><span><b>'+x.name+'</b><br><small><input data-qty="'+id+'" type="number" min="1" value="'+x.quantity+'" style="width:55px"> × Rs. '+money(x.price)+' = Rs. '+money(line)+'</small></span><button class="remove" data-remove="'+id+'">×</button></div>'}).join('');let tax=Math.round(sub*TAX/100),total=sub+tax;document.getElementById('subtotal').textContent=money(sub);document.getElementById('tax').textContent=money(tax);document.getElementById('total').textContent=money(total);document.querySelectorAll('[data-remove]').forEach(b=>b.onclick=()=>{delete cart[b.dataset.remove];render()});document.querySelectorAll('[data-qty]').forEach(b=>b.oninput=()=>{cart[b.dataset.qty].quantity=Math.max(1,Number(b.value||1));render()})}document.querySelectorAll('.item').forEach(b=>b.onclick=()=>{let id=b.dataset.id;if(!cart[id])cart[id]={id:Number(id),name:b.dataset.name,price:Number(b.dataset.price),quantity:0};cart[id].quantity++;render()});document.getElementById('menuSearch').oninput=filterMenu;document.getElementById('save').onclick=async()=>{let msg=document.getElementById('message'),ids=Object.keys(cart),waiter=document.getElementById('waiter').value;if(!waiter){msg.innerHTML='<div class=' + "'alert'" + '>Select a waiter.</div>';return}if(!ids.length){if(orderId){if(!confirm('All items are removed. Delete this order permanently?'))return;let r=await fetch('/orders/'+orderId+'/delete',{method:'POST'});let data=await r.json();if(!data.ok){msg.innerHTML='<div class=' + "'alert'" + '>'+data.error+'</div>';return}location.href=data.redirect;return}msg.innerHTML='<div class=' + "'alert'" + '>Add at least one item.</div>';return}let url=orderId?'/orders/'+orderId+'/update':'/orders/create';let r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({waiter_id:Number(waiter),order_type:document.getElementById('orderType').value,items:Object.values(cart)})});let data=await r.json();if(!data.ok){msg.innerHTML='<div class=' + "'alert'" + '>'+data.error+'</div>';return}location.href=data.redirect};render();</script>"""
    return page(title,body,editor_title=title,items=items,waiters=waiters,order=order,initial=initial,categories=categories,gst=GST_RATE,day=current_business_day(get_db()))

@app.post("/orders/create")
@protected
def create_order(): return save_order(None)

@app.post("/orders/<int:order_id>/update")
@protected
def update_order(order_id): return save_order(order_id)

@app.post("/orders/<int:order_id>/delete")
@protected
def delete_order(order_id):
    d=get_db()
    if not d.execute("SELECT id FROM orders WHERE id=?",(order_id,)).fetchone():
        return jsonify(ok=False,error="Order not found."),404
    d.execute("DELETE FROM order_items WHERE order_id=?",(order_id,))
    d.execute("DELETE FROM orders WHERE id=?",(order_id,))
    d.commit()
    if request.is_json:
        return jsonify(ok=True,redirect=url_for("orders"))
    flash("Order deleted.", "success")
    return redirect(request.referrer or url_for("orders"))

def save_order(order_id):
    try:
        payload=request.get_json() or {}; waiter_id=int(payload["waiter_id"]); order_type=payload.get("order_type","Dine In"); requested=payload.get("items",[]); d=get_db()
        if order_type not in ORDER_TYPES: raise ValueError("Select Dine In or Takeaway.")
        if not d.execute("SELECT id FROM waiters WHERE id=? AND is_active=1",(waiter_id,)).fetchone(): raise ValueError("Select a valid waiter.")
        clean=[]; subtotal=0
        for x in requested:
            item=d.execute("SELECT * FROM menu_items WHERE id=? AND is_active=1",(int(x["id"]),)).fetchone(); qty=int(x.get("quantity",0))
            if not item or qty<=0: continue
            line=item["price"]*qty; subtotal+=line; clean.append((item["id"],item["name"],qty,item["price"],line))
        if not clean: raise ValueError("Add at least one item.")
        tax=round(subtotal*GST_RATE/100); total=subtotal+tax; now=datetime.now().isoformat(timespec="seconds")
        if order_id:
            d.execute("UPDATE orders SET waiter_id=?,subtotal=?,tax=?,total=?,order_type=? WHERE id=?",(waiter_id,subtotal,tax,total,order_type,order_id)); d.execute("DELETE FROM order_items WHERE order_id=?",(order_id,))
        else:
            day=current_business_day(d)
            order_id=d.execute("INSERT INTO orders(waiter_id,subtotal,tax,total,order_type,business_day_id,created_at) VALUES (?,?,?,?,?,?,?)",(waiter_id,subtotal,tax,total,order_type,day["id"],now)).lastrowid
        d.executemany("INSERT INTO order_items(order_id,menu_item_id,item_name,quantity,unit_price,line_total) VALUES (?,?,?,?,?,?)",[(order_id,*x) for x in clean]); d.commit()
        return jsonify(ok=True,redirect=url_for("edit_order",order_id=order_id))
    except (ValueError,KeyError,TypeError,sqlite3.Error) as exc: return jsonify(ok=False,error=str(exc)),400

@app.get("/orders/<int:order_id>")
@protected
def view_order(order_id):
    d=get_db()
    order=d.execute("SELECT o.*,w.name waiter,w.waiter_code FROM orders o JOIN waiters w ON w.id=o.waiter_id WHERE o.id=?",(order_id,)).fetchone()
    if not order: return "Order not found",404
    items=d.execute("SELECT * FROM order_items WHERE order_id=? ORDER BY id",(order_id,)).fetchall()
    body="""<div class='row'><div><h1>Order #{{'%05d'|format(order['id'])}}</h1><p>Read-only order details</p></div><div><a class='btn gray' href='{{url_for("orders")}}'>Back to Orders</a> <a class='btn' href='{{url_for("edit_order",order_id=order["id"])}}'>Edit Order</a></div></div><div class='card'><div class='grid'><div><small>Waiter</small><h3>{{order['waiter_code']}} - {{order['waiter']}}</h3></div><div><small>Order Type</small><h3>{{order['order_type']}}</h3></div><div><small>Date and Time</small><h3>{{order['created_at']}}</h3></div></div><table class='table'><tr><th>Item</th><th>Quantity</th><th>Unit Price</th><th>Line Total</th></tr>{%for x in items%}<tr><td>{{x['item_name']}}</td><td>{{x['quantity']}}</td><td>Rs. {{'{:,}'.format(x['unit_price'])}}</td><td>Rs. {{'{:,}'.format(x['line_total'])}}</td></tr>{%else%}<tr><td colspan='4'>No items found.</td></tr>{%endfor%}</table><div style='max-width:360px;margin-left:auto'><div class='row'><b>Subtotal</b><b>Rs. {{'{:,}'.format(order['subtotal'])}}</b></div><div class='row'><span>GST {{gst}}%</span><span>Rs. {{'{:,}'.format(order['tax'])}}</span></div><div class='row' style='font-size:20px;margin-top:8px'><b>Grand Total</b><b>Rs. {{'{:,}'.format(order['total'])}}</b></div></div><a class='print-btn' href='{{url_for("receipt",order_id=order["id"])}}'>Print Bill</a></div>"""
    return page("Order Details",body,order=order,items=items,gst=GST_RATE)

@app.get("/orders/<int:order_id>/edit")
@protected
def edit_order(order_id):
    d=get_db(); order=d.execute("SELECT * FROM orders WHERE id=?",(order_id,)).fetchone()
    if not order:return "Order not found",404
    items=d.execute("SELECT * FROM menu_items WHERE is_active=1 ORDER BY category,name").fetchall(); waiters=d.execute("SELECT * FROM waiters WHERE is_active=1 ORDER BY name").fetchall(); return order_editor("Edit Order #"+str(order_id),order,items,waiters)

@app.get("/orders/<int:order_id>/receipt")
@protected
def receipt(order_id):
    d=get_db(); order=d.execute("SELECT o.*,w.name waiter,w.waiter_code FROM orders o JOIN waiters w ON w.id=o.waiter_id WHERE o.id=?",(order_id,)).fetchone(); items=d.execute("SELECT * FROM order_items WHERE order_id=?",(order_id,)).fetchall()
    if not order:return "Order not found",404
    d.execute("UPDATE orders SET printed_at=? WHERE id=?",(datetime.now().isoformat(timespec="seconds"),order_id)); d.commit()
    body="""<div class='receipt'><h2>KB TIPU</h2><p class='center'>CAFE & RESTAURANT</p><p class='center'>Good Food | Good Mood</p><hr><p><b>Order:</b> #{{'%05d'|format(order['id'])}}<br><b>Date:</b> {{order['created_at']}}<br><b>Waiter:</b> {{order['waiter']}}<br><b>Order Type:</b> {{order['order_type']}}</p><hr>{%for x in items%}<div class='receipt-line'><span>{{x['item_name']}} x{{x['quantity']}}</span><span>Rs. {{'{:,}'.format(x['line_total'])}}</span></div>{%endfor%}<hr><div class='receipt-line'><span>Subtotal</span><span>Rs. {{'{:,}'.format(order['subtotal'])}}</span></div><div class='receipt-line'><span>GST {{gst}}%</span><span>Rs. {{'{:,}'.format(order['tax'])}}</span></div><div class='receipt-line'><b>GRAND TOTAL</b><b>Rs. {{'{:,}'.format(order['total'])}}</b></div><hr><p class='center'>Thank You!</p><button class='print-btn no-print' onclick='window.print()'>Print Bill</button> <a class='print-btn no-print' href='{{url_for("edit_order",order_id=order["id"])}}'>Edit Order</a></div>"""
    return page("Receipt",body,order=order,items=items,gst=GST_RATE)

@app.get("/history")
@protected
def history():
    d=get_db()
    days=d.execute("SELECT b.id,b.day_number,b.business_date,b.started_at,b.closed_at,COUNT(o.id) order_count,COALESCE(SUM(o.subtotal),0) subtotal,COALESCE(SUM(o.tax),0) tax,COALESCE(SUM(o.total),0) gross,COALESCE(SUM(o.subtotal*? / 100),0) commission,COALESCE(SUM(o.total-(o.subtotal*? / 100)),0) net FROM business_days b LEFT JOIN orders o ON o.business_day_id=b.id WHERE b.status='closed' GROUP BY b.id ORDER BY b.day_number DESC",(COMMISSION_RATE,COMMISSION_RATE)).fetchall()
    body="""<h1>History</h1><p>Previous business dates are saved here when the cashier clicks New Day.</p><div class='card'><table class='table'><tr><th>Business Date</th><th>Orders</th><th>Gross Amount</th><th>Commission 15%</th><th>Amount to Collect</th><th></th></tr>{%for x in days%}<tr><td>{{x['business_date']}}</td><td>{{x['order_count']}}</td><td>Rs. {{'{:,}'.format(x['gross'])}}</td><td>Rs. {{'{:,}'.format(x['commission'])}}</td><td><b>Rs. {{'{:,}'.format(x['net'])}}</b></td><td><a class='btn small' href='{{url_for("orders",day_id=x["id"])}}'>View Orders</a></td></tr>{%else%}<tr><td colspan='7'>No previous days yet.</td></tr>{%endfor%}</table></div>"""
    return page("History",body,days=days)

@app.get("/orders")
@protected
def orders():
    d=get_db(); q=request.args.get("q","").strip(); day_id=request.args.get("day_id",type=int); requested_date=request.args.get("date")
    day=d.execute("SELECT * FROM business_days WHERE id=?",(day_id,)).fetchone() if day_id else None
    active=current_business_day(d)
    if day:
        selected=day["business_date"]; scope_label=day["business_date"]; params=[day_id]; where="o.business_day_id=?"; summary_scope="o.business_day_id=?"; summary_value=day_id
    elif requested_date:
        selected=requested_date; scope_label=selected; params=[selected]; where="date(o.created_at)=?"; summary_scope="date(o.created_at)=?"; summary_value=selected
    else:
        selected=active["business_date"]; scope_label=active["business_date"]; day_id=active["id"]; params=[day_id]; where="o.business_day_id=?"; summary_scope="o.business_day_id=?"; summary_value=day_id
    if q: where += " AND (w.name LIKE ? OR w.waiter_code LIKE ? OR CAST(o.id AS TEXT) LIKE ?)"; params += [f"%{q}%",f"%{q}%",f"%{q}%"]
    rows=d.execute(f"SELECT o.*,w.name waiter,w.waiter_code FROM orders o JOIN waiters w ON w.id=o.waiter_id WHERE {where} ORDER BY o.id DESC",params).fetchall()
    items={r["id"]:d.execute("SELECT item_name,quantity,line_total FROM order_items WHERE order_id=?",(r["id"],)).fetchall() for r in rows}
    summary=d.execute(f"SELECT w.name,w.waiter_code,COUNT(o.id) order_count,COALESCE(SUM(o.subtotal),0) subtotal,COALESCE(SUM(o.tax),0) tax,COALESCE(SUM(o.total),0) gross,COALESCE(SUM(o.subtotal*? / 100),0) commission,COALESCE(SUM(o.total - (o.subtotal*? / 100)),0) net FROM waiters w LEFT JOIN orders o ON o.waiter_id=w.id AND {summary_scope} GROUP BY w.id ORDER BY gross DESC",(COMMISSION_RATE,COMMISSION_RATE,summary_value)).fetchall()
    body="""<div class='row'><h1>Orders & Waiter Collection</h1><form><input class='form-control' style='width:auto;display:inline-block' name='q' placeholder='Search waiter or order' value='{{q}}'>{%if day_id%}<input type='hidden' name='day_id' value='{{day_id}}'>{%else%}<input class='form-control' style='width:auto;display:inline-block' type='date' name='date' value='{{selected}}'>{%endif%}<button class='btn'>Search</button></form></div><div class='card'><h3>Waiter Collection Summary</h3><p>Commission is calculated only for end-of-day settlement. No payment is entered in the POS.</p><table class='table'><tr><th>Waiter</th><th>Orders</th><th>Gross Amount</th><th>Commission 15%</th><th>Amount to Collect</th></tr>{%for x in summary%}<tr><td><a href='{{url_for("orders",q=x["name"],date=selected)}}'>{{x['waiter_code']}} - {{x['name']}}</a></td><td>{{x['order_count']}}</td><td>Rs. {{'{:,}'.format(x['gross'])}}</td><td>Rs. {{'{:,}'.format(x['commission'])}}</td><td><b>Rs. {{'{:,}'.format(x['net'])}}</b></td></tr>{%endfor%}</table></div><div class='card'><h3>Orders for {{scope_label}}</h3><table class='table'><tr><th>Order</th><th>Waiter</th><th>Type</th><th>Items</th><th>Subtotal</th><th>GST</th><th>Grand Total</th><th></th></tr>{%for x in rows%}<tr><td><a href='{{url_for("view_order",order_id=x["id"])}}'>#{{'%05d'|format(x['id'])}}</a></td><td>{{x['waiter']}}</td><td>{{x['order_type']}}</td><td>{%for i in items[x['id']]%}{{i['item_name']}} × {{i['quantity']}}<br>{%endfor%}</td><td>Rs. {{'{:,}'.format(x['subtotal'])}}</td><td>Rs. {{'{:,}'.format(x['tax'])}}</td><td>Rs. {{'{:,}'.format(x['total'])}}</td><td><a href='{{url_for("edit_order",order_id=x["id"])}}'>Edit</a><br><a href='{{url_for("receipt",order_id=x["id"])}}'>Print</a></td></tr>{%else%}<tr><td colspan='8'>No orders found.</td></tr>{%endfor%}</table></div>"""
    return page("Orders",body,q=q,selected=selected,scope_label=scope_label,day_id=day_id,rows=rows,items=items,summary=summary)

if __name__ == "__main__":
    init_db(); app.run(host="127.0.0.1",port=5000,debug=False)
