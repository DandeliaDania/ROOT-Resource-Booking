from odoo import api, models


class IrUiMenu(models.Model):
    _inherit = "ir.ui.menu"

    @api.model
    def _visible_menu_ids(self, debug=False):
        visible = super()._visible_menu_ids(debug)
        if self.env.user.has_group("room_booking.group_booking_administrator"):
            browse = self.env.ref("room_booking.menu_booking_resource_browse", raise_if_not_found=False)
            if browse:
                return visible - {browse.id}
        return visible
