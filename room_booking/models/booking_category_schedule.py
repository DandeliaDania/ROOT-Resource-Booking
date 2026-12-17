from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BookingCategorySchedule(models.Model):
    _inherit = "booking.schedule_guard"
    _name = "booking.category_schedule"
    _description = "Resource Category Weekly Schedule"
    _order = "date_start, id"

    name = fields.Char(string="Schedule Name", required=True)
    category_id = fields.Many2one(
        "booking.category",
        string="Resource Category",
        required=True,
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="category_id.company_id",
        store=True,
    )
    date_start = fields.Date(string="Effective From", required=True)
    date_end = fields.Date(string="Effective Until", required=True)
    active = fields.Boolean(default=True)
    line_ids = fields.One2many(
        "booking.category_schedule_line",
        "schedule_id",
        string="Working Period Lines",
    )

    @api.constrains("category_id", "date_start", "date_end", "active")
    def _check_schedule_dates(self):
        for schedule in self:
            if schedule.date_start > schedule.date_end:
                raise ValidationError(
                    "The schedule effective start date must not be after its end date."
                )
            overlapping = schedule.search([
                ("id", "!=", schedule.id),
                ("category_id", "=", schedule.category_id.id),
                ("active", "=", True),
                ("date_start", "<=", schedule.date_end),
                ("date_end", ">=", schedule.date_start),
            ], limit=1)
            if schedule.active and overlapping:
                raise ValidationError(
                    "This schedule overlaps another active schedule for the same category."
                )


class BookingCategoryScheduleLine(models.Model):
    _inherit = "booking.schedule_guard"
    _name = "booking.category_schedule_line"
    _description = "Resource Category Weekly Schedule Line"
    _order = "dayofweek, hour_from"

    schedule_id = fields.Many2one(
        "booking.category_schedule",
        string="Schedule",
        required=True,
        ondelete="cascade",
        index=True,
    )
    category_id = fields.Many2one(
        "booking.category",
        string="Resource Category",
        related="schedule_id.category_id",
        store=True,
    )
    dayofweek = fields.Selection(
        [
            ("0", "Monday"),
            ("1", "Tuesday"),
            ("2", "Wednesday"),
            ("3", "Thursday"),
            ("4", "Friday"),
            ("5", "Saturday"),
            ("6", "Sunday"),
        ],
        string="Day",
        required=True,
    )
    closed = fields.Boolean(string="Closed", default=False)
    hour_from = fields.Float(string="Start Time")
    hour_to = fields.Float(string="End Time")

    @api.constrains("schedule_id", "dayofweek", "closed", "hour_from", "hour_to")
    def _check_line(self):
        for line in self:
            others = self.search([
                ("id", "!=", line.id), ("schedule_id", "=", line.schedule_id.id),
                ("dayofweek", "=", line.dayofweek),
            ])
            if others and (line.closed or any(others.mapped("closed"))):
                raise ValidationError("A closed day cannot have any other working periods.")
            if line.closed:
                continue
            if any(not 0 <= value <= 24 or abs(value * 60 - round(value * 60)) > 1e-6
                   for value in (line.hour_from, line.hour_to)):
                raise ValidationError("Use whole minutes between 00:00 and 24:00.")
            if line.hour_from < 0 or line.hour_from >= 24:
                raise ValidationError("The working period start time must be between 00:00 and 23:59.")
            if line.hour_to <= line.hour_from or line.hour_to > 24:
                raise ValidationError("The working period end time must be later than its start time.")
            if any(other.hour_from < line.hour_to and other.hour_to > line.hour_from for other in others):
                raise ValidationError("Working periods must not overlap on the same day.")
