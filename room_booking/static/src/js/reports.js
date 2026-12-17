/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class Reports extends Component {
    static template = "room_booking.Reports";
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({tab: "summary", filters: {unit: "month"}, data: null, busy: false});
        this.sequence = 0;
        onWillStart(() => this.refresh());
    }
    async refresh() {
        const token = ++this.sequence;
        this.state.busy = true;
        try {
            const data = await this.orm.call("booking.booking", "root_report", [{...this.state.filters}]);
            if (token === this.sequence) this.state.data = data;
        } finally {
            if (token === this.sequence) this.state.busy = false;
        }
    }
    change(ev) {
        const {name, value} = ev.target;
        const f = this.state.filters;
        f[name] = name.endsWith("_id") ? Number(value) : value;
        if (name === "category_id") f.resource_id = 0;
        if (!this.invalid) return this.refresh();
    }
    get invalid() {
        const f = this.state.filters;
        return f.from && f.to && f.from > f.to;
    }
    get categories() {
        const f = this.state.filters;
        return this.state.data.categories.filter(c => !f.category_id || c.id === f.category_id);
    }
    get resources() {
        const f = this.state.filters;
        return this.state.data.resources.filter(r => !f.category_id || r.category === f.category_id);
    }
    peak(rows) {
        return rows.reduce((max, row) => Math.max(max, row.count), 1);
    }
    get ticks() {
        const top = this.peak(this.categories);
        const step = Math.max(1, Math.ceil(top / 4));
        return Array.from({length: Math.ceil(top / step) + 1}, (_, i) => i * step);
    }
    analyze() {
        return this.action.doAction({
            type: "ir.actions.act_window", name: "Booking analysis - Thailand Time (UTC+7)",
            res_model: "booking.booking", domain: this.state.data.domain,
            context: {tz: "Asia/Bangkok", group_by: ["state"]},
            views: [[false,"graph"], [false,"pivot"], [false,"list"], [false,"form"]],
        });
    }
}
registry.category("actions").add("room_booking.reports", Reports);
