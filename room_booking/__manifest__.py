{
    "name": "Room & Equipment Booking",
    "version": "19.0.1.1.7",
    "category": "Operations",
    "summary": "Manage room and equipment reservations",
    "description": """
        Room & Equipment Booking Management System.

        Features:
        - Manage rooms and equipment
        - Configure resource availability
        - Create and manage bookings
        - Prevent overlapping reservations
        - Track booking status
    """,
    "author": "Room Booking Development Team",
    "license": "LGPL-3",
    "depends": [
        "base",
        "mail",
        "resource",
    ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/sequence.xml",
        "views/category_views.xml",
        "views/resource_views.xml",
        "views/availability_views.xml",
        "views/booking_views.xml",
        "views/menu_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "room_booking/static/src/css/room_booking.css",
            "room_booking/static/src/js/supporting_documents.js",
            "room_booking/static/src/js/booking_calendar.js",
            "room_booking/static/src/js/booking_form.js",
            "room_booking/static/src/js/reports.js",
            "room_booking/static/src/xml/reports.xml",
            "room_booking/static/src/css/reports.css",
            "room_booking/static/src/xml/booking_calendar.xml",
        ],
    },
    "application": True,
    "installable": True,
}
