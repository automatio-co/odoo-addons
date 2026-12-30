from odoo import _, api, fields, models
from odoo.exceptions import UserError


class AutomatioAsk(models.TransientModel):
    _name = "automatio.ask"
    _description = "Ask Automatio about a record"

    question = fields.Text(string="What do you want to find out?", required=True)
    res_model = fields.Char(readonly=True, required=True)
    res_id = fields.Integer(readonly=True, required=True)
    include_record = fields.Boolean(string="Send the text below with the question")
    record_text = fields.Text(string="About this record", compute="_compute_record_text")

    def _get_record(self):
        self.ensure_one()
        model = self.env.get(self.res_model)
        if model is None or not hasattr(model, "_automatio_record_text"):
            raise UserError(_("This kind of record cannot be researched."))
        record = model.browse(self.res_id).exists()
        record.check_access("read")
        return record

    @api.depends("res_model", "res_id")
    def _compute_record_text(self):
        for ask in self:
            ask.record_text = ask._get_record()._automatio_record_text()

    def action_ask(self):
        self.ensure_one()
        record = self._get_record()
        tasks = self.env["automatio.task"]
        tasks._api_key()
        question = self.question.strip()
        if not question:
            raise UserError(_("Write a question first."))
        tasks.sudo().create(
            {
                "question": question[:4000],
                "record_text": record._automatio_record_text() if self.include_record else False,
                "res_model": record._name,
                "res_id": record.id,
                "record_name": record.display_name,
            }
        )
        tasks._wake_job()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": _("Automatio is looking it up. The answer comes as a note on this record, usually within some minutes."),
                "next": {"type": "ir.actions.act_window_close"},
            },
        }
