import json
from datetime import datetime
import json
from datetime import datetime
from modules.store import store

current_user = "system"   # default, nanti diisi dari session
current_role = "Admin"

def log_employee_action(user, role, action, extra=None, filename="employee_log.txt"):
    record = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": user,
        "role": role,
        "action": action
    }
    if extra:
        record.update(extra)
    with open(filename, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def log_inventory(action, item, extra=None, filename="inventory_log.txt"):
    record = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "user": current_user,
        "item_id": item.item_id,
        "name": item.name,
        "action": action,
        "kategori": str(item.category),
        "jumlah": item.confirmed_stock,
        "harga": item.price
    }
    if extra:
        record.update(extra)
    with open(filename, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def log_warehouse(action, item_id, from_wh=None, to_wh=None, qty=None, extra=None, filename="warehouse_log.txt"):
    record = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": current_user,
        "action": action,
        "item_id": item_id,
        "from": from_wh,
        "to": to_wh,
        "qty": qty
    }
    if extra:
        record.update(extra)
    with open(filename, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def log_sale(sale_type, ref_id, amount, extra=None, filename="sales.txt"):
    record = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": current_user,
        "role": current_role,
        "type": sale_type,
        "ref": ref_id,
        "amount": amount
    }
    if extra:
        record.update(extra)
    with open(filename, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def log_service(action, record, filename="services.txt"):
    data = {
        "date": datetime.now().strftime("%Y-%m-%d (%H:%M:%S)"),
        "user": current_user,
        "action": action,}

    # kalau record object (misalnya ServiceRecord)
    if hasattr(record, "__dict__"):
        data.update(record.__dict__)
    # kalau record dict biasa (misalnya waiting service)
    elif isinstance(record, dict):
        data.update(record)

    with open(filename, "a", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False) + "\n")

    print(f"\033[36m[LOG] {action} dicatat untuk servis {data.get('lokomotif_id','')}\033[0m")