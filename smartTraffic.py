"""SmartTraffic - Traffic Violation and Vehicle Monitoring System"""
import csv
import re
from functools import reduce


# ========== A. VEHICLE AND OWNER MANAGEMENT ==========

VEHICLE_FILE = "vehicles.csv"
VIOLATION_FILE = "violations.csv"

VEHICLE_FIELDS = ["reg_no", "category", "model", "owner", "contact", "address"]
VIOLATION_FIELDS = ["vid", "reg_no", "type", "date", "location", "fine", "status"]

CATEGORIES = ("Two-Wheeler", "Four-Wheeler", "Commercial")
FINES = {"Overspeeding": 1000, "Signal Jumping": 500, "Improper Parking": 300,
         "No Helmet/Seatbelt": 500, "Drunk Driving": 10000}


def show_vehicle(v):
    print(f"\n{v['reg_no']} | {v['category']} | {v['model']}")
    print(f"Owner: {v['owner']} | Contact: {v['contact']} | Address: {v['address']}")


def add_vehicle():
    vehicles = load(VEHICLE_FILE)
    reg = ask_reg()
    if find(vehicles, "reg_no", reg):
        print("Vehicle already registered.")
        return
    vehicles.append({
        "reg_no": reg,
        "category": choose("Category:", CATEGORIES),
        "model": ask("Model: "),
        "owner": ask("Owner name: "),
        "contact": ask("Contact number: ", valid_phone, "Enter 10 digits."),
        "address": ask("Address: ")
    })
    save(VEHICLE_FILE, VEHICLE_FIELDS, vehicles)
    print("Vehicle registered.")


def update_vehicle():
    vehicles = load(VEHICLE_FILE)
    vehicle = find(vehicles, "reg_no", ask_reg())
    if vehicle is None:
        print("Vehicle not found.")
        return
    show_vehicle(vehicle)
    print("Press Enter to keep the old value.")
    for field in VEHICLE_FIELDS[1:]:
        if field == "category":
            if input("Change category? (y/n): ").strip().lower() == "y":
                vehicle[field] = choose("Category:", CATEGORIES)
            continue
        new = input(f"New {field}: ").strip()
        if field == "contact" and new and not valid_phone(new):
            print("Invalid number, old one kept.")
        elif new:
            vehicle[field] = new
    save(VEHICLE_FILE, VEHICLE_FIELDS, vehicles)
    print("Vehicle updated.")


def search_vehicle():
    vehicle = find(load(VEHICLE_FILE), "reg_no", ask_reg())
    if vehicle:
        show_vehicle(vehicle)
    else:
        print("Vehicle not found.")


def delete_vehicle():
    vehicles = load(VEHICLE_FILE)
    reg = ask_reg()
    vehicle = find(vehicles, "reg_no", reg)
    if vehicle is None:
        print("Vehicle not found.")
    elif any(v["reg_no"] == reg and v["status"] == "Unpaid"
             for v in load(VIOLATION_FILE)):
        print("Cannot delete: this vehicle has unpaid fines.")
    else:
        vehicles.remove(vehicle)
        save(VEHICLE_FILE, VEHICLE_FIELDS, vehicles)
        print("Vehicle deleted. Its violation history is kept.")


def list_vehicles():
    vehicles = load(VEHICLE_FILE)
    if not vehicles:
        print("No vehicles registered.")
    for category in CATEGORIES:
        for v in filter(lambda x: x["category"] == category, vehicles):
            show_vehicle(v)


# ========== B. VIOLATION AND FINE PROCESSING ==========

def show_violations(rows):
    if not rows:
        print("No records found.")
        return
    for v in rows:
        print(f"{v['vid']} | {v['reg_no']} | {v['type']} | {v['date']} | "
              f"{v['location']} | Rs.{v['fine']} | {v['status']}")


def total_fine(rows):
    return reduce(lambda total, v: total + int(v["fine"]), rows, 0)


def record_violation():
    reg = ask_reg()
    if find(load(VEHICLE_FILE), "reg_no", reg) is None:
        print("Register the vehicle first.")
        return
    violations = load(VIOLATION_FILE)
    numbers = [int(v["vid"][1:]) for v in violations]
    vid = f"V{max(numbers, default=0) + 1:04d}"
    kind = choose("Violation type:", FINES)
    violations.append({
        "vid": vid,
        "reg_no": reg,
        "type": kind,
        "date": ask("Date (YYYY-MM-DD): ", valid_date, "Invalid date."),
        "location": ask("Location: ").title(),
        "fine": FINES[kind],
        "status": "Unpaid"
    })
    save(VIOLATION_FILE, VIOLATION_FIELDS, violations)
    print(f"Recorded. ID: {vid}, Fine: Rs.{FINES[kind]}")


def pay_fine():
    violations = load(VIOLATION_FILE)
    record = find(violations, "vid", ask("Violation ID: ").upper())
    if record is None:
        print("Violation not found.")
    elif record["status"] == "Paid":
        print("Already paid.")
    else:
        record["status"] = "Paid"
        save(VIOLATION_FILE, VIOLATION_FIELDS, violations)
        print(f"Payment of Rs.{record['fine']} recorded.")


