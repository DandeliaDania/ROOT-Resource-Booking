"""Read-only ROOT queries. No model, field or domain comes from the provider."""
from datetime import datetime, timedelta

from pytz import utc
from pytz.exceptions import InvalidTimeError


from .localisation import format_rows, say


LIMIT = 10
UNCERTAIN = say("en", "uncertain")
EMPTY = say("en", "empty")
STATES = ("requested", "confirmed", "completed", "cancelled")


def _stamp(value, tz):
    return utc.localize(value).astimezone(tz).strftime("%Y-%m-%d %H:%M")


def _hour(value):
    minutes = round(value * 60)
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _matching(fields, query):
    if not query:
        return []
    # Match generic resource terms in both naming conventions. Display stored names unchanged.
    terms = {"room": ("room", "ห้อง"), "vehicle": ("vehicle", "car", "รถ"),
             "equipment": ("equipment", "อุปกรณ์")}.get(query, (query,))
    clauses = [(field, "ilike", term) for field in fields for term in terms]
    return ["|"] * (len(clauses) - 1) + clauses


def _interval(plan, today, tz):
    day = plan["day"]
    if day in ("today", "tomorrow"):
        day = today + timedelta(days=int(day == "tomorrow"))
    else:
        day = datetime.strptime(day, "%Y-%m-%d").date()
    times = []
    for key in ("start", "end"):
        local = datetime.combine(day, datetime.strptime(plan[key], "%H:%M").time())
        times.append(tz.localize(local, is_dst=None).astimezone(utc).replace(tzinfo=None))
    if times[0] >= times[1]:
        raise ValueError
    return times


def _availability(env, plan, domain, today, tz, lang):
    try:
        start, end = _interval(plan, today, tz)
    except (ValueError, InvalidTimeError, OverflowError):
        return say(lang, "range")
    # A restricted search returning no rows cannot prove that the slot is free.
    for model in ("booking.booking", "booking.availability", "booking.category_schedule",
                  "booking.category_schedule_line"):
        if not env[model].has_access("read") or not env["ir.rule"]._compute_domain(model, "read").is_true():
            return say(lang, "uncertain")
    resources = env["booking.resource"].search(domain, limit=31)
    if len(resources) > 30:
        return say(lang, "narrow")
    if not resources:
        return say(lang, "empty")
    bookings = env["booking.booking"]
    busy = bookings.search([
        ("resource_id", "in", resources.ids),
        ("state", "in", bookings._BLOCKING_STATES),
        ("start_datetime", "<", end), ("end_datetime", ">", start),
    ]).resource_id
    free = [r for r in resources if r not in busy and r._open_periods(start, end) == [(start, end)]]
    if not free:
        return say(lang, "busy")
    span = f"{_stamp(start, tz)} – {_stamp(end, tz)}"
    lines = [say(lang, "free", span=span, zone=tz.zone), *(r.name for r in free[:LIMIT])]
    if len(free) > LIMIT:
        lines.append(say(lang, "more"))
    return "\n".join(lines)


def retrieve(env, plan, today, tz, lang="en"):
    intent, query = plan["intent"], plan["query"]
    if intent in ("other", "write", "private"):
        return say(lang, intent)
    company = [("company_id", "=", env.company.id)]
    active = company + [("active", "=", True)]
    zone = tz.zone
    if intent == "categories":
        records = env["booking.category"].search(active + _matching(["name"], query), limit=LIMIT + 1)
        rows = [(c.name, c.requires_driver_license) for c in records]
    elif intent == "statistics":
        bookings = env["booking.booking"]
        rows = [(state, bookings.search_count(company + [("state", "=", state)])) for state in STATES]
    elif intent == "bookings":
        domain = company + [("user_id", "=", env.uid)]
        if query:
            domain += ["|", ("name", "ilike", query), ("resource_id.name", "ilike", query)]
        if plan["state"]:
            domain.append(("state", "=", plan["state"]))
        if plan["upcoming"]:
            domain += [("end_datetime", ">", datetime.utcnow()),
                       ("state", "in", env["booking.booking"]._BLOCKING_STATES)]
        records = env["booking.booking"].search(domain, order="start_datetime asc" if plan["upcoming"]
                                                else "start_datetime desc", limit=LIMIT + 1)
        rows = [(f"{b.name} · {b.resource_id.name}", b.state, _stamp(b.start_datetime, tz),
                 _stamp(b.end_datetime, tz)) for b in records]
    elif intent == "schedules":
        domain = active + [("category_id.active", "=", True)] + _matching(["category_id.name"], query)
        records = env["booking.category_schedule"].search(domain, limit=LIMIT + 1)
        zone = env.company.resource_calendar_id.tz or "UTC"
        rows = []
        for schedule in records:
            periods = [(int(line.dayofweek), None if line.closed else
                        f"{_hour(line.hour_from)}-{_hour(line.hour_to)}") for line in schedule.line_ids]
            rows.append((schedule.category_id.name, schedule.date_start, schedule.date_end, periods))
    elif intent == "exceptions":
        scope = active + [("kind", "in", ("maintenance", "closure", "public_holiday")),
                          ("end_datetime", ">", datetime.utcnow())]
        scope += _matching(["resource_id.name", "category_id.name", "resource_id.category_id.name"], query)
        records = env["booking.availability"].search(scope, limit=LIMIT + 1)
        rows = [((w.resource_id or w.category_id).name, w.kind, _stamp(w.start_datetime, tz),
                 _stamp(w.end_datetime, tz)) for w in records]
    elif intent in ("availability", "resources", "requirements"):
        domain = active + [("category_id.active", "=", True), ("capacity", ">=", plan["capacity"])]
        domain += _matching(["name", "category_id.name"], query)
        if intent == "availability":
            return _availability(env, plan, domain, today, tz, lang)
        records = env["booking.resource"].search(domain, limit=LIMIT + 1)
        rows = [(r.name, r.category_id.name, r.capacity, r.location, r.category_id.requires_driver_license,
                 r.requires_attachment, r.attachment_requirement_title) for r in records]
    else:
        return say(lang, "empty")
    reply = format_rows(lang, intent, rows[:LIMIT], zone)
    if len(rows) > LIMIT:
        reply += "\n" + say(lang, "more")
    return reply
