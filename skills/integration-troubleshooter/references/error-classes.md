# Failure classes: causes and read-only checks

> **Draft: Nurlin to review.** Error wording varies by version and language.
> Match on meaning. Lines marked `REVIEW` (in the source) need checking.

Each class has the signals to recognise it, the usual causes, read-only
checks, and fix options. Fixes are changes: test them in a sandbox first.

---

## Authentication

**Status:** 401, or an `AADSTS` error before any call to F&O.

**Signals:** "Unauthorized", "invalid_client", an `AADSTS` code in the
caller's log, no `Authorization` header sent, a token for the wrong resource.

**Usual causes**
- Expired client secret or certificate.
- Wrong secret value, client ID or tenant.
- Token audience isn't the environment URL (trailing slash, capitals, an app
  ID instead of the URL).
- The app isn't registered on the Microsoft Entra applications page in F&O,
  or the mapped user is disabled.

**Read-only checks:** walk `auth-checklist.md` steps 1 to 7. Find the token
request in the caller's log before looking at F&O.

**Fix options:** create a new secret or certificate in Entra and update every
caller (rotate, don't reuse an exposed one); fix the token resource; add the
app on the Microsoft Entra applications page.

Source: [Troubleshoot service authentication issues](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/troubleshoot-service-authentication)

---

## Authorization

**Status:** 403.

**Signals:** "Forbidden", "User is not authorized for this operation", an
`ODataSecurityException`, or an access-denied Infolog message.

**Usual causes**
- The F&O user mapped to the app (or the named user) has no role with the
  privilege for this entity or operation, or only read access.
- The user's roles don't cover the company in the request.
- In "works in UAT, fails in PROD": a different identity, or the same client
  ID mapped to a different user, with different roles.

**Read-only checks:** `auth-checklist.md` steps 6 to 9. Compare the mapped
user and its roles in both environments. Try one GET with the same identity.

**Fix options:** give the mapped user a role (or a custom duty) with the
missing privilege, at the lowest access level that works. Not System
administrator.

Source: [Service endpoints overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/services-home-page)

---

## Addressing

**Status:** 404, or 200 with an empty result.

**Signals:** "Resource not found for the segment", "No HTTP resource was found",
an empty `value` array, a record that "exists" in the UI.
<!-- REVIEW: the 404 message texts are common OData and ASP.NET wording, not confirmed on an F&O Learn page. -->

**Usual causes**
- The AOT name used instead of the public collection name, or a typo.
- The entity isn't public, or the custom service URL is wrong.
- Missing key fields, or a key without `dataAreaId`.
- The record is in another company: the call ran in the caller's default
  company without `cross-company=true`.

**Read-only checks:** look up the collection name and keys in
`/data/$metadata`; repeat the GET with `cross-company=true` and a
`dataAreaId` filter; check the caller's default company.

**Fix options:** correct the URL or key; add `cross-company=true` and a
`dataAreaId` filter for reads; set `dataAreaId` in the body for writes.

Source: [Open Data Protocol (OData)](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/odata)

---

## Validation

**Status:** 400, DMF rows with an error status, Infolog messages, a
recurring message in ProcessedWithErrors.

**Signals:** "does not exist", "is not found in the related table", "must be
filled in", "cannot be converted", number sequence messages, "Write failed for
table row".
<!-- REVIEW: these message fragments are from field experience; confirm typical wording in a current version. -->

**Usual causes**
- Data that refers to setup that doesn't exist in that company (customer
  group, payment terms, item group).
- Mandatory fields missing; values in the wrong format (dates, decimals,
  enums).
- Number sequence missing or set to manual.
- For DMF: errors in two stages. Source-to-staging errors (file format,
  mapping, conversion) and staging-to-target errors (business validation).
  A job can have both.
- Entity sequence: data imported before the reference data it needs.

**Read-only checks:** in DMF, Job history > Execution details > View staging
data (rows with an error status) and View execution log (log text, staging
log details, Infolog). Check the referenced setup in the right company. For
OData, read the whole error body: the Infolog lines are often at the end.

**Fix options:** fix the source data or the missing setup and run again;
change the entity sequence so reference data loads first. Don't switch off
**Run business validations** to get rows in.

Sources: [Data import and export jobs overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/fin-ops/data-entities/data-import-export-job),
[Data management overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/data-entities-data-packages)

---

## Throttling