def vehicle_history():
    reg = ask_reg()
    rows = [v for v in load(VIOLATION_FILE) if v["reg_no"] == reg]
    show_violations(rows)
    unpaid = filter(lambda v: v["status"] == "Unpaid", rows)
    print(f"Total violations: {len(rows)}")
    print(f"Total fines: Rs.{total_fine(rows)}")
    print(f"Pending: Rs.{total_fine(unpaid)}")


# ========== C. ANALYTICS AND REPORTS ==========

def count_by(rows, key):
    counts = {}
    for row in rows:
        counts[row[key]] = counts.get(row[key], 0) + 1
    return counts


def summary_report():
    rows = load(VIOLATION_FILE)
    paid = [v for v in rows if v["status"] == "Paid"]
    pending = [v for v in rows if v["status"] == "Unpaid"]
    print(f"Total violations: {len(rows)}")
    print(f"Fines collected: Rs.{total_fine(paid)}")
    print(f"Fines pending: Rs.{total_fine(pending)}")

    types = count_by(rows, "type")
    if types:
        highest = max(types.values())
        common = [name for name, n in types.items() if n == highest]
        print(f"Most common: {', '.join(common)} ({highest})")

    print("\nPending payments:")
    show_violations(pending)

    print("\nRepeat offenders:")
    repeats = [(reg, n) for reg, n in count_by(rows, "reg_no").items() if n > 1]
    for reg, n in sorted(repeats, key=lambda pair: pair[1], reverse=True):
        print(f"{reg}: {n} violations")
    if not repeats:
        print("None")


def location_report():
    rows = load(VIOLATION_FILE)
    for place in sorted({v["location"] for v in rows}):   # set = unique places
        here = [v for v in rows if v["location"] == place]
        print(f"\n--- {place}: {len(here)} violation(s) ---")
        show_violations(here)
    if not rows:
        print("No records found.")


# ========== D. DATA MANAGEMENT ==========

def load(filename):
    """Read a CSV file and return a list of dictionaries."""
    try:
        with open(filename, "r", newline="") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def save(filename, fields, rows):
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def ask(message, check=lambda text: text != "", error="This cannot be empty."):
    """Keep asking until check(text) is True (check is a callback)."""
    while True:
        text = input(message).strip()
        if check(text):
            return text
        print(error)


def choose(title, options):
    options = list(options)
    print(title)
    for number, option in enumerate(options, 1):
        print(f"  {number}. {option}")
    valid = [str(n) for n in range(1, len(options) + 1)]
    choice = ask("Enter choice: ", lambda t: t in valid, "Invalid choice.")
    return options[int(choice) - 1]


def valid_reg(text):
    return re.fullmatch(r"[A-Z]{2}\d{2}[A-Z]{1,3}\d{4}", text.upper()) is not None


def valid_phone(text):
    return re.fullmatch(r"\d{10}", text) is not None


def valid_date(text):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return False
    year, month, day = map(int, text.split("-"))
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return 1 <= month <= 12 and 1 <= day <= days[month - 1]


def ask_reg():
    return ask("Registration number (e.g. KA01AB1234): ", valid_reg,
               "Invalid registration number.").upper()


def find(rows, key, value):
    """Return the first row where row[key] == value, else None."""
    for row in rows:
        if row[key] == value:
            return row
    return None


def search_violations():
    key = choose("Search by:", ("reg_no", "vid"))
    value = ask(f"Enter {key}: ").upper()
    show_violations([v for v in load(VIOLATION_FILE) if v[key] == value])


def date_report():
    period = choose("Report type:", ("Daily", "Monthly"))
    if period == "Daily":
        key = ask("Date (YYYY-MM-DD): ", valid_date, "Invalid date.")
    else:
        key = ask("Month (YYYY-MM): ", lambda t: valid_date(t + "-01"),
                  "Invalid month.")
    rows = [v for v in load(VIOLATION_FILE) if v["date"].startswith(key)]
    show_violations(rows)
    print(f"Violations: {len(rows)}, Total fines: Rs.{total_fine(rows)}")


def main():
    menu = {
        "Register vehicle": add_vehicle,
        "Update vehicle": update_vehicle,
        "Search vehicle": search_vehicle,
        "Delete vehicle": delete_vehicle,
        "List vehicles by category": list_vehicles,
        "Record violation": record_violation,
        "Pay fine": pay_fine,
        "Search violations": search_violations,
        "Vehicle violation history": vehicle_history,
        "Summary report": summary_report,
        "Location-wise report": location_report,
        "Daily / monthly report": date_report,
        "Exit": None
    }
    while True:
        choice = choose("\n===== SmartTraffic =====", menu)
        if choice == "Exit":
            print("Goodbye!")
            break
        try:
            menu[choice]()
        except (OSError, KeyError, ValueError) as error:
            print("Something went wrong with the data file:", error)


if __name__ == "__main__":
    main()
