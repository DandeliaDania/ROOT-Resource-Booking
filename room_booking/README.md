# Company Resource Booking for Odoo 19

## Overview

This module provides internal users with room, equipment, vehicle, and service booking management. Booking Administrators maintain categories, resources, availability and approvals; Booking Users create and manage their own permitted bookings.

The module creates no sample categories, resources, availability periods, bookings, or attachments. All operational records must be created through Odoo.

## Main Features

- Dynamic, administrator-managed resource categories
- Room, equipment, vehicle, people, and service resources
- Booking list, form, calendar, and search views
- Requested, Confirmed, Cancelled, and Completed lifecycle
- Resource capacity validation
- Category schedule validation
- Company working-hour and holiday validation
- Vehicle licence attachment validation
- Concurrent conflict protection
- Chatter and activities
- Booking User and Booking Administrator roles
- Multi-company fields and company compatibility checks
- Automated Odoo tests

## Architecture

Models:

- `booking.category`: dynamic resource category definitions
- `booking.resource`: reservable company resources
- Category schedules define weekly hours and breaks.
- `booking.booking`: booking records and lifecycle

The module also reuses Odoo's standard `resource.calendar`, `resource.calendar.attendance`, and `resource.calendar.leaves` models for company working hours and holidays.

## Installation

1. Add `D:\Odoo-Development\custom_addons` to the Odoo addons path.
2. Install or upgrade `room_booking` through Apps.
3. Assign one or more module roles to internal users.

No demo or sample data is loaded by the module.

## Roles

### Booking User

- Read active categories and resources
- Create bookings for themselves
- Read and update their own Requested or Confirmed bookings
- Cancel their own Requested or Confirmed bookings
- Delete only their own Requested bookings

### Booking Administrator

- Confirm and reject requested bookings
- Manage resources, availability and dynamic categories
- Read and manage all bookings
- Hard-delete Requested bookings
- Complete and cancel allowed bookings
- Configure company-level module records

## Category and Resource Setup

1. Open **Room & Equipment Booking → Resource Categories**.
2. Create a category and optionally enable **Requires Driver's Licence**.
3. Open **Resources** and create resources.
4. Select the resource category, company, location, capacity, and active status.
5. Define effective dates and weekly hours under **Availability Schedules**.

Existing resources do not receive automatic categories during upgrade. Administrators must assign them explicitly.

## Working Hours and Holidays

Company working hours are configured through the standard Odoo company resource calendar. The default Odoo company calendar can be adjusted to the required Monday-Friday 09:00-18:00 schedule and timezone.

Company holidays and special closures are managed through Odoo resource calendar leaves. Bookings are evaluated using the company's configured calendar and timezone.

## ROOT Dashboard

Administrators open **Overview** for the ROOT SaaS dashboard. It uses an Odoo 19 OWL client action and reads live booking, resource, user, availability and activity data through secure backend methods. The layout includes a charcoal vertical sidebar, orange accent styling, recent booking actions, global search, quick actions and responsive resource cards.

No dashboard statistics or notices are sample data. When no records or announcements exist, the interface displays empty states.

## Resource Images

Booking Administrators can upload or replace a JPG, JPEG, PNG or other PIL-supported resource image through the Resource form. Odoo stores and generates thumbnails automatically. Images appear in resource management, resource browsing and booking details. Resources without images use the standard Odoo placeholder behavior.

## Vehicle Bookings

Enable **Requires Driver's Licence** on a dynamic category to require a binary licence attachment for every booking in that category. The attachment is validated on server-side create/write operations and is associated with the booking record.

## Booking Workflow

- New bookings start in **Requested**.
- Booking Administrators confirm Requested bookings.
- Booking Users cancel their own Requested or Confirmed bookings.
- Booking Administrators reject or cancel bookings according to workflow rules.
- Booking Administrators complete Confirmed bookings.
- Cancelled and Completed records remain as history.
- Invalid transitions and direct ORM state changes are rejected.

## Conflict Prevention

The module:

- Locks resource rows during create/write operations.
- Rejects overlapping Requested or Confirmed bookings.
- Requires the booking to fit a continuous category operating period.
- Rejects maintenance overlaps.
- Revalidates capacity and company ownership.

## Testing

Run tests for the database where the module is installed:

```powershell
python odoo-bin -c config\odoo.conf -d <database> -u room_booking --test-enable --stop-after-init
```

Use `odoo-bin` or `setup\odoo` from the project environment if your local installation uses a wrapper instead of `odoo-bin`.

Tests cover category/resource setup, owner assignment, capacity, overlap, lifecycle, cancellations, licence requirements, and permissions where included in the test class.

## Known Limitations

- Complex custom calendar availability shading is intentionally not implemented; backend validation remains authoritative.
- Working-hour coverage is evaluated against the company's standard Odoo resource calendar.
- Existing unclassified resources require a category assignment after upgrade.
- Historical records are preserved rather than hard-deleted.

## Business time and reports

Booking inputs, lists, calendar events, weekly schedules, dashboard times and reports use Thailand Time (UTC+7). The form parses local input as Asia/Bangkok. Odoo stores UTC. Changing the browser or account zone does not change a booking. The separate Nong ROOT controller still uses the account timezone.

Reports & Analytics is restricted to booking administrators. Both tabs use the same filters and the companies enabled in Odoo. From and Through include both Bangkok dates and filter by booking start. Empty dates mean no lower or upper bound. Open analysis carries the current selection into graph, pivot and list views.

- Total bookings counts records once, including cancellations unless excluded by the status filter. Status counts use the current booking state.
- Trends count starts by Bangkok day, Monday week start or calendar month. Only periods with bookings appear.
- Category Analysis includes active categories with no bookings and archived categories represented in the result. Refresh reloads category names and totals from Odoo.
- Resource ranks count all matching bookings. Reserved hours sum complete elapsed durations for confirmed and completed bookings only, without clipping to the filter dates. Display rounds each total to two decimals.

Run the field serialization check from the workspace root with node custom_addons/room_booking/tests/bangkok_widget.cjs. It uses the bundled Luxon library, the field's change and display methods and the Odoo serializer without a browser.
