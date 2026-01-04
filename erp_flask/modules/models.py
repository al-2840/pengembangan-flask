from dataclasses import dataclass

# === Employee ===
@dataclass
class Employee:
    emp_id: str
    name: str
    role: str
    status: str = "Aktif"

# === Lokomotif ===
@dataclass
class Lokomotif:
    id: str
    name: str
    rate_per_day: int
    service_type: str = "Umum"
    status: str = "Tersedia"

# === MenuItem (modul Food) ===
@dataclass
class MenuItem:
    item_id: str
    name: str
    price: int
    stock: int

# === Sale (modul Sales) ===
@dataclass
class Sale:
    sale_id: str
    items: list  # list of (item_id, qty)
    total: int
    date: str
    cashier: str
    payment_method: str = "Cash"
    warehouse_id: str = None

# === ServiceRecord (modul Service) ===
@dataclass
class ServiceRecord:
    service_id: str
    lokomotif_id: str
    customer: str
    service_type: str
    days: int
    parts_used: list  # list of item names
    parts_cost: int
    total_fee: int
    start_date: str
    end_date: str
    officer: str
    status: str = "Diservis"

# === FoodOrder (modul Food) ===
@dataclass
class FoodOrder:
    order_id: str
    items: list  # list of (menu_id, qty)
    total: int
    date: str
    waiter: str
    customer_name: str
    table_number: str

# === InventoryItem (modul Sales/Service) ===
@dataclass
class InventoryItem:
    item_id: str
    name: str
    category: str
    price: int
    confirmed_stock: int
    status: str = "Siap Jual"

# === Warehouse (modul Sales) ===
@dataclass
class Warehouse:
    wid: str
    name: str
    stock: dict  # {item_id: {"qty": int}}

# === RentalRecord (modul Rental) ===
@dataclass
class RentalRecord:
    rental_id: str
    lokomotif_id: str
    customer: str
    days: int
    total_fee: int
    start_date: str
    end_date: str
    officer: str