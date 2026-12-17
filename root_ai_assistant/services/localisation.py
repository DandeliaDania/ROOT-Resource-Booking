"""Local wording only. Values supplied by ROOT are never translated or reinterpreted."""

COPY = {
    "hello": ("Hi! I'm Nong ROOT 💜 Can I help you find a room, check equipment or look up a booking?",
              "สวัสดีค่ะ น้องรูทเองนะคะ 💜 วันนี้ให้ช่วยหาห้องประชุม เช็กอุปกรณ์ หรือดูการจองดีคะ?"),
    "thanks": ("You're welcome! I'm here whenever you need a hand 💜",
               "ยินดีมากเลยค่ะ เรียกน้องรูทได้เสมอนะคะ 💜"),
    "bye": ("See you next time! Have a lovely day.", "แล้วพบกันใหม่นะคะ ขอให้วันนี้เป็นวันที่ดีค่ะ 💜"),
    "identity": ("I'm Nong ROOT, your room and equipment booking assistant. I can look things up, but only you can make changes in ROOT.",
                 "น้องรูทเป็นผู้ช่วยค้นหาข้อมูลในระบบจองห้องและอุปกรณ์ของ ROOT ค่ะ น้องรูทดูข้อมูลให้ได้ แต่ทำรายการแทนไม่ได้นะคะ"),
    "help": ("I can check free times, resources, requirements, schedules, closures, your bookings and booking counts. Try “Which rooms are free tomorrow 09:00-10:00?”",
             "น้องรูทช่วยหาห้องและอุปกรณ์ว่าง ดูเงื่อนไข ตารางเวลา ช่วงปิดให้บริการ การจองของคุณ และสถิติได้ค่ะ ลองถามว่า “พรุ่งนี้มีห้องว่าง 09:00-10:00 ไหม”"),
    "other": ("I specialise in ROOT's booking system. I can help you find rooms or equipment, or check your bookings instead. 💜",
              "น้องรูทเชี่ยวชาญเรื่องการจองใน ROOT ค่ะ ถ้าอยากหาห้องประชุม อุปกรณ์ว่าง หรือเช็กการจอง น้องรูทพร้อมช่วยนะคะ 💜"),
    "write": ("I can look up information only. Please use ROOT to make or change a booking.",
              "น้องรูทช่วยดูข้อมูลได้อย่างเดียวค่ะ หากต้องการทำรายการ กรุณาใช้หน้าการจองใน ROOT นะคะ"),
    "private": ("I can only show your own booking details.", "น้องรูทแสดงรายละเอียดได้เฉพาะการจองของคุณเองค่ะ"),
    "denied": ("You'll need ROOT Overview access to use this assistant.", "ต้องมีสิทธิ์เข้าหน้าภาพรวมของ ROOT จึงจะใช้น้องรูทได้ค่ะ"),
    "invalid": ("Please enter a question of up to 500 characters.", "พิมพ์คำถามไม่เกิน 500 ตัวอักษรนะคะ"),
    "provider": ("I couldn't process that question just now. Please try again or use ROOT directly.",
                 "ตอนนี้น้องรูทยังตอบคำถามนี้ไม่ได้ค่ะ ลองอีกครั้งหรือเปิดดูใน ROOT ได้เลยนะคะ"),
    "access": ("I can't verify that with your current permissions.", "สิทธิ์ของคุณยังไม่เพียงพอให้น้องรูทตรวจสอบข้อมูลนี้ค่ะ"),
    "error": ("I couldn't verify that information. Please try again.", "น้องรูทยังตรวจสอบข้อมูลไม่ได้ค่ะ ลองอีกครั้งนะคะ"),
    "empty": ("I couldn't find a match in ROOT. Try a different name or search term.",
              "น้องรูทไม่พบข้อมูลที่ตรงกันใน ROOT ค่ะ ลองใช้ชื่อหรือคำค้นอื่นนะคะ"),
    "uncertain": ("I can't verify all bookings or opening hours. Please check with a booking administrator.",
                  "น้องรูทตรวจสอบการจองหรือเวลาเปิดให้บริการได้ไม่ครบ จึงยังยืนยันเวลาว่างไม่ได้ค่ะ กรุณาสอบถามผู้ดูแลนะคะ"),
    "narrow": ("Please narrow the search by name, category or capacity.", "ช่วยระบุชื่อ หมวดหมู่ หรือจำนวนคนเพิ่มเติมนะคะ"),
    "more": ("There are more matches. Try a narrower search.", "ยังมีรายการอื่นอีกค่ะ ลองระบุคำค้นให้เจาะจงขึ้นนะคะ"),
    "date": ("Which date should I check? Try today, tomorrow or YYYY-MM-DD.", "ให้เช็กวันไหนดีคะ? ระบุวันนี้ พรุ่งนี้ หรือปี-เดือน-วันได้เลยค่ะ"),
    "time": ("What time should I check? Please include the start and end, e.g. 09:00-10:00.",
             "ได้เลยค่ะ อยากใช้ช่วงเวลาไหนคะ? บอกเวลาเริ่มและสิ้นสุด เช่น 09:00-10:00 ได้เลยค่ะ"),
    "range": ("Please specify a date and a same-day time range, e.g. tomorrow 09:00-10:00.",
              "ขอวันที่และช่วงเวลาในวันเดียวกัน เช่น พรุ่งนี้ 09:00-10:00 นะคะ"),
    "busy": ("I found no matching resource free for that whole period. Would another time work?",
             "ไม่พบรายการที่ว่างตลอดช่วงเวลานี้ค่ะ ลองเช็กเวลาอื่นไหมคะ?"),
    "free": ("Free at last check for {span} ({zone}). Booking requirements still apply.",
             "รายการที่ว่างล่าสุดช่วง {span} ({zone}) ยังต้องตรวจสอบเงื่อนไขก่อนจองนะคะ"),
    "categories": ("Here are the resource categories I found in ROOT.", "น้องรูทพบหมวดหมู่ทรัพยากรใน ROOT ดังนี้ค่ะ"),
    "resources": ("Here are the resources I found.", "น้องรูทพบรายการต่อไปนี้ค่ะ"),
    "requirements": ("Here are the booking requirements.", "เงื่อนไขการจองของแต่ละรายการมีดังนี้ค่ะ"),
    "bookings": ("Here are your matching bookings ({zone}).", "น้องรูทพบการจองของคุณดังนี้ค่ะ ({zone})"),
    "statistics": ("Booking counts you can see in this company, across all dates", "สถิติการจองทุกวันที่คุณมีสิทธิ์ดูในบริษัทนี้ค่ะ"),
    "schedules": ("Weekly hours ({zone}). Company hours and exceptions also apply.",
                  "ตารางประจำสัปดาห์ ({zone}) ต้องดูเวลาทำการของบริษัทและข้อยกเว้นประกอบด้วยนะคะ"),
    "exceptions": ("Current and upcoming exceptions ({zone})", "ช่วงปิดให้บริการในปัจจุบันและที่กำลังจะมาถึง ({zone})"),
    "no_schedule": ("No matching weekly schedule found. Dated windows may still apply.",
                    "ไม่พบตารางประจำสัปดาห์ที่ตรงกันค่ะ อาจมีช่วงเวลาเปิดให้บริการเฉพาะวันที่กำหนดไว้"),
    "licence": ("Driver's licence required", "ต้องใช้ใบขับขี่"),
    "document": ("Supporting document required", "ต้องแนบเอกสารประกอบ"),
    "none": ("No document requirement listed", "ไม่ได้ระบุว่าต้องใช้เอกสาร"),
    "capacity": ("Capacity", "ความจุ"),
    "location": ("Location unspecified", "ไม่ระบุสถานที่"),
    "closed": ("Closed", "ปิด"),
    "no_hours": ("No opening periods", "ไม่มีช่วงเปิดให้บริการ"),
    "requested": ("Requested", "รออนุมัติ"), "confirmed": ("Confirmed", "ยืนยันแล้ว"),
    "completed": ("Completed", "เสร็จสิ้น"), "cancelled": ("Cancelled", "ยกเลิกแล้ว"),
    "maintenance": ("Maintenance", "ซ่อมบำรุง"), "closure": ("Closure", "ปิดชั่วคราว"),
    "public_holiday": ("Public holiday", "วันหยุด"),
}


