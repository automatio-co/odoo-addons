import contextlib
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, TransactionCase, new_test_user, tagged

CLIENT = "odoo.addons.automatio_web_research.models.automatio_client."
GOOD = "===\nSteel ruler for <b>drawings</b>.\n---\n- [Maker](https://maker.example/ruler) confirms it.\nNot confirmed: the weight."


@tagged("post_install", "-at_install")
class TestProductDescription(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["ir.config_parameter"].sudo().set_param("automatio_web_research.api_key", "made-up")
        cls.user = new_test_user(cls.env, "anna", groups="base.group_user,product.group_product_manager")
        cls.reader = new_test_user(cls.env, "ben", groups="base.group_user")
        brand = cls.env["product.attribute"].create({"name": "Brand", "value_ids": [(0, 0, {"name": "Maker"})]})
        cls.product = cls.env["product.template"].create(
            {
                "name": "Ruler 30",
                "default_code": "R-30",
                "list_price": 4711,
                "standard_price": 1234,
                "description": "<p>Secret note</p>",
                "attribute_line_ids": [(0, 0, {"attribute_id": brand.id, "value_ids": [(6, 0, brand.value_ids.ids)]})],
            }
        )

    def setUp(self):
        super().setUp()
        self.patch(type(self.env["automatio.task"]), "_keep", lambda task: None)
        self.mine = self.product.with_user(self.user)

    def write_wizard(self, **values):
        context = self.mine.action_automatio_write()["context"]
        with Form(self.env["automatio.product.write"].with_user(self.user).with_context(**context)) as form:
            for name, value in values.items():
                setattr(form, name, value)
        return form.record

    def ask(self, result=GOOD, status="completed", **values):
        self.write_wizard(**values).action_write()
        task = self.env["automatio.task"].search([], limit=1)
        with patch(CLIENT + "start_task", return_value="job-1") as start:
            self.env["automatio.task"]._cron_follow_tasks()
        self.goal = start.call_args[0][1]
        with patch(CLIENT + "read_task", return_value={"status": status, "result": result, "creditsSpent": 9}):
            self.env["automatio.task"]._cron_follow_tasks()
        self.env.invalidate_all()
        return task

    def draft(self):
        context = self.mine.action_automatio_draft()["context"]
        # A form sends what the page sends.
        with Form(self.env["automatio.product.draft"].with_user(self.user).with_context(**context)) as form:
            return form.save()

    def test_only_what_names_the_product_is_sent(self):
        self.ask(maker_page="https://maker.example/ruler")
        self.assertIn("Name: Ruler 30\nInternal reference: R-30\nBrand: Maker\nPage of the maker: https://maker.example/ruler", self.goal)
        for secret in ("4711", "1234", "Secret note"):
            self.assertNotIn(secret, self.goal)

    def test_the_draft_is_read_changed_and_put_in(self):
        self.product.description_sale = "Old words"
        task = self.ask()
        self.assertEqual((task.state, task.not_confirmed), ("done", "the weight."))
        self.assertEqual(self.product.description_sale, "Old words", "nothing changes before the person says so")
        self.assertEqual(self.mine.automatio_task_state, "done")
        self.assertIn("https://maker.example/ruler", str(self.product.message_ids[0].body))
        draft = self.draft()
        self.assertEqual((draft.text, draft.old_text), ("Steel ruler for <b>drawings</b>.", "Old words"))
        self.assertIn('href="https://maker.example/ruler"', str(draft.sources))
        draft.text += "\nChecked."
        draft.action_use()
        self.env.invalidate_all()
        self.assertEqual(self.product.description_sale, "Steel ruler for <b>drawings</b>.\nChecked.")
        self.assertIn("Old words", str(self.product.message_ids[0].body))
        self.assertFalse(self.mine.automatio_task_id)
        with self.assertRaises(UserError):
            draft.action_use()

    def test_the_shop_description_is_offered_when_the_shop_is_there(self):
        self.ask()
        draft = self.draft()
        has_shop = "description_ecommerce" in self.product._fields
        self.assertEqual("description_ecommerce" in dict(draft._targets()), has_shop)
        if has_shop:
            draft.target = "description_ecommerce"
            draft.action_use()
            self.env.invalidate_all()
            self.assertIn("Steel ruler for &lt;b&gt;drawings&lt;/b&gt;.", str(self.product.description_ecommerce))

    def test_an_older_draft_in_another_window_leaves_the_new_one_alone(self):
        self.ask()
        old = self.draft()
        new = self.ask()
        for action in (old.action_use, old.action_put_away):
            with contextlib.suppress(UserError):
                action()
        self.assertEqual((self.mine.automatio_task_id, new.is_settled), (new, False))
        self.assertFalse(self.product.description_sale)

    def test_a_draft_that_is_put_away_changes_nothing(self):
        self.ask()
        self.draft().action_put_away()
        self.env.invalidate_all()
        self.assertFalse(self.mine.automatio_task_id)
        self.assertFalse(self.product.description_sale)

    def test_an_unknown_product_says_what_to_add(self):
        notes = len(self.product.message_ids)
        for result, words in (("===\nUNKNOWN PRODUCT\n---", "part number"), ("Sorry.", "no description")):
            task = self.ask(result)
            self.assertEqual(task.state, "failed")
            self.assertIn(words, self.mine.automatio_task_problem)
            with self.assertRaises(UserError):
                self.mine.action_automatio_draft()
        self.assertEqual(len(self.product.message_ids), notes)
        self.mine.action_automatio_settle()
        self.env.invalidate_all()
        self.assertFalse(self.mine.automatio_task_id)

    def test_one_description_at_a_time(self):
        self.write_wizard().action_write()
        self.env.invalidate_all()
        self.assertEqual(self.mine.automatio_task_state, "queued")
        with self.assertRaises(UserError):
            self.write_wizard().action_write()

    def test_a_wrong_address_and_a_missing_key(self):
        with self.assertRaisesRegex(UserError, "web address"):
            self.write_wizard(maker_page="maker").action_write()
        self.env["ir.config_parameter"].sudo().set_param("automatio_web_research.api_key", False)
        with self.assertRaisesRegex(UserError, "API key"):
            self.write_wizard().action_write()

    def test_other_people(self):
        self.ask()
        other = self.product.with_user(self.reader)
        self.assertFalse(other.automatio_task_id, "a draft belongs to the person who asked")
        with self.assertRaises(AccessError):
            other.action_automatio_write()

    def test_the_language_of_the_draft(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        self.ask("===\nRègle en acier.\n---", text_lang="fr_FR")
        self.assertIn("French", self.goal)
        self.product.description_sale = "Steel ruler"
        self.draft().action_use()
        self.env.invalidate_all()
        self.assertEqual(self.product.with_context(lang="fr_FR").description_sale, "Règle en acier.")
        self.assertEqual(self.product.with_context(lang="en_US").description_sale, "Steel ruler")

    def test_questions_about_contacts_stay_as_they_were(self):
        task = self.env["automatio.task"].create({"question": "What?", "res_model": "res.partner", "res_id": self.env.company.partner_id.id})
        self.assertEqual(task.kind, "question")
        self.assertIn("What they ask:\nWhat?", task.goal)
