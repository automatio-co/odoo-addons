from odoo import _, models


class AutomatioMixin(models.AbstractModel):
    _name = "automatio.mixin"
    _description = "Record that can be researched on the web"

    def _automatio_facts(self):
        """What may be sent about this record, as (label, value). Names, websites and places only."""
        return []

    def _automatio_record_text(self):
        self.ensure_one()
        return "\n".join("%s: %s" % (label, value) for label, value in self._automatio_facts() if value)

    def action_automatio_ask(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Ask Automatio"),
            "res_model": "automatio.ask",
            "view_mode": "form",
            "target": "new",
            "context": {"default_res_model": self._name, "default_res_id": self.id},
        }
