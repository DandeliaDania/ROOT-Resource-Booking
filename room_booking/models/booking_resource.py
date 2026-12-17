from datetime import datetime, timedelta

from pytz import utc

from .business_time import BANGKOK

from odoo import api, fields, models
from odoo.exceptions import ValidationError


def _merge(periods):
    result = []
    for start, end in sorted(periods):
        if start >= end:
            continue
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], end))
        else:
            result.append((start, end))
    return result


def _subtract(periods, blocked):
    for left, right in _merge(blocked):
        remaining = []
        for start, end in periods:
            if start < left:
                remaining.append((start, min(left, end)))
            if end > right:
                remaining.append((max(start, right), end))
        periods = remaining
    return periods


def _utc_naive(value):
    return value.astimezone(utc).replace(tzinfo=None)


class BookingResource(models.Model):
    _name = "booking.resource"
    _description = "Bookable Resource"
    _inherit = ["mail.thread", "mail.activity.mixin", "image.mixin"]
    _order = "name"

    name = fields.Char(
        string="Resource Name",
        required=True,
        tracking=True,
    )

    # Kept for backward compatibility with existing records and views.
    resource_type = fields.Selection(
        [("room", "Room"), ("equipment", "Equipment")],
        string="Legacy Resource Type",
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

    location = fields.Char(string="Location")

    capacity = fields.Integer(
        string="Capacity",
        default=1,
        required=True,
        tracking=True,
    )

    description = fields.Text(string="Description")

    requires_attachment = fields.Boolean(
        string="Add Attachment Requirement",
        default=False,
        tracking=True,
    )

    attachment_requirement_title = fields.Char(
        string="Attachment Requirement Title",
        tracking=True,
    )

    active = fields.Boolean(
        string="Active",
        default=True,
        tracking=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
        tracking=True,
    )

    # Retain the installed inverse field metadata without exposing an editor.
    availability_ids = fields.One2many(
        "booking.availability", "resource_id", readonly=True, copy=False,
    )

    booking_ids = fields.One2many(
        "booking.booking",
        "resource_id",
        string="Bookings",
    )

    booking_count = fields.Integer(
        string="Booking Count",
        compute="_compute_booking_count",
    )

    @api.constrains("capacity", "category_id", "company_id")
    def _check_capacity_and_company(self):
        for resource in self:
            if not resource.category_id:
                raise ValidationError("Please select a resource category.")
            if resource.capacity < 1:
                raise ValidationError("The resource capacity must be at least 1.")
            if (
                resource.category_id
                and resource.category_id.company_id
                and resource.category_id.company_id != resource.company_id
            ):
                raise ValidationError("The resource and its category must belong to the same company.")

    @api.constrains("category_id", "company_id", "active", "capacity")
    def _protect_resource_bookings(self):
        bookings = self.env["booking.booking"]
        bookings._lock_resources(self.ids)
        for booking in bookings.search([
            ("resource_id", "in", self.ids), ("state", "in", bookings._BLOCKING_STATES),
        ]):
            resource = booking.resource_id
            if (not resource.active or booking.category_id != resource.category_id
                    or booking.company_id != resource.company_id or booking.attendee_count > resource.capacity):
                raise ValidationError("This resource change conflicts with booking %s." % booking.name)

    def _compute_booking_count(self):
        for resource in self:
            resource.booking_count = len(resource.booking_ids)

    @api.constrains("requires_attachment", "attachment_requirement_title")
    def _check_attachment_requirement_title(self):
        for resource in self:
            if resource.requires_attachment and not (resource.attachment_requirement_title or "").strip():
                raise ValidationError(
                    "Please enter an Attachment Requirement Title when the attachment requirement is enabled."
                )

    def unlink(self):
        for resource in self:
            bookings = self.env["booking.booking"].with_context(active_test=False).search_count(
                [("resource_id", "=", resource.id)]
            )
            if bookings:
                raise ValidationError(
                    "A resource with booking history cannot be deleted. Archive the resource instead."
                )
        return super().unlink()

    def action_view_bookings(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": "Bookings",
            "res_model": "booking.booking",
            "view_mode": "list,form,calendar",
            "domain": [("resource_id", "=", self.id)],
            "context": {"default_resource_id": self.id, "default_category_id": self.category_id.id},
        }

    def _open_periods(self, start, end):
        return self._operating_periods(start, end)[0]

    def _operating_periods(self, start, end):
        """Half-open UTC intervals. Weekly hours use Thailand time."""
        self.ensure_one()
        calendar = self.company_id.resource_calendar_id
        if not self.active or not calendar or start >= end or not self.category_id.active:
            return [], "Inactive resource, category or missing company calendar."
        tz = BANGKOK
        schedules = self.env["booking.category_schedule"].search([
            ("category_id", "=", self.category_id.id), ("active", "=", True),
        ])
        if schedules:
            periods = []
            effective = False
            day = utc.localize(start).astimezone(tz).date()
            last = utc.localize(end - timedelta(microseconds=1)).astimezone(tz).date()
            while day <= last:
                current = schedules.filtered(lambda item: item.date_start <= day <= item.date_end)
                effective |= bool(current)
                midnight = datetime.combine(day, datetime.min.time())
                for line in current.line_ids:
                    if not line.closed and line.dayofweek == str(day.weekday()):
                        periods.append(tuple(
                            _utc_naive(tz.localize(midnight + timedelta(minutes=round(hour * 60))))
                            for hour in (line.hour_from, line.hour_to)
                        ))
                day += timedelta(days=1)
        else:
            return [], "No active category schedule."
        allowed = _merge((max(start, a), min(end, b)) for a, b in periods)
        if not allowed:
            if schedules and effective:
                return [], "Closed — outside scheduled hours or during a break."
            return [], "No category schedule covers this date."

        # Company attendance is independent of resource hours. Keep calendar leaves.
        leaves = calendar._leave_intervals_batch(
            utc.localize(start), utc.localize(end), tz=tz,
        )[False]
        blocked = [(_utc_naive(a), _utc_naive(b), "Company holiday or calendar closure")
                   for a, b, _ in leaves]
        reasons = sorted({label for a, b, label in blocked
                          if any(a < right and b > left for left, right in allowed)})
        return _subtract(allowed, [(a, b) for a, b, _ in blocked]), ", ".join(reasons)

    def _availability(self, start, end):
        self.ensure_one()
        opened = self._open_periods(start, end)
        bookings = self.env["booking.booking"]
        # Only occupancy is needed across owner record rules. Never return booking data.
        busy = bookings.sudo().search([
            ("resource_id", "=", self.id), ("company_id", "=", self.company_id.id),
            ("state", "in", bookings._BLOCKING_STATES),
            ("start_datetime", "<", end), ("end_datetime", ">", start),
        ])
        reserved = [(max(start, b.start_datetime), min(end, b.end_datetime), b.state) for b in busy]
        free = _subtract(opened, [(a, b) for a, b, state in reserved])
        return opened, free, reserved

    def _availability_minutes(self, start, end):
        opened, free, _reserved = self._availability(start, end)
        return tuple(sum((b - a).total_seconds() for a, b in spans) / 60 for spans in (opened, free))

    @api.model
    def calendar_periods(self, resource_id, start, end):
        start, end = fields.Datetime.to_datetime(start), fields.Datetime.to_datetime(end)
        if not start or not end or not start < end <= start + timedelta(days=50):
            raise ValidationError("Select a day, week or month to view availability.")
        resource = self.search([
            ("id", "=", int(resource_id)), ("active", "=", True),
            ("company_id", "in", self.env.companies.ids), ("category_id.active", "=", True),
        ], limit=1)
        if not resource:
            return []
        opened, free, reserved = resource._availability(start, end)
        closed = _subtract([(start, end)], opened + [(a, b) for a, b, state in reserved])
        periods = reserved + [(a, b, "available") for a, b in free] + [(a, b, "closed") for a, b in closed]
        return [(fields.Datetime.to_string(a), fields.Datetime.to_string(b), state)
                for a, b, state in sorted(periods)]
