import json, random
from dataclasses import asdict
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime, timedelta
from modules.models import Lokomotif, MenuItem, Sale, ServiceRecord, FoodOrder, InventoryItem, Warehouse, RentalRecord
from modules.store import store, save_users, save_employees, save_inventory, save_warehouses, users
from modules.seed import seed_data
from modules.helpers import add_employee, add_inventory, add_lokomotif, add_menu, add_warehouse, adjust_stock, transfer_stock
from modules.logger import log_inventory, log_warehouse, log_employee_action, log_sale, log_service
from modules.utils import format_rupiah, KATEGORI_LIST

app = Flask(__name__)
app.secret_key = "rahasia_super"   # penting untuk session

# ---------------- START & LOGIN ----------------
# simulasi (dummy)
dummy_users = {
    "admin": {"password": "123", "role": "admin"},
    "kasir": {"password": "222", "role": "kasir"},
    "gudang": {"password": "333", "role": "gudang"}}

@app.route("/")
def start_menu():
    return render_template("start.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # cek dummy dulu
        if username in dummy_users and dummy_users[username]["password"] == password:
            session["current_user"] = username
            session["current_role"] = dummy_users[username]["role"]

        # kalau tidak ada di dummy, cek ke users dari seed
        elif username in users and users[username]["password"] == password:
            session["current_user"] = username
            session["current_role"] = users[username]["role"]

        else:
            return render_template("login.html", error="Login gagal")

        # redirect sesuai role
        role = session["current_role"]
        if role == "admin":
            return redirect(url_for("dashboard_admin"))
        elif role == "kasir":
            return redirect(url_for("dashboard_kasir"))
        elif role == "service":
            return redirect(url_for("dashboard_service"))
        elif role == "rental":
            return redirect(url_for("dashboard_rental"))
        elif role == "dapur":
            return redirect(url_for("dashboard_dapur"))
        elif role == "gudang":
            return redirect(url_for("dashboard_gudang"))
        else:
            return redirect(url_for("dashboard"))

    return render_template("login.html")

# decorator login_required
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "current_user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

# decorator roles_required
def roles_required(allowed_roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "current_user" not in session:
                return redirect(url_for("login"))
            if session.get("current_role") not in allowed_roles:
                return "Akses ditolak"
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("start_menu"))

# ------------------ DASHBOARD -------------------- */
@app.route("/dashboard")
@login_required
def dashboard():
    if "current_role" not in session:
        return redirect(url_for("login"))
    role = session["current_role"]
    return render_template("dashboard.html", mode="role", role=role)

@app.route("/dashboard/admin")
@roles_required(["admin"])
def dashboard_admin():
    low_inventory = [
        {
            "name": it.name,
            "total": it.total_stock(),
            "warehouses": [w.name for w in store.warehouses.values() if it.item_id in w.stock]
        }
        for it in store.inventory.values() if it.total_stock() < 5
    ]
    low_menu = [m for m in store.menu.values() if m.stock < 5]

    total_sales   = sum(s.total for s in store.sales.values())
    total_service = sum(r.total_fee for r in store.services)
    total_food    = sum(o.total for o in store.food_orders)
    total_rental  = sum(r.total_fee for r in store.rentals)
    grand_total   = total_sales + total_service + total_food + total_rental

    summary = {
        "sales": (len(store.sales), total_sales),
        "service": (len(store.services), total_service),
        "food": (len(store.food_orders), total_food),
        "rental": (len(store.rentals), total_rental),
        "grand_total": grand_total
    }

    laporan = []
    for emp_id, emp in store.employees.items():
        username = "-"
        role_akun = "-"
        for uname, udata in users.items():
            if udata["employee_id"] == emp_id:
                username = uname
                role_akun = udata.get("role","-")
                break
        laporan.append({
            "id": emp.id,
            "name": emp.name,
            "role": emp.role,
            "username": username,
            "role_akun": role_akun
        })

    counter = {}
    for s in store.sales.values():
        for i, q in s.items:
            it = store.inventory.get(i)
            key = it.name if it else f"[UNKNOWN:{i}]"
            counter[key] = counter.get(key, 0) + q

    food_count = {}
    for o in store.food_orders:
        for i, q in o.items:
            m = store.menu.get(i)
            key = m.name if m else f"[UNKNOWN:{i}]"
            food_count[key] = food_count.get(key, 0) + q

    parts_summary = {}
    for r in store.services:
        for part in r.parts_used:
            parts_summary[part] = parts_summary.get(part,0)+1

    return render_template("dashboard.html", mode="admin",
                           low_inventory=low_inventory,
                           low_menu=low_menu,
                           summary=summary,
                           laporan=laporan,
                           counter=counter,
                           food_count=food_count,
                           parts_summary=parts_summary,
                           format_rupiah=format_rupiah)

@app.route("/dashboard/kasir")
@roles_required(["kasir"])
def dashboard_kasir():
    total_sales = sum(s.total for s in store.sales.values())
    counter = {}
    for s in store.sales.values():
        for i,q in s.items:
            nm = store.inventory[i].name
            counter[nm] = counter.get(nm,0)+q
    return render_template("dashboard.html", mode="kasir",
                           total_sales=total_sales,
                           sales_count=len(store.sales),
                           counter=counter,
                           format_rupiah=format_rupiah)

@app.route("/dashboard/service")
@roles_required(["service"])
def dashboard_service():
    total_service = sum(r.total_fee for r in store.services)
    lokomotif_count = {}
    for r in store.services:
        lok = store.lokomotif.get(r.lokomotif_id)
        if lok:
            lokomotif_count[lok.name] = lokomotif_count.get(lok.name,0)+1
    return render_template("dashboard.html", mode="service",
                           total_service=total_service,
                           service_count=len(store.services),
                           lokomotif_count=lokomotif_count,
                           lokomotif=store.lokomotif,
                           format_rupiah=format_rupiah)

@app.route("/dashboard/rental")
@roles_required(["rental"])
def dashboard_rental():
    total_rental = sum(r.total_fee for r in store.rentals)
    active = sum(1 for r in store.rentals if r.status=="Berjalan")
    selesai = sum(1 for r in store.rentals if r.status=="Selesai")
    rental_count = {}
    for r in store.rentals:
        lok = store.lokomotif.get(r.lokomotif_id)
        if lok:
            rental_count[lok.name] = rental_count.get(lok.name,0)+1
    return render_template("dashboard.html", mode="rental",
                           total_rental=total_rental,
                           rental_count=len(store.rentals),
                           active=active,
                           selesai=selesai,
                           rental_count_map=rental_count,
                           rentals=store.rentals,
                           lokomotif=store.lokomotif,
                           format_rupiah=format_rupiah)

@app.route("/dashboard/dapur")
@roles_required(["rental"])
def dashboard_dapur():
    total_food = sum(o.total for o in store.food_orders)
    food_count = {}
    for o in store.food_orders:
        for i,q in o.items:
            nm = store.menu[i].name
            food_count[nm] = food_count.get(nm,0)+q
    return render_template("dashboard.html", mode="dapur",
                           total_food=total_food,
                           food_orders=len(store.food_orders),
                           food_count=food_count,
                           format_rupiah=format_rupiah)

@app.route("/dashboard/gudang")
@roles_required(["gudang"])
def dashboard_gudang():
    warehouses_summary = {}
    for wid, wh in store.warehouses.items():
        items = []
        total_gudang = 0
        for item_id, data in wh.stock.items():
            qty = data.get("qty", 0)
            status = data.get("status", "Baik")
            if qty > 0:
                item = store.inventory.get(item_id)
                nama = item.name if item else "Unknown"
                harga = item.price if item else 0
                subtotal = qty * harga
                total_gudang += subtotal
                items.append({
                    "id": item_id,
                    "name": nama,
                    "qty": qty,
                    "price": harga,
                    "status": status,
                    "subtotal": subtotal
                })
        warehouses_summary[wid] = {
            "id": wh.warehouse_id,
            "name": wh.name,
            "address": wh.address,
            "items": items,
            "total": total_gudang
        }
    return render_template("dashboard.html", mode="gudang",
                           warehouses=warehouses_summary,
                           total_warehouses=len(store.warehouses),
                           format_rupiah=format_rupiah)

@app.route("/dashboard/summary")
def dashboard_summary():
    total_sales   = sum(s.total for s in store.sales.values())
    total_service = sum(r.total_fee for r in store.services)
    total_food    = sum(o.total for o in store.food_orders)
    total_rental  = sum(r.total_fee for r in store.rentals)
    grand_total   = total_sales + total_service + total_food + total_rental

    summary = {
        "sales_count": len(store.sales),
        "sales_total": total_sales,
        "service_count": len(store.services),
        "service_total": total_service,
        "food_count": len(store.food_orders),
        "food_total": total_food,
        "rental_count": len(store.rentals),
        "rental_total": total_rental,
        "grand_total": grand_total,
        "inventory_count": len(store.inventory),
        "employee_count": len(store.employees),
        "lokomotif_count": len(store.lokomotif),
        "menu_count": len(store.menu),
        "warehouse_count": len(store.warehouses)}
    return render_template("dashboard.html", mode="summary", summary=summary, format_rupiah=format_rupiah)

@app.route("/dashboard/top")
def dashboard_top():
    # Barang terlaris
    counter = {}
    for s in store.sales.values():
        for i, q in s.items:
            it = store.inventory.get(i)
            key = it.name if it else f"[UNKNOWN:{i}]"
            counter[key] = counter.get(key, 0) + q

    # Lokomotif terlaris
    lokomotif_count = {}
    for r in store.services:
        lok = store.lokomotif.get(r.lokomotif_id)
        if lok:
            lokomotif_count[lok.name] = lokomotif_count.get(lok.name, 0) + 1

    # Menu favorit
    food_count = {}
    for o in store.food_orders:
        for i, q in o.items:
            m = store.menu.get(i)
            key = m.name if m else f"[UNKNOWN:{i}]"
            food_count[key] = food_count.get(key, 0) + q

    return render_template("dashboard.html", mode="top",
                           barang=sorted(counter.items(), key=lambda x: x[1], reverse=True),
                           lokomotif=sorted(lokomotif_count.items(), key=lambda x: x[1], reverse=True),
                           menu=sorted(food_count.items(), key=lambda x: x[1], reverse=True))

# ------------------ ADMIN MODULE ----------------- */
@app.route("/admin/sales", methods=["GET","POST"])
def admin_sales():
    if session.get("current_role") != "admin":
        return "Hanya admin yang boleh menghapus/mengedit transaksi"

    sales_list = list(store.sales.values())

    if request.method == "POST":
        idx = int(request.form["idx"])
        action = request.form["action"]

        if idx < 0 or idx >= len(sales_list):
            return "Nomor tidak valid"

        sale = sales_list[idx]

        if action == "hapus":
            del store.sales[sale.sale_id]
            log_employee_action(session.get("current_user"), session.get("current_role"),
                                "Hapus Transaksi", {"sale_id": sale.sale_id, "reason": "Koreksi admin"})
        elif action == "edit":
            new_payment = request.form.get("payment")
            new_total = request.form.get("total")
            if new_payment:
                sale.payment_method = new_payment
            if new_total and new_total.isdigit():
                sale.total = int(new_total)
            log_employee_action(session.get("current_user"), session.get("current_role"),
                                "Edit Transaksi", {"sale_id": sale.sale_id, "reason": "Perubahan admin"})
        return redirect(url_for("admin_sales"))

    return render_template("admin_sales.html", sales=sales_list, inventory=store.inventory)

@app.route("/admin/rentals", methods=["GET","POST"])
def admin_rentals():
    if session.get("current_role") != "admin":
        return "Hanya admin yang boleh menghapus/mengedit rental"

    rentals = store.rentals

    if request.method == "POST":
        idx = int(request.form["idx"])
        action = request.form["action"]

        if idx < 0 or idx >= len(rentals):
            return "Nomor tidak valid"

        r = rentals[idx]

        if action == "hapus":
            if r.lokomotif_id in store.lokomotif and store.lokomotif[r.lokomotif_id].status == "Disewa":
                store.lokomotif[r.lokomotif_id].status = "Tersedia"
            rentals.remove(r)
            log_employee_action(session.get("current_user"), session.get("current_role"),
                                "Hapus Rental", {"lok_id": r.lokomotif_id, "customer": r.customer, "reason": "Koreksi admin"})
        elif action == "edit":
            new_days = request.form.get("days")
            new_customer = request.form.get("customer")
            if new_days and new_days.isdigit():
                r.days = int(new_days)
                r.total_fee = r.days * store.lokomotif[r.lokomotif_id].rate_per_day
            if new_customer:
                r.customer = new_customer
            log_employee_action(session.get("current_user"), session.get("current_role"),
                                "Edit Rental", {"lok_id": r.lokomotif_id, "new_days": r.days, "new_customer": r.customer, "reason": "Perubahan admin"})
        return redirect(url_for("admin_rentals"))

    return render_template("admin_rentals.html", rentals=rentals, lokomotif=store.lokomotif)

# ---------------- FOOD MODULE -------------------- */
@app.route("/food/menu")
def food_menu():
    return render_template("food.html", mode="menu", menu=store.menu)

@app.route("/food/add", methods=["GET","POST"])
def food_add():
    if request.method == "POST":
        mid = store.gen_id("FOOD")
        name = request.form["name"]
        price = int(request.form["price"])
        stock = int(request.form["stock"])
        store.menu[mid] = MenuItem(mid, name, price, stock)
        # simpan ke file menu.txt
        with open("menu.txt", "a", encoding="utf-8") as f:
            f.write(json.dumps(store.menu[mid].__dict__, ensure_ascii=False) + "\n")

        return redirect(url_for("food_menu"))
    return render_template("food_add.html", mode="add")

@app.route("/food/order", methods=["GET","POST"])
def food_order():
    if request.method == "POST":
        customer_name = request.form["customer"]
        table_number = request.form["table"]
        mids = request.form.getlist("mid")
        qtys = request.form.getlist("qty")

        cart = []
        for mid, q in zip(mids, qtys):
            q = int(q)
            if mid in store.menu and q > 0:
                cart.append((mid, q))

        if not cart:
            return "Keranjang kosong, ulangi pesanan."

        total = sum(store.menu[mid].price * q for mid, q in cart)

        order = FoodOrder(
            items=cart,
            total=total,
            date=datetime.now().strftime("%Y-%m-%d (%H:%M)"),
            waiter=session.get("current_user","anon"),
            customer_name=customer_name,
            table_number=table_number)
        store.food_orders.append(order)

        # kurangi stok
        for mid, qty in cart:
            store.menu[mid].stock -= qty

        # simpan ke file
        with open("food_orders.txt", "a", encoding="utf-8") as f:
            f.write(json.dumps(order.__dict__, ensure_ascii=False) + "\n")

        # integrasi ke penjualan
        sale_id = store.gen_id("SALE")
        sale = Sale(
            sale_id=sale_id,
            items=cart,
            total=total,
            date=order.date,
            cashier=session.get("current_user","anon")
        )
        store.sales[sale_id] = sale
        with open("sales.txt", "a", encoding="utf-8") as f:
            f.write(json.dumps(sale.__dict__, ensure_ascii=False) + "\n")

        return redirect(url_for("food_receipt", idx=len(store.food_orders)-1))

    return render_template("food.html",mode="order", menu=store.menu)

@app.route("/food/receipt/<int:idx>")
def food_receipt(idx):
    if idx < 0 or idx >= len(store.food_orders):
        return "Order tidak ditemukan"
    order = store.food_orders[idx]
    return render_template("food.html",mode="receipt", order=order, menu=store.menu)

@app.route("/food/orders")
def food_orders_history():
    return render_template("food.html", orders=store.food_orders, menu=store.menu)

# ---------------- WAREHOUSE MODULE ---------------- */
@app.route("/warehouse/add", methods=["GET", "POST"])
def warehouse_add():
    if request.method == "POST":
        name = request.form["name"]
        address = request.form["address"]
        add_warehouse(name, address)
        save_warehouses()   # simpan perubahan
        return redirect(url_for("warehouse_list"))
    return render_template("warehouse.html", mode="add")

@app.route("/warehouse/transfer", methods=["GET", "POST"])
def warehouse_transfer():
    if request.method == "POST":
        source_id = request.form["source_id"]
        target_id = request.form["target_id"]
        item_id = request.form["item_id"]
        qty = int(request.form["qty"])
        transfer_stock(source_id, target_id, item_id, qty)
        save_warehouses()   # simpan perubahan
        return redirect(url_for("warehouse_list"))
    return render_template("warehouse.html", mode="transfer", warehouses=store.warehouses, inventory=store.inventory)

@app.route("/warehouse/delete/<wid>", methods=["POST"])
def warehouse_delete(wid):
    if wid in store.warehouses:
        del store.warehouses[wid]
        save_warehouses()   # simpan perubahan
        return redirect(url_for("warehouse_list"))
    return "Warehouse tidak ditemukan"

# ---------------- RENTAL MODULE ------------------ */
@app.route("/rental/list")
def rental_list():
    return render_template("rental_list.html", rentals=store.rentals)

@app.route("/rental/start/<lok_id>", methods=["GET","POST"])
def rental_start(lok_id):
    lok = store.lokomotif.get(lok_id)
    if not lok:
        return "Lokomotif tidak ditemukan"

    if request.method == "POST":
        customer = request.form["customer"]
        days = int(request.form["days"])
        rate = lok.rate_per_day
        total = days * rate

        rental_id = store.gen_id("REN")
        store.rentals[rental_id] = {
            "id": rental_id,
            "lokomotif": lok.name,
            "customer": customer,
            "days": days,
            "rate": rate,
            "total": total,
            "status": "Berjalan"
        }
        lok.status = "Disewa"

        return redirect(url_for("rental_list"))

    return render_template("rental_start.html", lok=lok)

@app.route("/rental/admin", methods=["GET","POST"])
def rental_admin():
    rentals = store.rentals

    if request.method == "POST":
        rid = request.form["rid"]
        action = request.form["action"]
        r = rentals.get(rid)

        if not r:
            return "Rental tidak ditemukan"

        if action == "hapus":
            # reset status lokomotif
            for lok in store.lokomotif.values():
                if lok.name == r["lokomotif"]:
                    lok.status = "Tersedia"
            del rentals[rid]

        elif action == "edit":
            new_days = request.form.get("days")
            new_customer = request.form.get("customer")
            if new_days and new_days.isdigit():
                r["days"] = int(new_days)
                r["total"] = r["days"] * r["rate"]
            if new_customer:
                r["customer"] = new_customer

        return redirect(url_for("rental_admin"))

    return render_template("admin_rentals.html", rentals=rentals, lokomotif=store.lokomotif)

# ---------------- SERVICE MODULE ----------------- */
@app.route("/service/inventory")
def service_inventory():
    items = [it for it in store.inventory.values() if it.status in ["Siap Jual","Pending"]]
    return render_template("service.html", mode="inventory", inventory=items, warehouses=store.warehouses)

@app.route("/service/start/<lok_id>", methods=["GET","POST"])
def service_start(lok_id):
    lok = store.lokomotif.get(lok_id)
    if not lok:
        return "Lokomotif tidak ditemukan"

    if request.method == "POST":
        customer = request.form["customer"]
        days = int(request.form["days"])
        parts = request.form.getlist("parts")

        parts_cost = sum(store.inventory[p].price for p in parts if p in store.inventory)
        jasa = lok.rate_per_day * days
        total_fee = jasa + parts_cost
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)

        record = ServiceRecord(
            service_id=store.gen_id("SRV"),
            lokomotif_id=lok.id,
            customer=customer,
            service_type=lok.service_type,
            days=days,
            parts_used=[store.inventory[p].name for p in parts],
            parts_cost=parts_cost,
            total_fee=total_fee,
            start_date=start_date.strftime("%Y-%m-%d (%H:%M)"),
            end_date=end_date.strftime("%Y-%m-%d (%H:%M)"),
            officer=session.get("current_user","anon"),
            status="Diservis")
        store.services.append(record)
        lok.status = "Diservis"

        log_service("Mulai Service", record)
        log_employee_action(session.get("current_user","anon"), session.get("current_role","service"),
            "Mulai Service", {"lok_id": lok.id, "customer": customer, "days": days, "total_fee": total_fee})

        return redirect(url_for("service_receipt", idx=len(store.services)-1))

    items = [it for it in store.inventory.values() if it.status in ["Siap Jual","Pending"]]
    return render_template("service.html", mode="start", lok=lok, inventory=items)

