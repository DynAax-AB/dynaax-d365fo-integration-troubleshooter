# Contributing

Thanks for helping. A diagnosis is only useful if it's right, so every change
is checked by someone who builds and supports F&O integrations.

## Ways to help

- **Report a wrong diagnosis.** Open an issue with a small made-up example,
  what the answer said and what it should have said. Never paste secrets,
  tokens, tenant IDs, environment names or customer data.
- **Improve a pattern or failure class.** Sharpen where to look, fix a menu
  path, or add a common cause with how to confirm it.
- **Add an error message.** The wording people see, what it really means, and
  the read-only check that proves it.
- **Add a sample.** A small made-up failure with one clear root cause, and
  ideally a red herring that the answer must not fall for.

## Where things live

- `skills/integration-troubleshooter/SKILL.md`: how the assistant works
  through a failure and the answer format.
- `references/integration-patterns.md`: each integration pattern and where it
  shows its errors.
- `references/error-classes.md`: the eight failure classes. Each class has
  `**Status:**`, `**Signals:**`, `**Usual causes**`, `**Read-only checks:**`
  and `**Fix options:**`. If you add a class, add it to the table in
  `SKILL.md` too. The checks catch it if you forget.
- `references/auth-checklist.md`: the step-by-step 401 and 403 checklist.

## Samples

Samples are in `samples/`, one `.txt` file each. The first line must start
with `SYNTHETIC`. Each sample needs a section in `samples/expected-findings.md`
with `**Failing hop:**`, `**Failure class:**`, `**Root cause:**`,
`**Must also cover:**` and `**Must not:**`. Use the Microsoft demo names
(Contoso, USMF, USRT, DEMF) and obviously fake IDs. If a sample contains a
fake secret, put it on a `"ClientSecret": "..."` line: the checks make sure it
is never repeated anywhere else in the repo.

## Rules for content

- **Your own words.** Don't copy text from Microsoft Learn, blogs, books or
  other checklists. Link to the source instead. Short error messages quoted
  as error messages are fine.
- **No customer data.** No customer names, environment names, tenant IDs or
  real secrets, even fake-looking ones from a real system.
- **Read-only first.** Checks only look. Changes are listed separately, with
  side effects and "test in a sandbox first".
- **Say when you're not sure.** Leave a comment in the file:
  `<!-- REVIEW: what needs checking -->`.
- **No product promotion.** No links to paid products or services.

## Check your changes

With Python 3 installed:

```bash
python3 tests/check_skills.py
```

This checks the skill frontmatter and sections, the test questions, the
failure classes, that every sample has complete expected findings, that fake
secrets in samples aren't repeated, and that no long dashes slipped in. To
also check that every link still opens:

```bash
python3 tests/check_skills.py --online
```

The same checks run on every pull request.

## Review

The maintainer reviews every pull request and may run the samples through
the skill. When the content has been checked, the skill's status changes to
`reviewed` and `checked-against` names the F&O version.
