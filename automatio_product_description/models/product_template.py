from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    automatio_task_id = fields.Many2one("automatio.task", string="Description task", compute="_compute_automatio_task", groups="base.group_user")
    automatio_task_state = fields.Char(string="State of the description task", compute="_compute_automatio_task", groups="base.group_user")
    automatio_task_problem = fields.Text(string="Problem of the description task", compute="_compute_automatio_task", groups="base.group_user")

    @api.depends_context("uid")
    def _compute_automatio_task(self):
        """The newest description that the person asked for and has not settled."""
        for product in self:
            task = self.env["automatio.task"].search(
                [
                    ("kind", "=", "description"),
                    ("create_uid", "=", self.env.uid),
                    ("res_model", "=", "product.template"),
                    ("res_id", "=", product._origin.id),
                    ("is_settled", "=", False),
                ],
                limit=1,
            )
            product.automatio_task_id = task
            product.automatio_task_state = task.state
            product.automatio_task_problem = task.problem

    def _automatio_facts(self):
        """What says which product it is. Prices, costs, stock, suppliers and notes stay here."""
        self.ensure_one()
        attributes = [
            (line.attribute_id.name, ", ".join(line.value_ids.mapped("name")))
            for line in self.attribute_line_ids
        ]
        facts = [(_("Name"), self.name), (_("Internal reference"), self.default_code), (_("Barcode"), self.barcode), *attributes]
        return [(" ".join(label.split()), " ".join(value.split())[:300]) for label, value in facts if value]

    def _automatio_product_text(self):
        return "\n".join("%s: %s" % fact for fact in self._automatio_facts())

    def _automatio_window(self, model, name):
        self.ensure_one()
        self.check_access("write")
        return {
            "type": "ir.actions.act_window",
            "name": name,
            "res_model": model,
            "view_mode": "form",
            "target": "new",
            "context": {"default_product_id": self.id},
        }

    def action_automatio_write(self):
        return self._automatio_window("automatio.product.write", _("Write Description"))

    def action_automatio_draft(self):
        if self.automatio_task_id.state != "done":
            raise UserError(_("There is no draft for this product."))
        return self._automatio_window("automatio.product.draft", _("Draft of the Description"))

    def action_automatio_look(self):
        self.automatio_task_id.action_refresh()

    def action_automatio_settle(self):
        """Puts the draft or the message away. The task stays in the list under Web Research."""
        self.ensure_one()
        self.automatio_task_id.sudo().is_settled = True
