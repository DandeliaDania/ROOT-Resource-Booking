/** @odoo-module **/

import { Component, useState, useRef, useEffect } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useBus, useService } from "@web/core/utils/hooks";
import { rpc } from "@web/core/network/rpc";
import { user } from "@web/core/user";

export class NongRoot extends Component {
    static template = "root_ai_assistant.NongRoot";
    static props = {};

    setup() {
        const action = useService("action");
        this.avatar = "/root_ai_assistant/static/src/img/nong_root.jpeg";
        this.generation = 0;
        this.state = useState({
            visible: false, open: false, large: false, busy: false,
            draft: "", messages: [], error: "", mode: "", pending: null,
            thai: user.context.lang?.startsWith("th") || false,
        });
        this.feed = useRef("feed");
        this.input = useRef("input");
        const sync = () => {
            this.state.visible = action.currentController?.action?.tag === "room_booking.root_dashboard";
        };
        useBus(this.env.bus, "ACTION_MANAGER:UI-UPDATED", sync);
        sync();
        useEffect(() => {
            const el = this.feed.el;
            if (el) el.scrollTop = el.scrollHeight;
        }, () => [this.feed.el, this.state.messages.length, this.state.busy, this.state.large]);
        useEffect(() => {
            this.input.el?.focus();
        }, () => [this.input.el, this.state.large]);
    }

    get prompts() {
        return this.state.thai
            ? ["พรุ่งนี้มีห้องว่าง 09:00-10:00 ไหม", "การจองของฉัน", "ตารางประจำสัปดาห์",
                "เงื่อนไขการจอง", "สถิติการจอง", "หมวดหมู่ทรัพยากร"]
            : ["Available tomorrow 09:00-10:00", "My bookings", "Weekly schedules",
                "Resource requirements", "Booking statistics", "List categories"];
    }

    get indicator() {
        const { mode, thai } = this.state;
        if (mode === "demo") return thai ? "โหมดทดลอง · ข้อมูลจริงจาก ROOT" : "Demo mode · Live ROOT data";
        if (mode === "ai") return thai ? "โหมด AI · ข้อมูลจาก ROOT" : "AI mode · ROOT data";
        return "";
    }

    onKeydown(event) {
        if (event.key === "Escape") this.minimise();
    }

    openChat() { this.state.open = true; }
    minimise() { this.state.open = false; }
    toggleSize() { this.state.large = !this.state.large; }

    async send(text) {
        const s = this.state;
        const question = (text || s.draft).trim();
        if (!question || s.busy || question.length > 500) return;
        const generation = this.generation;
        if (/[ก-๛]/.test(question)) s.thai = true;
        else if (/[a-z]/i.test(question)) s.thai = false;
        s.busy = true;
        s.error = "";
        s.draft = "";
        s.messages.push({ question });
        if (s.messages.length > 20) s.messages.shift();
        const turn = s.messages[s.messages.length - 1];
        try {
            const result = await rpc("/root_ai_assistant/ask", {
                question, pending: s.pending, company_id: user.activeCompany.id,
            });
            if (generation !== this.generation) return;
            s.mode = result.mode;
            s.thai = result.lang === "th";
            s.pending = result.pending || null;
            turn.answer = result.answer;
        } catch {
            if (generation !== this.generation) return;
            s.error = s.thai ? "น้องรูทเชื่อมต่อไม่ได้ค่ะ ลองอีกครั้งนะคะ" : "I couldn't connect. Please try again.";
            if (!s.draft) s.draft = question;
        } finally {
            if (generation === this.generation) {
                s.busy = false;
                this.input.el?.focus();
            }
        }
    }

    close() {
        this.generation++;
        Object.assign(this.state, { busy: false, pending: null, open: false, large: false, draft: "", messages: [], error: "" });
    }
}

registry.category("main_components").add("root_ai_assistant.NongRoot", { Component: NongRoot });
