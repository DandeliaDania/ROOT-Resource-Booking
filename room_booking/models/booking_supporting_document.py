import base64
import binascii
import os

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class BookingSupportingDocument(models.Model):
    _name = "booking.supporting_document"
    _description = "Booking Supporting Document"
    _order = "id desc"

    booking_id = fields.Many2one(
        "booking.booking",
        string="Booking",
        required=True,
        ondelete="cascade",
        index=True,
    )
    resource_id = fields.Many2one(
        "booking.resource",
        string="Source Resource",
        required=True,
        ondelete="restrict",
        index=True,
    )
    name = fields.Char(string="Filename", required=True)
    data = fields.Binary(string="File", required=True, attachment=True)
    file_size = fields.Integer(string="File Size", readonly=True)
    mimetype = fields.Char(string="File Type")

    @staticmethod
    def _decode_data(value):
        if not value:
            return b""
        if isinstance(value, str):
            value = value.encode("ascii")
        try:
            return base64.b64decode(value, validate=True)
        except (binascii.Error, UnicodeEncodeError):
            raise ValidationError("The uploaded file contains invalid encoded data.")

    @classmethod
    def _validate_signature(cls, filename, mimetype, content):
        extension = os.path.splitext(filename or "")[1].lower()
        allowed_extensions = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
        if extension not in allowed_extensions:
            raise ValidationError(
                "Unsupported file format. Allowed formats are JPG, JPEG, PNG, WEBP and PDF."
            )

        allowed_mimetypes = {
            "image/jpeg",
            "image/png",
            "image/webp",
            "application/pdf",
        }
        mimetype = (mimetype or "").lower().split(";", 1)[0].strip()
        if mimetype and mimetype not in allowed_mimetypes:
            raise ValidationError("The file MIME type is not supported.")

        if extension in (".jpg", ".jpeg"):
            if not content.startswith(b"\xff\xd8\xff") or not content.endswith(b"\xff\xd9"):
                raise ValidationError("The selected JPG/JPEG file is malformed or does not contain valid JPEG content.")
            if mimetype and mimetype != "image/jpeg":
                raise ValidationError("The selected file does not match JPEG MIME type.")
            mimetype = "image/jpeg"
        elif extension == ".png":
            if not content.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValidationError("The selected PNG file is malformed or does not contain valid PNG content.")
            if mimetype and mimetype != "image/png":
                raise ValidationError("The selected file does not match PNG MIME type.")
            mimetype = "image/png"
        elif extension == ".webp":
            if len(content) < 12 or content[:4] != b"RIFF" or content[8:12] != b"WEBP":
                raise ValidationError("The selected WEBP file is malformed or does not contain valid WEBP content.")
            if mimetype and mimetype != "image/webp":
                raise ValidationError("The selected file does not match WEBP MIME type.")
            mimetype = "image/webp"
        elif extension == ".pdf":
            if b"%PDF-" not in content[:1024]:
                raise ValidationError("The selected PDF file is malformed or does not contain a valid PDF header.")
            if mimetype and mimetype != "application/pdf":
                raise ValidationError("The selected file does not match PDF MIME type.")
            mimetype = "application/pdf"
        return mimetype

    def _check_document_owner(self):
        if self.env.su:
            return
        if self.env.user.has_group("room_booking.group_booking_administrator"):
            return
        for document in self:
            if document.booking_id.user_id != self.env.user:
                raise AccessError("You cannot access supporting documents belonging to another user's booking.")

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [dict(vals) for vals in vals_list]
        for vals in vals_list:
            booking = self.env["booking.booking"].browse(vals.get("booking_id"))
            if vals.get("booking_id") and not vals.get("resource_id") and booking.resource_id:
                vals["resource_id"] = booking.resource_id.id

            if vals.get("booking_id"):
                booking = self.env["booking.booking"].browse(vals["booking_id"])
                if not self.env.su and not self.env.user.has_group(
                    "room_booking.group_booking_administrator"
                ) and booking.user_id != self.env.user:
                    raise AccessError(
                        "You cannot add supporting documents to another user's booking."
                    )

            content = self._decode_data(vals.get("data"))
            if len(content) == 0:
                raise ValidationError("The uploaded file is empty.")
            if len(content) > 10 * 1024 * 1024:
                raise ValidationError(
                    "Each supporting document must be 10 MB or smaller."
                )
            vals["mimetype"] = self._validate_signature(
                vals.get("name"),
                vals.get("mimetype"),
                content,
            )
            vals["file_size"] = len(content)

        documents = super().create(vals_list)
        documents._check_document_owner()
        documents._check_booking_document_limits()
        return documents

    def write(self, vals):
        if "booking_id" in vals:
            for document in self:
                if vals["booking_id"] != document.booking_id.id:
                    raise AccessError("Supporting documents cannot be moved to another booking.")
        if "resource_id" in vals:
            for document in self:
                if vals["resource_id"] != document.resource_id.id:
                    raise ValidationError("The source resource of an uploaded document cannot be changed.")

        self._check_document_owner()
        result = super().write(vals)

        for document in self:
            content = document._decode_data(document.data)
            if len(content) == 0:
                raise ValidationError("The uploaded file is empty.")
            if len(content) > 10 * 1024 * 1024:
                raise ValidationError("Each supporting document must be 10 MB or smaller.")
            actual_mimetype = document._validate_signature(document.name, document.mimetype, content)
            super(BookingSupportingDocument, document).write({
                "file_size": len(content),
                "mimetype": actual_mimetype,
            })

        self._check_document_owner()
        self._check_booking_document_limits()
        return result

    def unlink(self):
        self._check_document_owner()
        return super().unlink()

    def _check_booking_document_limits(self):
        for booking in self.mapped("booking_id"):
            documents = booking.supporting_document_ids
            if len(documents) > 20:
                raise ValidationError("A booking can contain at most 20 supporting documents.")
            total_size = sum(documents.mapped("file_size"))
            if total_size > 100 * 1024 * 1024:
                raise ValidationError("Supporting documents for a booking must total 100 MB or less.")
