# Run my day

A read-only morning briefing. It reads a calendar, a mailbox, and an optional CRM, then shows a short page: what is on today, what is coming up, who is waiting on a reply, which asks have a date, and — when a CRM is connected — the accounts behind today's meetings, the opportunities that have gone quiet, and the pipeline closing this month.

The sample day belongs to Alex Okonkwo, a fictional solutions engineer at the fictional company Northline Software. The customers, colleagues, and figures are invented. This project is a portfolio reference by Tai Aladeojebi. It is not a product of any employer, and it does not contain anyone else's data. It talks only to public APIs, and only when you point it at your own org.

The assistant reads and summarises. It does not send mail, accept meetings, or write back to the CRM. There is no button for that, and no tool that could do it.

## Try it

You need Python 3.11 or newer. From a fresh clone:

```bash
make demo
```

That creates a virtual environment, installs the package, and starts the page at <http://127.0.0.1:8000>. No API key and no Salesforce or Google account are required. The banner says the data is sample data.

`make demo` is the whole setup. On a normal connection it is a short install, then the page.

The briefing you should see:

- **Today.** Eight events. Pembroke Logistics QBR is on Alex's calendar and on the Sales team calendar at the same time: one meeting, recorded twice, not two. Bramble Health discovery overlaps the Calder & Finch security review.
- **Coming up.** The Quay & Copper renewal, the Northline all-hands, and a Pembroke steering committee. Lunch and focus time stay off this list.
- **People waiting on you.** Five threads. The newsletter and the thread Alex has already answered are not in it.
- **Deadlines and admin.** Five dated asks, soonest first, including one that is already overdue.
- **CRM.** Five of today's meetings match an account. The intro with Sable Studio does not, and the page says so instead of guessing. Three open opportunities have not been updated in 21 days (including one that is exactly 21 days quiet). Two open deals close this month. A closed-won deal is left out.

Press **Refresh**. It reads the sources again. It still sends nothing.

Without `ANTHROPIC_API_KEY`, the sentences are assembled in code from those records. Set the key and `ANTHROPIC_MODEL` (the default is `claude-sonnet-5-5`) if you want Claude to write the wording. The rows underneath stay the records either way. If the model call fails, the page keeps the assembled wording and says so.

## Architecture

```mermaid
flowchart TB
  page[Web page]
  api[FastAPI]
  runner[Briefing runner]
  compose[Deterministic composer]
  claude[Claude tool use]
  tools[Read-only tools]
  cal[Calendar source]
  mail[Email source]
  crm[CRM source]
  demo[Sample day]
  google[Google Calendar and Gmail]
  sf[Salesforce client]
  mcp[MCP server]
  guard[SOQL guard and rate limit]
  sfapi[Salesforce REST API]

  page --> api --> runner
  runner --> compose
  runner -->|API key present| claude
  claude --> tools
  compose --> cal
  compose --> mail
  compose --> crm
  tools --> cal
  tools --> mail
  tools --> crm
  cal --> demo
  cal --> google
  mail --> demo
  mail --> google
  crm --> demo
  crm --> sf
  mcp --> sf
  sf --> guard --> sfapi
```

Calendar, email, and CRM each have a small interface. The demo implementations serve the fictional day. Google Calendar, Gmail, and Salesforce are the live ones. A further CRM implements the same interface; nothing else has to change. HubSpot is not built. The interface is the extension point: `accounts_for_meetings`, `stale_opportunities`, and `pipeline`.

The composer turns records into rows. It decides duplicates and clashes, which threads are waiting, which asks are in the window, and which opportunities are stale or in this month's pipeline. Claude, when a key is set, calls the same read tools and then submits prose. A validator on the loop refuses that prose until the read tools have been called. The prose cannot add or remove a row.

Salesforce is also exposed as a real MCP server (`python -m runmyday.mcp`) so another assistant can call the same read-only tools over stdio. The web app calls the client directly. Both paths share the SOQL guard.

## Layout

```
src/runmyday/
  briefing/     composer, duplicate and clash rules, wording
  sources/      calendar and email interfaces, demo, Google, Gmail
  crm/          CRM interface, demo book, Salesforce client, SOQL guard
  mcp/          stdio MCP server over the Salesforce tools
  agent/        Claude tool-use loop
  sample/       the fictional Northline day
  web/          FastAPI and the page
tests/unit/     mechanisms
tests/evals/    the briefing checked against the sample day
```

## Connect a Salesforce Developer Edition org

The connector is read-only. It runs `SELECT` through the REST API. It never sends `INSERT`, `UPDATE`, `DELETE`, or any other write.

