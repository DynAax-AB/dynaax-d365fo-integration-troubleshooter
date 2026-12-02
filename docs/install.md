# Install the skill

Pick the tool you use. The skill is the folder `skills/integration-troubleshooter/`, with a
`SKILL.md` file and a `references/` folder.

<!-- REVIEW: Nurlin to walk through each method once and update the screen names if they've moved. -->

- [Claude on the web or desktop app](#claude-on-the-web-or-desktop-app)
- [Claude Code](#claude-code)
- [Microsoft Copilot Studio](#microsoft-copilot-studio)
- [Other AI assistants](#other-ai-assistants)

---

## Claude on the web or desktop app

Skills work in claude.ai and the Claude desktop app on plans where Skills are
available. Code execution and file creation must be turned on under
**Settings > Capabilities**. On Team and Enterprise plans, an owner controls this.

1. Download `integration-troubleshooter.zip` from the repository's **Releases** page. Or
   build it yourself (see [Build the zip file](#build-the-zip-file)).
2. In Claude, open **Customize > Skills**.
3. Select **+**, then **+ Create skill**, then **Upload a skill**, and upload the
   zip.
4. Turn the skill on from its row in the list.
5. Start a new chat, paste an error or log (or one of the files in `samples/`)
   and ask: *"Why does this integration fail?"* Claude picks the skill by
   itself.

Team and Enterprise admins can also add the skill for everyone in the
organization.

### Build the zip file

The zip must contain the skill folder at the top level
(`integration-troubleshooter/SKILL.md`).

With Python 3 installed, from the repository folder:

```bash
python3 scripts/build_zips.py
```

The zip is written to `dist/`.

Without Python, on Windows PowerShell:

```powershell
Get-ChildItem skills -Directory | ForEach-Object {
  Compress-Archive -Path $_.FullName -DestinationPath "dist\$($_.Name).zip" -Force
}
```

(Create the `dist` folder first.)

---

## Claude Code

### As a plugin (recommended)

In Claude Code, run:

```text
/plugin marketplace add DynAax-AB/dynaax-d365fo-integration-troubleshooter
/plugin install d365fo-integration-troubleshooter@d365fo-integration-troubleshooter
```

Restart Claude Code if the skill doesn't show straight away.

Then paste an error, or point Claude Code at a log file, and ask, for
example: *"Read logs/run-4471.log and tell me why the order export fails."*
Claude reads the files you name; it doesn't change anything unless you ask
it to, and it never connects to F&O by itself.

### By copying the folder

Copy the `skills/integration-troubleshooter` folder to one of these places:

- `~/.claude/skills/` to use it in every project, or
- `.claude/skills/` inside your integration repository, so the whole team
  gets it.

On Windows, `~` is your user folder, for example `C:\Users\you\.claude\skills\`.

---

## Microsoft Copilot Studio

Copilot Studio can [upload skill files](https://learn.microsoft.com/en-us/microsoft-copilot-studio/agents-experience/skills-add-existing) directly on agents built with
the Microsoft Copilot harness. Using these agents can consume Copilot Credits.
This works well for an integration support agent in Teams that developers
and administrators paste errors into.

The zip on the Releases page is built for Claude, with the skill inside a folder.
For Copilot Studio, make a zip with `SKILL.md` at the top level. From the
repository folder on macOS or Linux:

```bash
mkdir -p dist && cd skills/integration-troubleshooter && zip -r ../../dist/integration-troubleshooter-copilot.zip . -x test-questions.md
```

On Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force dist | Out-Null
$files = Get-ChildItem skills\integration-troubleshooter -Exclude test-questions.md
Compress-Archive -Path $files.FullName -DestinationPath dist\integration-troubleshooter-copilot.zip -Force
```

Then add the skill to your agent:

1. Open your agent in Copilot Studio and select the **Build** tab.
2. In the components panel, select **Skills**.
3. In **Add skill**, select **Upload a skill**, then upload the zip.
4. Test in the **Preview** tab with the questions in `test-questions.md` and the
   files in `samples/`.

### If your agent doesn't show Skills

Older agents can use the same files as knowledge:

1. In Copilot Studio, open the agent.
2. Under **Knowledge**, choose **Add knowledge > Files** and upload:
   - `SKILL.md` (rename it `integration-troubleshooter.md`), and
   - every file in the `references/` folder.
   If your tenant doesn't accept `.md` files, rename them to `.txt`.
3. Paste the text below into the agent's **Instructions**.
4. Test with the questions in `test-questions.md` and the files in `samples/`.

Instructions to paste:

```text
You troubleshoot failing or slow integrations with Dynamics 365 Finance and
Supply Chain Management (F&O): OData, custom services, Data management,
recurring integrations, dual-write, virtual entities, business events and
Power Automate.

Follow the integration-troubleshooter guide in your knowledge files. Draw the
integration path in one line, find the failing hop, quote the innermost real
error, name the failure class from the error classes file, check the company
context, and list read-only checks before any fix. Label each cause as
Confirmed, Likely or Unknown.

If the user pastes a secret, token or connection string, never repeat it:
say it is exposed and should be rotated. Never suggest changing production
directly; changes go to a sandbox first. Never suggest the System
administrator role as a fix.
```

---

## Other AI assistants

Any assistant that accepts custom instructions or uploaded documents can use the
skill as knowledge: upload the `SKILL.md` and `references/` files as documents,
and paste the instructions above.

---

## Updating

When a new version is released, upload the new zip (Claude), pull the plugin
update (Claude Code: `/plugin marketplace update`), or use **Replace** on the
uploaded skill (Copilot Studio).
