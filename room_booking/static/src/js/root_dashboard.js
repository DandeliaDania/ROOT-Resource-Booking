
/** @odoo-module **/

import {
    Component,
    useState,
    onWillStart,
    onMounted,
    onWillUnmount,
    useRef,
} from "@odoo/owl";

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class RootDashboard extends Component {
    static template = "room_booking.RootDashboard";

    setup() {
        // DEBUG: Component initialization
        console.log("[ROOT DEBUG] setup() started");

        onMounted(() => {
            console.log("[ROOT DEBUG] RootDashboard MOUNTED");
        });

        onWillUnmount(() => {
            console.warn("[ROOT DEBUG] RootDashboard UNMOUNTED");
        });

        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.searchInput = useRef("rootSearch");

        this.state = useState({
            loading: true,
            sidebarOpen: false,
            notificationsOpen: false,
            profileOpen: false,
            searchOpen: false,
            searchQuery: "",
            searchResults: {
                resources: [],
                bookings: [],
                categories: [],
            },
            data: {
                administrator_name: "Administrator",
                administrator_avatar: false,
                total_bookings: 0,
                active_resources: 0,
                pending_requests: 0,
                confirmed_bookings: 0,
                active_users: 0,
                recent_requests: [],
                resource_overview: [],
                unread_notifications: 0,
                notifications: [],
            },
        });

        onWillStart(async () => {
            console.log("[ROOT DEBUG] onWillStart started");
            await this.loadDashboard();
            console.log("[ROOT DEBUG] onWillStart completed");
        });
    }

    async loadDashboard() {
        console.log("[ROOT DEBUG] loadDashboard started");

        this.state.loading = true;

        try {
            const data = await this.orm.call(
                "booking.booking",
                "get_dashboard_data",
                []
            );

            console.log("[ROOT DEBUG] Dashboard data received:", data);

            this.state.data = data;
        } catch (error) {
            console.error("[ROOT DEBUG] loadDashboard ERROR:", error);

            this.notification.add(
                error?.data?.message ||
                    "Unable to load ROOT dashboard data.",
                { type: "danger" }
            );
        } finally {
            this.state.loading = false;
            console.log("[ROOT DEBUG] loadDashboard completed");
        }
    }

    async onSearch(event) {
        const query = event.target.value;

        this.state.searchQuery = query;
        this.state.searchOpen = Boolean(query.trim());

        if (!this.state.searchOpen) {
            this.state.searchResults = {
                resources: [],
                bookings: [],
                categories: [],
            };
            return;
        }

        try {
            this.state.searchResults = await this.orm.call(
                "booking.booking",
                "get_global_search_results",
                [query]
            );
        } catch (error) {
            console.error("[ROOT DEBUG] Search ERROR:", error);

            this.state.searchResults = {
                resources: [],
                bookings: [],
                categories: [],
            };
        }
    }

    openAction(xmlId) {
        console.trace(
            "[ROOT DEBUG] openAction called:",
            xmlId
        );

        this.state.sidebarOpen = false;
        this.action.doAction(xmlId);
    }

    openCreateBooking() {
        console.trace(
            "[ROOT DEBUG] openCreateBooking called"
        );

        this.action.doAction({
            type: "ir.actions.act_window",
            name: "New Booking",
            res_model: "booking.booking",
            views: [[false, "form"]],
            target: "current",
            context: {
                default_state: "requested",
            },
        });
    }

    openRecord(model, id) {
        console.trace(
            "[ROOT DEBUG] openRecord called:",
            model,
            id
        );

        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Record",
            res_model: model,
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    async approve(bookingId) {
        try {
            await this.orm.call(
                "booking.booking",
                "action_confirm_from_dashboard",
                [[bookingId]]
            );

            this.notification.add(
                "Booking confirmed.",
                { type: "success" }
            );

            await this.loadDashboard();
        } catch (error) {
            console.error("[ROOT DEBUG] Approve ERROR:", error);

            this.notification.add(
                error?.data?.message ||
                    "Unable to confirm booking.",
                { type: "danger" }
            );
        }
    }

    async reject(bookingId) {
        try {
            await this.orm.call(
                "booking.booking",
                "action_reject_from_dashboard",
                [[bookingId]]
            );

            this.notification.add(
                "Booking rejected.",
                { type: "success" }
            );

            await this.loadDashboard();
        } catch (error) {
            console.error("[ROOT DEBUG] Reject ERROR:", error);

            this.notification.add(
                error?.data?.message ||
                    "Unable to reject booking.",
                { type: "danger" }
            );
        }
    }

    toggleSidebar() {
        this.state.sidebarOpen = !this.state.sidebarOpen;
    }

    toggleNotifications() {
        this.state.notificationsOpen =
            !this.state.notificationsOpen;

        this.state.profileOpen = false;
    }

    toggleProfile() {
        this.state.profileOpen = !this.state.profileOpen;
        this.state.notificationsOpen = false;
    }

    openProfile() {
        console.trace(
            "[ROOT DEBUG] openProfile called"
        );

        this.action.doAction("base.action_res_users");
    }

    logout() {
        console.trace(
            "[ROOT DEBUG] logout called"
        );

        window.location.assign("/web/session/logout");
    }

    get todayLabel() {
        return new Intl.DateTimeFormat(undefined, {
            timeZone: "Asia/Bangkok",
            weekday: "long",
            year: "numeric",
            month: "long",
            day: "numeric",
        }).format(new Date());
    }

    formatDateTime(value) {
        if (!value) return "—";

        const date = new Date(
            value.replace(" ", "T") + "Z"
        );

        return new Intl.DateTimeFormat(undefined, {
            timeZone: "Asia/Bangkok",
            month: "short",
            day: "numeric",
            hour: "numeric",
            minute: "2-digit",
        }).format(date);
    }

    statusLabel(state) {
        return ({
            requested: "Pending",
            confirmed: "Confirmed",
            cancelled: "Cancelled",
            completed: "Completed",
        })[state] || state;
    }
}

registry.category("actions").add(
    "room_booking.root_dashboard",
    RootDashboard
);

console.log(
    "[ROOT DEBUG] Client Action registered:",
    "room_booking.root_dashboard"
);
