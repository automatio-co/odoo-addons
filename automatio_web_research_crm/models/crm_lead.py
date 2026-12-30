from odoo import _, models


class CrmLead(models.Model):
    _name = "crm.lead"
    _inherit = ["crm.lead", "automatio.mixin"]

    def _automatio_facts(self):
        self.ensure_one()
        place = ", ".join(part for part in (self.city, self.country_id.name) if part)
        return [
            (_("Person"), self.contact_name),
            (_("Job title"), self.function),
            (_("Company"), self.partner_name or self.partner_id.commercial_company_name),
            (_("Website"), self.website),
            (_("Place"), place),
        ]