@app.route("/service/waiting")
def service_waiting():
    try:
        with open("waiting_services.txt", "r", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f.readlines()]
    except FileNotFoundError:
        lines = []
    return render_template("service.html", mode="waiting", waiting=lines)

@app.route("/service/notifications")
def service_notifications():
    try:
        with open("servis_notifications.txt", "r", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f.readlines()]
    except FileNotFoundError:
        lines = []
    return render_template("service.html", mode="notifications", notifications=lines)

@app.route("/service/receipt/<int:idx>")
def service_receipt(idx):
    if idx < 0 or idx >= len(store.services):
        return "Record tidak ditemukan"
    rec = store.services[idx]
    jasa = store.lokomotif[rec.lokomotif_id].rate_per_day * rec.days if rec.lokomotif_id in store.lokomotif else 0
    return render_template("service.html", mode="receipt", rec=rec, jasa=jasa)

# ----------------- SALES MODULE ------------------ */
# 📌 Stok siap jual untuk penjualan
@app.route("/sales/stock")
def sales_stock():
    ready_items = [it for it in store.inventory.values() if it.status == "Siap Jual" and it.confirmed_stock > 0]
    return render_template("sales.html", mode="stock", inventory=ready_items, format_rupiah=format_rupiah)

# 📌 Transaksi penjualan
@app.route("/sales/transaction", methods=["GET","POST"])
def sales_transaction():
    if request.method == "POST":
        cashier = session.get("current_user", "anon")
        warehouse_id = request.form["warehouse"]
        items = request.form.getlist("items")
        qtys = request.form.getlist("qty")
        payment = request.form["payment"]

        sale_id = store.gen_id("SALE")
        total = 0
        sale_items = []

        for item_id, qty in zip(items, qtys):
            qty = int(qty)
            item = store.inventory.get(item_id)
            if item and qty > 0 and item.status == "Siap Jual" and item.confirmed_stock >= qty:
                total += item.price * qty
                sale_items.append((item_id, qty))
                # kurangi stok di gudang
                if warehouse_id in store.warehouses:
                    wh = store.warehouses[warehouse_id]
                    wh.stock[item_id]["qty"] = wh.stock[item_id].get("qty", 0) - qty
                item.confirmed_stock -= qty
            else:
                return f"Stok tidak mencukupi untuk {item.name if item else item_id}"

        sale = {
            "sale_id": sale_id,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "cashier": cashier,
            "items": sale_items,
            "total": total,
            "payment_method": payment,
            "warehouse_id": warehouse_id
        }
        store.sales[sale_id] = sale

        # simpan ke file sales.txt
        with open("sales.txt", "a", encoding="utf-8") as f:
            f.write(json.dumps(sale, ensure_ascii=False) + "\n")

        # catat log
        log_sale("Penjualan", sale_id, total, {"items": sale_items, "payment": payment, "warehouse": warehouse_id})
        log_employee_action(cashier, session.get("current_role","kasir"), "Transaksi Penjualan",
            {"items": sale_items, "total": total, "payment": payment, "warehouse": warehouse_id})

        return redirect(url_for("sales_list"))

    # hanya tampilkan ready stock di form transaksi
    ready_items = [it for it in store.inventory.values() if it.status == "Siap Jual" and it.confirmed_stock > 0]
    return render_template("sales.html", mode="transaction", inventory=ready_items, warehouses=store.warehouses, format_rupiah=format_rupiah)

