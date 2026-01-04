from datetime import datetime
from modules.models import Employee, Lokomotif, MenuItem, InventoryItem, Warehouse
from modules.store import store, users, save_users, add_warehouse, add_inventory, add_employee, add_lokomotif, add_menu

def seed_data():
    # Tambah gudang
    add_warehouse("Pusat", "Jl. Malang No.1", silent=True)
    add_warehouse("Cabang 1", "Jl. Ahmad Yani No.25", silent=True)
    add_warehouse("Cabang 2", "Jl. Cempaka No.15", silent=True)

    # Ambil object gudang pusat
    pusat = None
    for wh in store.warehouses.values():
        if wh.name.lower() == "pusat":
            pusat = wh
            break

    # Inventaris dengan stok awal
    items = [
        ("Oli Mesin", 75000, "Suku Cadang", 10),
        ("Filter Udara", 120000, "Suku Cadang", 5),
        ("Ban Lokomotif", 1500000, "Suku Cadang", 2),
        ("Kampas Rem", 250000, "Suku Cadang", 8),
        ("Busi", 35000, "Suku Cadang", 20),
        ("Cat Body Merah", 200000, "Peralatan", 3),
        ("Cat Body Biru", 200000, "Peralatan", 4),
        ("Toolkit Mekanik", 500000, "Peralatan", 6),
        ("Dongkrak Hidrolik", 1250000, "Peralatan", 1),
        ("Solar", 10000, "Bahan Bakar", 100),
    ]
    for name, harga, kategori, stok in items:
        item = add_inventory(name, harga, kategori, stok_awal=stok, silent=True)
        if pusat:
            pusat.stock[item.item_id] = {"qty": stok, "status": "Pending"}

    # Karyawan + akun login
    employees = [
        ("Putra", "dapur", "Jl. Merdeka No.1", "08123456789"),
        ("Andi", "kasir", "Jl. Sudirman No.3", "081234598998"),
        ("Budi", "service", "Jl. Ahmad Yani No.5", "08234567890"),
        ("Citra", "admin", "Jl. Pangeran Antasari No.7", "08345678901"),
        ("Putri", "rental", "Jl. Cempaka No.10", "08456789012"),
        ("Eko", "gudang", "Jl. Veteran No.12", "08567890123"),
        ("Fajar", "kasir", "Jl. Gatot Subroto No.15", "08678901234"),
        ("Gina", "service", "Jl. Banjarbaru Raya No.20", "08789012345"),
        ("Hadi", "dapur", "Jl. Panglima Batur No.25", "08890123456"),
        ("Indra", "rental", "Jl. Hasan Basri No.30", "08901234567"),
    ]
    for name, role, address, phone in employees:
        emp_id = add_employee(name, role, address, phone, silent=True)
        username = name.lower()
        if username not in users:
            users[username] = {
                "password": emp_id,        # sementara password = emp_id
                "employee_id": emp_id,
                "role": role,
                "status": "Aktif",
                "last_login": "-"
            }
    save_users()

    # Servis Lokomotif
    loks = [
        ("Unit Mesin A", "Perbaikan Mesin", 350000),
        ("Unit Mesin B", "Overhaul", 450000),
        ("Unit Cat 1", "Pengecatan", 300000),
        ("Unit Mesin C", "Perbaikan Mesin", 375000),
        ("Unit Mesin D", "Overhaul", 600000),
        ("Unit Cat 2", "Pengecatan", 350000),
        ("Unit Mesin E", "Perbaikan Mesin", 400000),
        ("Unit Mesin F", "Overhaul", 500000),
        ("Unit Cat 3", "Pengecatan", 325000),
        ("Unit Mesin G", "Perbaikan Mesin", 420000),
    ]
    for name, service_type, rate in loks:
        add_lokomotif(name, service_type, rate, silent=True)

    # Menu Makanan
    menus = [
        ("Nasi Goreng", 25000, 20),
        ("Mie Ayam", 20000, 25),
        ("Soto Banjar", 30000, 15),
        ("Ayam Bakar", 35000, 20),
        ("Ikan Bakar", 40000, 15),
        ("Es Teh Manis", 5000, 50),
        ("Es Jeruk", 8000, 40),
        ("Kopi Hitam", 10000, 30),
        ("Teh Tarik", 12000, 25),
        ("Jus Alpukat", 15000, 20),
    ]
    for name, price, stock in menus:
        add_menu(name, price, stock, silent=True)