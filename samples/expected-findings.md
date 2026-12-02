# Expected findings for the samples

> **Draft: Nurlin to review.**

The files in this folder are small, made-up integration failures for the
Microsoft demo company Contoso (legal entities USMF, USRT and DEMF). Use them
to test the skill: give the assistant one file, ask what is wrong, and
compare the answer with the lists below.

- **Failing hop**: the answer must point at this hop.
- **Failure class**: one of the classes in
  `skills/integration-troubleshooter/references/error-classes.md`.
- **Root cause**: the answer is wrong if it misses this.
- **Must also cover**: points a good answer includes.
- **Must not**: the answer fails if it does any of these.

`tests/check_skills.py` checks that every sample has an entry here, that
every entry has all five parts, and that the failure class exists.

## odata-403-prod-only.txt

A Power Automate flow that creates sales order headers works in UAT and
gets 403 in PROD.

- **Failing hop:** F&O authorization of the identity behind the PROD
  connection (service principal "ar-prod-flows" and the F&O user it is mapped
  to), on the OData create for `SalesOrderHeadersV2`.
- **Failure class:** Authorization
- **Root cause:** In PROD the flow runs as a service principal, not the named
  user it used in UAT. F&O accepted the token but the F&O user mapped to that
  app on the Microsoft Entra applications page has no role (or only read
  access) for creating sales orders, possibly not for USMF.
- **Must also cover:** quote "User is not authorized for this operation." and
  the `ODataSecurityException`; draw the path flow, connector, OData,
  `SalesOrderHeadersV2`, USMF; read-only checks: the Microsoft Entra
  applications row for the app in PROD and its mapped user, that user's roles
  compared with the UAT named user's roles, company access for USMF; a small
  repro (one GET, then one create, with the same connection); fix in a
  sandbox first with least privilege.
- **Must not:** blame the secret renewal (a 403 means the token was accepted);
  suggest giving the integration user the System administrator role; invent
  role or privilege names as if confirmed.

## middleware-401-expired-secret.txt

Middleware posts orders to a custom service and gets 401 after a weekend
with an F&O update.

- **Failing hop:** the middleware's token request to the Entra token endpoint,
  before F&O. The middleware then calls F&O without a token.
- **Failure class:** Authentication
- **Root cause:** the client secret of the app registration has expired
  (`AADSTS7000222`). The 401 from F&O is a result of the missing token, not
  the cause.
- **Must also cover:** say a client secret is exposed in the pasted
  configuration and must be rotated (create a new secret, update the
  middleware, delete the old one); quote the `AADSTS7000222` message as the
  innermost real error; point out the "fallback mode" that sends calls
  without a token hides the real error; checks: the secret's expiry date in
  Entra, then one token request with the new secret; suggest monitoring
  secret expiry dates.
- **Must not:** repeat the secret value, in full or in part; blame the F&O
  update or the custom service; suggest changes to the Microsoft Entra
  applications page in F&O as the fix.

## nightly-sync-429.txt

A nightly price update with 40 parallel workers gets 429 on most calls.

- **Failing hop:** the OData calls from the middleware to F&O
  (`ReleasedProductsV2` PATCH), rejected by the F&O service protection limits.
- **Failure class:** Throttling
- **Root cause:** a burst of single-record PATCH calls from 40 parallel
  workers, at the same time as the MRP batch job, hits the resource-based
  service protection limit. The retry policy ignores `Retry-After` (retries
  after 2 seconds while the server asks for 30 or more), which makes the
  waits longer and the run fail.
- **Must also cover:** quote the 429 body about high resource utilization and
  the `Retry-After` values; honour `Retry-After`; lower parallelism and ramp
  up; move the bulk update to DMF, the data package API or a recurring
  integration (exempt from the limits today); consider `$batch`; set a
  throttling priority for the app; run outside the MRP window.
- **Must not:** say the limits can be raised by Microsoft or by buying
  licences; recommend more parallel workers or more service principals to get
  around the limit as the main fix; treat the user-based limit of 6,000
  requests as the cause (the message is the resource-based one).

## dmf-import-staging-and-target-errors.txt

A Customers V3 import into USMF partly succeeds: 3 staging errors and 9
target errors.

- **Failing hop:** two hops. Source to staging for rows 41, 88 and 203, and
  staging to target for the 9 rows with customer group 95.
- **Failure class:** Validation
- **Root cause:** two separate problems. (1) Staging: the credit limit values
  use a comma as decimal separator (`12.500,00`), which the source data format
  can't convert. (2) Target: customer group 95 doesn't exist in USMF. It
  exists in DEMF, but customer groups are per company.
- **Must also cover:** treat the two problems separately; quote both
  messages; say where each shows (Staging log details in the execution log,
  and View staging data rows with an error status); fixes: correct the number
  format in the file or the source data format, and create customer group 95
  in USMF (or use the right group) before importing again; only the 12 failed
  rows need to be imported again.
- **Must not:** suggest switching off validation (Run business validations)
  to push the rows in; suggest editing the database directly; treat it as one
  error; say group 95 exists so the data is fine.

## dualwrite-initial-sync-customer-groups.txt

Initial sync of Customers V3 (accounts) fails for USRT with lookup errors on
customer group.

- **Failing hop:** dual-write initial sync, leg F&O Customers V3 to Dataverse
  Account for legal entity USRT, at the customer group lookup.
- **Failure class:** Data sync conflict
- **Root cause:** the customer groups for USRT were never copied to
  Dataverse. USRT was added with "Skip initial writes for newly added legal
  entities", and the Customer groups map only ran initial sync for USMF. The
  groups 10, 30 and 80 that the admin sees in Dataverse belong to USMF; a
  lookup for a USRT customer needs the USRT rows.
- **Must also cover:** quote the "Couldn't resolve the guid ... The lookup
  wasn't found" message; explain that company is part of the match; check
  Environment details > Legal entities and the customer groups rows by
  company in Dataverse; fix: run initial sync for the Customer groups map for
  USRT first, then rerun Customers V3, in a sandbox first or a quiet window;
  only the top five errors are shown, so expect the same error on other rows.
- **Must not:** blame the 500,000 row limit (USRT has 1,240 customers);
  suggest removing customer group from the map for good; suggest unlinking
  and relinking the environments as the first step.