1. Create a free org at [developer.salesforce.com](https://developer.salesforce.com).
2. Add a few accounts and opportunities, or recreate the sample names if you want the page to look familiar. Matching uses the account name inside the meeting title, and the attendee's email domain against the account website.
3. Sign in with the Salesforce CLI and copy the session:

```bash
sf org login web --alias runmyday
sf org display --target-org runmyday --json
```

4. Put the access token and instance URL in `.env` (copy `.env.example`):

```bash
CRM_SOURCE=salesforce
SALESFORCE_ACCESS_TOKEN=...
SALESFORCE_INSTANCE_URL=https://your-domain.my.salesforce.com
```

CLI sessions expire. When calls start failing, display the org again and replace the token.

A connected app is the alternative, if the org still allows the username-password flow. Create a connected app with the `api` scope, enable that flow, and set `SALESFORCE_CLIENT_ID`, `SALESFORCE_CLIENT_SECRET`, `SALESFORCE_USERNAME`, `SALESFORCE_PASSWORD`, and `SALESFORCE_SECURITY_TOKEN`. The password sent to Salesforce is the password with the security token appended. Many new orgs have this flow turned off; the CLI session above is the reliable path.

Amounts are shown in `SALESFORCE_CURRENCY` (GBP by default). They are not converted.

To expose the same tools to another MCP client:

```json
{
  "mcpServers": {
    "runmyday-salesforce": {
      "command": "python",
      "args": ["-m", "runmyday.mcp"]
    }
  }
}
```

Set the Salesforce variables in that process's environment. The tools are `get_accounts_for_meeting`, `get_stale_opportunities`, `get_pipeline`, and `run_read_only_soql`.

`run_read_only_soql` accepts one `SELECT`. A second statement, a comment, or a write keyword outside a string literal is rejected before any request is made, including when Salesforce is not configured. Queries without a `LIMIT` get `LIMIT 200`.

## Connect Google Calendar and Gmail

The scopes are `calendar.readonly` and `gmail.readonly`. The token cannot send mail.

1. In Google Cloud, create a project, enable the Google Calendar API and the Gmail API, and configure the OAuth consent screen. Add yourself as a test user if the app is in testing.
2. Create an OAuth client of type **Desktop**, and download the JSON.
3. Point `GOOGLE_CREDENTIALS_FILE` at that file and run `make google-auth`. A browser opens on this machine. The token is written to `.google-token.json`, which is gitignored.
4. Set `CALENDAR_SOURCE=google` and `EMAIL_SOURCE=gmail`.

You can turn on one live source and leave the others on the sample. The banner changes when any source is still sample data, and each source is labelled in the header.

The calendar reader loads up to five selected calendars, so the same event on two calendars can be flagged as a duplicate. Declined events are skipped. All-day events are shown and are not treated as clashes with timed meetings. Gmail treats a thread as waiting when the latest message is from someone else. A date is taken only from an explicit day or from "by/on/before/due" plus a weekday. The sample mailbox uses structured asks so the demo does not depend on that parser.

## Tests and evals

```bash
make test
```

That is `pytest` on `tests/unit` and `tests/evals`.

The evals in `tests/evals/test_sample_briefing.py` build the briefing from the sample day with the clock fixed at 07:30 on Monday 15 June 2026, in Europe/London. They check:

- every event on the page is one of the sample events, and the sample events that should appear do
- the Pembroke QBR is a duplicate, and it is not described as clashing with itself
- Bramble Health discovery clashes with the Calder & Finch security review
- the newsletter and the answered thread are not in "people waiting"
- the dated asks are exactly the sample asks, soonest first
- stale opportunities are Hale Archive (60 days), Quay & Copper (40), and Dunwich Marine (21, the boundary); Bramble Health at 20 days is not stale
- the pipeline is the open deals closing this month, and the closed-won Northline deal is absent
- Sable Studio is shown with no account, rather than a made-up one
- every citation is an id that exists on the sample calendar, mailbox, or CRM

Unit tests cover the parts those evals sit on: the classifier (including a one-minute overlap, a back-to-back pair, and an all-day event), the SOQL guard, the rate limiter, failure isolation, the date parser, account matching, the Salesforce client with a fake HTTP transport, and the agent loop with a scripted model.

`tests/evals/test_live_agent.py` calls Claude when `ANTHROPIC_API_KEY` is set, and checks that the rows are unchanged. With no key the test is skipped. GitHub Actions runs the same `pytest` command and therefore skips it too. CI does not need a secret.

## Design decisions

**Read-only access.** Source interfaces have no write methods. The agent tools are reads plus `submit_narrative`, which only returns wording. The Salesforce client funnels every query through a guard that allows a single `SELECT`. The Gmail scope cannot send. The page has a refresh button and nothing else.

**The model does not own the facts.** Duplicate and clash flags, stale deals, and the pipeline are computed from the records. Claude writes the sentences, and only after it has called the read tools. That is why the demo is still a full briefing with no API key, and why a fluent sentence cannot invent a meeting. The trade-off is that the prose is a summary of a classification the code already made, not a second opinion about which meetings clash.

**Failure isolation.** Each source is called inside its own guard. A calendar failure leaves the mailbox and the CRM on the page, and the header shows which source failed. The three CRM reads are separate as well: a stale-opportunity query can fail and the pipeline can still appear. The status is then "degraded". Unexpected exception messages are not shown. They can contain tokens or record text. The UI gets the exception type, or a sentence this code wrote.

**Rate limiting.** The Salesforce client uses a sliding window, 20 calls per 10 seconds by default. An identical query in the same process is cached and does not take another slot. The window is there so a refresh, or an MCP client looping, cannot stampede a Developer Edition org.

**Demo by default.** `CALENDAR_SOURCE`, `EMAIL_SOURCE`, and `CRM_SOURCE` choose the implementation. Unset, they are `demo`. Secrets live in the environment. `.env` is gitignored. `.env.example` has empty values and the variable names.

**Human in the loop.** The briefing stops at the page. A person sends the reply and updates the opportunity. The assistant's note on the page says that it only reads.

## Development

```bash
make test     # unit tests and evals
make lint     # ruff
make mcp      # Salesforce MCP server on stdio
make google-auth
```

The app binds to `127.0.0.1` only.

## Not in this version

- A HubSpot connector. `CRMSource` is the place it would go.
- Stored briefings. Each refresh reads the sources again.
- A richer reading of Gmail than the latest message and an explicit date.
- More than five Google calendars.
- Deployment. Run it locally.

## Licence

[MIT](LICENSE). Copyright © 2026 Tai Aladeojebi.