**Status:** 429 Too Many Requests, with a `Retry-After` header in seconds.

**Signals:** "Number of requests exceeded the limit", "Combined execution time
of incoming requests exceeded the limit", "Number of concurrent requests
exceeded the limit", or "...due to system experiencing high resource
utilization".

**Usual causes**
- Many small OData calls in a short burst, often with high parallelism.
- A client that retries at once instead of waiting for `Retry-After`. Each
  early retry makes the next `Retry-After` longer.
- A heavy batch window (for example MRP or month-end jobs) at the same time,
  which pushes the web servers over the resource threshold.
- Resource-based limits apply to all environments. The user-based limits
  (6,000 requests, 1,200 seconds of execution time and 52 concurrent
  requests per 5 minutes per user, app and web server) are off from version
  10.0.36, so on current versions the resource message is the usual one.

**Read-only checks:** count calls and parallel workers per minute in the
caller's log; check whether the client reads `Retry-After`; compare the
timing with the batch jobs that run in the same window; look at the
**Throttling priority mapping** page for this app.

**Fix options:** honour `Retry-After`; lower parallelism and ramp up slowly;
group writes in `$batch` changesets; move bulk loads to DMF, the data package
API or recurring integrations (exempt from the limits today); set the app's
priority under **System administration > Setup > Throttling priority
mapping**; move the run away from heavy batch windows. The limits themselves
can't be configured or raised.

Sources: [Service protection API limits](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/service-protection-api-limits),
[Retry operations](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/service-protection-retry-operations),
[Throttling prioritization](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/priority-based-throttling)

---

## Server error

**Status:** 500.

**Signals:** "An error has occurred", an X++ exception type, a stack trace.

**Usual causes**
- An unhandled X++ exception in the entity, a custom service, or an
  extension on the table.
- Data that breaks custom logic (a null where code expects a value).
- Rarely, a platform problem.

**Read-only checks:** read the full response body for the inner exception;
repeat the same request in a sandbox with a copy of the data; ask the
developer for the Infolog or trace for that timestamp.

**Fix options:** depends on the inner exception. Custom code goes to its
developer. A 500 with no detail that repeats for every call goes to the F&O
administrator, who may open a case with Microsoft.

---

## Timeout

**Status:** no response, 504, or the client's own timeout.

**Signals:** "The operation has timed out", a flow action that runs for minutes
then fails, a dual-write initial sync that stays Running for hours.

**Usual causes**
- A large payload or a large page in one synchronous call.
- A slow query (missing index, `postLoad` work on a virtual field).
- A long business operation called synchronously.
- The first call after an AOS restart while metadata is cached.

**Read-only checks:** time a smaller request (`$top`, `$select`, one
company); check whether it fails at a fixed duration (a client or gateway
limit) or at random.

**Fix options:** page and filter; move bulk work to DMF; make long operations
asynchronous (batch, then notify with a business event).

---

## Data sync conflict

**Status:** a dual-write map that is **Not running**, initial sync errors,
rows missing on one side.

**Signals:** "Couldn't resolve the guid for the field ... The lookup wasn't
found ...", "Party number couldn't be found in Dataverse", plug-in
registration errors, a save in F&O blocked by a dual-write message.

**Usual causes**
- Related maps not synced first: a lookup row doesn't exist on the other side
  yet.
- Company mismatch: the legal entity isn't linked, or the lookup exists for
  another company.
- Key mismatch: the alternate key in Dataverse doesn't match the F&O key, or
  values differ in case or spacing.
- Self-references (invoice account, primary contact) in customers and vendors.
- Limits: more than 500,000 rows per legal entity, more than 40 legal
  entities, maps with 10 or more lookups.

**Read-only checks:** Dual-write page > the map > **Initial sync details**;
the **FinOps job name** in Data management Job history; Environment details >
**Legal entities**; whether the related map ran initial sync for the same
company.

**Fix options:** run initial sync for the related map first, then rerun; add
the legal entity (decide on **Skip initial writes for newly added legal
entities** on purpose); follow the Microsoft Learn steps for
self-references. Plan map changes in a sandbox and in a quiet window.

Sources: [Considerations for initial synchronization](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/dual-write/initial-sync-guidance),
[Troubleshoot initial synchronization](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/dual-write/dual-write-troubleshooting-initial-sync)
<!-- REVIEW: confirm the alternate key on customer groups in Dataverse includes the company. -->
