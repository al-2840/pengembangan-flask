from modules.models import (
    Employee, Lokomotif, MenuItem, Sale, ServiceRecord,
    FoodOrder, InventoryItem, Warehouse, RentalRecord
)
import random, string, json

class Store:
    def __init__(self):
        self.warehouses = {}
        self.inventory = {}
        self.employees = {}
        self.lokomotif = {}
        self.menu = {}
        self.sales = {}
        self.services = []
        self.food_orders = {}
        self.rentals = {}

    # === Helper generate ID unik ===
    def gen_id(self, prefix: str) -> str:
        suffix = ''.join(random.choices(string.digits, k=4))
        return f"{prefix}{suffix}"

# Inisialisasi store global
store = Store()

# === Users untuk login ===
users = {}

# === Save Functions ===
def save_users():
    """Simpan users ke file JSON"""
    with open("users.txt", "w", encoding="utf-8") as f:
        f.write(json.dumps(users, ensure_ascii=False, indent=2))

def save_employees():
    """Simpan employees ke file JSON"""
    with open("employees.txt", "w", encoding="utf-8") as f:
        f.write(json.dumps({eid: emp.__dict__ for eid, emp in store.employees.items()}, ensure_ascii=False, indent=2))

def save_inventory():
    """Simpan inventory ke file JSON"""
    with open("inventory.txt", "w", encoding="utf-8") as f:
        f.write(json.dumps({iid: inv.__dict__ for iid, inv in store.inventory.items()}, ensure_ascii=False, indent=2))

def save_warehouses():
    """Simpan warehouses ke file JSON"""
    with open("warehouses.txt", "w", encoding="utf-8") as f:
        f.write(json.dumps(
            {wid: {"wid": wh.wid, "name": wh.name, "stock": wh.stock}
             for wid, wh in store.warehouses.items()},
            ensure_ascii=False,
            indent=2
        ))


# === Helper add_* ===
def add_warehouse(name, address, silent=False):
    wid = store.gen_id("WH")
    wh = Warehouse(wid=wid, name=name, stock={})
    store.warehouses[wid] = wh
    if not silent:
        print(f"Warehouse {name} ditambahkan.")
    return wh

def add_inventory(name, harga, kategori, stok_awal=0, silent=False):
    iid = store.gen_id("INV")
    item = InventoryItem(item_id=iid, name=name, category=kategori, price=harga, confirmed_stock=stok_awal)
    store.inventory[iid] = item
    if not silent:
        print(f"Item {name} ditambahkan.")
    return item

def add_employee(name, role, address, phone, silent=False):
    eid = store.gen_id("EMP")
    emp = Employee(emp_id=eid, name=name, role=role, status="Aktif")
    store.employees[eid] = emp
    if not silent:
        print(f"Employee {name} ditambahkan.")
    return eid

def add_lokomotif(name, service_type, rate_per_day, silent=False):
    lid = store.gen_id("LOK")
    lok = Lokomotif(id=lid, name=name, service_type=service_type, rate_per_day=rate_per_day)
    store.lokomotif[lid] = lok
    if not silent:
        print(f"Lokomotif {name} ditambahkan.")
    return lok

def add_menu(name, price, stock, silent=False):
    mid = store.gen_id("FOOD")
    m = MenuItem(item_id=mid, name=name, price=price, stock=stock)
    store.menu[mid] = m
    if not silent:
        print(f"Menu {name} ditambahkan.")
    return m