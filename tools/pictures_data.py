# Run in "odoo shell": fills a fresh database for the store pictures.
# The answer is the one the real service gave to this question on 2026-12-30.
from unittest.mock import patch

QUESTION = 'Read their website and say in three sentences what they do and for whom.'
ANSWER = "The Python Software Foundation is the US 501(c)(3) nonprofit charity behind the Python programming language: it promotes, protects and advances Python, holds its intellectual property and trademarks, produces the free core Python distribution, and runs the infrastructure the community depends on, including python.org, the Python Package Index (PyPI) and Python's documentation. It supports that community with grants (in 2024 it gave 655,000 US dollars to 257 groups and individuals in 61 countries), by producing and underwriting the PyCon US conference, the largest annual Python gathering, and through volunteer, membership and sponsorship programs. Those it serves are Python programmers worldwide, a diverse and international community of developers, educators, projects and open source technology related to Python, which it funds through donations, sponsors and members.\n\nSources: https://www.python.org/psf/ and https://www.python.org/psf/mission/"
CREDITS = 46

env["ir.config_parameter"].set_param("automatio_web_research.api_key", "aut_FAKE")
vals = {"name": "Python Software Foundation", "website": "https://www.python.org/psf/", "is_company": True, "city": "Beaverton"}
partner = env["res.partner"].create(vals)
lead = env["crm.lead"].create({"name": "Training for 20 developers", "partner_id": partner.id, "website": vals["website"], "type": "opportunity", "expected_revenue": 12000, "user_id": env.ref("base.user_admin").id})
admin = env.ref("base.user_admin")
admin.password = "admin"
client = "odoo.addons.automatio_web_research.models.automatio_client."
for record in (partner, lead):
    context = record.with_user(admin).action_automatio_ask()["context"]
    env["automatio.ask"].with_user(admin).with_context(**context).create({"question": QUESTION, "include_record": True}).action_ask()
    task = env["automatio.task"].search([], limit=1)
    with patch(client + "start_task", return_value="job-1"):
        task._follow()
    with patch(client + "read_task", return_value={"status": "completed", "result": ANSWER, "creditsSpent": CREDITS}):
        task._follow()
    assert task.state == "done", task.problem

# The answer is the one the real service gave for this product on 2027-01-02.
DESCRIPTION = "===\n\nThe Fluke 117 is a compact true-rms digital multimeter for electricians, used to troubleshoot electrical systems in commercial buildings, hospitals and schools.\nSafety rating: CAT III 600 V per IEC 61010-1\nMeasurement type: true-rms for accurate measurements on non-linear loads\nNon-contact voltage detection: VoltAlert built in\nVoltage range: 600.0 V AC and DC\nCurrent range: 10 A AC and DC (20 A overload for 30 seconds max)\nOther measurements: resistance to 40 MΩ, continuity, capacitance to 9999 µF, frequency to 50 kHz\nDisplay: 6,000 counts with white LED backlight\nBattery life: 400 hours typical, 9 V alkaline\n\n---\n\n- [Fluke – Fluke 117 Electrician's Multimeter product page](https://www.fluke.com/en-us/product/electrical-testing/digital-multimeters/fluke-117) — maker's page; confirms the product is Fluke's compact true-rms meter with CAT III 600 V rating, non-contact voltage detection and 600 V maximum voltage to earth ground (IEC 61010).\n- [Fluke 117 datasheet (PDF, media.fluke.com)](https://media.fluke.com/2dfc6457-2f44-4764-9c44-b10600670b0b_original%20file.pdf) — maker's datasheet; confirms VoltAlert non-contact detection, AutoVolt and LoZ functions, true-rms on non-linear loads, 10 A current (20 A overload 30 s), CAT III 600 V, 6,000-count display, white LED backlight, 9 V battery with 400-hour life, and resistance/continuity/capacitance/frequency functions.\n- [Fluke-Direct (Fluke's official US store) – Fluke 117 product page](https://www.fluke-direct.com/product/fluke-117-digital-multimeter-with-non-contact-voltage) — confirms the full spec table: 600.0 V AC/DC ranges, 40 MΩ resistance, 9999 µF capacitance, 50 kHz frequency, 6,000-count display, and applications in commercial buildings, hospitals and schools.\n\nNot confirmed: three-year warranty (stated only on the Fluke-Direct store page, so omitted)."
brand = env["product.attribute"].create({"name": "Brand", "create_variant": "no_variant", "value_ids": [(0, 0, {"name": "Fluke"})]})
attributes = [(0, 0, {"attribute_id": brand.id, "value_ids": [(6, 0, brand.value_ids.ids)]})]
product = env["product.template"].create({"name": "Fluke 117 Electrician's Multimeter", "default_code": "FLUKE-117", "list_price": 249, "attribute_line_ids": attributes})
context = product.with_user(admin).action_automatio_write()["context"]
env["automatio.product.write"].with_user(admin).with_context(**context).create({"text_length": "full"}).action_write()
task = env["automatio.task"].search([], limit=1)
with patch(client + "start_task", return_value="job-2"):
    task._follow()
with patch(client + "read_task", return_value={"status": "completed", "result": DESCRIPTION, "creditsSpent": 70}):
    task._follow()
assert task.state == "done", task.problem
env.cr.commit()
print("IDS", partner.id, lead.id, product.id)
