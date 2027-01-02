from odoo import _, api, fields, models
from odoo.exceptions import UserError

from ..models.description_text import web_page


class AutomatioProductWrite(models.TransientModel):
    _name = "automatio.product.write"
    _description = "Have the description of a product written"

    product_id = fields.Many2one("product.template", required=True, readonly=True, ondelete="cascade")
    product_text = fields.Text(string="About this product", compute="_compute_product_text")
    maker_page = fields.Char(string="Maker's page")
    text_length = fields.Selection([("short", "One paragraph"), ("full", "With a list of properties")], string="Length", default="short", required=True)
    text_lang = fields.Selection(lambda self: self.env["res.lang"].get_installed(), string="Language", default=lambda self: self.env.lang or "en_US", required=True)

    @api.depends("product_id")
    def _compute_product_text(self):
        for wizard in self:
            wizard.product_text = wizard.product_id._automatio_product_text()

    def action_write(self):
        self.ensure_one()
        product = self.product_id
        product.check_access("write")
        tasks = self.env["automatio.task"]
        tasks._api_key()
        page = web_page(self.maker_page)
        if (self.maker_page or "").strip() and not page:
            raise UserError(_("The maker's page is not a web address. It starts with https://"))
        if product.automatio_task_state in ("queued", "running"):
            raise UserError(_("A description of this product is being written already."))
        product.automatio_task_id.sudo().is_settled = True
        tasks.sudo().create(
            {
                "kind": "description",
                "question": _("Write the description of %s", product.name),
                "record_text": self.product_text,
                "maker_page": page,
                "text_length": self.text_length,
                "text_lang": self.text_lang,
                "res_model": product._name,
                "res_id": product.id,
                "record_name": product.display_name,
            }
        )
        tasks._wake_job()
        return {"type": "ir.actions.act_window_close"}
