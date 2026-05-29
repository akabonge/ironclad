"""
Tool execution handlers for Ironclad Home Services.
Each function maps to one tool definition and returns a plain dict.
"""
from app.tools.mock_db import (
    get_available_slots,
    create_ticket,
    find_ticket,
    get_quote,
)


def handle_check_availability(service_type: str, preferred_date: str = "") -> dict:
    return get_available_slots(service_type, preferred_date or None)


def handle_book_service_call(name: str, address: str, phone: str, service_type: str,
                              date: str, window: str, issue_description: str = "",
                              is_emergency: bool = False) -> dict:
    # Validate window is still open
    slots_data = get_available_slots(service_type, date)
    available_for_date = next(
        (entry["available_windows"] for entry in slots_data.get("availability", [])
         if entry["date"] == date),
        None,
    )
    if is_emergency:
        # Emergency bypasses normal slot check
        pass
    elif available_for_date is None:
        return {
            "success": False,
            "error": f"No availability on {date} for {service_type}. Check availability first.",
        }
    elif window not in available_for_date:
        return {
            "success": False,
            "error": f"The {window} window on {date} is taken. Available: {available_for_date}.",
        }

    result = create_ticket(name, address, phone, service_type, date, window,
                           issue_description, is_emergency)
    if result.get("success"):
        window_label = "Morning (8 AM–12 PM)" if window == "08:00-12:00" else "Afternoon (12 PM–5 PM)"
        result["message"] = (
            f"Service call booked for {name} — {service_type} on {date}, {window_label}. "
            f"Technician: {result['technician']}. Ticket: {result['ticket_number']}. "
            "We'll call 30 minutes before arrival."
        )
        if is_emergency:
            result["message"] = (
                f"Emergency service request created. Ticket: {result['ticket_number']}. "
                "A dispatcher will call you within 15 minutes. "
                "For immediate help call (540) 412-7800."
            )
    return result


def handle_get_quote(service_type: str) -> dict:
    return get_quote(service_type)


def handle_check_ticket(lookup: str) -> dict:
    results = find_ticket(lookup)
    if not results:
        return {
            "found": False,
            "message": f"No service tickets found for '{lookup}'. Check the name, phone, or ticket number.",
        }
    return {"found": True, "count": len(results), "tickets": results}


def execute_tool(name: str, inputs: dict) -> dict:
    """Dispatch tool call by name."""
    if name == "check_service_availability":
        return handle_check_availability(
            service_type=inputs["service_type"],
            preferred_date=inputs.get("preferred_date", ""),
        )
    if name == "book_service_call":
        return handle_book_service_call(
            name=inputs["name"],
            address=inputs["address"],
            phone=inputs["phone"],
            service_type=inputs["service_type"],
            date=inputs["date"],
            window=inputs["window"],
            issue_description=inputs.get("issue_description", ""),
            is_emergency=inputs.get("is_emergency", False),
        )
    if name == "get_service_quote":
        return handle_get_quote(service_type=inputs["service_type"])
    if name == "check_existing_ticket":
        return handle_check_ticket(lookup=inputs["lookup"])
    return {"error": f"Unknown tool: {name}"}
