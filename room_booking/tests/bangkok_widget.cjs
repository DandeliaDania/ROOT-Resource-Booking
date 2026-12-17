const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const read = file => fs.readFileSync(file, "utf8");
const web = "odoo/odoo/addons/web/static";
const luxon = Function(read(web + "/lib/luxon/luxon.js") + ";return luxon")();
const dates = read(web + "/src/core/l10n/dates.js");
const serialize = Function("dateTimeCache","SERVER_DATETIME_FORMAT",
    dates.match(/function serializeDateTime\(value\) \{[\s\S]*?\n\}/)[0] + ";return serializeDateTime"
)(new WeakMap(),"yyyy-MM-dd HH:mm:ss");
// Exercise the installed Odoo parser and picker selection methods without a DOM.
const localization = {dateFormat:"dd/MM/yyyy", timeFormat:"h:mm a"};
const core = name => read(web + "/src/core/" + name + ".js");
function load(source, deps, result) {
    return Function(...Object.keys(deps), source.replace(/^import [^;]*;/gm, "")
        .replace(/^export /gm, "") + "\nreturn " + result)(...Object.values(deps));
}
const parse = load(dates.match(/function parseDateTime\(value, options = \{\}\) \{[\s\S]*?\n\}/)[0],
    {...luxon, isValidDate: d => d.isValid}, "parseDateTime");
const Time = load(core("l10n/time"), {luxon, localization}, "Time");
const Component = class {};
const TimePicker = load(core("time_picker/time_picker"),
    {Time, Component, Dropdown:class {}, DropdownItem:class {}}, "TimePicker");
const DateTimePicker = load(core("datetime/datetime_picker"), {
    Component, luxon, TimePicker, Time, localization, _t:s=>s, isInRange:()=>true,
    MIN_VALID_DATE:luxon.DateTime.utc(1900), MAX_VALID_DATE:luxon.DateTime.utc(2100),
}, "DateTimePicker");
let Widget, config, Popup;
const services = {popover:{}, datetime_picker:{create:p=>{config=p;}}};
const source = read(path.join(__dirname,"../static/src/js/booking_form.js"));
load(source, {
    registry:{category:()=>({add:(_,f)=>{Widget=f.component;}})},
    useSubEnv:env=>{services.local=env.services.datetime_picker;},
    DateTimeField:class {
        setup(){ services.local.create({pickerProps:{type:"datetime"}}); }
        getRecordValue(){ return this.raw; }
    },
    dateTimeField:{}, DateTimePickerPopover:Component, DateTimePicker, TimePicker,
    localization, luxon, Time, makePopover:(_,component)=>{Popup=component;},
}, "BangkokDateTime");
const widget = new Widget();
widget.env={services};
widget.setup();
config.createPopover();
const Picker = Popup.components.DateTimePicker;
const clock = new Picker.components.TimePicker();
assert.equal(config.showSeconds,false);
assert.equal(config.pickerProps.tz,"Asia/Bangkok");
assert.equal(clock.getSuggestions({minutesRounding:1})[36].toString(),"09:00");
assert.equal(clock.getSuggestions({minutesRounding:1})[72].toString(),"18:00");
for (const zone of ["Asia/Bangkok","Asia/Shanghai","Europe/London","America/New_York"]) {
    process.env.TZ=zone;
    assert.equal(luxon.DateTime.local().zoneName,zone);
    for (const day of ["2026-12-18","2026-06-18"]) {
        for (const [hour,utc] of [["09","02"],["18","11"]]) {
            const input = day.split("-").reverse().join("/")+" "+hour+":00";
            const typed = parse(input,{tz:config.pickerProps.tz,format:config.format});
            const expected=day+" "+utc+":00:00";
            assert.equal(serialize(typed),expected);
            const picker=new Picker();
            let chosen;
            picker.props={type:"datetime",onSelect:value=>{chosen=value;}};
            picker.values=[typed.startOf("day")];
            picker.state={timeValues:[]};
            picker.onTimeChange(0,new Time({hour:Number(hour)}));
            assert.equal(serialize(chosen),expected);
            widget.raw=chosen.toLocal().plus({seconds:37});
            widget.values=[widget.getRecordValue()];
            assert.equal(widget.getFormattedValue(0),input);
            assert.equal(widget.raw.second,37);
        }
    }
    console.log(zone,"passed");
}
