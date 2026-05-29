"""
SQLite mock database for Ironclad Home Services.
Technicians, service availability, job tickets, and price guides.
"""
import sqlite3
import random
import string
from datetime import date, datetime, timedelta
from pathlib import Path

_DB_PATH = Path(__file__).parent.parent.parent / "ironclad.db"

# Business hours: Mon-Sat 8am-5pm (emergency 24/7)
_OPEN_DAYS = {0, 1, 2, 3, 4, 5}
_WINDOWS = ["08:00-12:00", "12:00-17:00"]  # Morning / Afternoon arrival windows

_TECHNICIANS = {
    "Marcus Webb": {
        "title": "Lead HVAC Technician",
        "specialties": ["AC Repair", "AC Maintenance", "Heating Repair",
                        "Heating Maintenance", "New Installation"],
        "cert": "EPA 608 Universal, VA HVAC Licensed",
    },
    "Devon Harris": {
        "title": "HVAC and Plumbing Specialist",
        "specialties": ["AC Repair", "Heating Repair", "AC Maintenance",
                        "Heating Maintenance", "Plumbing", "Drain Cleaning",
                        "Water Heater"],
        "cert": "EPA 608 Universal, VA HVAC Licensed, Master Plumber",
    },
    "Luis Ortega": {
        "title": "Electrical and HVAC Technician",
        "specialties": ["Electrical", "AC Repair", "Heating Repair",
                        "Panel Upgrade", "EV Charger"],
        "cert": "EPA 608, VA Journeyman Electrician",
    },
}

_PRICE_GUIDE = {
    "AC Repair": {
        "diagnostic": "$89 (waived with repair)",
        "typical_range": "$150–$600",
        "notes": "Most common repairs: capacitor $150-$300, refrigerant recharge $200-$400, contactor $100-$200.",
    },
    "AC Maintenance": {
        "cost": "$129 per system",
        "notes": "Includes full 21-point inspection, coil cleaning, filter check, and written report.",
    },
    "Heating Repair": {
        "diagnostic": "$89 (waived with repair)",
        "typical_range": "$150–$700",
        "notes": "Ignitor replacement $200-$350, heat exchanger $500-$800, blower motor $300-$600.",
    },
    "Heating Maintenance": {
        "cost": "$129 per system",
        "notes": "Includes furnace safety inspection, CO test, filter replacement, and heat exchanger check.",
    },
    "New Installation": {
        "typical_range": "$5,500–$12,000 installed",
        "notes": "Free in-home estimate. Financing available — 0% for 18 months through GreenSky.",
    },
    "Plumbing": {
        "service_call": "$89",
        "typical_range": "$150–$800 depending on repair",
        "notes": "Includes toilets, faucets, supply lines, shutoff valves.",
    },
    "Drain Cleaning": {
        "typical_range": "$149–$499",
        "notes": "Standard drain $149-$249. Main sewer line with camera inspection $299-$499.",
    },
    "Water Heater": {
        "repair_range": "$150–$400",
        "replacement": "$1,100–$1,600 (50-gal tank) | $2,200–$3,800 (tankless)",
        "notes": "All major brands serviced and installed.",
    },
    "Electrical": {
        "service_call": "$89",
        "typical_range": "$100–$600 depending on work",
        "notes": "Outlets, switches, breakers, fixtures, fans.",
    },
    "Panel Upgrade": {
        "typical_range": "$2,500–$4,500 installed",
        "notes": "200A panel upgrade. Permit pulled and inspected.",
    },
    "EV Charger": {
        "typical_range": "$350–$650 installed",
        "notes": "240V circuit, NEMA 14-50 outlet or hardwired Level 2 charger.",
    },
    "Emergency": {
        "call_rate": "$175 (applied to repair cost)",
        "notes": "24/7 emergency response. Typical response time under 2 hours.",
    },
}

_SERVICE_CATEGORIES = {
    "AC Repair": "hvac",
    "AC Maintenance": "hvac",
    "Heating Repair": "hvac",
    "Heating Maintenance": "hvac",
    "New Installation": "hvac",
    "Plumbing": "plumbing",
    "Drain Cleaning": "plumbing",
    "Water Heater": "plumbing",
    "Electrical": "electrical",
    "Panel Upgrade": "electrical",
    "EV Charger": "electrical",
    "Emergency": "emergency",
}


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _gen_ticket() -> str:
    return "IHS-" + "".join(random.choices(string.digits, k=5))