# 📌 Daftar penjualan
@app.route("/sales/list")
def sales_list():
    return render_template("sales.html", mode="list", sales=store.sales.values(), inventory=store.inventory, format_rupiah=format_rupiah)

# 📌 Riwayat penjualan semua
@app.route("/sales/history")
def sales_history():
    return render_template("sales.html", mode="history", sales=store.sales.values(), inventory=store.inventory, format_rupiah=format_rupiah)

# 📌 Riwayat penjualan oleh user saat ini
@app.route("/sales/myhistory")
def sales_myhistory():
    current_user = session.get("current_user", "anon")
    my_sales = [s for s in store.sales.values() if s["cashier"] == current_user]
    return render_template("sales.html", mode="myhistory", sales=my_sales, inventory=store.inventory, format_rupiah=format_rupiah)

# 📌 Nota penjualan
@app.route("/sales/receipt/<sale_id>")
def sales_receipt(sale_id):
    sale = store.sales.get(sale_id)
    if not sale:
        return "Transaksi tidak ditemukan"
    return render_template("sales.html", mode="receipt", sale=sale, inventory=store.inventory, format_rupiah=format_rupiah)

# 📌 Log penjualan
@app.route("/logs/sales")
def logs_sales():
    try:
        with open("sales_log.txt", "r", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f.readlines()]
    except FileNotFoundError:
        lines = []
    return render_template("sales.html", mode="logs", logs=lines, inventory=store.inventory, format_rupiah=format_rupiah)

