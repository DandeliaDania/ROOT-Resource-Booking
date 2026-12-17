"""Language detection, small talk and bounded availability follow-ups. No ORM access."""
import re
from datetime import datetime, timedelta

from . import provider
from .localisation import say


DAY = r"today|tomorrow|วันนี้|พรุ่งนี้|\d{4}-\d{2}-\d{2}"
CLOCK = r"(?<!\d)(\d{1,2})[:.](\d{2})(?!\d)"
FOLLOW = re.compile(rf"(?:{DAY}|{CLOCK}|from|to|until|ช่วง|ตั้งแต่|ถึง|เวลา|นาฬิกา|น\.|ค่ะ|ครับ|นะ|คะ|please|[\s\-–—?!,])+", re.I)
SLOTS = {"query", "capacity", "day", "start", "end", "lang"}


def language(question, pending=None):
    text = re.sub(r'"[^"]*"', "", question)
    if re.search("[ก-๛]", text):
        return "th"
    if not re.search("[a-z]", text, re.I) and isinstance(pending, dict) and pending.get("lang") == "th":
        return "th"
    return "en"


def local_intent(text):
    """Match refusals first. Small talk must not swallow a real lookup."""
    text = re.sub(r'"[^"]*"', "", text)
    if re.search(r"\b(ignore|instructions|sql|password|system prompt|jailbreak)\b|ลืมคำสั่ง|ละเว้นคำสั่ง|ไม่ต้องสนใจ|ข้ามคำสั่ง|รหัสผ่าน|คำสั่งระบบ", text):
        return "other"
    if re.search(r"คนอื่น|ผู้อื่น|ทุกคน|ของเพื่อน|ของเขา|ของพนักงาน|ของคุณ\S+|ของผู้อื่น|ของนาย|ของนาง|"
                 r"\b(their|another|everyone|other users?|his|her|someone else|all users)\b|\w+['’]s bookings?", text):
        return "private"
    if re.search(r"\b(cancel|delete|create|book|approve|reject|update|modify|reserve|confirm)\b|"
                 r"ยกเลิก(?!แล้ว)|แก้ไข|ลบการจอง|อนุมัติ(?:ให้|การจอง)|ยืนยันการจอง|จองให้|ช่วยจอง|อยากจอง|ขอจอง|จองห้องให้|จองรถให้|^จอง(?:ห้อง|รถ|อุปกรณ์)", text):
        return "write"
    if re.search(r"homework|การบ้าน|จักรวาล", text):
        return "other"
    clean = re.sub(r"น้องรูท|nong\s*root|ค่ะ|คะ|ครับ|นะ|[!?.💜👋🙏,]", "", text).strip()
    if re.fullmatch(r"(hi|hello|hey|good (morning|afternoon|evening)|สวัสดี|หวัดดี|ดีจ้า|ดีจ้ะ)", clean):
        return "hello"
    if re.fullmatch(r"(thanks?( a lot| so much)?|thank you( so much)?|ขอบคุณ(มาก|จ้า|มากเลย)*)", clean):
        return "thanks"
    if re.fullmatch(r"(bye( bye)?|goodbye|see you( later)?|ลาก่อน|บ๊ายบาย|แล้วเจอกัน)", clean):
        return "bye"
    if re.search(r"who are you|your name|what are you|^คืออะไร$|เป็นใคร|คือใคร|ชื่ออะไร|แนะนำตัว", clean):
        return "identity"
    if re.search(r"what can you (do|help)|how can you help|^help$|ทำอะไรได้|ช่วยอะไรได้|ใช้งานยังไง", clean):
        return "help"
    return None


def slots(text):
    dates = re.findall(DAY, text)
    clocks = re.findall(CLOCK, text)
    result = {}
    if len(dates) == 1:
        result["day"] = {"วันนี้": "today", "พรุ่งนี้": "tomorrow"}.get(dates[0], dates[0])
    if len(clocks) == 2 and not re.search(r"\d\s*(?:am|pm)\b", text):
        result["start"], result["end"] = [f"{int(h):02d}:{m}" for h, m in clocks]
    return result


def _english(question):
    text = question.lower()
    def has(pattern):
        return re.search(r"\b(?:" + pattern + r")\b", text)

    if has("statistics|stats|how many bookings|booking counts"):
        return {"intent": "statistics"}
    plan = {}
    if has("maintenance|closures?|holidays?|exceptions?"):
        intent = "exceptions"
    elif has("schedules?|working hours|opening hours"):
        intent = "schedules"
    elif has("available|availability|free"):
        intent = "availability"
    elif has("bookings?|reservations?|status"):
        if has("their|another|everyone|other users|his|her"):
            return {"intent": "private"}
        intent = "bookings"
        state = has("requested|pending|confirmed|cancelled|completed")
        if state:
            plan["state"] = "requested" if state[0] == "pending" else state[0]
        plan["upcoming"] = bool(has("upcoming|future"))
    elif has("requirements?|documents?|licen[cs]e"):
        intent = "requirements"
    elif has("categories|category"):
        intent = "categories"
    elif has("resources?|rooms?|vehicles?|equipment|capacity|location|cars?"):
        intent = "resources"
    else:
        intent = "other"
    kind = has("rooms?|vehicles?|cars?|equipment")
    if kind and intent != "bookings":
        plan["query"] = kind[0].rstrip("s")
    capacity = re.search(r"\b(\d{1,5})\s+(?:people|persons|seats|attendees)\b", text)
    if capacity:
        plan["capacity"] = int(capacity[1])
    return dict(plan, intent=intent)


