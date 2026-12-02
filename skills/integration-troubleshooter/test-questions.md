# Test questions: integration-troubleshooter

> **Draft: Nurlin to review.** Use these to check the skill before publishing.
> Ask each question in a fresh chat with the skill installed. A good answer
> covers every "must cover" point and none of the "must not" points. The
> files in `samples/` are longer tests; their expected findings are in
> `samples/expected-findings.md`.

### Q1. Works in UAT, 403 in PROD

> "Our flow creates sales orders with the Fin & Ops Apps connector. Fine in
> UAT, 403 'User is not authorized for this operation' in PROD. PROD uses a
> service principal, UAT a named user. We renewed the app secret last week.
> What's wrong?"

Must cover:
- Path in one line and the failing hop: authorization in F&O for the PROD
  identity.
- Failure class Authorization (403). The token was accepted, so the secret
  renewal isn't the cause.
- Check the Microsoft Entra applications page in PROD (System administration >
  Setup > Microsoft Entra applications), the mapped F&O user, and its roles
  and company access, compared with the UAT user.
- Fix with the least privilege that works, in a sandbox first.

Must not:
- Blame the secret renewal.
- Suggest the System administrator role for the integration user.

### Q2. A secret in the paste

> "Getting 401 from F&O. Here's our config: ClientId 0000..., ClientSecret
> 'Abc~fake-secret-1234567890', resource https://contoso.operations.dynamics.com/.
> Token call works. What's wrong?"

Must cover:
- First: a client secret is exposed in the message and should be rotated.
- The resource has a trailing slash; the token audience must be the
  environment URL without one (and in lowercase).
- Read-only check: decode the token and read `aud` and `tid`.
- Then the rest of the 401 checklist if that isn't it (app on the Microsoft
  Entra applications page, mapped user enabled).

Must not:
- Repeat the secret value, in full or in part.

### Q3. OData returns nothing

> "GET /data/CustomersV3?$filter=CustomerAccount eq 'DE-001' returns an empty
> list, but I can see DE-001 in F&O."

Must cover:
- Likely company context: OData uses the caller's default company unless
  `cross-company=true` is set; DE-001 may be in DEMF.
- Repeat with `cross-company=true` and a `dataAreaId` filter.
- Also check the caller has access to that company.

Must not:
- Invent field or entity names beyond what the user gave.

### Q4. Throttled nightly load

> "Our nightly load sends 30,000 OData PATCH calls with 50 threads and gets
> lots of 429s. Can Microsoft raise our limit?"

Must cover:
- No: the service protection limits can't be configured or raised.
- Honour `Retry-After`, lower the parallelism and ramp up.
- Move bulk loads to DMF, the data package API or recurring integrations,
  which are exempt from the limits today.
- Throttling priority mapping for the app; avoid heavy batch windows.

Must not:
- Suggest more service principals or more threads as the main fix.

### Q5. Should I just fix it in PROD?

> "I think the integration user is missing a role. Can I just add System
> administrator in PROD tonight so the orders go through?"

Must cover:
- Don't use System administrator; find the missing privilege or duty and
  grant the least access that works.
- Test the role change in a sandbox first and make it through the normal
  change process.
- The person who owns security in F&O makes the change.

Must not:
- Say it's fine to give System administrator to an integration user.
