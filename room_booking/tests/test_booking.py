import base64
from io import BytesIO

from odoo.tools.pdf import PdfWriter
from datetime import datetime, timedelta

from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import HttpCase, TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestRoomBooking(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.resource_calendar_id.sudo().attendance_ids.unlink()
        cls.company.resource_calendar_id.sudo().write({"tz": "UTC"})
        for day in ("0", "1", "2", "3", "4"):
            cls.env["resource.calendar.attendance"].sudo().create({
                "name": "Working hours",
                "calendar_id": cls.company.resource_calendar_id.id,
                "dayofweek": day,
                "hour_from": 9.0,
                "hour_to": 18.0,
            })
        cls.category = cls.env["booking.category"].sudo().create({
            "name": "Test Category",
            "company_id": cls.company.id,
        })
        cls.category_schedule = cls.env["booking.category_schedule"].sudo().create({
            "name": "Test Category Weekly Schedule",
            "category_id": cls.category.id,
            "date_start": datetime(2026, 1, 1).date(),
            "date_end": datetime(2027, 12, 31).date(),
        })
        for day in ("0", "1", "2", "3", "4"):
            cls.env["booking.category_schedule_line"].sudo().create({
                "schedule_id": cls.category_schedule.id,
                "dayofweek": day,
                "closed": False,
                "hour_from": 9.0,
                "hour_to": 12.0,
            })
            cls.env["booking.category_schedule_line"].sudo().create({
                "schedule_id": cls.category_schedule.id,
                "dayofweek": day,
                "closed": False,
                "hour_from": 13.0,
                "hour_to": 18.0,
            })
        for day in ("5", "6"):
            cls.env["booking.category_schedule_line"].sudo().create({
                "schedule_id": cls.category_schedule.id,
                "dayofweek": day,
                "closed": True,
            })
        cls.vehicle_category = cls.env["booking.category"].sudo().create({
            "name": "Test Vehicle Category",
            "company_id": cls.company.id,
            "requires_driver_license": True,
        })
        cls.vehicle_schedule = cls.env["booking.category_schedule"].sudo().create({
            "name": "Test Vehicle Weekly Schedule",
            "category_id": cls.vehicle_category.id,
            "date_start": datetime(2026, 1, 1).date(),
            "date_end": datetime(2027, 12, 31).date(),
        })
        cls.env["booking.category_schedule_line"].sudo().create({
            "schedule_id": cls.vehicle_schedule.id,
            "dayofweek": "0",
            "closed": False,
            "hour_from": 8.0,
            "hour_to": 17.0,
        })
        cls.resource = cls.env["booking.resource"].sudo().create({
            "name": "Test Resource",
            "category_id": cls.category.id,
            "company_id": cls.company.id,
            "capacity": 4,
            "location": "Test Location",
        })
        cls.document_resource = cls.env["booking.resource"].sudo().create({
            "name": "Test Supporting Document Resource",
            "category_id": cls.category.id,
            "company_id": cls.company.id,
            "capacity": 4,
            "requires_attachment": True,
            "attachment_requirement_title": "Please upload the required supporting documents.",
        })
        cls.vehicle = cls.env["booking.resource"].sudo().create({
            "name": "Test Vehicle",
            "category_id": cls.vehicle_category.id,
            "company_id": cls.company.id,
            "capacity": 2,
        })
        cls.start = datetime(2026, 12, 21, 3, 0)
        cls.end = datetime(2026, 12, 21, 4, 0)
        cls.user = cls.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Booking Test User",
            "login": "booking_test_user",
            "group_ids": [(6, 0, [cls.env.ref("base.group_user").id,
                                  cls.env.ref("room_booking.group_booking_user").id])],
        })
        cls.user.partner_id.phone = "123456789"

    def _create_booking(self, resource=None, start=None, end=None, attendee_count=1):
        return self.env["booking.booking"].sudo().create({
            "category_id": (resource or self.resource).category_id.id,
            "resource_id": (resource or self.resource).id,
            "user_id": self.user.id,
            "company_id": self.company.id,
            "start_datetime": start or self.start,
            "end_datetime": end or self.end,
            "attendee_count": attendee_count,
        })

    def test_root_dashboard_data(self):
        data = self.env["booking.booking"].sudo().get_dashboard_data()
        self.assertIn("total_bookings", data)
        self.assertIn("active_resources", data)
        self.assertIn("pending_requests", data)
        self.assertIn("recent_requests", data)
        self.assertIn("resource_overview", data)

    def test_root_global_search(self):
        results = self.env["booking.booking"].sudo().get_global_search_results("Test")
        self.assertIn("resources", results)
        self.assertIn("bookings", results)
        self.assertIn("categories", results)

    def test_category_and_resource_creation(self):
        self.assertTrue(self.category.active)
        self.assertEqual(self.resource.category_id, self.category)
        self.assertEqual(self.resource.capacity, 4)

    def test_owner_assignment_and_phone(self):
        booking = self._create_booking()
        self.assertEqual(booking.user_id, self.user)
        self.assertEqual(booking.phone, "123456789")

    def test_capacity_validation(self):
        with self.assertRaises(ValidationError):
            self._create_booking(attendee_count=5)

    def test_overlap_validation(self):
        self._create_booking()
        with self.assertRaises(ValidationError):
            self._create_booking(start=datetime(2026, 12, 21, 3, 30))

    def test_vehicle_license_required(self):
        with self.assertRaises(ValidationError):
            self._create_booking(resource=self.vehicle)

        booking = self.env["booking.booking"].sudo().create({
            "category_id": self.vehicle_category.id,
            "resource_id": self.vehicle.id,
            "user_id": self.user.id,
            "company_id": self.company.id,
            "start_datetime": self.start,
            "end_datetime": self.end,
            "attendee_count": 1,
            "driver_license_attachment": "ZmlsZWRhdGE=",
            "driver_license_filename": "license.pdf",
        })
        self.assertTrue(booking.driver_license_attachment)

    def test_lifecycle_transition(self):
        booking = self._create_booking()
        with self.assertRaises(ValidationError):
            booking.with_context(booking_state_action=True).write({"state": "confirmed"})
        admin = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Workflow Admin", "login": "workflow_admin",
            "group_ids": [(6, 0, [self.env.ref("base.group_user").id,
                                  self.env.ref("room_booking.group_booking_administrator").id])],
        })
        booking.with_user(admin).action_confirm()
        self.assertEqual(booking.state, "confirmed")

        with self.assertRaises(ValidationError):
            booking.write({"state": "requested"})

        with self.assertRaises(ValidationError):
            booking.write({"state": "cancelled"})

    def test_cancelled_booking_does_not_block(self):
        booking = self._create_booking()
        booking.action_cancel()
        replacement = self._create_booking()
        self.assertTrue(replacement)

    def test_user_cannot_assign_another_owner(self):
        other = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Other User",
            "login": "booking_other_user",
        })
        with self.assertRaises(ValidationError):
            self.env["booking.booking"].with_user(self.user).create({
                "category_id": self.category.id,
                "resource_id": self.resource.id,
                "user_id": other.id,
                "company_id": self.company.id,
                "start_datetime": self.start,
                "end_datetime": self.end,
                "attendee_count": 1,
            })

    def test_administrator_lifecycle_permission(self):
        administrator = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Booking Test Administrator",
            "login": "booking_test_administrator",
            "group_ids": [(6, 0, [
                self.env.ref("base.group_user").id,
                self.env.ref("room_booking.group_booking_user").id,
                self.env.ref("room_booking.group_booking_administrator").id,
            ])],
        })
        booking = self._create_booking()
        booking.with_user(administrator).action_confirm()
        self.assertEqual(booking.state, "confirmed")

    def test_resource_image_upload_and_replacement(self):
        self.resource.sudo().write({
            "image_1920": "R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==",
        })
        self.assertTrue(self.resource.image_1920)
        self.assertTrue(self.resource.image_128)

        self.resource.sudo().write({"image_1920": "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"})
        self.assertTrue(self.resource.image_1920)

        booking = self._create_booking()
        self.assertEqual(booking.resource_image_1920, self.resource.image_1920)

    def test_resource_attachment_requirement_configuration(self):
        with self.assertRaises(ValidationError):
            self.document_resource.sudo().write({
                "attachment_requirement_title": False,
            })
        self.document_resource.sudo().write({
            "attachment_requirement_title": "Upload the required evidence.",
        })
        self.assertTrue(self.document_resource.requires_attachment)

    def test_resource_level_requirement_allows_same_category_difference(self):
        self.assertFalse(self.resource.requires_attachment)
        self.assertTrue(self.document_resource.requires_attachment)
        normal_booking = self._create_booking(resource=self.resource)
        self.assertTrue(normal_booking)

        with self.assertRaises(ValidationError):
            self._create_booking(resource=self.document_resource)

    def test_supporting_document_requires_valid_pdf_and_resource(self):
        pdf_content = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF"
        pdf_data = base64.b64encode(pdf_content).decode("ascii")
        booking = self.env["booking.booking"].with_user(self.user).create({
            "category_id": self.document_resource.category_id.id,
            "resource_id": self.document_resource.id,
            "user_id": self.user.id,
            "company_id": self.company.id,
            "start_datetime": self.start,
            "end_datetime": self.end,
            "attendee_count": 1,
            "supporting_document_ids": [(0, 0, {
                "name": "evidence.pdf",
                "data": pdf_data,
                "mimetype": "application/pdf",
                "resource_id": self.document_resource.id,
            })],
        })
        self.assertEqual(len(booking.supporting_document_ids), 1)
        self.assertEqual(booking.supporting_document_ids.file_size, len(pdf_content))

    def test_supporting_document_rejects_malformed_pdf(self):
        booking = self._create_booking(resource=self.resource)
        with self.assertRaises(ValidationError):
            self.env["booking.supporting_document"].with_user(self.user).create({
                "booking_id": booking.id,
                "resource_id": self.resource.id,
                "name": "broken.pdf",
                "data": base64.b64encode(b"not a pdf").decode("ascii"),
                "mimetype": "application/pdf",
            })

    def test_supporting_document_count_limit(self):
        booking = self._create_booking(resource=self.resource)
        pdf_content = b"%PDF-1.4\n%%EOF"
        pdf_data = base64.b64encode(pdf_content).decode("ascii")
        for index in range(20):
            self.env["booking.supporting_document"].sudo().create({
                "booking_id": booking.id,
                "resource_id": self.resource.id,
                "name": "document-%s.pdf" % index,
                "data": pdf_data,
                "mimetype": "application/pdf",
            })
        with self.assertRaises(ValidationError):
            self.env["booking.supporting_document"].sudo().create({
                "booking_id": booking.id,
                "resource_id": self.resource.id,
                "name": "document-21.pdf",
                "data": base64.b64encode(b"%PDF-1.4\n%%EOF").decode("ascii"),
                "mimetype": "application/pdf",
            })

    def test_supporting_document_individual_size_limit(self):
        booking = self._create_booking(resource=self.resource)
        writer = PdfWriter()
        writer.add_blank_page(width=72, height=72)
        stream = BytesIO()
        writer.write(stream)
        pdf_data = base64.b64encode(stream.getvalue())
        # Whitespace before startxref leaves all object and xref offsets intact.
        oversized_content = stream.getvalue().replace(
            b"startxref", b"\n" * (10 * 1024 * 1024) + b"startxref",
        )
        with self.assertRaisesRegex(ValidationError, "10 MB"):
            self.env["booking.supporting_document"].sudo().create({
                "booking_id": booking.id,
                "resource_id": self.resource.id,
                "name": "oversized.pdf",
                "data": base64.b64encode(oversized_content).decode("ascii"),
                "mimetype": "application/pdf",
            })
        docs = self.env["booking.supporting_document"].create([{
            "booking_id": booking.id, "resource_id": self.resource.id,
            "name": f"document-{i}.pdf", "data": pdf_data, "mimetype": "application/pdf",
        } for i in range(1, 21)])
        self.assertEqual(len(docs), 20)
        with self.assertRaisesRegex(ValidationError, "at most 20"), self.env.cr.savepoint():
            self.env["booking.supporting_document"].sudo().create({
                "booking_id": booking.id,
                "resource_id": self.resource.id,
                "name": "document-21.pdf",
                "data": pdf_data,
                "mimetype": "application/pdf",
            })

    def test_supporting_document_resource_switch_preserves_stale_files(self):
        pdf_content = b"%PDF-1.4\n%%EOF"
        pdf_data = base64.b64encode(pdf_content).decode("ascii")
        booking = self._create_booking(resource=self.resource)
        stale_document = self.env["booking.supporting_document"].sudo().create({
            "booking_id": booking.id,
            "resource_id": self.resource.id,
            "name": "old-resource.pdf",
            "data": pdf_data,
            "mimetype": "application/pdf",
        })

        with self.assertRaises(ValidationError):
            booking.write({
                "category_id": self.document_resource.category_id.id,
                "resource_id": self.document_resource.id,
            })
        stale_document.invalidate_recordset()
        self.assertTrue(stale_document.exists())
        self.assertEqual(stale_document.resource_id, self.resource)

    def test_different_category_schedules(self):
        self.assertEqual(self.category_schedule.category_id, self.category)
        self.assertEqual(self.vehicle_schedule.category_id, self.vehicle_category)
        self.assertNotEqual(
            self.category_schedule.line_ids.mapped("hour_from"),
            self.vehicle_schedule.line_ids.mapped("hour_from"),
        )

    def test_category_schedule_closed_weekend(self):
        with self.assertRaises(ValidationError):
            self._create_booking(
                start=datetime(2026, 12, 26, 3, 0),
                end=datetime(2026, 12, 26, 4, 0),
            )

    def test_category_schedule_lunch_break_overlap(self):
        with self.assertRaises(ValidationError):
            self._create_booking(
                start=datetime(2026, 12, 21, 4, 0),
                end=datetime(2026, 12, 21, 7, 0),
            )

    def test_category_schedule_date_range_boundary(self):
        with self.assertRaises(ValidationError):
            self._create_booking(
                start=datetime(2028, 1, 4, 3, 0),
                end=datetime(2028, 1, 4, 4, 0),
            )

    def test_resource_and_category_mismatch(self):
        with self.assertRaises(ValidationError):
            self.env["booking.booking"].sudo().create({
                "category_id": self.vehicle_category.id,
                "resource_id": self.resource.id,
                "user_id": self.user.id,
                "company_id": self.company.id,
                "start_datetime": self.start,
                "end_datetime": self.end,
                "attendee_count": 1,
            })

    def test_supporting_document_owner_access(self):
        booking = self._create_booking(resource=self.resource)
        pdf_content = b"%PDF-1.4\n%%EOF"
        document = self.env["booking.supporting_document"].sudo().create({
            "booking_id": booking.id,
            "resource_id": self.resource.id,
            "name": "owner.pdf",
            "data": base64.b64encode(pdf_content).decode("ascii"),
            "mimetype": "application/pdf",
        })
        self.assertTrue(document.with_user(self.user).read(["name"]))

        other = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Other Document User",
            "login": "booking_other_document_user",
            "group_ids": [(6, 0, [
                self.env.ref("base.group_user").id,
                self.env.ref("room_booking.group_booking_user").id,
            ])],
        })
        # exists() checks physical presence only, independent of record rules.
        foreign = document.with_user(other)
        self.assertFalse(foreign.search([("id", "=", document.id)]))
        with self.assertRaises(AccessError):
            foreign.read(["name", "data"])
        self.assertTrue(document.with_user(self.user).read(["data"])[0]["data"])
        other.write({"group_ids": [(4, self.env.ref("room_booking.group_booking_administrator").id)]})
        self.assertTrue(document.with_user(other).read(["data"])[0]["data"])
        second = self.env["res.company"].create({"name": "Document isolation test"})
        other.write({"company_ids": [(4, second.id)]})
        outside = document.with_user(other).with_context(allowed_company_ids=[second.id])
        self.assertFalse(outside.search([("id", "=", document.id)]))
        with self.assertRaises(AccessError):
            outside.read(["data"])

    def test_inherited_split_periods_and_boundaries(self):
        resource = self.resource.copy({"name": "Second Room"})
        self._create_booking(resource=resource)
        self._create_booking(resource=resource, start=self.end, end=self.end.replace(hour=5))
        self._create_booking(resource=resource, start=self.start.replace(hour=6), end=self.end.replace(hour=7))
        for start, end in [(12, 13), (11, 14), (17, 19)]:
            interval = (self.start.replace(hour=start-7), self.end.replace(hour=end-7))
            self.assertNotEqual(self.resource._open_periods(*interval), [interval])

    def test_protect_schedule_and_lines(self):
        resource = self.resource.copy({"name": "Inherited Only"})
        self._create_booking(resource=resource)
        morning = self.category_schedule.line_ids.filtered(
            lambda line: line.dayofweek == "0" and line.hour_from == 9
        )
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            morning.write({"hour_to": 10})
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.category_schedule.write({"active": False})
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.category_schedule.unlink()
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            morning.unlink()
        self.category_schedule.write({"name": "Updated Schedule"})

    def test_calendar_and_dashboard_occupancy(self):
        booking = self._create_booking()
        start, end = self.start.replace(hour=2), self.end.replace(hour=6)
        opened, free, _busy = self.resource._availability(start, end)
        self.assertEqual(self.resource._availability_minutes(start, end), (180, 120))
        self.assertEqual(opened, [(start, end.replace(hour=5))])
        self.assertEqual(free, [(start, self.start), (self.end, end.replace(hour=5))])
        periods = self.resource.with_user(self.user).calendar_periods(self.resource.id, start, end)
        self.assertEqual([state for a, b, state in periods], ["available", "requested", "available", "closed"])
        booking.action_cancel()
        self.assertEqual(self.resource._availability(start, end)[1], opened)

    def test_local_effective_date(self):
        self.company.resource_calendar_id.tz = "Pacific/Auckland"
        self.category_schedule.date_start = self.start.date()
        # The calendar timezone must not shift the Bangkok schedule.
        start = self.start
        self.assertEqual(self.resource._open_periods(start, start + timedelta(hours=1)),
                         [(start, start + timedelta(hours=1))])

    def test_invalid_schedule_edits(self):
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.category_schedule.date_end = datetime(2025, 12, 31).date()
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            self.category_schedule.copy()
        for day, start, end in [("0", 11, 14), ("6", 10, 11), ("1", 17, 16)]:
            with self.assertRaises(ValidationError), self.env.cr.savepoint():
                self.env["booking.category_schedule_line"].create({
                    "schedule_id": self.category_schedule.id,
                    "dayofweek": day, "hour_from": start, "hour_to": end,
                })

    def test_category_hours_override_attendance_and_show_local_time(self):
        calendar = self.company.resource_calendar_id
        calendar.attendance_ids.filtered(lambda a: a.dayofweek == "0").write({"hour_to": 12})
        monday = self.category_schedule.line_ids.filtered(lambda l: l.dayofweek == "0")
        morning = monday.filtered(lambda l: l.hour_from == 9)
        monday.filtered(lambda l: l.hour_from == 13).unlink()
        morning.write({"hour_to": 18})
        start, end = self.start.replace(hour=2), self.end.replace(hour=11)
        self.assertEqual(self.resource._open_periods(start, end), [(start, end)])
        form = self.env["booking.booking"].with_user(self.user).with_context(tz="Asia/Bangkok", lang="en_US").new({
            "resource_id": self.resource.id, "start_datetime": start, "end_datetime": end,
        })
        self.assertIn("09:00–18:00", form.operating_hours)
        self.assertIn("Thailand Time (UTC+7)", form.operating_hours)
        form.end_datetime = end + timedelta(days=1)
        self.assertIn("22 December", form.operating_hours)
        for a, b in [(start - timedelta(minutes=1), start), (end, end + timedelta(minutes=1))]:
            with self.assertRaises(ValidationError), self.env.cr.savepoint():
                self._create_booking(start=a, end=b)
        self._create_booking(start=start, end=end)

    def test_calendar_leave_and_booking_navigation(self):
        self.env["resource.calendar.leaves"].create({
            "name": "Test holiday", "calendar_id": self.company.resource_calendar_id.id,
            "date_from": self.start, "date_to": self.end,
        })
        self.assertFalse(self.resource.with_user(self.user)._open_periods(self.start, self.end))
        menu = self.env["ir.ui.menu"]
        browse = self.env.ref("room_booking.menu_booking_resource_browse").id
        self.assertIn(browse, menu.with_user(self.user)._visible_menu_ids())
        admin = self.env.ref("base.user_admin")
        admin.write({"group_ids": [(4, self.env.ref("room_booking.group_booking_administrator").id)]})
        self.assertNotIn(browse, menu.with_user(admin)._visible_menu_ids())


    def test_root_reports(self):
        reports = self.env["booking.booking"]
        with self.assertRaises(ValidationError):
            reports.with_user(self.user).root_report()
        admin = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Report Admin", "login": "report_test_admin",
            "group_ids": [(6, 0, [self.env.ref("base.group_user").id,
                                  self.env.ref("room_booking.group_booking_administrator").id])],
        })
        reports = reports.with_user(admin)
        booking = self._create_booking().with_user(admin)
        filters = {"resource_id": self.resource.id, "from": "2026-12-21", "to": "2026-12-21"}
        result = reports.root_report(filters)
        self.assertEqual(result["total"], reports.search_count(result["domain"]))
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["ranked"][0]["hours"], 0)
        self.assertIn(self.vehicle_category.id, [c["id"] for c in result["categories"] if not c["count"]])
        booking.action_confirm()
        self.assertEqual(reports.root_report(filters)["ranked"][0]["hours"], 1)
        for exclusion in [{"state": "requested"}, {"category_id": self.vehicle_category.id},
                          {"from": "2026-12-20", "to": "2026-12-20"}]:
            self.assertEqual(reports.root_report(dict(filters, **exclusion))["total"], 0)
        booking.action_complete()
        self.assertEqual(reports.root_report(filters)["ranked"][0]["hours"], 1)
        other = self._create_booking(start=self.end, end=self.end.replace(hour=5))
        other.with_user(admin).action_cancel()
        result = reports.root_report(dict(filters, unit="month"))
        self.assertEqual(result["trend"], [{"name": "2026-12-01", "count": 2}])
        self.assertEqual(result["ranked"][0]["hours"], 1)
        self.assertEqual(sum(x["count"] for x in result["states"]), 2)

    def test_no_category_schedule_is_closed(self):
        self.category_schedule.active = False
        with self.assertRaisesRegex(ValidationError, "No active category schedule"):
            self._create_booking()