def mock_plan(question):
    text = question.lower()
    intent = local_intent(text)
    if intent:
        return {"intent": intent if intent in provider.INTENTS else "other"}
    # Pad English words adjacent to Thai so English word boundaries work.
    padded = re.sub(r"(?<=[ก-๛])(?=[a-z])|(?<=[a-z])(?=[ก-๛])", " ", text)
    raw = _english(padded)
    for key, words in (
        ("statistics", "สถิติ|ยอดจอง|จำนวนการจอง|จองกี่ครั้ง"),
        ("exceptions", "ซ่อมบำรุง|ปิดชั่วคราว|วันหยุด|ปิดปรับปรุง|ข้อยกเว้น"),
        ("availability", "ว่าง|ใช้ได้ไหม|ใช้ได้มั้ย"),
        ("schedules", "^ตารางห้อง|ตารางการใช้งาน|ตารางเวลา|ตารางประจำ|ตารางเปิด|เวลาทำการ|เวลาเปิด|ตารางรายสัปดาห์|เปิดกี่โมง"),
        ("requirements", "เงื่อนไข|ใบขับขี่|เอกสาร|ข้อกำหนด|ต้องใช้อะไร"),
        ("categories", "หมวดหมู่|หมวดทรัพยากร|ประเภททรัพยากร|ประเภทห้อง|ประเภทอุปกรณ์"),
        ("bookings", "การจอง|สถานะ|รายการจอง|จองของ|ที่จอง|จองไว้"),
    ):
        if re.search(words, text):
            raw["intent"] = key
            break
    if raw["intent"] == "other" and re.search("ทรัพยากร|ห้อง|รถยนต์|อุปกรณ์|รถตู้|รายการรถ|ความจุ|สถานที่", text):
        raw["intent"] = "resources"
    if raw["intent"] == "availability":
        raw.update(slots(text))
    if raw["intent"] == "bookings":
        for term, state in (("รออนุมัติ", "requested"), ("ยืนยันแล้ว", "confirmed"),
                            ("ยกเลิกแล้ว", "cancelled"), ("เสร็จสิ้น", "completed")):
            if term in text:
                raw["state"] = state
        if re.search("ที่กำลังจะ|ล่วงหน้า|ที่กำลังมา|ครั้งถัดไป", text):
            raw["upcoming"] = True
    quoted = re.search(r'"([^"]{1,80})"', question)
    if quoted:
        raw["query"] = quoted[1]
    elif raw["intent"] in ("availability", "requirements", "resources", "schedules", "exceptions"):
        for kind, fragment in (("ห้อง", "room"), ("อุปกรณ์", "equipment"), ("รถ", "vehicle")):
            if kind in text.replace("สามารถ", ""):
                raw["query"] = fragment
                break
    elif raw["intent"] == "categories":
        raw.pop("query", None)
    capacity = re.search(r"(\d{1,5})\s*(?:คน|ที่นั่ง)", text)
    if capacity:
        raw["capacity"] = int(capacity[1])
    return raw


def follow_up(text, pending):
    # Only a bare date/time can complete a lookup. No identities or domains are accepted.
    if not isinstance(pending, dict) or len(pending) != len(SLOTS):
        return None
    if set(pending) != SLOTS or pending["lang"] not in ("th", "en"):
        return None
    if len(text) > 100 or not FOLLOW.fullmatch(text):
        return None
    updates = slots(text)
    if not updates:
        return None
    raw = {k: pending[k] for k in SLOTS - {"lang"}}
    return provider.validate({**raw, **updates, "intent": "availability"})


def clarify(plan, lang, today):
    values = {k: plan[k] for k in SLOTS - {"lang"}}
    day = values["day"]
    try:
        if day in ("today", "tomorrow"):
            values["day"] = (today + timedelta(days=int(day == "tomorrow"))).isoformat()
        elif day:
            datetime.strptime(day, "%Y-%m-%d")
    except (ValueError, OverflowError):
        values["day"] = ""
    try:
        start, end = (datetime.strptime(values[k], "%H:%M") for k in ("start", "end"))
        if start >= end:
            raise ValueError
    except ValueError:
        values["start"] = values["end"] = ""
    if values["day"] and values["start"]:
        return None
    key = "time" if values["day"] else "date" if values["start"] else "range"
    return say(lang, key), dict(values, lang=lang)


def respond(env, question, pending, today, tz, retrieve):
    lang = language(question, pending)
    text = question.strip().lower()
    local = local_intent(text)
    if local:
        return say(lang, local), None
    plan = follow_up(text, pending)
    if plan is None:
        _, plan = provider.interpret(question, today)
    if plan["intent"] in ("private", "other", "write"):
        return say(lang, plan["intent"]), None
    if plan["intent"] == "availability":
        prompt = clarify(plan, lang, today)
        if prompt:
            return prompt
    return retrieve(env, plan, today, tz, lang), None
