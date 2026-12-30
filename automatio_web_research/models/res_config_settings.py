from odoo import _, fields, models
from odoo.exceptions import UserError

from . import automatio_client as client


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    automatio_api_key = fields.Char(
        string="Automatio API key", config_parameter="automatio_web_research.api_key", groups="base.group_system"
    )

    def action_automatio_check_key(self):
        self.ensure_one()
        if not self.automatio_api_key:
            raise UserError(_("Paste the key first."))
        try:
            client.check_key(self.automatio_api_key)
        except client.AutomatioError as error:
            raise UserError(str(error)) from error
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"type": "success", "message": _("The key works.")},
        }
