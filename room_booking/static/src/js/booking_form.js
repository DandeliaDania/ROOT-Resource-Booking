/** @odoo-module **/

import { useSubEnv } from "@odoo/owl";
import { DateTimePicker } from "@web/core/datetime/datetime_picker";
import { DateTimePickerPopover } from "@web/core/datetime/datetime_picker_popover";
import { localization } from "@web/core/l10n/localization";
import { Time } from "@web/core/l10n/time";
import { makePopover } from "@web/core/popover/popover_hook";
import { registry } from "@web/core/registry";
import { TimePicker } from "@web/core/time_picker/time_picker";
import { DateTimeField, dateTimeField } from "@web/views/fields/datetime/datetime_field";

const zone = "Asia/Bangkok";
const now = () => luxon.DateTime.now().setZone(zone);
const format = () => localization.dateFormat + " HH:mm";

// The stock dropdown formats each suggestion with Time.toString(), which
// otherwise follows the account's 12/24-hour preference.
class ClockTime extends Time {
    toString() {
        return String(this.hour).padStart(2, "0") + ":" + String(this.minute).padStart(2, "0");
    }
}

class BookingTimePicker extends TimePicker {
    getSuggestions(props) {
        return super.getSuggestions(props).map(value => new ClockTime(value));
    }

    updateStateValue(value) {
        super.updateStateValue(value && new ClockTime(value));
    }

    getPlaceholder() {
        return "HH:mm";
    }
}

class BookingPicker extends DateTimePicker {
    static components = { ...DateTimePicker.components, TimePicker: BookingTimePicker };

    adjustFocus(values, index) {
        super.adjustFocus(values[index] ? values : [now()], index);
    }

    getTimeValues(props) {
        const times = super.getTimeValues(props);
        if (!this.values[0]) {
            times[0] = new ClockTime({ hour: now().hour });
        }
        return times;
    }

    onTimeChange(index, time) {
        this.state.timeValues[index] = time;
        this.validateAndSelect(this.values[index] || now(), index, "time");
    }
}

class BookingPopover extends DateTimePickerPopover {
    static components = { DateTimePicker: BookingPicker };
}

export class BangkokDateTime extends DateTimeField {
    setup() {
        const { services } = this.env;
        // Keep Odoo's focus, keyboard, Apply and Clear handling. Only this
        // field receives the Bangkok parser and the 24-hour popup.
        const picker = {
            create(params) {
                const local = Object.create(params);
                local.format = format();
                local.showSeconds = false;
                local.createPopover = (_, options) =>
                    makePopover(services.popover.add, BookingPopover, options);
                Object.defineProperty(local, "pickerProps", {
                    get: () => ({ ...params.pickerProps, tz: zone, rounding: 1 }),
                });
                return services.datetime_picker.create(local);
            },
        };
        useSubEnv({ services: { ...services, datetime_picker: picker } });
        super.setup();
    }

    getRecordValue() {
        const value = super.getRecordValue();
        // Keep the original instant on the record if the field is untouched.
        return value && value.setZone(zone).startOf("minute");
    }

    getFormattedValue(index) {
        const value = this.values[index];
        return value ? value.setZone(zone).toFormat(format()) : "";
    }
}

registry.category("fields").add("root_datetime", {
    ...dateTimeField,
    component: BangkokDateTime,
});
