import sys
import time

# Kategori default
KATEGORI_LIST = {
    "1": "Suku Cadang",
    "2": "Peralatan",
    "3": "Bahan Bakar"
}

def pilih_kategori(prompt="Pilih kategori (1-3): ", return_name=False):
    """
    Di Flask nanti diganti <select> di form.
    Fungsi ini tetap ada untuk kompatibilitas CLI/testing.
    """
    while True:
        print("\n>>> PILIH KATEGORI")
        for key, value in KATEGORI_LIST.items():
            print(f"{key}. {value}")
        pilih = input(prompt).strip()
        if pilih in KATEGORI_LIST:
            return KATEGORI_LIST[pilih] if return_name else pilih
        print("\nPilihan kategori tidak valid")

# Format angka ke Rupiah
def format_rupiah(n: int) -> str:
    s = f"{n:,}".replace(",", ".")
    return f"Rp {s}"

# Input angka dengan validasi (CLI)
def input_int(prompt: str, min_val: int = None, max_val: int = None) -> int:
    while True:
        try:
            v = int(input(prompt).strip())
            if min_val is not None and v < min_val:
                print(f"Masukkan angka minimal {min_val}")
                continue
            if max_val is not None and v > max_val:
                print(f"Masukkan angka maksimal {max_val}")
                continue
            return v
        except ValueError:
            print("Masukkan angka yang valid")

# Input aman (CLI)
def safe_input(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print("Input dibatalkan")
        return ""

# Fungsi tampilan CLI (tidak dipakai di Flask, tapi disimpan)
def head(prompt):
    print(f"\n=== {prompt} ===")
    print_line()

def print_line():
    print("="*40)

def input_menu(title: str, options: dict):
    while True:
        print(f"\n=== {title} ===")
        for key, desc in options.items():
            print(f"{key}. {desc}")
        val = input("Pilih: ").strip()
        if val in options:
            return val
        print(f"Pilihan tidak valid. Pilih {', '.join(options.keys())}")

def pause(duration: float = 0.02, total: int = 20):
    print('Tunggu...')
    for i in range(total + 1):
        percent = int((i / total) * 100)
        bar = "█" * i + " " * (total - i)
        sys.stdout.write(f"\r|{bar}| {percent}%")
        sys.stdout.flush()
        time.sleep(duration)
    print(" - Selesai!")

def kategori_color(kategori):
    if kategori == "Suku Cadang":
        return f"\033[36m{kategori}\033[0m"
    elif kategori == "Peralatan":
        return f"\033[35m{kategori}\033[0m"
    elif kategori == "Bahan Bakar":
        return f"\033[34m{kategori}\033[0m"
    else:
        return kategori