# ---------------- ACCOUNT MODULE ------------------ */
@app.route("/account/register", methods=["GET","POST"])
def account_register():
    if request.method == "POST":
        username = request.form["username"].lower()
        password = request.form["password"]
        role = request.form["role"]

        if username in users:
            return "Username sudah terdaftar"

        users[username] = {
            "password": password,
            "role": role,
            "status": "Aktif",
            "employee_id": None,
            "last_login": "-"
        }
        save_users()
        return redirect(url_for("account_list"))

    # gunakan mode add/register
    return render_template("account.html", mode="add", roles=["admin","kasir","pembeli"], employees=store.employees)

@app.route("/account/add", methods=["GET","POST"])
def account_add():
    if request.method == "POST":
        username = request.form["username"].lower()
        password = request.form["password"]
        role = request.form["role"]
        emp_id = request.form.get("employee")

        if username in users:
            return "Username sudah ada"

        users[username] = {
            "password": password,
            "role": role,
            "status": "Aktif",
            "employee_id": emp_id,
            "last_login": "-"
        }
        save_users()
        return redirect(url_for("account_list"))

    return render_template("account.html", mode="add", roles=["admin","kasir","pembeli"], employees=store.employees)

@app.route("/account/role/<username>", methods=["GET","POST"])
def account_role(username):
    if username not in users:
        return "User tidak ditemukan"

    if request.method == "POST":
        new_role = request.form["role"]
        users[username]["role"] = new_role
        save_users()
        return redirect(url_for("account_list"))

    return render_template("account.html", mode="role", username=username, current_role=users[username]["role"])

