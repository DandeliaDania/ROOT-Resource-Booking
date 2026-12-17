from contextlib import contextmanager
from contextvars import ContextVar

from odoo import api, fields, models
from odoo.exceptions import ValidationError


# One2many commands may temporarily remove a period before replacing it.
# Check the final result once, including all old and new scopes.
_pending_resources = ContextVar("booking_pending_resources", default=None)


class BookingScheduleGuard(models.AbstractModel):
    _name = "booking.schedule_guard"
    _description = "Protect bookings during availability changes"

    def _affected_resources(self):
        resources = self.env["booking.resource"].with_context(active_test=False)
        return resources.search([("category_id", "in", self.category_id.ids)])

    @contextmanager
    def _protect_bookings(self):
        pending = _pending_resources.get()
        if pending is not None:
            yield pending
            return
        pending = set()
        token = _pending_resources.set(pending)
        try:
            yield pending
            if pending:
                bookings = self.env["booking.booking"]
                bookings._lock_resources(pending)
                affected = bookings.search([
                    ("resource_id", "in", sorted(pending)),
                    ("state", "in", bookings._BLOCKING_STATES),
                ])
                for booking in affected:
                    try:
                        booking._check_open_period()
                    except ValidationError as error:
                        raise ValidationError(
                            "This change conflicts with booking %s. Keep its time available "
                            "or resolve the booking first." % booking.name
                        ) from error
        finally:
            _pending_resources.reset(token)

    @api.model_create_multi
    def create(self, vals_list):
        with self._protect_bookings() as pending:
            records = super().create(vals_list)
            pending.update(records._affected_resources().ids)
        return records

    def write(self, vals):
        with self._protect_bookings() as pending:
            pending.update(self._affected_resources().ids)
            result = super().write(vals)
            pending.update(self._affected_resources().ids)
        return result

    def unlink(self):
        with self._protect_bookings() as pending:
            pending.update(self._affected_resources().ids)
            return super().unlink()


class BookingAvailability(models.Model):
    """Read-only legacy schema retained for historical data and Nong ROOT."""
    _inherit = "booking.schedule_guard"  # Preserve installed inheritance metadata.
    _name = "booking.availability"
    _description = "Resource Availability"
    _order = "start_datetime"

    name = fields.Char(
        string="Availability Name",
        required=True,
    )

    resource_id = fields.Many2one(
        "booking.resource",
        string="Resource",
        required=False,
        ondelete="cascade",
        index=True,
        check_company=True,
    )

    category_id = fields.Many2one(
        "booking.category",
        string="Resource Category",
        ondelete="cascade",
        index=True,
        check_company=True,
    )

    start_datetime = fields.Datetime(
        string="Available From",
        required=True,
    )

    end_datetime = fields.Datetime(
        string="Available Until",
        required=True,
    )

    active = fields.Boolean(
        string="Active",
        default=True,
    )

    kind = fields.Selection(
        [
            ("available", "Available"),
            ("maintenance", "Maintenance"),
            ("closure", "Closure"),
            ("public_holiday", "Public Holiday"),
        ],
        string="Period Type",
        default="available",
        required=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
    )

    notes = fields.Text(string="Notes")
