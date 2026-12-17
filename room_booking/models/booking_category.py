from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BookingCategory(models.Model):
    _name = "booking.category"
    _description = "Company Resource Category"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"

    name = fields.Char(required=True, tracking=True)
    description = fields.Text(tracking=True)
    active = fields.Boolean(default=True, tracking=True)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
    )
    requires_driver_license = fields.Boolean(
        string="Requires Driver's Licence",
        default=False,
        help="When enabled, bookings for resources in this category require a licence attachment.",
    )
    schedule_ids = fields.One2many(
        "booking.category_schedule",
        "category_id",
        string="Availability Schedules",
    )

    def _check_administrator(self):
        if not self.env.su and not self.env.user.has_group("room_booking.group_booking_administrator"):
            raise ValidationError("Only Booking Administrators can manage resource categories.")

    @api.model_create_multi
    def create(self, vals_list):
        self._check_administrator()
        return super().create(vals_list)

    def write(self, vals):
        self._check_administrator()
        if vals.get("active") is False or "company_id" in vals:
            resources = self.env["booking.resource"].with_context(active_test=False).search([
                ("category_id", "in", self.ids),
            ])
            if any(r.company_id.id != vals.get("company_id", r.company_id.id) for r in resources):
                raise ValidationError("Move assigned resources before changing the category company.")
            bookings = self.env["booking.booking"]
            bookings._lock_resources(resources.ids)
            if vals.get("active") is False and bookings.search_count([
                ("resource_id", "in", resources.ids), ("state", "in", bookings._BLOCKING_STATES),
            ]):
                raise ValidationError("Cannot archive a category with requested or confirmed bookings.")
        return super().write(vals)

    def unlink(self):
        self._check_administrator()
        for category in self:
            resources = self.env["booking.resource"].with_context(active_test=False).search_count(
                [("category_id", "=", category.id)]
            )
            if resources:
                raise ValidationError(
                    "A category cannot be deleted while resources are assigned to it. Archive the category or move the resources first."
                )
        return super().unlink()
