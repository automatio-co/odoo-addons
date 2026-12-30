from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestLeads(TransactionCase):
    def test_a_lead_can_be_researched(self):
        self.env["ir.config_parameter"].sudo().set_param("automatio_web_research.api_key", "made-up")
        lead = self.env["crm.lead"].create(
            {"name": "New shop", "partner_name": "Example Shop", "contact_name": "Ana", "website": "https://shop.example.com", "email_from": "ana@example.com"}
        )
        context = lead.action_automatio_ask()["context"]
        ask = self.env["automatio.ask"].with_context(**context).create({"question": "Who are they?", "include_record": True})
        self.assertEqual(ask.record_text, "Person: Ana\nCompany: Example Shop\nWebsite: https://shop.example.com")
        ask.action_ask()
        task = self.env["automatio.task"].search([], limit=1)
        self.assertEqual((task.res_model, task.res_id), ("crm.lead", lead.id))
        self.assertNotIn("ana@example.com", task.goal)