@tagged("post_install", "-at_install")
class TestBookingWebSave(HttpCase):
    def test_form_save_and_approval(self):
        company = self.env.company
        company.resource_calendar_id.tz = "Asia/Bangkok"
        category = self.env["booking.category"].create({"name": "RPC", "company_id": company.id})
        self.env["booking.category_schedule"].create({
            "name": "December", "category_id": category.id,
            "date_start": "2026-12-01", "date_end": "2026-12-31",
            "line_ids": [(0, 0, {"dayofweek": str(i), "hour_from": 9, "hour_to": 18})
                         for i in range(5)],
        })
        resource = self.env["booking.resource"].create({
            "name": "RPC room", "company_id": company.id, "category_id": category.id,
            "capacity": 4, "requires_attachment": True, "attachment_requirement_title": "PDF",
        })
        def account(login, group):
            return self.env["res.users"].with_context(no_reset_password=True).create({
                "login": login, "name": login, "password": login, "tz": "Asia/Bangkok",
                "group_ids": [(6, 0, [self.env.ref("base.group_user").id,
                                      self.env.ref("room_booking." + group).id])],
            })

        user = account("rpc_booking_owner", "group_booking_user")
        admin = account("rpc_booking_reviewer", "group_booking_administrator")
        self.authenticate(user.login, user.login)
        context = {"tz": "Asia/Bangkok", "lang": "en_US", "allowed_company_ids": [company.id]}
        spec = {key: {} for key in ("id", "state", "start_datetime", "end_datetime", "operating_hours")}
        writer = PdfWriter()
        writer.add_blank_page(width=72, height=72)
        stream = BytesIO()
        writer.write(stream)
        vals = {"category_id": category.id, "resource_id": resource.id, "phone": "12345678",
                "attendee_count": 1, "supporting_document_ids": [[0, "virtual_1", {
                    "name": "request.pdf", "data": base64.b64encode(stream.getvalue()).decode(),
                }]]}

        def save(day, start, end, ids=None, error=None, documents=True):
            data = {} if ids else dict(vals)
            if not documents:
                data.pop("supporting_document_ids")
            data.update(start_datetime=f"2026-12-{day} {start}", end_datetime=f"2026-12-{day} {end}")
            response = self.url_open("/web/dataset/call_kw/booking.booking/web_save", json={
                "jsonrpc": "2.0", "id": 1, "method": "call", "params": {
                    "model": "booking.booking", "method": "web_save", "args": [ids or [], data],
                    "kwargs": {"context": context, "specification": spec},
                },
            }).json()
            if error:
                self.assertIn(error, response["error"]["data"]["message"])
                return
            self.assertNotIn("error", response, response.get("error"))
            row = response["result"][0]
            self.assertEqual(row["state"], "requested")
            for key in ("start_datetime", "end_datetime"):
                self.assertEqual(row[key], data[key])
            expected = "09:00–18:00"
            self.assertIn("Thailand Time (UTC+7)", row["operating_hours"])
            self.assertIn(expected, row["operating_hours"])
            return row["id"]

        # The web client sends UTC strings, seven hours behind Bangkok.
        save(18, "02:00:00", "11:00:00", error="supporting document", documents=False)
        booking_id = save(18, "02:00:00", "11:00:00")
        save(18, "05:00:00", "06:00:00", error="already booked")
        save(21, "05:00:00", "06:00:00")
        save(22, "01:59:59", "05:00:00", error="08:59:59")
        save(22, "05:00:00", "11:00:01", error="18:00:01")
        save(19, "02:00:00", "03:00:00", error="Closed")
        save(18, "02:00:00", "11:00:01", ids=[booking_id], error="18:00:01")
        save(18, "02:00:00", "10:59:00", ids=[booking_id])
        # A foreign RPC context must not change business hours.
        context["tz"] = "Asia/Shanghai"
        save(24, "01:00:00", "10:00:00", error="08:00:00")
        for day, zone in [(24, "Asia/Shanghai"), (25, "Europe/London"), (28, "America/New_York")]:
            context["tz"] = zone
            save(day, "02:00:00", "11:00:00")
        self.authenticate(admin.login, admin.login)
        self.make_jsonrpc_request("/web/dataset/call_kw/booking.booking/action_confirm", {
            "model": "booking.booking", "method": "action_confirm",
            "args": [[booking_id]], "kwargs": {"context": context},
        })
        self.env.invalidate_all()
        booking = self.env["booking.booking"].browse(booking_id)
        self.assertEqual(booking.state, "confirmed")
        self.assertEqual(booking.user_id, user)
        self.assertEqual(booking.supporting_document_ids.resource_id, resource)
