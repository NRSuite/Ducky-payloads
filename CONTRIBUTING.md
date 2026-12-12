# Contributing

Thank you for contributing DuckyScript payloads to NRSuite.

## License policy

All contributions must be licensed under **GPL-3.0-or-later**.

By submitting a pull request, you confirm that:

- you authored the payload, or
- you have the right to submit it under GPL-3.0-or-later, and
- any required upstream attribution is included in the payload entry.

Do not submit payloads with unclear provenance, incompatible licenses, or copied
content without permission.

## Developer Certificate of Origin

Every commit must be signed off:

```bash
git commit -s -m "feat: add <payload name>"
```

The sign-off certifies that you have the right to contribute the work under the
repository license.

## Payload requirements

- Plain-text DuckyScript only
- Use `.txt` for payload files
- Keep payloads small, reviewable, and scoped
- Include a short `REM` description in the script when practical
- Do not include binaries, archives, encoded downloads, or secrets
- Do not include destructive, credential-stealing, surveillance, persistence, or
  access-control bypass payloads intended for unauthorized use
- Mark the risk level honestly
- Mark `requiresAdmin` when elevation is normally required
- Test on your own hardware where practical

## Adding a payload

1. Pick a platform and category.
2. Add the script under:

```text
payloads/<platform>/<category>/<payload>.txt
```

3. Add a matching entry to `metadata.json`.
4. Set the exact `sizeBytes` and `sha256`.
5. Run:

```bash
python3 scripts/validate_catalog.py
```

6. Open a pull request describing:
   - target platform
   - expected effect
   - hardware/test environment, if tested
   - whether it was tested successfully
   - any limitations

## Category changes

Use stable, lowercase category IDs:

```text
windows.system
windows.files
linux.shell
macos.system
android.input
```

Categories must reference an existing platform. Avoid creating near-duplicate
categories when an existing category fits.

## Review criteria

Maintainers may reject payloads that are unsafe, unreviewable, unlicensed,
duplicative, unreliable, or outside the project's authorized-testing scope.

## Code of conduct

Be respectful, assume good faith, and keep discussion focused on the technical
and safety merits of a payload.
