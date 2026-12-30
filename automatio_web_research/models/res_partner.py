from odoo import _, models


class ResPartner(models.Model):
    _name = "res.partner"
    _inherit = ["res.partner", "automatio.mixin"]

    def _automatio_facts(self):
        self.ensure_one()
        place = ", ".join(part for part in (self.city, self.country_id.name) if part)
        return [
            (_("Company") if self.is_company else _("Person"), self.name),
            (_("Job title"), self.function),
            (_("Company"), self.parent_id.name),
            (_("Website"), self.website or self.parent_id.website),
            (_("Place"), place),
        ]
