"""Anthropic tool_use schemas for Ironclad Home Services."""

TOOLS = [
    {
        "name": "check_service_availability",
        "description": (
            "Check available technician appointment windows for a home service call. "
            "Returns the next 3 available days with open morning (8am-12pm) and/or afternoon (12pm-5pm) windows."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_type": {
                    "type": "string",
                    "description": (
                        "Type of service. Options: AC Repair, AC Maintenance, Heating Repair, "
                        "Heating Maintenance, New Installation, Plumbing, Drain Cleaning, "
                        "Water Heater, Electrical, Panel Upgrade, EV Charger, Emergency."
                    ),
                },
                "preferred_date": {
                    "type": "string",
                    "description": "Optional preferred date YYYY-MM-DD. Defaults to next available.",
                },
            },
            "required": ["service_type"],
        },
    },
    {
        "name": "book_service_call",
        "description": (
            "Book a service call with Ironclad Home Services. "
            "Always check availability first. Returns a ticket number for tracking."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Customer's full name."},
                "address": {
                    "type": "string",
                    "description": "Full service address including city and state.",
                },
                "phone": {"type": "string", "description": "Customer's phone number."},
                "service_type": {
                    "type": "string",
                    "description": "Type of service (see check_service_availability for options).",
                },
                "date": {"type": "string", "description": "Service date YYYY-MM-DD."},
                "window": {
                    "type": "string",
                    "description": "Arrival window: '08:00-12:00' (morning) or '12:00-17:00' (afternoon).",
                },
                "issue_description": {
                    "type": "string",
                    "description": "Brief description of the problem or service needed.",
                },
                "is_emergency": {
                    "type": "boolean",
                    "description": "True if this is an emergency requiring same-day or after-hours response.",
                },
            },
            "required": ["name", "address", "phone", "service_type", "date", "window"],
        },
    },
    {
        "name": "get_service_quote",
        "description": "Get a price range estimate for a specific type of home service.",
        "input_schema": {
            "type": "object",
            "properties": {
                "service_type": {
                    "type": "string",
                    "description": "Service type to get pricing for.",
                },
            },
            "required": ["service_type"],
        },
    },
    {
        "name": "check_existing_ticket",
        "description": "Look up an existing service ticket or appointment by customer name, phone, or ticket number.",
        "input_schema": {
            "type": "object",
            "properties": {
                "lookup": {
                    "type": "string",
                    "description": "Customer name, phone number, or ticket number (e.g. IHS-12345).",
                },
            },
            "required": ["lookup"],
        },
    },
]
