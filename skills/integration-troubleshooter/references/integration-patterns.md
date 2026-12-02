# Integration patterns: where each one fails and where to look

> **Draft: Nurlin to review.** Menu paths and behaviour can change between
> versions. Lines marked `REVIEW` (in the source) need checking.

Source: [Service endpoints overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/services-home-page)

## Overview

| Pattern | Typical use | Where to look when it fails |
|---|---|---|
| OData (`/data/<PublicCollectionName>`) | Synchronous create, read, update and delete on data entities | HTTP status and the JSON error body; the entity is public; the caller's roles and company |
| Custom services (`/api/services/<ServiceGroup>/<Service>/<Operation>`) | Synchronous business operations written in X++ | The response body and the X++ exception text |
| Data management (DMF) and the data package API | Bulk, asynchronous import and export | Data management workspace > Job history > Execution details: staging data and the execution log |
| Recurring integrations (enqueue, dequeue, ack) | Scheduled file or package exchange | Data Management IT workspace > Recurring data jobs > Manage messages, plus the batch job |
| Dual-write | Near real-time row sync between F&O and Dataverse | The Dual-write page: map status, Initial sync details tab, linked legal entities |
| Virtual entities | F&O data shown in Dataverse without copying it | The entity is made visible in Dataverse; the calling user's roles in F&O |
| Business events | Outbound notifications to Power Automate, Service Bus, Event Grid and other endpoints | Business events catalog > Errors tab, the endpoint's own health |
| Power Automate with the Fin & Ops Apps connector | Low-code flows over OData and business events | Flow run history > the failing action > raw inputs and outputs |
| Dynamics 365 ERP MCP | AI agents reading data and running actions in F&O | The Allowed MCP clients page, the user's security roles, the tool response |

## OData

Source: [Open Data Protocol (OData)](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/odata)

- Only entities marked public are exposed. The URL uses the entity's
  **public collection name**, not its name in the AOT. Look it up in
  `/data/$metadata`.
- A request returns only the caller's **default company** unless the URL has
  `?cross-company=true`. To read one other company, add
  `$filter=dataAreaId eq 'usmf'` together with `cross-company=true`.
- To address one record, give **every key field**. Company-specific entities
  have `dataAreaId` in the key.
- Server-driven paging returns at most 10,000 records per page. A client that
  ignores the next link only sees the first page.
- A `$batch` request can group requests in a **changeset**. A changeset is
  atomic: if one request fails, none of them are saved.
- `$expand` only goes one level deep. The `has` and `in` filter operators
  aren't supported.
- After an AOS restart the first call can be slow while metadata is cached.

## Custom services

- The URL pattern is `/api/services/<ServiceGroup>/<Service>/<Operation>`.
  A wrong group, service or operation name gives 404.
- The caller needs a role with the privilege on the service operation, the
  same as for OData entities.
- An unhandled X++ exception comes back as 500. The useful text is the
  exception message in the response body, or the Infolog if the service
  returns it.
<!-- REVIEW: confirm that a missing privilege on a custom service operation returns 403 in current versions, and the exact response body shape. -->

## Data management (DMF) and the data package API

Sources: [Data import and export jobs overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/fin-ops/data-entities/data-import-export-job),
[Data management overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/data-entities-data-packages),
[Optimize data migration](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/sysadmin/optimize-data-migration)

- An import runs in **two stages**: source file to staging, then staging to
  target. Each stage has its own errors. Check both.
  - **Source to staging** errors are about the file: mapping, data types,
    number and date formats, delimiters, code page. They show in the
    execution log under **Staging log details**.
  - **Staging to target** errors are about the business data: missing
    related records, validation in `validateWrite()` or `validateField()`,
    number sequences, company. They show on rows with an error status in
    **View staging data**, and in the execution log.
- From **Job history**, open the run, then **Execution details**. Use
  **View staging data** and **View execution log** (log text, staging log
  details and Infolog).
- Records can be fixed in staging and moved with **Validate all** and
  **Copy data to target**, or the source file can be fixed and imported
  again. In production, fixing the source file is easier to audit.
<!-- REVIEW: confirm the exact button names in View staging data in current versions. -->
- **Sequence matters.** Entities in the same execution unit and level run in
  parallel. Reference data (for example customer groups) must be in an
  earlier level or sequence than the data that refers to it.
- **Set-based processing** writes rows in bulk. Not every entity supports it;
  check the **Set-based processing** column on the Data entities page.
  Business validations and insert or update logic are controlled separately
  on **Entity structure** (**Run business validations**, **Run business logic
  in insert or update method**). Don't switch these off to force bad data in.
<!-- REVIEW: Nurlin to confirm the wording on what set-based processing skips. Microsoft Learn says what blocks it, not exactly which logic it bypasses. -->
- **Mapping drift:** after an entity gets new fields, use **Generate source
  mapping** on the mapping page and check the result.
- DMF and recurring integrations are **exempt** from the service protection
  API limits today. That makes them the usual answer for bulk loads that get
  429 on OData.

## Recurring integrations

Source: [Recurring integrations](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/recurring-integrations)

- Import: `POST /api/connector/enqueue/<activity ID>?entity=<entity name>`.
  Export: `GET /api/connector/dequeue/<activity ID>`, then
  `POST /api/connector/ack/<activity ID>` with the dequeue response as the
  body.