@app.route("/account/delete/<username>", methods=["POST"])
def account_delete(username):
    if username in users:
        del users[username]
        save_users()
        return redirect(url_for("account_list"))
    return "User tidak ditemukan"

@app.route("/account/reset/<username>", methods=["POST"])
def account_reset(username):
    if username not in users:
        return "User tidak ditemukan"

    temp_pass = str(random.randint(100000,999999))
    users[username]["password"] = temp_pass
    users[username]["temporary"] = True
    save_users()
    return f"Password user '{username}' direset ke sementara: {temp_pass}"

@app.route("/account/list")
def account_list():
    return render_template("account.html", mode="list", users=users, employees=store.employees)

@app.route("/account/profile/<username>")
def account_profile(username):
    if username not in users:
        return "User tidak ditemukan"
    acc = users[username]
    emp = store.employees.get(acc.get("employee_id"))
    return render_template("account.html", mode="profile", username=username, acc=acc, emp=emp)

@app.route("/account/edit/<username>", methods=["GET","POST"])
def account_edit(username):
    if username not in users:
        return "User tidak ditemukan"
    acc = users[username]

    if request.method == "POST":
        acc["status"] = request.form["status"]
        emp_id = request.form.get("employee_id")
        acc["employee_id"] = emp_id if emp_id else None
        save_users()
        return redirect(url_for("account_list"))

    return render_template("account.html", mode="edit", username=username, acc=acc, employees=store.employees)