def _tech_for_service(service_type: str) -> str:
    for tech, info in _TECHNICIANS.items():
        if service_type in info["specialties"]:
            return tech
    return "Marcus Webb"


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS service_tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_number TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            address TEXT NOT NULL,
            phone TEXT NOT NULL,
            service_type TEXT NOT NULL,
            technician TEXT NOT NULL,
            date TEXT NOT NULL,
            window TEXT NOT NULL,
            issue_description TEXT DEFAULT '',
            is_emergency INTEGER DEFAULT 0,
            status TEXT DEFAULT 'scheduled',
            created_at TEXT NOT NULL
        )
    """)
    if cur.execute("SELECT COUNT(*) FROM service_tickets").fetchone()[0] == 0:
        _seed(cur)
    conn.commit()
    conn.close()


def _seed(cur) -> None:
    today = date.today()
    samples = [
        ("Parker, James", "412 Garrisonville Rd, Stafford VA", "540-555-0301",
         "AC Repair", 0, "08:00-12:00", "Unit not cooling — thermostat reads 78 but set to 70", False),
        ("Chen, Michelle", "88 Copper Mill Dr, Stafford VA", "540-555-0312",
         "AC Maintenance", 1, "12:00-17:00", "Annual tune-up", False),
        ("Rivera, Carlos", "1502 Princess Anne St, Fredericksburg VA", "540-555-0323",
         "Water Heater", 1, "08:00-12:00", "No hot water — gas water heater 8 years old", False),
        ("Thompson, Karen", "5600 Plank Rd, Spotsylvania VA", "540-555-0334",
         "Drain Cleaning", 2, "12:00-17:00", "Kitchen sink completely backed up", False),
        ("Williams, Derek", "90 White Oak Rd, King George VA", "540-555-0345",
         "Heating Repair", 3, "08:00-12:00", "Furnace short cycling", False),
    ]
    for name, address, phone, service, day_off, window, desc, emergency in samples:
        d = today + timedelta(days=day_off)
        if d.weekday() not in _OPEN_DAYS:
            d += timedelta(days=1)
        cur.execute("""
            INSERT INTO service_tickets
            (ticket_number, name, address, phone, service_type, technician, date, window,
             issue_description, is_emergency, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (_gen_ticket(), name, address, phone, service, _tech_for_service(service),
              d.isoformat(), window, desc, int(emergency), "scheduled",
              datetime.now().isoformat()))


def get_available_slots(service_type: str, preferred_date: str | None = None) -> dict:
    tech = _tech_for_service(service_type)
    start = date.today() + timedelta(days=1)
    if preferred_date:
        try:
            start = date.fromisoformat(preferred_date)
        except ValueError:
            pass

    conn = get_conn()
    results = []
    d = start
    for _ in range(14):
        if d.weekday() in _OPEN_DAYS:
            booked_windows = {row["window"] for row in conn.execute(
                "SELECT window FROM service_tickets WHERE date = ? AND technician = ? AND status != 'cancelled'",
                (d.isoformat(), tech)
            ).fetchall()}
            open_windows = [w for w in _WINDOWS if w not in booked_windows]
            if open_windows:
                results.append({"date": d.isoformat(), "available_windows": open_windows})
            if len(results) >= 3:
                break
        d += timedelta(days=1)
    conn.close()
    return {
        "service_type": service_type,
        "assigned_technician": tech,
        "availability": results,
        "note": "Emergency service available 24/7. Call (540) 412-7800 for same-day emergencies.",
    }


def create_ticket(name: str, address: str, phone: str, service_type: str,
                   for_date: str, window: str, issue_description: str = "",
                   is_emergency: bool = False) -> dict:
    tech = _tech_for_service(service_type)
    ticket_num = _gen_ticket()
    conn = get_conn()
    try:
        conn.execute("""
            INSERT INTO service_tickets
            (ticket_number, name, address, phone, service_type, technician, date, window,
             issue_description, is_emergency, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ticket_num, name, address, phone, service_type, tech, for_date, window,
              issue_description, int(is_emergency), "scheduled", datetime.now().isoformat()))
        conn.commit()
        return {
            "success": True,
            "ticket_number": ticket_num,
            "service_type": service_type,
            "technician": tech,
            "date": for_date,
            "window": window,
            "name": name,
            "address": address,
        }
    except sqlite3.IntegrityError:
        return {"success": False, "error": "Ticket number collision — please retry."}
    finally:
        conn.close()


def find_ticket(lookup: str) -> list[dict]:
    conn = get_conn()
    rows = conn.execute("""
        SELECT ticket_number, name, address, phone, service_type, technician,
               date, window, issue_description, status
        FROM service_tickets
        WHERE name LIKE ? OR phone LIKE ? OR ticket_number LIKE ?
        ORDER BY date DESC
        LIMIT 5
    """, (f"%{lookup}%", f"%{lookup}%", f"%{lookup}%")).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_quote(service_type: str) -> dict:
    info = _PRICE_GUIDE.get(service_type)
    if not info:
        # Try partial match
        for key, val in _PRICE_GUIDE.items():
            if service_type.lower() in key.lower():
                info = val
                service_type = key
                break
    if not info:
        return {
            "found": False,
            "message": f"No pricing info found for '{service_type}'. Call (540) 412-7800 for a quote.",
        }
    return {"found": True, "service_type": service_type, **info}
