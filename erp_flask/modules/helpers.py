from modules.store import store, users
from modules.models import MenuItem, Warehouse
from modules.logger import log_warehouse, log_employee_action
from modules.utils import format_rupiah, input_int
from datetime import datetime
import json
from modules.store import store, users, save_users
from modules.models import InventoryItem, Employee, Lokomotif

current_user = "system"   # default, nanti diisi dari session Flask
current_role = "admin"
current_user = None
current_role = None

def add_menu(name: str, stock: int, price: int, silent=False):
    for menu in store.menu.values():
        if menu.name.lower() == name.lower():
            if not silent:
                print("Menu dengan nama ini sudah ada")
            return
    menu_id = store.gen_id("MEN")
    store.menu[menu_id] = MenuItem(menu_id, name, stock, price)
    if not silent:
        print(f"Menu {name} ditambahkan dengan ID {menu_id}, stok {stock}")

def add_warehouse(name: str, address: str, silent=False):
    for w in store.warehouses.values():
        if w.name.lower() == name.lower():
            print(f"Gudang dengan nama '{name}' sudah ada (ID: {w.warehouse_id})")
            return None
    wid = f"W{len(store.warehouses) + 1:03}"
    store.warehouses[wid] = Warehouse(wid, name, address)
    log_warehouse("Tambah Gudang", item_id="N/A", extra={"id": wid, "name": name, "address": address})
    if not silent:
        print(f"Gudang {name} ditambahkan dengan ID {wid}")
    return store.warehouses[wid]

def hapus_edit_transaksi():
    if current_role != "admin":
        print("Hanya admin yang boleh menghapus/mengedit transaksi")
        return
    if not store.sales:
        print("Belum ada transaksi penjualan")
        return
    # logika hapus/edit transaksi seperti di CLI
    # (bisa diadaptasi ke Flask route untuk tampilkan tabel HTML + form edit)

def hapus_edit_rental():
    if current_role != "admin":
        print("Hanya admin yang boleh menghapus/mengedit rental")
        return
    if not store.rentals:
        print("Belum ada transaksi rental")
        return
    # logika hapus/edit rental seperti di CLI
    # (bisa diadaptasi ke Flask route untuk tampilkan tabel HTML + form edit)

def add_inventory(name: str, price: int, category: str = "Umum", stok_awal: int = 0, silent=False):
    for it in store.inventory.values():
        if it.name.lower() == name.lower():
            if not silent:
                print("Barang dengan nama ini sudah ada")
            return None
    item_id = store.gen_id("INV")
    item = InventoryItem(item_id, name, price, category)
    item.confirmed_stock = stok_awal
    store.inventory[item_id] = item

    record = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "user": current_user if not silent else "system",
        "item_id": item_id,
        "name": name,
        "jumlah": item.confirmed_stock,
        "harga": price,
        "kategori": str(category),
        "status": "Pending"
    }
    with open("inventory_log.txt", "a") as f:
        f.write(json.dumps(record) + "\n")

    pusat = store.warehouses.get("Pusat")
    if pusat:
        pusat.stock[item_id] = pusat.stock.get(item_id, 0) + stok_awal
    return item

def edit_inventory(item_id: str, new_name=None, new_price=None, new_category=None, new_confirmed_stock=None, delete=False, reason=None, note=None):
    if item_id not in store.inventory:
        print("Barang tidak ditemukan")
        return
    item = store.inventory[item_id]
    if delete:
        record = {
            "date": datetime.now().strftime("%Y-%m-%d (%H:%M)"),
            "operator": current_user,
            "item_id": item_id,
            "name": item.name,
            "price": item.price,
            "reason": reason or "Tidak ada alasan",
            "note": note or ""
        }
        with open("inventory_deletions.txt", "a") as f:
            f.write(json.dumps(record) + "\n")
        item.stock_by_warehouse.clear()
        del store.inventory[item_id]
        return
    changes = {}
    if new_name:
        changes["name"] = (item.name, new_name)
        item.name = new_name
    if new_price is not None:
        changes["price"] = (item.price, new_price)
        item.price = new_price
    if new_category:
        changes["category"] = (item.category, new_category)
        item.category = new_category
    if new_confirmed_stock is not None:
        changes["confirmed_stock"] = (item.confirmed_stock, new_confirmed_stock)
        item.confirmed_stock = new_confirmed_stock
    if changes:
        record = {
            "date": datetime.now().strftime("%Y-%m-%d (%H:%M)"),
            "operator": current_user,
            "item_id": item_id,
            "name": item.name,
            "changes": changes
        }
        with open("inventory_log.txt", "a") as f:
            f.write(json.dumps(record) + "\n")