@app.route("/account/search", methods=["GET","POST"])
def account_search():
    results = {}
    if request.method == "POST":
        keyword = request.form["keyword"].lower()
        results = {u: acc for u, acc in users.items() if keyword in u.lower() or keyword in acc["role"].lower()}
    return render_template("account.html", mode="search", results=results)

# ---------------- EMPLOYEE MODULE ---------------- */
@app.route("/employee/list")
def employee_list():
    return render_template("employee.html", mode="list", employees=store.employees)

@app.route("/employee/add", methods=["GET","POST"])
def employee_add():
    if request.method == "POST":
        name = request.form["name"]
        role = request.form["role"]
        address = request.form["address"]
        phone = request.form["phone"]
        status = request.form["status"]

        emp_id = add_employee(name, role, address, phone, silent=True)
        store.employees[emp_id].status = status
        save_employees()
        return redirect(url_for("employee_list"))

    return render_template("employee.html", mode="add", roles=["Admin","Kasir","Service","Rental","Dapur","Gudang"])

@app.route("/employee/edit/<emp_id>", methods=["GET","POST"])
def employee_edit(emp_id):
    emp = store.employees.get(emp_id)
    if not emp:
        return "Karyawan tidak ditemukan"

    if request.method == "POST":
        emp.name = request.form["name"]
        emp.role = request.form["role"]
        emp.address = request.form["address"]
        emp.phone = request.form["phone"]
        emp.status = request.form["status"]
        save_employees()
        return redirect(url_for("employee_list"))

    return render_template("employee.html", mode="edit", emp=emp, roles=["Admin","Kasir","Service","Rental","Dapur","Gudang"])

