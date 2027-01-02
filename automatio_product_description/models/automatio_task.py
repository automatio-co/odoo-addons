import uuid

from markupsafe import Markup

from odoo import _, fields, models

from . import description_text


class AutomatioTask(models.Model):
    _inherit = "automatio.task"

    kind = fields.Selection([("question", "Question"), ("description", "Product description")], default="question", required=True, readonly=True)
    maker_page = fields.Char(readonly=True)
    text_length = fields.Selection([("short", "One paragraph"), ("full", "With a list of properties")], readonly=True)
    text_lang = fields.Char(string="Language", readonly=True)
    sources = fields.Json(readonly=True)
    not_confirmed = fields.Text(readonly=True)
    is_settled = fields.Boolean(readonly=True, help="The draft was used or put away.")

    def _build_goal(self):
        if self.kind != "description":
            return super()._build_goal()
        language = self.env["res.lang"]._lang_get(self.text_lang)
        return description_text.build_goal(
            self.record_text, self.maker_page, self.text_length, language.name or "English", "product-%s" % uuid.uuid4().hex[:8]
        )

    def _post_note(self):
        if self.kind == "description" and not self._read_draft():
            return
        super()._post_note()

    def _read_draft(self):
        """Keeps the parts of the answer. Without a description there is nothing to note down."""
        found = description_text.read_answer(self.answer)
        if not found or found["is_unknown"]:
            problem = (
                _("Public pages do not show clearly which product this is. Add its brand, its part number or the page of its maker, then try again.")
                if found
                else _("The answer held no description. Try again.")
            )
            self.write({"state": "failed", "problem": problem})
            return False
        self.write({"answer": found["text"], "sources": found["sources"], "not_confirmed": found["open"]})
        return True

    def _sources_html(self):
        links = [Markup('<a href="%s" target="_blank" rel="noopener noreferrer">%s</a>') % (one["url"], one["title"]) for one in self.sources or []]
        return Markup("<br/>").join(links)

    def _note_body(self):
        if self.kind != "description":
            return super()._note_body()
        parts = [
            Markup("<p>%s</p>") % _("Automatio (AI) wrote a draft of the description. Reload this page, then press Read the Draft."),
            Markup("<p>%s<br/>%s</p>") % (_("Sources:"), self._sources_html() or _("None was named.")),
        ]
        return Markup().join(parts)
