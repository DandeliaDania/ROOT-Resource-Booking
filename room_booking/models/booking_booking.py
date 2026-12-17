from datetime import datetime, timedelta

from babel.dates import format_date
from pytz import utc

from .business_time import BANGKOK

from odoo import SUPERUSER_ID, api, fields, models
from odoo.exceptions import ValidationError


class BookingBooking(models.Model):
    _name = "booking.booking"
    _description = "Room and Equipment Booking"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "start_datetime desc"

    name = fields.Char(
        string="Booking Reference",
        required=True,
        default="New",
        copy=False,
        readonly=True,
        tracking=True,
    )

    category_id = fields.Many2one(
        "booking.category",
        string="Resource Category",
        required=True,
        ondelete="restrict",
        index=True,
        tracking=True,
        check_company=True,
        domain="[('active', '=', True), ('company_id', 'in', (False, company_id))]",
    )

    resource_id = fields.Many2one(
        "booking.resource",
        string="Resource",
        required=True,
        ondelete="restrict",
        index=True,
        tracking=True,
        check_company=True,
        domain="[('active', '=', True), ('category_id', '=', category_id), ('company_id', 'in', (False, company_id))]",
    )

    user_id = fields.Many2one(
        "res.users",
        string="Booked By",
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
        ondelete="restrict",
    )

    user_name = fields.Char(
        string="User Name",
        related="user_id.name",
        readonly=True,
    )

    phone = fields.Char(
        string="Tel",
        help="Telephone number from the user's contact, which can be updated for this booking.",
    )

    start_datetime = fields.Datetime(
        string="Start Date and Time",
        required=True,
        tracking=True,
        index=True,
    )

    end_datetime = fields.Datetime(
        string="End Date and Time",
        required=True,
        tracking=True,
        index=True,
    )

    attendee_count = fields.Integer(
        string="Number of Attendees",
        default=1,
        required=True,
    )

    resource_requires_driver_license = fields.Boolean(
        related="resource_id.category_id.requires_driver_license",
        readonly=True,
        store=False,
    )

    resource_requires_attachment = fields.Boolean(
        related="resource_id.requires_attachment",
        readonly=True,
        store=False,
    )

    resource_capacity = fields.Integer(
        string="Maximum Capacity",
        related="resource_id.capacity",
        readonly=True,
    )

    resource_description = fields.Text(
        string="Resource Description",
        related="resource_id.description",
        readonly=True,
    )

    resource_location = fields.Char(
        string="Location",
        related="resource_id.location",
        readonly=True,
    )

    state = fields.Selection(
        [
            ("requested", "Requested"),
            ("confirmed", "Confirmed"),
            ("cancelled", "Cancelled"),
            ("completed", "Completed"),
        ],
        string="Status",
        default="requested",
        required=True,
        readonly=True,
        tracking=True,
        index=True,
    )

    description = fields.Text(string="Purpose / Description")

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
        tracking=True,
    )

    driver_license_attachment = fields.Binary(
        string="Driver's Licence",
        attachment=True,
        help="A licence document is required for categories configured to require it.",
    )

    driver_license_filename = fields.Char(string="Licence Filename")

    supporting_document_ids = fields.One2many(
        "booking.supporting_document",
        "booking_id",
        string="Supporting Documents",
    )

    supporting_attachment_requirement_title = fields.Char(
        string="Supporting Document Instruction",
        related="resource_id.attachment_requirement_title",
        readonly=True,
    )

    resource_image_1920 = fields.Image(
        string="Resource Image",
        related="resource_id.image_1920",
        readonly=True,
    )

    resource_image_128 = fields.Image(
        string="Resource Thumbnail",
        related="resource_id.image_128",
        readonly=True,
    )

    _BLOCKING_STATES = ("requested", "confirmed")

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [dict(vals) for vals in vals_list]
        for vals in vals_list:
            if vals.get("state", "requested") != "requested":
                raise ValidationError("Every new booking must start in the Requested state.")

            vals["state"] = "requested"
            vals["user_id"] = vals.get("user_id", self.env.user.id)

            if self.env.uid != SUPERUSER_ID and not self.env.user.has_group("room_booking.group_booking_administrator"):
                if vals["user_id"] != self.env.user.id:
                    raise ValidationError("You cannot create a booking for another user.")

            if not vals.get("name") or vals.get("name") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("booking.booking") or "New"

            if vals.get("resource_id"):
                resource = self.env["booking.resource"].browse(vals["resource_id"])
                if not resource.active:
                    raise ValidationError("You cannot book an inactive resource.")
                vals["company_id"] = vals.get("company_id") or resource.company_id.id
                vals["category_id"] = vals.get("category_id") or resource.category_id.id
                if vals.get("category_id") and vals["category_id"] != resource.category_id.id:
                    raise ValidationError("The selected category does not match the selected resource.")
                if not vals.get("phone"):
                    owner = self.env["res.users"].browse(vals["user_id"])
                    vals["phone"] = owner.partner_id.phone
            else:
                raise ValidationError("Please select an existing resource.")

        resource_ids = [vals["resource_id"] for vals in vals_list if vals.get("resource_id")]
        self._lock_resources(resource_ids)

        bookings = super().create(vals_list)
        bookings._check_booking_rules()
        bookings._check_booking_owner()
        return bookings

    def _lock_booking_rows(self):
        if not self:
            return
        # Stabilise resource assignments before locking resources in ID order.
        self.flush_recordset()
        self.env.cr.execute(
            "SELECT id FROM booking_booking WHERE id IN %s ORDER BY id FOR UPDATE",
            [tuple(self.ids)],
        )
        self.invalidate_recordset(flush=False)

    def write(self, vals):
        if "state" in vals:
            raise ValidationError("Booking status must be changed through the workflow actions.")

        self.check_access("write")
        self._lock_booking_rows()
        if "user_id" in vals:
            for booking in self:
                if vals["user_id"] != booking.user_id.id:
                    if not self.env.user.has_group("room_booking.group_booking_administrator"):
                        raise ValidationError("You cannot change the booking owner.")

        resource_ids = set(self.mapped("resource_id").ids)
        if vals.get("resource_id"):
            resource_ids.add(vals["resource_id"])
        self._lock_resources(resource_ids)

        result = super().write(vals)

        self._check_booking_rules()
        self._check_booking_owner()
        return result

    def unlink(self):
        is_administrator = self.env.user.has_group("room_booking.group_booking_administrator")
        for booking in self:
            if booking.state != "requested":
                raise ValidationError("Only Requested bookings can be hard-deleted.")
            if not is_administrator and booking.user_id != self.env.user:
                raise ValidationError("You can only delete your own Requested bookings.")
        return super().unlink()

    def _lock_resources(self, resource_ids):
        """Serialize booking changes for the same resources."""
        for resource_id in sorted(set(resource_ids)):
            self.env.cr.execute(
                """
                SELECT id
                FROM booking_resource
                WHERE id = %s
                FOR UPDATE
                """,
                [resource_id],
            )

    def _check_booking_owner(self):
        for booking in self:
            if not self.env.su and not self.env.user.has_group("room_booking.group_booking_administrator"):
                if booking.user_id != self.env.user:
                    raise ValidationError("You cannot manage a booking owned by another user.")

    def _check_state_transition(self, old_state, new_state):
        allowed = {
            "requested": ("confirmed", "cancelled"),
            "confirmed": ("cancelled", "completed"),
            "cancelled": (),
            "completed": (),
        }
        if old_state == new_state:
            return
        if new_state not in allowed.get(old_state, ()):
            raise ValidationError(
                "Invalid booking status transition: %s to %s." % (old_state, new_state)
            )

    @api.onchange("user_id")
    def _onchange_user_id(self):
        if self.user_id:
            self.phone = self.user_id.partner_id.phone

    @api.onchange("category_id")
    def _onchange_category_id(self):
        if self.resource_id.category_id != self.category_id:
            self.resource_id = False

    @api.onchange("resource_id")
    def _onchange_resource_id(self):
        if self.resource_id:
            self.category_id = self.resource_id.category_id

    @api.constrains("phone")
    def _check_phone(self):
        for booking in self:
            if booking.phone:
                digits = "".join(character for character in booking.phone if character.isdigit())
                if len(digits) < 6:
                    raise ValidationError("Please enter a valid telephone number with at least 6 digits.")

    operating_hours = fields.Text(compute="_compute_operating_hours", readonly=True)

    @api.depends_context("tz", "uid", "lang")
    @api.depends("resource_id", "start_datetime", "end_datetime")
    def _compute_operating_hours(self):
        for booking in self:
            booking.operating_hours = booking._hours_summary() if (
                booking.resource_id and booking.start_datetime
            ) else False

    def _hours_summary(self):
        self.ensure_one()
        tz = BANGKOK
        start = self.start_datetime
        end = max(start, (self.end_datetime or start) - timedelta(microseconds=1))
        day = utc.localize(start).astimezone(tz).date()
        last = utc.localize(end).astimezone(tz).date()
        lines = ["Thailand Time (UTC+7)"]
        # Bound interactive previews; validation always checks the complete request.
        while day <= last and len(lines) <= 31:
            midnight = datetime.combine(day, datetime.min.time())
            left, right = (tz.localize(bound).astimezone(utc).replace(tzinfo=None)
                           for bound in (midnight, midnight + timedelta(days=1)))
            periods, reason = self.resource_id._operating_periods(left, right)

            def clock(value):
                if value == right:
                    return "24:00"
                return utc.localize(value).astimezone(tz).strftime("%H:%M")

            hours = ", ".join(f"{clock(a)}–{clock(b)}" for a, b in periods)
            detail = " · ".join(filter(None, (hours, reason)))
            label = format_date(day, "EEEE, dd MMMM yyyy", locale=self.env.lang or "en_US")
            lines.append(f"{label}   {detail}")
            day += timedelta(days=1)
        if day <= last:
            lines.append("Showing the first 31 days only.")
        return "\n".join(lines)

    def _check_open_period(self):
        for booking in self:
            start, end = booking.start_datetime, booking.end_datetime
            if start >= end:
                raise ValidationError("The booking end time must be later than the start time.")
            if booking.resource_id._open_periods(start, end) != [(start, end)]:
                local_start = utc.localize(start).astimezone(BANGKOK)
                local_end = utc.localize(end).astimezone(BANGKOK)
                raise ValidationError(
                    f"Requested {local_start:%Y-%m-%d %H:%M:%S} to "
                    f"{local_end:%Y-%m-%d %H:%M:%S} ({local_start.tzinfo}).\n"
                    "The full booking must fit within one continuous operating period.\n"
                    f"Resource Operating Hours\n{booking._hours_summary()}"
                )

    @api.onchange("resource_id", "start_datetime", "end_datetime")
    def _onchange_availability(self):
        if self.resource_id and self.start_datetime and self.end_datetime:
            try:
                self._check_open_period()
            except ValidationError as error:
                return {"warning": {"title": "Resource unavailable", "message": str(error)}}

    def _check_booking_rules(self):
        for booking in self:
            if not booking.start_datetime or not booking.end_datetime:
                continue

            if booking.start_datetime >= booking.end_datetime:
                raise ValidationError("The booking end time must be later than the start time.")

            if booking.state not in self._BLOCKING_STATES:
                continue

            if not booking.resource_id.active:
                raise ValidationError("You cannot book an inactive resource.")

            if booking.category_id != booking.resource_id.category_id:
                raise ValidationError("The selected category does not match the selected resource.")

            if booking.company_id != booking.resource_id.company_id:
                raise ValidationError("The booking and resource must belong to the same company.")

            if booking.attendee_count < 1:
                raise ValidationError("The number of attendees must be at least 1.")

            if booking.attendee_count > booking.resource_id.capacity:
                raise ValidationError("The number of attendees exceeds the resource capacity.")

            if booking.resource_id.category_id.requires_driver_license:
                if not booking.driver_license_attachment:
                    raise ValidationError("A driver's licence attachment is required for this resource category.")

            documents = booking.supporting_document_ids
            if len(documents) > 20:
                raise ValidationError("A booking can contain at most 20 supporting documents.")
            if sum(documents.mapped("file_size")) > 100 * 1024 * 1024:
                raise ValidationError("Supporting documents for a booking must total 100 MB or less.")
            if booking.resource_id.requires_attachment:
                matching_documents = documents.filtered(
                    lambda document: document.resource_id == booking.resource_id
                )
                if not matching_documents:
                    raise ValidationError(
                        "At least one supporting document is required for the selected resource."
                    )

            booking._check_open_period()

            if booking.state in self._BLOCKING_STATES:
                overlapping = self.sudo().search(
                    [
                        ("id", "!=", booking.id),
                        ("resource_id", "=", booking.resource_id.id),
                        ("state", "in", self._BLOCKING_STATES),
                        ("start_datetime", "<", booking.end_datetime),
                        ("end_datetime", ">", booking.start_datetime),
                    ],
                    limit=1,
                )
                if overlapping:
                    raise ValidationError("This resource is already booked during the selected time.")

    def _check_dashboard_administrator(self):
        if not self.env.su and not self.env.user.has_group("room_booking.group_booking_administrator"):
            raise ValidationError("Only Booking Administrators can access the ROOT dashboard.")

    @api.model
    def get_dashboard_data(self):
        self._check_dashboard_administrator()
        company = self.env.company

        scope = [("company_id", "=", company.id)]
        total_bookings = self.search_count(scope)
        pending_requests = self.search_count(scope + [("state", "=", "requested")])
        confirmed_bookings = self.search_count(scope + [("state", "=", "confirmed")])
        active_resources = self.env["booking.resource"].search_count([
            ("active", "=", True),
            ("company_id", "=", company.id),
        ])
        active_users = self.env["res.users"].search_count([
            ("active", "=", True),
            ("share", "=", False),
            ("company_ids", "in", company.ids),
        ])

        recent = self.search([("company_id", "=", company.id)], limit=8)
        recent_requests = [{
            "id": booking.id,
            "name": booking.name,
            "resource_name": booking.resource_id.name,
            "resource_image": (
                "/web/image/booking.resource/%s/image_128" % booking.resource_id.id
                if booking.resource_id.image_128 else False
            ),
            "user_name": booking.user_id.name,
            "user_image": "/web/image/res.users/%s/avatar_128" % booking.user_id.id,
            "start": fields.Datetime.to_string(booking.start_datetime),
            "end": fields.Datetime.to_string(booking.end_datetime),
            "state": booking.state,
        } for booking in recent]

        tz = BANGKOK
        midnight = datetime.combine(datetime.now(tz).date(), datetime.min.time())
        today_start, today_end = (
            tz.localize(midnight + timedelta(days=offset)).astimezone(utc).replace(tzinfo=None)
            for offset in (0, 1)
        )
        categories = self.env["booking.category"].search([
            ("active", "=", True),
            ("company_id", "=", company.id),
        ], limit=3)
        resource_overview = []
        accent_colors = ["#F28C28", "#35B7A0", "#4B8DE8"]

        for index, category in enumerate(categories):
            resources = self.env["booking.resource"].search([
                ("active", "=", True),
                ("company_id", "=", company.id),
                ("category_id", "=", category.id),
            ])
            available_count = 0
            total_minutes = 0
            available_minutes = 0

            for resource in resources:
                resource_total, resource_free = resource._availability_minutes(today_start, today_end)
                total_minutes += resource_total
                available_minutes += resource_free
                if resource_free == resource_total and resource_total:
                    available_count += 1

            total_resources = len(resources)
            percentage = int((available_minutes * 100 / total_minutes) if total_minutes else 0)
            resource_overview.append({
                "name": category.name,
                "available": available_count,
                "total": total_resources,
                "percentage": percentage,
                "color": accent_colors[index % len(accent_colors)],
            })

        unread_activities = self.env["mail.activity"].search_count([
            ("user_id", "=", self.env.user.id),
            ("res_model", "=", "booking.booking"),
        ])

        return {
            "administrator_name": self.env.user.name,
            "administrator_avatar": "/web/image/res.users/%s/avatar_128" % self.env.user.id,
            "total_bookings": total_bookings,
            "active_resources": active_resources,
            "pending_requests": pending_requests,
            "confirmed_bookings": confirmed_bookings,
            "active_users": active_users,
            "recent_requests": recent_requests,
            "resource_overview": resource_overview,
            "unread_notifications": unread_activities + pending_requests,
            "notifications": [{
                "title": "%s booking requests awaiting review" % pending_requests,
                "description": "Open Booking Management to approve or reject requests.",
                "state": "pending" if pending_requests else "clear",
            }] if pending_requests else [],
        }

    @api.model
    def get_global_search_results(self, query):
        self._check_dashboard_administrator()
        query = (query or "").strip()
        if not query:
            return {"resources": [], "bookings": [], "categories": []}

        domain_resource = [("name", "ilike", query), ("active", "=", True)]
        resources = self.env["booking.resource"].search_read(
            domain_resource,
            ["name", "category_id", "location", "capacity", "image_128"],
            limit=8,
        )
        bookings = self.search_read(
            [("name", "ilike", query)],
            ["name", "resource_id", "user_id", "state"],
            limit=8,
        )
        categories = self.env["booking.category"].search_read(
            [("name", "ilike", query), ("active", "=", True)],
            ["name"],
            limit=8,
        )

        return {
            "resources": [{
                "id": record["id"],
                "name": record["name"],
                "subtitle": record["category_id"][1] if record["category_id"] else "Resource",
            } for record in resources],
            "bookings": [{
                "id": record["id"],
                "name": record["name"],
                "subtitle": record["resource_id"][1] if record["resource_id"] else "Booking",
            } for record in bookings],
            "categories": [{"id": record["id"], "name": record["name"]} for record in categories],
        }

    def action_confirm_from_dashboard(self):
        self.ensure_one()
        self.action_confirm()

    def action_reject_from_dashboard(self):
        self.ensure_one()
        self.action_reject()

    def _transition_state(self, new_state, *, reject=False):
        if not self:
            return
        self.check_access("write")
        administrator = self.env.user.has_group("room_booking.group_booking_administrator")
        if (reject or new_state != "cancelled") and not administrator:
            raise ValidationError("Only Booking Administrators can confirm, reject or complete bookings.")

        self._lock_booking_rows()
        self._lock_resources(self.mapped("resource_id").ids)
        self._check_booking_owner()
        for booking in self:
            if reject and booking.state != "requested":
                raise ValidationError("Only Requested bookings can be rejected.")
            if booking.state == new_state:
                raise ValidationError("The booking already has this status.")
            booking._check_state_transition(booking.state, new_state)

        super().write({"state": new_state})
        self._check_booking_rules()
        self._check_booking_owner()

    def action_confirm(self):
        self._transition_state("confirmed")

    def action_cancel(self):
        self._transition_state("cancelled")

    def action_reject(self):
        self._transition_state("cancelled", reject=True)

    def action_complete(self):
        self._transition_state("completed")
