# D365 F&O integration troubleshooter

[![Check skills](https://github.com/DynAax-AB/dynaax-d365fo-integration-troubleshooter/actions/workflows/check.yml/badge.svg)](https://github.com/DynAax-AB/dynaax-d365fo-integration-troubleshooter/actions/workflows/check.yml)
![Status: draft for review](https://img.shields.io/badge/status-draft%20for%20review-orange)
![Read only](https://img.shields.io/badge/access-read%20only-2ea44f)
[![Works with Claude and Copilot Studio](https://img.shields.io/badge/works%20with-Claude%20%C2%B7%20Copilot%20Studio-8A2BE2)](docs/install.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

> "It worked in UAT. In PROD every run fails with 403."

A free AI skill that troubleshoots integrations with Dynamics 365 Finance and
Supply Chain Management (F&O). Paste the error, the flow run, the middleware
log or the job history. You get the path drawn in one line, the hop that
fails, the real error quoted, the likely cause with the evidence for it, and
read-only checks to run before anyone changes anything.

> **Status: draft.** The skill is waiting for review by an experienced F&O
> integration lead before the first release. Use the answers as a second
> pair of eyes, not a final diagnosis.

## What problem this solves

When an F&O integration fails, the error people see is rarely the error that
matters. A Power Automate action says "Forbidden". A middleware log says
"401". A Data management job says "Partially succeeded". The real cause is
two layers down: a role missing on the user an app is mapped to, a client
secret that expired on Sunday, a customer group that exists in the wrong
company, a retry policy that ignores `Retry-After`.

Finding it takes someone who knows where each integration pattern keeps its
errors and which differences between UAT and PROD matter. This skill teaches
an AI assistant to work like that person: draw the path, find the failing
hop, quote the innermost error, check the company, rule out red herrings, and
suggest the smallest test that proves the cause.

It only reads what you give it. It needs **no connection** to F&O, Entra or
Dataverse, and it never changes anything.

## How it works

```mermaid
flowchart LR
    dev["👩‍💻 <b>Integration developer</b><br/>or administrator<br/>with a failing run"]
    evidence["📄 <b>The evidence</b><br/>error body, flow run,<br/>log or job history"]
    ai["🤖 <b>AI assistant</b><br/>Claude, Claude Code<br/>or Copilot Studio"]
    skill["🧩 <b>integration-troubleshooter</b><br/>9 patterns, 8 failure<br/>classes, auth checklist"]
    answer["📝 <b>Diagnosis</b><br/>failing hop, real error,<br/>read-only checks, fixes"]
    owner["🧑‍💼 <b>System administrator</b><br/>makes the change,<br/>sandbox first"]

    dev --> evidence --> ai
    skill -- "loaded for<br/>integration errors" --> ai
    ai --> answer
    answer -- "run the<br/>checks" --> dev
    answer -.-> owner

    classDef people fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#0f172a
    classDef input fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#0f172a
    classDef ai fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#0f172a
    classDef skill fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#0f172a
    classDef output fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#0f172a
    class dev,owner people
    class evidence input
    class ai ai
    class skill skill
    class answer output
```

The skill is instructions and reference notes for the AI assistant. It never
connects to any system by itself.

## What it covers

| Area | For example |
|---|---|
| OData and custom services | 401, 403, 404, 400 and 500 responses, `cross-company=true` and `dataAreaId`, public collection names |
| Data management (DMF) | Staging errors versus target errors, entity sequence, set-based processing, mapping drift |
| Recurring integrations | Enqueue, dequeue and ack, message status, files downloaded again and again |
| Dual-write | Initial sync errors, missing lookups, linked legal entities, row and lookup limits |
| Virtual entities | Entity not visible in Dataverse, the caller's F&O security |
| Business events | Events not activated for a legal entity, the error log and resend |
| Power Automate | The Fin & Ops Apps connector, named user versus service principal connections |
| Throttling | 429 and `Retry-After`, service protection limits, bulk alternatives |
| Authentication | Expired secrets, token audience and tenant, the Microsoft Entra applications page |

Every answer names one of eight failure classes: Authentication,
Authorization, Addressing, Validation, Throttling, Server error, Timeout or
Data sync conflict. If you paste a secret by mistake, the skill says it is
exposed and should be rotated, and never repeats it.

## Example

A real answer from Claude following the draft skill, for
[samples/odata-403-prod-only.txt](samples/odata-403-prod-only.txt):

![Claude finding the failing hop in a Power Automate flow that gets 403 in PROD](docs/images/example-403.png)

## Try it on the samples

[samples/](samples/) has five small made-up failures for the Contoso demo
companies: a 403 that only happens in PROD, a 401 from an expired secret, a
429 throttling burst, a DMF import with staging and target errors, and a
dual-write initial sync with missing lookups.
[expected-findings.md](samples/expected-findings.md) lists the failing hop,
the failure class, the root cause and what a good answer must not do for
each. Give the assistant one and compare.

## Install

**Claude (web or desktop app):** download `integration-troubleshooter.zip`
from Releases, then Customize > Skills > + > Create skill > Upload a skill.

**Claude Code:**

```text
/plugin marketplace add DynAax-AB/dynaax-d365fo-integration-troubleshooter
/plugin install d365fo-integration-troubleshooter@d365fo-integration-troubleshooter
```

Then paste an error or a log and ask: *"Why does this integration fail?"*

**Copilot Studio:** upload the skill to your agent under Build > Skills > Add
skill > Upload a skill. The install guide shows how to package it.

Full steps: [docs/install.md](docs/install.md).

## Accuracy

- The skill is written from scratch and links to
  [Microsoft Learn](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/services-home-page)
  for the official documentation. Points still to be confirmed are marked
  `REVIEW` in the files.
- The skill tells the assistant to label each cause as confirmed, likely or
  unknown, and to say what it couldn't check.
- It only suggests read-only checks first. Changes go to a sandbox first and
  are made by the person who owns the system.
- This is a community project. It isn't affiliated with or endorsed by
  Microsoft.

Wrong hop, missed cause, or a risky fix? Please
[open an issue](CONTRIBUTING.md#ways-to-help).

Related: many 401 errors come from expired app secrets. The free
[F&O app secret expiry](https://github.com/DynAax-AB/dynaax-d365fo-secret-expiry)
script lists the secrets your F&O environments depend on and when they
expire.

## Contributing

New patterns, error messages and samples are welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md) for the format and the checks to run.

## Licence

[MIT](LICENSE). Free to use, change and share.
