# Authentication and authorization checklist (401 and 403)

> **Draft: Nurlin to review.** Lines marked `REVIEW` (in the source) need
> checking.

Sources: [Service endpoints overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/services-home-page),
[Troubleshoot service authentication issues](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/troubleshoot-service-authentication)

Walk the steps in order. Stop at the first one that fails: that is the
failing hop. Every step here is read-only.

## The chain for a service-to-service call

```text
Caller -> Entra token endpoint (client ID + secret or certificate) -> token
       -> F&O checks the token (tenant, audience)
       -> F&O finds the client ID on the Microsoft Entra applications page -> mapped F&O user
       -> F&O checks that user's roles and companies -> entity or service
```

A call with a named user (delegated) skips the Microsoft Entra applications
page: the F&O user is the signed-in user.

## Steps

1. **The token request worked.** Look in the caller's log for the call to
   `login.microsoftonline.com`. An `AADSTS` error code there means no token
   was issued, and F&O was never asked. Common ones:
   - `AADSTS7000222`: the client secret has expired.
   - `AADSTS7000215`: the secret value is wrong (often the secret ID was
     used instead of the value).
   - `AADSTS700016`: the app isn't found in that tenant (wrong tenant or
     client ID).
   <!-- REVIEW: these AADSTS codes come from Entra documentation, not from F&O pages. Confirm the wording before release. -->
2. **The token is for the right tenant.** The token's `tid` claim must be the
   tenant of the F&O environment. Get the token from the tenant endpoint
   (`https://login.microsoftonline.com/<tenant>`), not from `organizations`.
3. **The audience is the environment URL.** The `aud` claim must be the F&O
   base URL: all lowercase, no trailing slash, no path. An app ID or another
   URL in `aud` gives 401.
4. **The token has an `oid` claim.** A multitenant app without a service
   principal in the F&O tenant gets no `oid` and is refused.
5. **The secret or certificate is current.** Check the expiry date in Entra
   (App registrations > the app > Certificates & secrets). After a renewal,
   check that every caller uses the new value (Key Vault, flow connections,
   middleware configuration).
6. **The app is registered in F&O.** In F&O, **System administration >
   Setup > Microsoft Entra applications** must have a row with the app's
   client ID. The row maps the app to an F&O user ID.
   <!-- REVIEW: confirm whether a client ID missing from this page returns 401 or 403 in current versions. Field experience says 401; Nurlin's notes said 403. -->
7. **The mapped F&O user is enabled** and is the user you expect. In UAT and
   PROD the same client ID can map to different users, especially after a
   database refresh.
8. **The mapped user has the right roles.** Under **System administration >
   Users > Users**, check the user's roles. They need a role whose
   privileges cover the entity or service operation, with the right access
   level (read for GET, create or update for POST and PATCH).
   This is the usual cause of **403**: the token is fine, the app is known,
   the user may not do this.
9. **The user has access to the company.** If roles are limited to some
   legal entities, a call for `usmf` fails while the same call for another
   company works.
10. **Pattern-specific registration.** Recurring integrations also need the
    app ID enabled on the recurring data job. Dual-write uses its own app
    rows on the Microsoft Entra applications page. ERP MCP clients must be on
    the Allowed MCP clients page.

## Reading the result

| What you see | Most likely steps |
|---|---|
| `AADSTS...` error, no call to F&O | 1, 5 |
| 401 from F&O with a token | 2, 3, 4, 6, 7 |
| 403 from F&O | 8, 9 |
| Works for a named user, fails for the service principal | 6, 7, 8 |
| Worked until a date, then 401 everywhere | 5 |
| Worked in UAT, 403 in PROD | 7, 8, 9 (compare the mapped user's roles in both) |

A secret renewal can't cause a 403. A 403 means F&O accepted the token and
knew who was calling. A bad or expired secret fails earlier, at the token
request or with 401.

## How to check without changing anything

- Decode the token (paste it into a local JWT decoder, never into a public
  website, and never into the chat) and read `aud`, `tid`, `appid` and `oid`.
- Compare the Microsoft Entra applications row and the mapped user's roles
  in UAT and PROD side by side.
- Repeat one GET of the same entity with the same identity. If GET works and
  POST fails, the role has read access but not create.