def add_employee(name: str, role: str, address="", phone="", status="Aktif", silent=False):
    for emp in store.employees.values():
        if emp.name.lower() == name.lower():
            return None
    emp_id = store.gen_id("EMP")
    store.employees[emp_id] = Employee(emp_id, name, role, address, phone)
    store.employees[emp_id].status = status
    username = name.lower().replace(" ", "")
    password = emp_id
    users[username] = {
        "password": password,
        "employee_id": emp_id,
        "role": role,
        "status": status,
        "last_login": "-"
    }
    save_users()
    return emp_id

def add_lokomotif(name: str, service_type: str, rate_per_day: int, silent=False):
    for lok in store.lokomotif.values():
        if lok.name.lower() == name.lower():
            return
    lok_id = store.gen_id("LOK")
    store.lokomotif[lok_id] = Lokomotif(
        id=lok_id,
        name=name,
        service_type=service_type,
        rate_per_day=rate_per_day,
        status="Tersedia"
    )
    return store.lokomotif[lok_id]

def find_item(query: str, warehouse_id: str = None):
    keywords = [q.strip().lower() for q in query.split(",") if q.strip()]
    results = []
    for kw in keywords:
        if kw.upper() in store.inventory:
            item = store.inventory[kw.upper()]
            if warehouse_id:
                wh = store.warehouses.get(warehouse_id)
                if wh and item.item_id in wh.stock:
                    results.append(item)
            else:
                results.append(item)
            continue
        for item in store.inventory.values():
            if item.name.lower() == kw or (kw and kw in item.name.lower()):
                if warehouse_id:
                    wh = store.warehouses.get(warehouse_id)
                    if wh and item.item_id in wh.stock:
                        results.append(item)
                else:
                    results.append(item)
                break
    if len(results) == 1:
        return results[0]
    return results if results else None

def find_warehouse(query: str):
    q = query.strip().lower()
    for wh in store.warehouses.values():
        if wh.warehouse_id.lower() == q or wh.name.lower() == q or q in wh.name.lower():
            return wh
    return None

def adjust_stock(item_id: str, warehouse_id: str, delta: int, silent=False):
    if item_id not in store.inventory or warehouse_id not in store.warehouses:
        return
    item = store.inventory[item_id]
    current = item.stock_by_warehouse.get(warehouse_id, 0)
    new_stock = current + delta
    if new_stock < 0:
        return
    item.stock_by_warehouse[warehouse_id] = new_stock
    if not silent:
        wh_name = store.warehouses[warehouse_id].name
        print(f"Stok {item.name} di {wh_name} sekarang {new_stock}")

def transfer_stock(item_id: str, from_wh: str, to_wh: str, qty: int):
    if item_id not in store.inventory:
        return
    if from_wh not in store.warehouses or to_wh not in store.warehouses:
        return
    if from_wh == to_wh:
        return
    item = store.inventory[item_id]
    current_stock = item.stock_by_warehouse.get(from_wh, 0)
    if current_stock < qty:
        return
    item.stock_by_warehouse[from_wh] = current_stock - qty
    item.stock_by_warehouse[to_wh] = item.stock_by_warehouse.get(to_wh, 0) + qty
    log_warehouse("Mutasi Stok", item_id, from_wh=from_wh, to_wh=to_wh, qty=qty)