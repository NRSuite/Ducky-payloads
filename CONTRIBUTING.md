# Contributing

Thank you for contributing DuckyScript payloads to NRSuite.

## License policy

All contributions must be licensed under **GPL-3.0-or-later**.

By submitting a pull request, you confirm that:

- you authored the payload, or
- you have the right to submit it under GPL-3.0-or-later, and
- any required upstream attribution is included in the payload metadata.

Do not submit payloads with unclear provenance, incompatible licenses, or copied
content without permission.

## Developer Certificate of Origin

Every commit must be signed off:

```bash
git commit -s -m "feat: add <payload name>"
```

The sign-off certifies that you have the right to contribute the work under the
repository license.

## Do not edit the generated catalog

`metadata.json` is generated. **Do not edit it manually.**

The source of truth is:

- `catalog/catalog.json` — top-level catalog settings and platforms
- `catalog/categories.json` — category taxonomy
- `payloads/<platform>/<category>/<payload>/payload.json` — payload metadata
- `payloads/<platform>/<category>/<payload>/payload.txt` — payload script

After adding or changing a payload, regenerate the catalog:

```bash
python3 scripts/build_catalog.py
```

Then validate:

```bash
python3 scripts/validate_catalog.py
```

## Adding a payload

1. Pick an existing platform and category.
2. Create a payload folder:

```text
payloads/<platform>/<category>/<payload-slug>/
```

Example:

```text
payloads/windows/system/open-notepad/
  payload.txt
  payload.json
```

3. Add the script as `payload.txt`.
4. Add `payload.json`:

```json
{
  "id": "windows.system.open-notepad",
  "name": "Open Notepad",
  "description": "Opens Notepad from the Windows Run dialog.",
  "categoryId": "windows.system",
  "script": "payload.txt",
  "tags": ["demo", "gui", "non-destructive"],
  "risk": "low",
  "requiresAdmin": false,
  "author": "Your Name",
  "license": "GPL-3.0-or-later"
}
```

Rules:

- `id` must exactly match the folder path joined with dots:
  `windows.system.open-notepad`
- `categoryId` must already exist in `catalog/categories.json`
- `script` must be a filename in the same payload folder
- Do not add `path`, `sizeBytes`, or `sha256`; the builder computes them
- `license` must be `GPL-3.0-or-later`
- `risk` must be `low`, `medium`, or `high`
- tags must be lowercase stable labels

5. Regenerate and validate:

```bash
python3 scripts/build_catalog.py
python3 scripts/validate_catalog.py
```

6. Commit the payload files and regenerated `metadata.json`:

```bash
git add payloads/ metadata.json
git commit -s -m "feat: add open notepad payload"
```

Do not edit `metadata.json` by hand. The generated file is committed so the
Android app and release artifacts can consume a deterministic catalog.

## Adding a category

Category changes are maintainer-reviewed because they affect app navigation and
grouping.

1. Edit `catalog/categories.json`.
2. Choose a stable ID prefixed by the platform:

```text
windows.system
linux.shell
macos.automation
android.input
```

3. Regenerate and validate:

```bash
python3 scripts/build_catalog.py
python3 scripts/validate_catalog.py
```

4. Explain the new category and expected payload grouping in the pull request.

## Payload requirements

- Plain-text DuckyScript only
- Use `.txt` or `.duck` for payload files
- Keep payloads small, reviewable, and scoped
- Include a short `REM` description in the script when practical
- Do not include binaries, archives, encoded downloads, or secrets
- Do not include destructive, credential-stealing, surveillance, persistence, or
  access-control bypass payloads intended for unauthorized use
- Mark the risk level honestly
- Mark `requiresAdmin` when elevation is normally required
- Test on your own hardware where practical

## CI checks

Pull requests run:

```bash
python3 scripts/build_catalog.py --check
python3 scripts/validate_catalog.py
```

If the generated metadata is stale, CI fails and tells you to run the builder.

## Review criteria

Maintainers may reject payloads that are unsafe, unreviewable, unlicensed,
duplicative, unreliable, or outside the project's authorized-testing scope.

## Code of conduct

Be respectful, assume good faith, and keep discussion focused on the technical
and safety merits of a payload.
