# NRSuite DuckyScript Payloads

Curated DuckyScript payload catalog for NRSuite BadUSB and BLE HID workflows.

> Authorized testing only. Use these payloads only on systems and devices you own
> or have explicit permission to test. Never use them to access, disrupt, or
> damage systems without authorization.

## What this repository contains

- A machine-readable payload catalog in `metadata.json`
- Source DuckyScript files under `payloads/`
- A JSON schema and validation script
- License, attribution, and contribution policy

The Android app consumes this catalog. Payload files are downloaded only when a
user explicitly selects them; they are never executed automatically.

## Repository layout

```text
Ducky-payloads/
  catalog/
    catalog.json          # maintainer-edited catalog configuration
    categories.json       # maintainer-edited platform/category taxonomy
  payloads/
    windows/
      system/
        open-notepad/
          payload.txt
          payload.json
      files/
        open-file-explorer/
          payload.txt
          payload.json
    linux/
      shell/
        open-terminal/
          payload.txt
          payload.json
    macos/
      system/
        open-spotlight/
          payload.txt
          payload.json
    android/
      input/
        type-demo-text/
          payload.txt
          payload.json
  metadata.json           # generated; never edit manually
  schema.json
  LICENSE
  NOTICE.md
  CONTRIBUTING.md
  scripts/
    build_catalog.py
    validate_catalog.py
  .github/workflows/
    validate.yml
```

## Catalog model

The catalog uses three normalized levels:

- **Platform**: Windows, Linux, macOS, Android
- **Category**: a task group within a platform, such as Windows System or Linux Shell
- **Payload**: a DuckyScript file with stable metadata

Every category belongs to exactly one platform. Every payload belongs to exactly
one category. Tags provide additional cross-cutting filters.

### Generated catalog

`metadata.json` is generated from:

- `catalog/catalog.json`
- `catalog/categories.json`
- each payload's `payload.json`
- each payload's script file

Never edit `metadata.json` manually. Contributors add their payload files and
metadata sidecar, then run the builder.

### Payload source metadata

Each payload directory contains `payload.txt` and `payload.json`. The sidecar
does not contain a path or checksum; those are computed by the builder.

Example:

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
  "author": "NRSuite",
  "license": "GPL-3.0-or-later"
}
```

The generated payload entry includes:

| Field | Purpose |
|---|---|
| `id` | Stable unique identifier |
| `name` | Display name |
| `description` | Short explanation |
| `categoryId` | Category reference |
| `path` | Relative path inside `payloads/` |
| `sha256` | SHA-256 of the payload file |
| `sizeBytes` | Exact payload file size |
| `tags` | Search/filter labels |
| `risk` | `low`, `medium`, or `high` |
| `requiresAdmin` | Whether elevated privileges are normally expected |
| `author` | Payload author or upstream attribution |
| `license` | Must be `GPL-3.0-or-later` |

## Adding a payload

1. Choose a platform and category.
2. Create a folder:

```text
payloads/<platform>/<category>/<payload-slug>/
```

3. Add `payload.txt` and `payload.json`.
4. Do **not** edit `metadata.json` manually.
5. Regenerate and validate:

```bash
python3 scripts/build_catalog.py
python3 scripts/validate_catalog.py
```

6. Commit the payload files and the regenerated `metadata.json` with a DCO
   sign-off:

```bash
git commit -s -m "feat: add <payload name>"
```

The payload folder name must match the payload ID:

```text
payloads/windows/system/open-notepad/
id: windows.system.open-notepad
```

## Validation

The builder and validator check:

- generated metadata is up to date
- contributor metadata does not use unsupported fields
- payload folder IDs match payload IDs and categories
- unique platform, category, and payload IDs
- category/platform references
- safe relative payload paths
- supported payload extensions
- file existence, size, and SHA-256
- license consistency
- duplicate paths and content-hash warnings

GitHub Actions runs both commands on pushes and pull requests:

```bash
python3 scripts/build_catalog.py --check
python3 scripts/validate_catalog.py
```

If `metadata.json` is stale, CI instructs the contributor to run the builder
locally and commit the generated result.

## Android integration

The Android DuckyScript Studio downloads `metadata.json` from a configured
catalog URL, caches the last validated catalog, and downloads selected payloads
using the repository and ref recorded in the catalog. Every downloaded payload
is checked against its declared size and SHA-256 before being added to the local
library.

## Categories

Initial categories:

- Windows: System, Files
- Linux: Shell
- macOS: System
- Android: Input

New categories can be added through metadata without an app update. The app
should provide a generic fallback icon for categories it does not recognize.

## License

All payloads and catalog metadata in this repository are licensed under
**GPL-3.0-or-later** unless a file explicitly states otherwise.

See [LICENSE](LICENSE), [NOTICE.md](NOTICE.md), and
[CONTRIBUTING.md](CONTRIBUTING.md).

## Security and content policy

Do not submit payloads whose primary purpose is:

- destroying or encrypting user data
- credential theft, surveillance, or persistence without explicit authorization
- bypassing access controls on systems you do not own
- evading antivirus or security controls for unauthorized use
- distributing malware, binaries, secrets, or personal data

Payloads must be reviewable plain text and clearly describe their expected
effect.