@app.route("/employee/delete/<emp_id>", methods=["POST"])
def employee_delete(emp_id):
    if emp_id in store.employees:
        del store.employees[emp_id]
        save_employees()
        return redirect(url_for("employee_list"))
    return "Karyawan tidak ditemukan"

# ---------------- INVENTORY MODULE ---------------- */
@app.route("/inventory/list")
def inventory_list():
    return render_template("inventory.html", mode="list",
                           inventory=store.inventory.values(),
                           warehouses=store.warehouses)

@app.route("/inventory/add", methods=["GET","POST"])
def inventory_add():
    if request.method == "POST":
        name = request.form["name"]
        price = int(request.form["price"])
        category = request.form["category"]
        stok = int(request.form["stok"])

        item = add_inventory(name, price, category, stok)
        if item:
            log_inventory("Tambah Barang", item)
            return redirect(url_for("inventory_list"))
        else:
            return "Barang dengan nama ini sudah ada"

    return render_template("inventory.html", mode="add", categories=["Suku Cadang","Peralatan","Bahan Bakar"])

@app.route("/inventory/transfer", methods=["GET","POST"])
def inventory_transfer():
    if request.method == "POST":
        item_id = request.form["item_id"]
        from_wh = request.form["from_wh"]
        to_wh = request.form["to_wh"]
        qty = int(request.form["qty"])

        transfer_stock(item_id, from_wh, to_wh, qty)
        log_warehouse("Transfer Stok", item_id, from_wh=from_wh, to_wh=to_wh, qty=qty)
        return redirect(url_for("inventory_list"))

    return render_template("inventory.html", mode="transfer", inventory=store.inventory.values(), warehouses=store.warehouses)