def say(lang, key, **values):
    return COPY[key][int(lang == "th")].format(**values)


def format_rows(lang, intent, rows, zone):
    """Format materialised, access-checked facts without accessing the ORM."""
    def label(key):
        return say(lang, key)

    days = ("จันทร์ อังคาร พุธ พฤหัสบดี ศุกร์ เสาร์ อาทิตย์" if lang == "th"
            else "Mon Tue Wed Thu Fri Sat Sun").split()
    lines = []
    for row in rows:
        if intent == "categories":
            name, licence = row
            line = name + (" · " + label("licence") if licence else "")
        elif intent == "statistics":
            state, count = row
            line = f"{label(state)} · {count}"
        elif intent in ("exceptions", "bookings"):
            name, status, start, end = row
            line = f"{name} · {label(status)}\n  {start} – {end}"
        elif intent == "schedules":
            category, start, end, periods = row
            hours = [days[day] + " " + (span or label("closed")) for day, span in periods]
            line = f"{category} · {start} – {end}\n  " + (", ".join(hours) or label("no_hours"))
        else:
            name, category, capacity, location, licence, attachment, title = row
            docs = [label("licence")] if licence else []
            if attachment:
                docs.append(title or label("document"))
            line = (f"{name} · {category}\n  {label('capacity')} {capacity} · {location or label('location')}"
                    + "\n  " + (" · ".join(docs) or label("none")))
        lines.append("• " + line)
    if not lines:
        return label("no_schedule" if intent == "schedules" else "empty")
    return "\n".join([say(lang, intent, zone=zone), *lines])
