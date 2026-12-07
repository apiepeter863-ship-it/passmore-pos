# GREAT PASSMORE INVESTMENT LIMITED - SINGLE FILE v3 - ALL IN ONE
# PC: python app.py -> works offline, auto-syncs every 5 mins when internet dey
# Online: upload only this file to Render, set IS_ONLINE=1
# Login: admin / admin123
import os, sys, json, threading, time, uuid, urllib.request
from datetime import datetime
from flask import Flask, request, redirect, session, jsonify
import socket, webbrowser

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

# ===== EDIT ONLY THIS PART =====
SYNC_SERVER_URL = "https://greatpassmore.onrender.com"  # <-- put your Render link here
SYNC_SECRET = "passmore-sync-2026"  # must be same for PC and Render
IS_ONLINE_SERVER = os.environ.get("IS_ONLINE", "0") == "1"
# ===============================

def get_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]; s.close(); return ip
    except: return "127.0.0.1"

app = Flask(__name__)
app.secret_key = "passmore-secret-123"

try:
    with open("device_id.txt") as f: DEVICE_ID = f.read().strip()
except:
    DEVICE_ID = str(uuid.uuid4())[:8]
    with open("device_id.txt","w") as f: f.write(DEVICE_ID)

def load(f, default):
    if not os.path.exists(f):
        save(f, default); return default
    try:
        with open(f) as x: return json.load(x)
    except: return default
def save(f, data):
    with open(f, "w") as x: json.dump(data, x, indent=2)
