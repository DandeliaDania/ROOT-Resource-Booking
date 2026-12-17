/** @odoo-module **/

import { user } from "@web/core/user";
import { registry } from "@web/core/registry";
import { deserializeDateTime, serializeDateTime } from "@web/core/l10n/dates";
import { calendarView } from "@web/views/calendar/calendar_view";
import { CalendarCommonRenderer } from "@web/views/calendar/calendar_common/calendar_common_renderer";

const zone = "Asia/Bangkok";
const now = () => luxon.DateTime.now().setZone(zone);

class BookingCalendarController extends calendarView.Controller {
    get today() {
        return now().toFormat("d");
    }
    async setDate(move) {
        if (move === "today") {
            return this.model.load({date: now().startOf("day")});
        }
        return super.setDate(move);
    }
}

const colors = {
    available: "#18864B", requested: "#CB6300", confirmed: "#BC3542", closed: "#687480",
};
const labels = {
    available: "Available", requested: "Requested", confirmed: "Confirmed", closed: "Closed",
};

class BookingCalendarModel extends calendarView.Model {
    async load(params = {}) {
        const date = params.date || this.meta.date;
        const day = date ? date.setZone(zone, {keepLocalTime: true})
            : params.context?.initial_date ? deserializeDateTime(params.context.initial_date, {tz: zone})
            : now();
        return super.load({...params, date: day.startOf("day")});
    }

    normalizeRecord(raw) {
        const rec = super.normalizeRecord(raw);
        rec.start = rec.start.setZone(zone);
        rec.end = rec.end.setZone(zone);
        rec.isTimeHidden = rec.isAllDay || !rec.start.hasSame(rec.end, "day");
        return rec;
    }

    computeDomain(data) {
        const domain = super.computeDomain(data);
        if (this.meta.availabilityResource && this.scale !== "year") {
            domain.push(["resource_id", "=", this.meta.availabilityResource]);
        }
        return domain;
    }

    makeContextDefaults(rawRecord) {
        const context = super.makeContextDefaults(rawRecord);
        const resource = this.data.resources?.find((r) => r.id === this.meta.availabilityResource);
        if (resource && this.scale !== "year") {
            context.default_resource_id = resource.id;
            context.default_category_id = resource.category_id[0];
            context.default_company_id = resource.company_id[0];
        }
        return context;
    }

    async loadRecords(data) {
        const selected = this.meta.availabilityResource;
        const records = await super.loadRecords(data);
        for (const record of Object.values(records)) {
            record.colorIndex = colors[record.rawRecord.state] || colors.closed;
        }
        data.periods = [];
        if (this.scale !== "year") {
            data.resources = await this.orm.searchRead("booking.resource", [
                ["active", "=", true], ["category_id.active", "=", true],
                ["company_id", "in", user.context.allowed_company_ids],
            ], ["display_name", "category_id", "company_id"]);
            if (selected) {
                data.periods = await this.orm.call("booking.resource", "calendar_periods", [
                    selected, serializeDateTime(data.range.start),
                    serializeDateTime(data.range.end.plus({ milliseconds: 1 })),
                ]);
            }
        }
        return records;
    }
}

class BookingPeriodsRenderer extends CalendarCommonRenderer {
    get options() {
        return {...super.options, timeZone: zone};
    }

    fcEventToRecord(event) {
        const record = super.fcEventToRecord(event);
        const old = this.props.model.records[event.id];
        for (const key of ["start", "end"]) {
            const value = event[key] || (key === "start" && event.date);
            if (!value) continue;
            let dt = luxon.DateTime.fromJSDate(value, {zone});
            if (key === "end" && event.allDay && ["week", "month"].includes(this.props.model.scale)) {
                dt = dt.minus({days: 1});
            }
            if (old && this.props.model.scale === "month") {
                dt = dt.set({hour: old[key].hour, minute: old[key].minute, second: old[key].second});
            }
            record[key] = dt;
        }
        return record;
    }

    isSelectionAllowed(event) {
        const date = value => luxon.DateTime.fromJSDate(value, {zone});
        return event.allDay || date(event.start).hasSame(date(event.end), "day");
    }

    headerTemplateProps(date) {
        if (this.props.model.scale === "month") return super.headerTemplateProps(date);
        const {weekdayShort, weekdayLong, day} = luxon.DateTime.fromJSDate(date, {zone});
        return {weekdayShort, weekdayLong, day, scale: this.props.model.scale};
    }

    mapRecordsToEvents() {
        const events = super.mapRecordsToEvents();
        const { records, data } = this.props.model;
        for (const [index, [from, until, state]] of data.periods.entries()) {
            const start = deserializeDateTime(from, {tz: zone});
            const end = deserializeDateTime(until, {tz: zone});
            // Retain normal interactions for bookings already visible under record rules.
            if (Object.values(records).some((record) =>
                record.rawRecord.state === state && record.start <= start && record.end >= end
            )) {
                continue;
            }
            events.push({
                id: "period-" + index, title: labels[state], start: start.toISO(), end: end.toISO(),
                editable: false, backgroundColor: colors[state], borderColor: colors[state],
                textColor: "#FFFFFF",
            });
        }
        return events;
    }

    onEventClick(info) {
        if (!info.event.id.startsWith("period-")) {
            return super.onEventClick(info);
        }
        const index = Number(info.event.id.slice("period-".length));
        const [from, until, state] = this.props.model.data.periods[index];
        if (state === "available") {
            return this.props.createRecord({
                start: deserializeDateTime(from, {tz: zone}), end: deserializeDateTime(until, {tz: zone}), isAllDay: false,
            });
        }
    }
}

class BookingYearRenderer extends calendarView.Renderer.components.year {
    onDateClick(info) {
        const date = luxon.DateTime.fromISO(info.dateStr, {zone});
        if (this.env.isSmall) return this.props.model.load({date, scale: "day"});
        const records = Object.values(this.props.model.records).filter(
            record => record.start < date.plus({days: 1}) && record.end > date
        );
        this.popover.close();
        if (records.length) this.openPopover(info.dayEl, date, records);
        else if (this.props.model.canCreate) this.props.createRecord({start: date, isAllDay: true});
    }

    async onSelect(info) {
        this.popover.close();
        await this.props.createRecord({
            start: luxon.DateTime.fromISO(info.startStr, {zone}),
            end: luxon.DateTime.fromISO(info.endStr, {zone}).minus({days: 1}),
            isAllDay: true,
        });
        this.unselect();
    }

    get options() {
        return {...super.options, timeZone: zone};
    }
}

class BookingCalendarRenderer extends calendarView.Renderer {
    static components = {
        ...calendarView.Renderer.components,
        year: BookingYearRenderer, day: BookingPeriodsRenderer, week: BookingPeriodsRenderer, month: BookingPeriodsRenderer,
    };
}

registry.category("views").add("room_booking_calendar", {
    ...calendarView,
    Controller: BookingCalendarController,
    Model: BookingCalendarModel,
    Renderer: BookingCalendarRenderer,
    buttonTemplate: "room_booking.CalendarButtons",
});