@app.route("/inventory/adjust", methods=["GET","POST"])
def inventory_adjust():
    if request.method == "POST":
        item_id = request.form["item_id"]
        warehouse_id = request.form["warehouse_id"]
        delta = int(request.form["delta"])
        adjust_stock(item_id, warehouse_id, delta)
        return redirect(url_for("inventory_list"))
    return render_template("inventory.html", mode="adjust", inventory=store.inventory.values(), warehouses=store.warehouses)

@app.route("/logs/inventory")
def logs_inventory():
    try:
        with open("inventory_log.txt", "r", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f.readlines()]
    except FileNotFoundError:
        lines = []
    return render_template("inventory.html", mode="logs", logs=lines)

@app.route("/inventory/review")
def inventory_review():
    try:
        with open("inventory_requests.txt", "r", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f.readlines()]
    except FileNotFoundError:
        lines = []
    return render_template("inventory.html", mode="review", requests=lines, inventory=store.inventory)

@app.route("/inventory/history")
def inventory_history():
    try:
        with open("inventory_log.txt", "r", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f.readlines()]
    except FileNotFoundError:
        lines = []
    return render_template("inventory.html", mode="history", logs=lines, kategori_list=KATEGORI_LIST)

@app.route("/inventory/ready")
def inventory_ready():
    ready_list = []
    waiting_list = []

    for item in store.inventory.values():
        if item.status == "Siap Jual" and item.confirmed_stock > 0:
            ready_list.append(item)
        else:
            total_gudang = sum(
                wh.stock.get(item.item_id, {}).get("qty", 0)
                for wh in store.warehouses.values()
            )
            if total_gudang > 0 and item.status != "Siap Jual":
                waiting_list.append((item.item_id, item.name, total_gudang))

    return render_template("inventory.html", mode="ready", ready=ready_list, waiting=waiting_list, warehouses=store.warehouses)

# -------------------- LAPORAN ---------------------
@app.route("/laporan/<tipe>")
def laporan(tipe):
    data = []
    title = ""

    if tipe == "transaksi":
        title = "Laporan Transaksi Penjualan"
        for s in store.sales.values():
            data.append({
                "id": s.sale_id,
                "tanggal": s.date,
                "kasir": s.cashier,
                "items": [(store.inventory[i].name if i in store.inventory else i, q) for i,q in s.items],
                "total": s.total,
                "payment": s.payment_method or "-"
            })

    elif tipe == "rental":
        title = "Laporan Rental Lokomotif"
        for rid, r in store.rentals.items():
            data.append({
                "id": rid,
                "lokomotif": r["lokomotif"],
                "customer": r["customer"],
                "days": r["days"],
                "total": r["total"],
                "status": r["status"]
            })

    elif tipe == "karyawan":
        title = "Laporan Karyawan"
        for eid, emp in store.employees.items():
            data.append({
                "id": eid,
                "name": emp.name,
                "role": emp.role,
                "address": emp.address,
                "phone": emp.phone,
                "status": emp.status
            })

    elif tipe == "gudang":
        title = "Laporan Gudang"
        for wid, wh in store.warehouses.items():
            total = 0
            for item_id, data_item in wh.stock.items():
                qty = data_item.get("qty",0)
                item = store.inventory.get(item_id)
                harga = item.price if item else 0
                total += qty * harga
            data.append({
                "id": wid,
                "name": wh.name,
                "address": wh.address,
                "total": total
            })

    else:
        return "Jenis laporan tidak dikenal"

    return render_template("laporan.html", tipe=tipe, title=title, data=data)

# ------------------- ENTRY POINT ------------------
if __name__ == "__main__":
    seed_data()   # isi data awal
    app.run(debug=True)
