from markupsafe import Markup

from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import html2plaintext, plaintext2html


class AutomatioProductDraft(models.TransientModel):
    _name = "automatio.product.draft"
    _description = "Draft of the description of a product"

    product_id = fields.Many2one("product.template", required=True, readonly=True, ondelete="cascade")
    task_id = fields.Many2one("automatio.task", default=lambda self: self._open_task())
    text = fields.Text(string="Draft", default=lambda self: self._open_task().answer)
    target = fields.Selection("_targets", string="Put it into", default="description_sale", required=True)
    old_text = fields.Text(string="There now", compute="_compute_old_text")
    sources = fields.Html(compute="_compute_sources")
    not_confirmed = fields.Text(related="task_id.not_confirmed")

    @api.model
    def _targets(self):
        """The fields a customer reads. The one for the shop is there when Odoo's shop is installed."""
        targets = [("description_sale", _("Quotation description (quotes, orders, invoices)"))]
        if "description_ecommerce" in self.env["product.template"]._fields:
            targets.append(("description_ecommerce", _("Description in the shop")))
        return targets

    @api.model
    def _open_task(self):
        task = self.env["product.template"].browse(self.env.context.get("default_product_id")).automatio_task_id
        return task if task.state == "done" else task.browse()

    @api.depends("task_id")
    def _compute_sources(self):
        for draft in self:
            draft.sources = draft.task_id._sources_html()

    def _product(self):
        """The product in the language of the draft: Odoo keeps a description for each language."""
        return self.product_id.with_context(lang=self.task_id.text_lang)

    @api.depends("product_id", "target", "task_id")
    def _compute_old_text(self):
        for draft in self:
            value = draft._product()[draft.target] if draft.target else False
            is_html = draft.product_id._fields[draft.target].type == "html" if draft.target else False
            draft.old_text = html2plaintext(value or "").strip() if is_html else value

    def action_use(self):
        self.ensure_one()
        task = self.task_id
        text = (self.text or "").strip()
        # Also when a newer draft came in another window: the text here is not that one.
        if not task or task != self.product_id.automatio_task_id:
            raise UserError(_("This draft was used or put away already."))
        if not text:
            raise UserError(_("The draft is empty."))
        product = self._product()
        old_text = self.old_text
        is_html = product._fields[self.target].type == "html"
        product.write({self.target: plaintext2html(text) if is_html else text})
        task.sudo().is_settled = True
        note = Markup("<p>%s</p>") % _("The description written by Automatio (AI) was put into: %s", dict(self._targets())[self.target])
        if old_text:
            note += Markup("<p>%s<br/>%s</p>") % (_("It replaced this text:"), Markup("<br/>").join(old_text.splitlines()))
        product.message_post(body=note, message_type="comment", subtype_xmlid="mail.mt_note")
        return {"type": "ir.actions.act_window_close"}

    def action_put_away(self):
        if self.task_id == self.product_id.automatio_task_id:
            self.task_id.sudo().is_settled = True
        return {"type": "ir.actions.act_window_close"}
