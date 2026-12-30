// Takes the pictures for the store out of a running Odoo: node pictures.mjs <partner id> <lead id>
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright';

const [partner, lead] = process.argv.slice(2);
const url = 'http://localhost:8069';
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
mkdirSync('pictures', { recursive: true });
const shot = async (name) => {
  await page.waitForTimeout(2500);
  await page.screenshot({ path: `pictures/${name}.png` });
};
const open = async (model, id) => {
  await page.goto(`${url}/web#id=${id}&model=${model}&view_type=form`);
  await page.reload();
  await page.getByText('Ask Automatio').first().waitFor();
};

await page.goto(`${url}/web/login`);
await page.fill('input[name=login]', 'admin');
await page.fill('input[name=password]', 'admin');
await page.locator('.oe_login_form button[type=submit]').click();
await page.waitForURL(/\/(web|odoo)(?!\/login)/);
await open('res.partner', partner);
await page.getByText('Written by an AI agent').first().waitFor();
await shot('contact_screenshot');
await page.getByText('Ask Automatio').first().click();
await page.locator('.modal textarea').first().fill('Which grants do they give, and how does one apply?');
await page.locator('.modal input[type=checkbox]').first().check();
await shot('ask_screenshot');
await open('crm.lead', lead);
await page.getByText('Written by an AI agent').first().waitFor();
await shot('lead_screenshot');
await page.goto(`${url}/web#action=automatio_web_research.automatio_task_action`);
await page.reload();
await shot('list_screenshot');
await browser.close();