- The activity ID is the GUID in the **ID** field on the Manage scheduled
  data jobs page.
- The app ID that calls the API must be entered and enabled on the recurring
  data job's authorization policy, as well as registered for the service.
- A message that isn't acknowledged comes back on dequeue every 30 minutes.
  Repeated downloads of the same file usually mean the ack fails.
- The message status API (`GetMessageStatus`) returns states such as
  Enqueued, Processing, Processed, ProcessedWithErrors and
  PreProcessingError. `GetExecutionIdByMessageId` and `GetExecutionErrors`
  return the job errors.
- Monitor in the **Data Management IT** workspace (from the System
  administration workspaces), **Recurring data jobs** tab, then
  **Manage messages**. Recurring jobs run in batch: a stopped or failed batch
  job means nothing is processed.
- The dequeue response can contain an `http://` download link in production
  behind a load balancer. The middleware should switch it to `https://`.

## Dual-write

Sources: [Troubleshoot initial synchronization](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/dual-write/dual-write-troubleshooting-initial-sync),
[Considerations for initial synchronization](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/dual-write/initial-sync-guidance),
[Edit a legal entity after dual-write setup](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/dual-write/edit-legal-entity),
[Company concept in Dataverse](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/fin-ops/data-entities/company-data)

- A map that stays **Not running** after it is started usually failed initial
  sync. The errors are on the **Initial sync details** tab of the Dual-write
  page. Only the top five errors are shown. The execution there names a
  **FinOps job name** that you can find in Data management **Job history**
  for more detail.
- **Lookups must exist first.** "Couldn't resolve the guid for the field ...
  The lookup wasn't found ..." means a related row (customer group, contact,
  invoice account) isn't on the Dataverse side yet. Run the map for the
  related table first, or follow the self-reference steps on Microsoft Learn
  for customers and vendors.
- **Company is part of the key.** Company-specific rows in Dataverse link to
  a `cdm_company` row. Only legal entities linked in the dual-write setup
  take part. A lookup for company USRT is not satisfied by a row that exists
  for USMF.
- Linked legal entities are on the Dual-write page, **Environment details**,
  **Legal entities** tab. **Add legal entity** has the option **Skip initial
  writes for newly added legal entities**. If it was ticked, existing rows of
  that company were never copied.
- Limits for initial sync: 500,000 rows per run per legal entity, 40 linked
  legal entities, a 24-hour limit for Dataverse to F&O runs, and problems on
  maps with 10 or more lookups. Above the row limits, migrate both sides
  separately and skip initial sync.
- Initial sync errors can't be retried row by row. With change tracking on,
  a rerun is incremental and doesn't resubmit failed rows.
- Live sync runs inside the F&O save. An error on the Dataverse side can stop
  the save in F&O with a dual-write message.
<!-- REVIEW: confirm the exact navigation to the Dual-write page (Data management workspace > Dual-write tile) in current versions. -->

## Virtual entities

Source: [Enable Microsoft Dataverse virtual entities](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/power-platform/enable-virtual-entities)

- An F&O entity only appears in Dataverse after it is made **Visible** in
  **Available finance and operations entities**. After the entity changes in
  F&O, tick **Refresh** to sync its metadata.
- Calls run in F&O with the calling user's F&O security. A user who can see
  the table in Dataverse but gets no rows or a security error usually lacks
  the role in F&O, or works in another company.
<!-- REVIEW: confirm how the Dataverse user is matched to the F&O user for virtual entity calls, and the error text when the F&O user is missing. -->

## Business events

Source: [Business events overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/business-events/home-page)

- The catalog is at **System administration > Set up > Business events**.
  Events are inactive until someone activates them, for all legal entities
  or for specific ones. An event activated only for USMF never fires for
  DEMF.
- Failed deliveries are retried (3 times by default), then go to the error
  log: the **Errors** tab, or the errors on the **Active events** tab. Use
  **Resend** after fixing the endpoint, or **Download payload**.
- Delivery runs asynchronously in batch. Order isn't guaranteed; use the
  control number in the payload to detect duplicates.
- Business events are for small notifications, not for exporting data.

## Power Automate with the Fin & Ops Apps connector

Source: [Application connector](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/fin-ops-connector)

- The connector actions (Get, Create, Update, Delete a record, Execute
  action, List items present in the table) call OData under the hood. A
  connector error wraps the OData error: open the failing action's raw
  outputs to find it.
- The connection's identity is the identity F&O sees. A flow that works with
  a named user's connection in UAT and fails with a service principal
  connection in PROD is almost always an identity or role difference.
- List items supports cross-company reads. Create and update need the
  company in the record (`dataAreaId`) for company-specific entities.
- The connector is exempt from the F&O service protection API limits today,
  but the flow still has Power Automate's own limits.

## Dynamics 365 ERP MCP

Source: [Security for Dynamics 365 ERP MCP](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/copilot/mcp/mcp-security)

- Only agent clients on the **Allowed MCP clients** page can connect. Other
  clients need an Entra app registration and a row there with **Allowed** set.
- Every call runs as the signed-in user (or the autonomous agent's own
  identity) with that identity's F&O roles. The MCP server never grants more
  than the user has in the F&O client.
