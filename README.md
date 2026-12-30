# Automatio modules for Odoo

Ask a question about a contact or a lead in plain words. An AI agent looks it up on the web, and the answer is added to the record as an internal note.

| Module | What it adds |
|---|---|
| `automatio_web_research` | The button "Ask Automatio" on contacts, a list of your questions, the settings |
| `automatio_web_research_crm` | The same button on leads and opportunities. It installs itself when CRM is there |

Each Odoo version has its own branch: `18.0`, `19.0`.

## Set up

1. Make an account at https://automatio.ai (free to start with 1,000 credits, no card).
2. Make a key at https://automatio.ai/integrations?tab=api-keys. Tick "Agent runs". Limit it to "Web & SEO" and "Browser", and set a spend budget.
3. In Odoo open Settings > General Settings > Automatio, paste the key and press "Check the key".
4. Open a contact and press "Ask Automatio". Example: `Read their website and say in three sentences what they sell and to whom.`

## What is sent

Your question. The name, job title, company, website and place of the record only when you tick the box. Never an email address, a phone number or a note. It goes to automatio.ai, see https://automatio.ai/privacy.

A question is saved before it is sent and a repeated start carries the same number, so a lost connection does not start or cost a task twice.

## Tests

`odoo -d test -i automatio_web_research_crm --test-tags /automatio_web_research,/automatio_web_research_crm --stop-after-init`

Help: support@automatio.ai. Licence: LGPL-3.