def add_sync_meta(item):
    if isinstance(item, dict) and not item.get("_updated"):
        item["_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        item["_device"] = DEVICE_ID
    return item
def users():
    d = load("users.json", None)
    if not d:
        d = {"passmore": {"full_name": "PASSMORE", "password": "1234", "role": "Admin", "active": True, "phone": ""}, "admin": {"full_name": "Admin", "password": "admin123", "role": "Admin", "active": True, "phone": ""}, "salesgirl": {"full_name": "Sales Girl", "password": "salesgirl123", "role": "Sales Girl", "active": True, "phone": ""}, "salesboy": {"full_name": "Sales Boy", "password": "salesboy123", "role": "Sales Boy", "active": True, "phone": ""}, "cashier1": {"full_name": "Cashier 1", "password": "cashier1123", "role": "Cashier 1", "active": True, "phone": ""}, "cashier2": {"full_name": "Cashier 2", "password": "cashier2123", "role": "Cashier 2", "active": True, "phone": ""}}
        save("users.json", d)
    return d
def printer_settings():
    d = load("printer_settings.json", None)
    if not d:
        d = {"printer_name": "XP-Q200", "printer_type": "Thermal Printer", "paper_size": "58mm", "auto_print": False, "shop_header": "GREAT PASSMORE INVESTMENT LIMITED", "shop_address": "No. 48 Enugu-Abakaliki Exp. Way, Opp. Centenary Junction, Abakaliki, Ebonyi, Nigeria", "shop_phone": "08036527113", "shop_email": "agwnetupascal3@gmail.com", "shop_footer": "Thank you for your patronage!"}
        save("printer_settings.json", d)
    return d
def products():
    all_p = load("products.json", [])
    for p in all_p:
        if not p.get("sku"): p["sku"] = str(p.get("barcode") or p["id"])
        if not p.get("unit"): p["unit"] = "piece"
        add_sync_meta(p)
    return all_p
def sales(): return load("sales.json", [])
def transfers(): return load("transfers.json", [])
def debtors(): return load("debtors.json", [])
def adjustments(): return load("adjustments.json", [])
def to_float(v):
    try: return float(v or 0)
    except: return 0
def to_int(v):
    try: return int(float(v or 0))
    except: return 0
CATEGORIES = ["Wires & Cables", "Switches & Sockets", "Lighting", "Breakers & Protection", "Pipes & Fittings", "Tools & Accessories", "Others"]
UNITS = ["piece", "metre", "yard(s)", "coil(s)", "roll(s)"]
def guess_category(name):
    n = str(name).lower()
    if any(x in n for x in ["cable", "wire", "flex", "armoured", "copper"]): return "Wires & Cables"
    if any(x in n for x in ["switch", "socket", "plug", "outlet", "gang"]): return "Switches & Sockets"
    if any(x in n for x in ["bulb", "light", "led", "chandelier", "lamp"]): return "Lighting"
    if any(x in n for x in ["breaker", "mcb", "rcd", "fuse", "contactor", "changeover"]): return "Breakers & Protection"
    if any(x in n for x in ["pipe", "trunking", "conduit", "clip", "box"]): return "Pipes & Fittings"
    if any(x in n for x in ["screwdriver", "tester", "plier", "tape", "drill"]): return "Tools & Accessories"
    return "Others"
def current_user():
    u = session.get("user")
    return users().get(u) if u else None
def need_login():
    if not current_user(): return redirect("/")
def need_admin():
    cu = current_user()
    if not cu: return redirect("/")
    if cu["role"] != "Admin": return redirect("/dashboard")
def is_admin(cu): return cu and cu["role"] == "Admin"
def merge_lists(local, incoming, keys):
    by_key = {}
    for x in local: by_key["-".join([str(x.get(f,"")) for f in keys])] = x
    for item in incoming:
        add_sync_meta(item)
        k = "-".join([str(item.get(f,"")) for f in keys])
        if k not in by_key or str(item.get("_updated","")) >= str(by_key[k].get("_updated","")): by_key[k] = item
    return list(by_key.values())

CSS = "<style>*{box-sizing:border-box}body{font-family:'Segoe UI',Arial,sans-serif;margin:0;background:#eef2ff;color:#1e293b}.top{background:linear-gradient(90deg,#4f46e5,#ec4899,#f59e0b);color:white;padding:16px 22px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap}.top b{font-size:19px}.top a{color:white;text-decoration:none;font-weight:700}.nav{background:white;padding:12px 22px;display:flex;gap:8px;flex-wrap:wrap;position:sticky;top:0;z-index:10}.nav a{padding:10px 16px;border-radius:999px;text-decoration:none;color:#334155;font-weight:700;background:#f1f5f9;font-size:14px}.nav a:hover{background:#4f46e5;color:white}.wrap{max-width:1080px;margin:20px auto;padding:0 16px 40px}.card{background:white;border-radius:18px;padding:20px;box-shadow:0 8px 25px rgba(0,0,0,.07);margin-bottom:18px}h2{margin:0 0 14px}input,select{padding:11px 12px;border:2px solid #e2e8f0;border-radius:12px;outline:none;background:#f8fafc}button{padding:12px 18px;border:none;border-radius:12px;background:linear-gradient(90deg,#4f46e5,#ec4899);color:white;font-weight:800;cursor:pointer;font-size:14px}.btn-green{background:linear-gradient(90deg,#16a34a,#84cc16)!important}.btn-orange{background:linear-gradient(90deg,#f59e0b,#ef4444)!important}.btn-red{background:linear-gradient(90deg,#ef4444,#f59e0b)!important}.btn-grey{background:#64748b!important}table{width:100%;border-collapse:collapse}th{background:#4f46e5;color:white;padding:12px;text-align:left}td{padding:11px;border-bottom:1px solid #f1f5f9}.stat{display:flex;gap:14px;flex-wrap:wrap}.stat div{flex:1;min-width:160px;border-radius:18px;padding:18px;color:white}.p1{background:linear-gradient(135deg,#4f46e5,#06b6d4)}.p2{background:linear-gradient(135deg,#16a34a,#84cc16)}.p3{background:linear-gradient(135deg,#f59e0b,#ef4444)}.p4{background:linear-gradient(135deg,#ec4899,#8b5cf6)}.sync-bar{background:#dcfce7;border:2px solid #16a34a;padding:12px;border-radius:12px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px}</style>"
def base(cu, body):
    admin = "<a href='/settings'>⚙️ Settings</a>" if cu["role"]=="Admin" else ""
    admin_tools = "<a href='/transfers'>🚚 Transfers</a><a href='/report'>📊 Report</a><a href='/import'>📥 Import</a>" if cu["role"]=="Admin" else ""
    last = load("last_sync.json", {"last_sync": "Never", "status": "Waiting..."})
    if IS_ONLINE_SERVER:
        sync_bar = "<div class='sync-bar'><span>🌐 <b>ONLINE SERVER</b> - Phone and PC sync to here</span></div>"
    else:
        sync_bar = f"<div class='sync-bar'><span>📶 Device: <b>{DEVICE_ID}</b> • Last Sync: <b>{last.get('last_sync')}</b> • Status: <b>{last.get('status','')}</b></span><a href='/sync_now'><button class='btn-green'>🔄 SYNC NOW</button></a></div>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>GREAT PASSMORE</title>{CSS}</head><body><div class='top'><b>⚡ GREAT PASSMORE INVESTMENT LIMITED</b><span>👋 Hi, {cu['full_name']} • {cu['role']} &nbsp; <a href='/logout'>Logout →</a></span></div><div class='nav'><a href='/dashboard'>🏠 Dashboard</a><a href='/products'>⚡ Products</a><a href='/pos'>💳 POS</a><a href='/stock_adjustment'>📦 Stock Adjustment</a><a href='/sales'>📜 Sales History</a><a href='/debtors'>💳 Debtors</a><a href='/sync_now'>🔄 Sync</a>{admin_tools}{admin}</div><div class='wrap'>{sync_bar}{body}</div></body></html>"
LOGIN_CSS = "<style>*{box-sizing:border-box}body{margin:0;min-height:100vh;background:#f8fafc;display:flex;flex-direction:column;font-family:'Segoe UI',sans-serif}.topbar{background:linear-gradient(90deg,#0f172a,#1e3a8a,#1d4ed8);color:#fff;padding:18px 20px;display:flex;align-items:center;justify-content:center;gap:14px}.logo{width:52px;height:52px;background:#facc15;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:28px}.topbar h1{font-size:22px;font-weight:900;margin:0}.center{flex:1;display:flex;align-items:center;justify-content:center;padding:24px}.card{width:100%;max-width:400px;background:#fff;border-radius:20px;padding:32px;box-shadow:0 20px 50px rgba(0,0,0,.12)}input{width:100%;border:1.5px solid #e2e8f0;border-radius:12px;padding:13px;margin-top:6px}button{width:100%;background:#1d4ed8;border:0;color:#fff;border-radius:12px;padding:13px;font-weight:800;margin-top:22px;cursor:pointer}</style>"
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method=="POST":
        u=request.form["username"].strip().lower(); p=request.form["password"].strip(); all_u=users()
        if u in all_u and all_u[u]["password"]==p and all_u[u].get("active",True):
            session["user"]=u; return redirect("/settings" if all_u[u]["role"]=="Admin" else "/dashboard")
        return redirect("/?error=1")
    err="<p style='color:#ef4444;text-align:center;font-weight:700;'>Wrong Login. Try again.</p>" if request.args.get("error") else ""
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{LOGIN_CSS}</head><body><div class='topbar'><div class='logo'>⚡</div><h1>GREAT PASSMORE<br>INVESTMENT LIMITED</h1></div><div class='center'><div class='card'><h3>Login</h3>{err}<form method='POST'><label>Username</label><input name='username' required><label>Password</label><input name='password' type='password' required><button>Login</button></form></div></div></body></html>"
@app.route("/logout")
def logout(): session.clear(); return redirect("/")

# ===== SYNC - ALL IN ONE FILE =====
@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"]="*"; resp.headers["Access-Control-Allow-Headers"]="Content-Type, X-Sync-Secret"; resp.headers["Access-Control-Allow-Methods"]="GET, POST, OPTIONS"; return resp
def sync_ok():
    return request.headers.get("X-Sync-Secret")==SYNC_SECRET or current_user() is not None
@app.route("/api/sync/pull", methods=["GET","OPTIONS"])
def sync_pull():
    if request.method=="OPTIONS": return jsonify({"ok":True})
    if not sync_ok(): return jsonify({"error":"unauthorized"}),401
    return jsonify({"products":products(),"sales":sales(),"debtors":debtors(),"transfers":transfers(),"adjustments":adjustments(),"users":users(),"server_time":datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
@app.route("/api/sync/push", methods=["POST","OPTIONS"])
def sync_push():
    if request.method=="OPTIONS": return jsonify({"ok":True})
    if not sync_ok(): return jsonify({"error":"unauthorized"}),401
    inc=request.get_json(force=True,silent=True) or {}
    save("products.json", merge_lists(products(), inc.get("products",[]), ["id"]))
    save("sales.json", merge_lists(sales(), inc.get("sales",[]), ["id","receipt_group"]))
    save("debtors.json", merge_lists(debtors(), inc.get("debtors",[]), ["id"]))
    save("transfers.json", merge_lists(transfers(), inc.get("transfers",[]), ["id"]))
    save("adjustments.json", merge_lists(adjustments(), inc.get("adjustments",[]), ["product","date","qty"]))
    save("last_sync.json", {"last_sync": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "device": DEVICE_ID, "status": "Synced ✅"})
    return jsonify({"ok":True})
@app.route("/api/sync/status")
def sync_status(): return jsonify(load("last_sync.json", {"last_sync":"Never"}))

def do_auto_sync_once():
    # This runs inside same app.py, no separate file needed
    if IS_ONLINE_SERVER: return
    if "your-online-link" in SYNC_SERVER_URL or "greatpassmore.onrender" not in SYNC_SERVER_URL and "onrender.com" not in SYNC_SERVER_URL:
        # Still try if user changed URL, else skip
        if "your-online-link" in SYNC_SERVER_URL: return
    try:
        # 1. Pull from online
        req = urllib.request.Request(SYNC_SERVER_URL+"/api/sync/pull", headers={"X-Sync-Secret": SYNC_SECRET})
        with urllib.request.urlopen(req, timeout=15) as r: online=json.loads(r.read())
        # 2. Merge online into local
        save("products.json", merge_lists(products(), online.get("products",[]), ["id"]))
        save("sales.json", merge_lists(sales(), online.get("sales",[]), ["id","receipt_group"]))
        save("debtors.json", merge_lists(debtors(), online.get("debtors",[]), ["id"]))
        save("transfers.json", merge_lists(transfers(), online.get("transfers",[]), ["id"]))
        save("adjustments.json", merge_lists(adjustments(), online.get("adjustments",[]), ["product","date","qty"]))
        # 3. Push local back to online
        local={"products":products(),"sales":sales(),"debtors":debtors(),"transfers":transfers(),"adjustments":adjustments()}
        req2=urllib.request.Request(SYNC_SERVER_URL+"/api/sync/push", data=json.dumps(local).encode(), headers={"Content-Type":"application/json","X-Sync-Secret":SYNC_SECRET})
        urllib.request.urlopen(req2, timeout=15).read()
        save("last_sync.json", {"last_sync": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "device": DEVICE_ID, "status": "Synced ✅"})
        print("AUTO SYNC OK", datetime.now())
    except Exception as e:
        save("last_sync.json", {"last_sync": load("last_sync.json",{}).get("last_sync","Never"), "device": DEVICE_ID, "status": f"Offline - will retry: {str(e)[:60]}"})
        print("AUTO SYNC OFFLINE:", e)

def auto_sync_loop():
    time.sleep(10)
    while True:
        do_auto_sync_once()
        time.sleep(300)  # every 5 mins

@app.route("/sync_now")
def sync_now_page():
    if need_login(): return need_login()
    cu=current_user()
    if IS_ONLINE_SERVER:
        return base(cu, "<div class='card'><h2>🌐 You dey online server already</h2><p>No need sync, this na master.</p><a href='/dashboard'><button>Back</button></a></div>")
    # Manual sync now - run in background thread so page no hang
    threading.Thread(target=do_auto_sync_once, daemon=True).start()
    last=load("last_sync.json", {"last_sync":"Never"})
    body=f"""<div class='card'><h2>🔄 Sync Now</h2><p>Device: <b>{DEVICE_ID}</b></p><p>Server: <b>{SYNC_SERVER_URL}</b></p><p>Last Sync: <b>{last.get('last_sync')}</b> | Status: <b>{last.get('status','')}</b></p><p>✅ Sync don start for background. E go auto-sync every 5 minutes by itself as long as app dey open. No need any other file.</p><p>Wait 10 seconds, refresh this page.</p><button onclick='location.reload()'>🔄 REFRESH STATUS</button><br><br><a href='/dashboard'><button class='btn-grey'>Back to Dashboard</button></a></div><script>setTimeout(()=>location.reload(), 12000);</script>"""
    return base(cu, body)

@app.route("/dashboard")
def dashboard():
    if need_login(): return need_login()
    cu=current_user(); prods=products(); all_s=sales()
    total_stock=sum(p["stock"] for p in prods); total_value=sum(p["stock"]*to_float(p.get("price",0)) for p in prods); total_sales=sum(to_float(s.get("total",0)) for s in all_s)
    total_profit=sum((to_float(s.get("price",0))-to_float(s.get("cost_price",0)))*to_int(s.get("qty",0))-to_float(s.get("discount",0)) for s in all_s)
    profit_html=f"<small>Profit: ₦{total_profit:,.0f}</small>" if is_admin(cu) else ""
    by_cat={}
    for s in all_s: by_cat[s.get("category","Others")]=by_cat.get(s.get("category","Others"),0)+to_float(s.get("total",0))
    chart="".join([f"<div><b>{k}</b>: ₦{v:,.0f}</div>" for k,v in by_cat.items()]) or "<p>No sales yet</p>"
    low=[p for p in prods if p["stock"]<=5]; low_html="".join([f"<tr><td>{p['name']}</td><td>{p['stock']}</td></tr>" for p in low[:10]])
    body=f"""<div class='stat'><div class='p1'><small>Total Products</small><h2>{len(prods):,}</h2></div><div class='p2'><small>Total Stock</small><h2>{total_stock:,}</h2></div><div class='p3'><small>Stock Value</small><h2>₦{total_value:,.0f}</h2></div><div class='p4'><small>Total Sales</small><h2>₦{total_sales:,.0f}</h2>{profit_html}</div></div><div class='card'><h2>📈 Sales By Category</h2>{chart}</div><div class='card'><h2>⚠️ Low Stock</h2><table><tr><th>Name</th><th>Stock</th></tr>{low_html}</table></div>"""
    return base(cu, body)
@app.route("/products")
def prod_list():
    if need_login(): return need_login()
    cu=current_user(); prods=sorted(products(), key=lambda x: x["name"].lower()); q=request.args.get("q","").lower()
    filtered=[p for p in prods if q in p["name"].lower() or q in str(p.get("sku","")).lower()] if q else prods
    rows=""
    for p in filtered:
        profit_td=f"<td>₦{to_float(p.get('price',0))-to_float(p.get('cost_price',0)):,.0f}</td>" if is_admin(cu) else ""
        rows+=f"<tr><td><b>{p['name']}</b></td><td>{p.get('sku','')}</td><td>{p['category']}</td><td>{p.get('unit','piece')}</td><td>₦{to_float(p.get('cost_price',0)):,.0f}</td><td><b>₦{to_float(p.get('price',0)):,.0f}</b></td>{profit_td}<td>{p['stock']}</td><td><a href='/edit_product/{p['id']}'>Edit</a> | <a href='/delete_product/{p['id']}' onclick=\"return confirm('Delete?')\">Delete</a></td></tr>"
    cat_opts="".join([f"<option>{c}</option>" for c in CATEGORIES]); unit_opts="".join([f"<option>{u}</option>" for u in UNITS])
    body=f"""<div class='card'><h2>⚡ Products - {len(filtered):,}</h2><form method='GET' action='/products'><input name='q' placeholder='Search...' value='{request.args.get('q','')}'><button>Search</button></form><br><form method='POST' action='/add_product' style='display:flex;gap:8px;flex-wrap:wrap;'><input name='name' placeholder='Name' required><input name='sku' placeholder='SKU'><input name='barcode' placeholder='Barcode'><select name='category'><option>Auto</option>{cat_opts}</select><select name='unit'>{unit_opts}</select><input name='cost_price' type='number' step='0.01' placeholder='Cost' required><input name='price' type='number' step='0.01' placeholder='Selling' required><input name='stock' type='number' placeholder='Qty' required><button>➕ ADD</button></form><br><table><tr><th>Name</th><th>SKU</th><th>Category</th><th>Unit</th><th>Cost</th><th>Selling</th>{'<th>Profit</th>' if is_admin(cu) else ''}<th>Stock</th><th>Action</th></tr>{rows}</table></div>"""
    return base(cu, body)
@app.route("/add_product", methods=["POST"])
def add_product():
    if need_login(): return need_login()
    prods=products(); nid=(max([p["id"] for p in prods], default=0)+1) if prods else 1
    name=request.form["name"].strip(); cat=request.form.get("category","").strip()
    if cat=="Auto" or not cat: cat=guess_category(name)
    p={"id":nid,"name":name,"sku":request.form.get("sku","").strip() or f"SKU-{nid}","barcode":request.form.get("barcode","").strip() or str(nid),"category":cat,"unit":request.form.get("unit","piece"),"cost_price":to_float(request.form.get("cost_price",0)),"price":to_float(request.form["price"]),"stock":to_int(request.form["stock"])}
    add_sync_meta(p); prods.append(p); save("products.json", prods); return redirect("/products")
@app.route("/edit_product/<int:pid>", methods=["GET","POST"])
def edit_product(pid):
    if need_login(): return need_login()
    cu=current_user(); prods=products(); p=next((x for x in prods if x["id"]==pid), None)
    if not p: return redirect("/products")
    if request.method=="POST":
        p["name"]=request.form["name"].strip(); p["sku"]=request.form.get("sku","").strip(); p["barcode"]=request.form.get("barcode","").strip(); p["category"]=request.form.get("category",""); p["unit"]=request.form.get("unit","piece"); p["cost_price"]=to_float(request.form.get("cost_price",0)); p["price"]=to_float(request.form["price"]); p["stock"]=to_int(request.form["stock"]); p["_updated"]=datetime.now().strftime("%Y-%m-%d %H:%M:%S"); p["_device"]=DEVICE_ID; save("products.json", prods); return redirect("/products")
    return base(cu, f"<div class='card'><h2>Edit Product</h2><form method='POST' style='display:flex;flex-direction:column;gap:8px;max-width:500px;'>Name <input name='name' value='{p['name']}' required>SKU <input name='sku' value='{p.get('sku','')}'>Barcode <input name='barcode' value='{p.get('barcode','')}'>Category <input name='category' value='{p['category']}'>Unit <input name='unit' value='{p.get('unit','piece')}'>Cost <input name='cost_price' type='number' step='0.01' value='{p.get('cost_price',0)}'>Selling <input name='price' type='number' step='0.01' value='{p.get('price',0)}'>Stock <input name='stock' type='number' value='{p['stock']}'><button>SAVE</button></form></div>")
@app.route("/delete_product/<int:pid>")
def delete_product(pid):
    if need_login(): return need_login()
    save("products.json", [p for p in products() if p["id"]!=pid]); return redirect("/products")
@app.route("/pos", methods=["GET","POST"])
def pos_page():
    if need_login(): return need_login()
    cu=current_user(); prods=products()
    if request.method=="POST":
        customer=request.form.get("customer","").strip() or "Walk-in Customer"; discount=to_float(request.form.get("discount",0)); payment=request.form.get("payment","Cash")
        try: items=json.loads(request.form.get("cart_json","") or "[]")
        except: items=[]
        if not items and request.form.get("single_id"): items=[{"id":to_int(request.form.get("single_id")),"qty":to_int(request.form.get("single_qty",1)),"price":to_float(request.form.get("single_price",0))}]
        if not items: return redirect("/pos?error=empty")
        all_s=sales(); max_gid=max([to_int(s.get("receipt_group", s.get("id",0))) for s in all_s], default=0); gid=max_gid+1
        for idx,it in enumerate(items):
            p=next((x for x in prods if x["id"]==to_int(it.get("id",0))), None)
            if not p: continue
            qty=max(1, to_int(it.get("qty",1))); sell=to_float(it.get("price",0) or p["price"])
            if p["stock"]<qty: qty=max(1, p["stock"]) if p["stock"]>0 else qty
            p["stock"]=max(0, p["stock"]-qty); p["_updated"]=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            total=max(0, qty*sell-(discount if idx==0 else 0))
            rec={"id":gid,"receipt_group":gid,"product":p["name"],"category":p["category"],"qty":qty,"price":sell,"cost_price":to_float(p.get("cost_price",0)),"total":total,"discount":discount if idx==0 else 0,"customer":customer,"payment":payment,"date":datetime.now().strftime("%Y-%m-%d %H:%M"),"by":cu["full_name"]}
            add_sync_meta(rec); all_s.append(rec)
        save("products.json", prods); save("sales.json", all_s); return redirect(f"/receipt/{gid}")
    opts="".join([f"<option value='{p['id']}' data-price='{p.get('price',0)}'>{p['name']} - ₦{to_float(p.get('price',0)):,.0f} (Stock {p['stock']})</option>" for p in prods])
    body=f"""<div class='card'><h2>💳 POS - New Sale</h2><form method='POST'><label>Customer</label><br><input name='customer' placeholder='Walk-in Customer' style='width:100%'><br><br><label>Product</label><br><select id='prodSel' style='width:100%'>{opts}</select><br><br><div style='display:flex;gap:8px;'><input id='qtyIn' type='number' value='1' min='1' style='width:100px;'><input id='priceIn' type='number' step='0.01' placeholder='Price'><button type='button' onclick='addToCart()'>Add to Cart</button></div><div id='cartDiv' style='margin:12px 0;'></div><input type='hidden' name='cart_json' id='cartJson'><label>Discount</label><br><input name='discount' type='number' step='0.01' value='0'><br><br><label>Payment</label><br><select name='payment'><option>Cash</option><option>Transfer</option><option>POS</option><option>Cash + Transfer</option></select><br><br><button>✅ COMPLETE SALE</button></form></div><script>let cart=[]; function addToCart(){{ let sel=document.getElementById('prodSel'); let id=parseInt(sel.value); let price=parseFloat(document.getElementById('priceIn').value || sel.options[sel.selectedIndex].dataset.price); let qty=parseInt(document.getElementById('qtyIn').value||1); cart.push({{id, qty, price}}); render(); }} function render(){{ document.getElementById('cartDiv').innerHTML=cart.map((c,i)=>`<div>${{i+1}}. ID ${{c.id}} x ${{c.qty}} @ ₦${{c.price}} = ₦${{(c.qty*c.price).toLocaleString()}} <button type='button' onclick='cart.splice(${{i}},1);render()'>Remove</button></div>`).join(''); document.getElementById('cartJson').value=JSON.stringify(cart); }} document.getElementById('prodSel').addEventListener('change', e=>{{ document.getElementById('priceIn').value=e.target.options[e.target.selectedIndex].dataset.price; }});</script>"""
    return base(cu, body)
@app.route("/receipt/<int:gid>")
def receipt_page(gid):
    if need_login(): return need_login()
    cu=current_user(); items=[s for s in sales() if to_int(s.get("receipt_group", s.get("id",0)))==gid]
    if not items: return redirect("/sales")
    total=sum(to_float(s.get("total",0)) for s in items); ps=printer_settings()
    rows="".join([f"<tr><td>{s.get('product')}</td><td>{s.get('qty')}</td><td>₦{to_float(s.get('price',0)):,.0f}</td><td>₦{to_float(s.get('total',0)):,.0f}</td></tr>" for s in items])
    return base(cu, f"<div class='card' style='max-width:520px;margin:auto;text-align:center;'><h2>{ps.get('shop_header')}</h2><p>{ps.get('shop_address')}<br>Tel: {ps.get('shop_phone')}</p><p>Date: {items[0].get('date')} | RCPT: P2-{gid:05d}<br>Customer: {items[0].get('customer')} | Method: {items[0].get('payment')}</p><table><tr><th>Item</th><th>Qty</th><th>Price</th><th>Total</th></tr>{rows}</table><h3>TOTAL: ₦{total:,.0f}</h3><p>{ps.get('shop_footer')}</p><button onclick='window.print()'>🖨️ PRINT</button> &nbsp; <a href='/pos'><button class='btn-green'>New Sale</button></a></div>")
@app.route("/sales")
def sales_page():
    if need_login(): return need_login()
    cu=current_user(); rows=""
    for s in sales()[::-1][:200]: rows+=f"<tr><td>P2-{to_int(s.get('receipt_group', s.get('id',0))):05d}</td><td>{s.get('product')}</td><td>{s.get('qty')}</td><td>₦{to_float(s.get('total',0)):,.0f}</td><td>{s.get('customer')}</td><td>{s.get('payment')}</td><td>{s.get('date')}</td><td>{s.get('by')}</td></tr>"
    return base(cu, f"<div class='card'><h2>📜 Sales History</h2><table><tr><th>Receipt</th><th>Product</th><th>Qty</th><th>Total</th><th>Customer</th><th>Payment</th><th>Date</th><th>By</th></tr>{rows}</table></div>")
@app.route("/debtors", methods=["GET","POST"])
def debtors_page():
    if need_login(): return need_login()
    cu=current_user()
    if request.method=="POST":
        all_d=debtors(); nid=(max([to_int(d.get("id",0)) for d in all_d], default=0)+1) if all_d else 1
        rec={"id":nid,"name":request.form["name"].strip(),"phone":request.form.get("phone",""),"amount":to_float(request.form.get("amount",0)),"paid":0,"date":datetime.now().strftime("%Y-%m-%d %H:%M"),"by":cu["full_name"]}; add_sync_meta(rec); all_d.append(rec); save("debtors.json", all_d); return redirect("/debtors")
    rows="".join([f"<tr><td>{d.get('name')}</td><td>{d.get('phone')}</td><td>₦{to_float(d.get('amount',0)):,.0f}</td><td>{d.get('date')}</td></tr>" for d in debtors()])
    return base(cu, f"<div class='card'><h2>💳 Debtors</h2><form method='POST' style='display:flex;gap:8px;flex-wrap:wrap;'><input name='name' placeholder='Name' required><input name='phone' placeholder='Phone'><input name='amount' type='number' step='0.01' placeholder='Amount' required><button>Add Debtor</button></form><br><table><tr><th>Name</th><th>Phone</th><th>Amount</th><th>Date</th></tr>{rows}</table></div>")
@app.route("/stock_adjustment", methods=["GET","POST"])
def stock_adj():
    if need_login(): return need_login()
    cu=current_user(); prods=products()
    if request.method=="POST":
        pid=to_int(request.form.get("product_id",0)); p=next((x for x in prods if x["id"]==pid), None)
        if p:
            qty=to_int(request.form.get("qty",0)); action=request.form.get("action","add"); old=p["stock"]; p["stock"]=p["stock"]+qty if action=="add" else max(0, p["stock"]-qty); p["_updated"]=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            all_a=adjustments(); rec={"product":p["name"],"action":"Added" if action=="add" else "Removed","qty":qty,"old_stock":old,"new_stock":p["stock"],"reason":request.form.get("reason",""),"by":cu["full_name"],"date":datetime.now().strftime("%Y-%m-%d %H:%M")}; add_sync_meta(rec); all_a.append(rec); save("adjustments.json", all_a); save("products.json", prods)
        return redirect("/stock_adjustment")
    opts="".join([f"<option value='{p['id']}'>{p['name']} (Stock {p['stock']})</option>" for p in prods])
    hist="".join([f"<tr><td>{a.get('product')}</td><td>{a.get('action')}</td><td>{a.get('qty')}</td><td>{a.get('old_stock')} → {a.get('new_stock')}</td><td>{a.get('reason')}</td><td>{a.get('by')}</td><td>{a.get('date')}</td></tr>" for a in adjustments()[-50:][::-1]])
    return base(cu, f"<div class='card'><h2>📦 Stock Adjustment</h2><form method='POST' style='display:flex;gap:8px;flex-wrap:wrap;'><select name='product_id'>{opts}</select><select name='action'><option value='add'>➕ Add</option><option value='remove'>➖ Remove</option></select><input name='qty' type='number' min='1' required placeholder='Qty'><input name='reason' placeholder='Reason'><button>Save</button></form></div><div class='card'><h2>History</h2><table><tr><th>Product</th><th>Action</th><th>Qty</th><th>Before → After</th><th>Reason</th><th>By</th><th>Date</th></tr>{hist}</table></div>")
@app.route("/transfers")
def transfers_page():
    if need_login(): return need_login()
    cu=current_user(); rows="".join([f"<tr><td>{t.get('product')}</td><td>{t.get('qty')}</td><td>{t.get('from')}</td><td>{t.get('to')}</td><td>{t.get('date')}</td></tr>" for t in transfers()])
    return base(cu, f"<div class='card'><h2>🚚 Transfers</h2><table><tr><th>Product</th><th>Qty</th><th>From</th><th>To</th><th>Date</th></tr>{rows}</table></div>")
@app.route("/report")
def report_page():
    if need_login(): return need_login()
    cu=current_user(); all_s=sales(); total=sum(to_float(s.get("total",0)) for s in all_s)
    return base(cu, f"<div class='card'><h2>📊 Report</h2><p>Total Sales: <b>₦{total:,.0f}</b></p><p>Total Transactions: <b>{len(all_s)}</b></p><p>Total Products: <b>{len(products())}</b></p><a href='/sales'><button>View Sales</button></a></div>")
@app.route("/import")
def import_page():
    if need_login(): return need_login()
    cu=current_user(); return base(cu, "<div class='card'><h2>📥 Import</h2><p>Use Products page to add products.</p></div>")
@app.route("/settings")
@app.route("/admin")
def admin_page():
    if need_admin(): return need_admin()
    cu=current_user(); rows=""
    for uname,d in users().items():
        status="Active" if d.get("active",True) else "Blocked"
        rows+=f"<tr><td><b>{d['full_name']}</b></td><td>@{uname}</td><td>{d['role']}</td><td>{d.get('phone','')}</td><td>{d['password']}</td><td>{status}</td><td><a href='/grant_user/{uname}'>Grant</a> | <a href='/deny_user/{uname}'>Deny</a> | <a href='/delete_user/{uname}'>Delete</a></td></tr>"
    ps=printer_settings()
    body=f"""<div class='card'><h2>⚙️ Settings - Manage Users</h2><form method='POST' action='/create_user' style='display:flex;gap:8px;flex-wrap:wrap;'><input name='full_name' placeholder='Full Name' required><input name='username' placeholder='Username' required><input name='phone' placeholder='Phone'><input name='password' placeholder='Password' required><select name='role'><option>Cashier</option><option>Sales Girl</option><option>Sales Boy</option><option>Cashier 1</option><option>Cashier 2</option><option>Admin</option></select><button>CREATE</button></form></div><div class='card'><h2>🖨️ Printer Settings</h2><p>Shop: {ps.get('shop_header')} | Phone: {ps.get('shop_phone')} | Paper: {ps.get('paper_size')}</p><form method='POST' action='/printer_settings' style='display:flex;gap:8px;flex-wrap:wrap;'><input name='shop_header' value="{ps.get('shop_header')}" style='flex:1;'><input name='shop_address' value="{ps.get('shop_address')}" style='flex:1;'><input name='shop_phone' value="{ps.get('shop_phone')}"><input name='shop_email' value="{ps.get('shop_email')}"><input name='shop_footer' value="{ps.get('shop_footer')}" style='flex:1;'><button class='btn-green'>SAVE</button></form></div><div class='card'><h2>👥 All Users</h2><table><tr><th>Full Name</th><th>Username</th><th>Role</th><th>Phone</th><th>Password</th><th>Status</th><th>Action</th></tr>{rows}</table></div>"""
    return base(cu, body)
@app.route("/create_user", methods=["POST"])
def create_user():
    if need_admin(): return need_admin()
    all_u=users(); u=request.form["username"].strip().lower(); all_u[u]={"full_name":request.form["full_name"].strip().upper(),"password":request.form["password"].strip(),"role":request.form["role"],"active":True,"phone":request.form.get("phone","").strip()}; save("users.json", all_u); return redirect("/settings")
@app.route("/grant_user/<uname>")
def grant_user(uname):
    if need_admin(): return need_admin()
    all_u=users()
    if uname in all_u: all_u[uname]["active"]=True; save("users.json", all_u)
    return redirect("/settings")
@app.route("/deny_user/<uname>")
def deny_user(uname):
    if need_admin(): return need_admin()
    all_u=users()
    if uname in all_u: all_u[uname]["active"]=False; save("users.json", all_u)
    return redirect("/settings")
@app.route("/delete_user/<uname>")
def delete_user(uname):
    if need_admin(): return need_admin()
    all_u=users()
    if uname in all_u and uname!=session.get("user"): del all_u[uname]; save("users.json", all_u)
    return redirect("/settings")
@app.route("/printer_settings", methods=["POST"])
def save_printer():
    if need_admin(): return need_admin()
    ps=printer_settings(); ps["shop_header"]=request.form.get("shop_header",""); ps["shop_address"]=request.form.get("shop_address",""); ps["shop_phone"]=request.form.get("shop_phone",""); ps["shop_email"]=request.form.get("shop_email",""); ps["shop_footer"]=request.form.get("shop_footer",""); save("printer_settings.json", ps); return redirect("/settings")
@app.route("/fix-login")
def fix_login():
    d=load("users.json", {}); d["admin"]={"full_name":"Admin","password":"admin123","role":"Admin","active":True,"phone":""}; save("users.json", d); return "Fixed - login admin / admin123 <a href='/'>Login</a>"

if __name__=="__main__":
    port=int(os.environ.get("PORT", 5000))
    print(f"GREAT PASSMORE running on http://127.0p.0.1:{port} | LAN: http://{get_ip()}:{port} | Device: {DEVICE_ID} | Online: {IS_ONLINE_SERVER}")
    if not IS_ONLINE_SERVER:
        threading.Thread(target=auto_sync_loop, daemon=True).start()
        try: webbrowser.open(f"http://127.0.0.1:{port}")
        except: pass
    app.run(host="0.0.0.0", port=port, debug=False)