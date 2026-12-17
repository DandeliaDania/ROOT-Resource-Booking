from collections import Counter
from datetime import datetime, time, timedelta

from pytz import utc

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .business_time import BANGKOK


class BookingReports(models.Model):
    _inherit = "booking.booking"

    @api.model
    def root_report(self, filters=None):
        self._check_dashboard_administrator()
        filters = filters or {}
        company = [("company_id", "in", self.env.companies.ids)]
        categories = self.env["booking.category"].with_context(active_test=False).search(company)
        resources = self.env["booking.resource"].with_context(active_test=False).search(company)
        domain = list(company)
        for key in ("category_id", "resource_id", "state"):
            if filters.get(key):
                domain.append((key, "=", filters[key]))
        first, last = (fields.Date.to_date(filters.get(k)) for k in ("from", "to"))
        if first and last and first > last:
            raise ValidationError("The end date must be on or after the start date.")
        for date, op in [(first, ">="), (last, "<")]:
            if date:
                boundary = datetime.combine(date, time.min)
                if op == "<":
                    boundary += timedelta(days=1)
                domain.append(("start_datetime", op, fields.Datetime.to_string(
                    BANGKOK.localize(boundary).astimezone(utc))))
        rows = self.search_fetch(domain, [
            "category_id", "resource_id", "state", "start_datetime", "end_datetime",
        ])
        states = dict(self._fields["state"]._description_selection(self.env))
        counts, trend, by_category, by_resource, seconds = (Counter() for _ in range(5))
        unit = filters.get("unit", "day")
        for row in rows:
            day = utc.localize(row.start_datetime).astimezone(BANGKOK).date()
            if unit == "week":
                day -= timedelta(days=day.weekday())
            elif unit == "month":
                day = day.replace(day=1)
            trend[day.isoformat()] += 1
            counts[row.state] += 1
            by_category[row.category_id.id] += 1
            by_resource[row.resource_id.id] += 1
            if row.state in ("confirmed", "completed"):
                seconds[row.resource_id.id] += (row.end_datetime - row.start_datetime).total_seconds()

        names = {c.id: c.name for c in categories}
        ranked = [{
            "id": res.id, "name": res.name, "category": names.get(res.category_id.id, ""),
            "count": by_resource[res.id], "hours": round(seconds[res.id] / 3600, 2),
        } for res in resources if by_resource[res.id]]
        selected = filters.get("category_id")
        return {
            "total": len(rows), "domain": domain,
            "states": [{"id": k, "name": v, "count": counts[k]} for k, v in states.items()],
            "categories": [{"id": c.id, "name": c.name, "count": by_category[c.id]}
                           for c in categories if c.active or by_category[c.id] or selected == c.id],
            "resources": [{"id": res.id, "name": res.name, "category": res.category_id.id}
                          for res in resources if res.active or res.id == filters.get("resource_id")],
            "ranked": sorted(ranked, key=lambda x: (-x["count"], x["name"])),
            "trend": [{"name": day, "count": trend[day]} for day in sorted(trend)],
        }
