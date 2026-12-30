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
env.cr.commit()
print("IDS", partner.id, lead.id)
