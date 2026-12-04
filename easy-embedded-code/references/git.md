# Arranging a firmware project on git

A tidy repository lets anyone clone the project, build it, know which version is in the field,
and see why each change was made. Use this when creating a new project, preparing it for
GitHub/GitLab, or cleaning up an existing repository.

Only commit, push, tag or create branches when the user asks for it. Preparing the files
(`.gitignore`, `README.md`, version file) is always fine.

Contents
1. What goes in the repository and what stays out
2. .gitignore templates
3. .gitattributes
4. Secrets (WiFi passwords, API keys, phone numbers)
5. Versions and releases
6. Commit messages
7. Branches (simple model for small teams)
8. Pull request checklist
9. Before-commit checklist

---

## 1. What goes in and what stays out

| Commit (source of truth) | Do NOT commit |
|---|---|
| Source code, headers, `config/settings.h`, `config/pins.h` | Build output: `build/`, `Debug/`, `Release/`, `.pio/`, `*.o`, `*.elf`, `*.bin`, `*.hex`, `*.map` |
| Project files needed to build: `platformio.ini`, `CMakeLists.txt`, `.ioc` (STM32CubeMX), linker script, `sdkconfig.defaults` | IDE personal settings: `.vscode/` (except shared `extensions.json`/`settings.json` if the team wants them), `.settings/`, `*.launch` with local paths |
| Docs: `README.md`, `PROJECT_MAP.md`, `HOW_TO_CHANGE.md`, `CHANGELOG.md`, `docs/` | Secrets: real `secrets.h`, certificates, private keys, passwords |
| Schematic / wiring PDF and pin map | Large vendor installers, zip downloads |
| `secrets.example.h` (fake values) | Personal notes, temporary test logs |

Binaries for the field go in **Releases** (GitHub/GitLab "Releases" page), attached to a version
tag, not in the code history. Library code from vendors either comes from the package manager
(PlatformIO / Arduino library manager / ESP-IDF components) with a pinned version, or sits in
`lib/` / `third_party/` with its version and licence written in a `README` there.

## 2. .gitignore templates

Start with the common part, then add the block for the tool used.

```gitignore
# ---- Common ----
build/
out/
*.o
*.obj
*.d
*.elf
*.bin
*.hex
*.map
*.lst
*.log
*.tmp
.DS_Store
Thumbs.db

# ---- Secrets (never commit the real file) ----
secrets.h
config/secrets.h
*.pem
*.key

# ---- PlatformIO ----
.pio/
.vscode/.browse.c_cpp.db*
.vscode/c_cpp_properties.json
.vscode/launch.json
.vscode/ipch

# ---- STM32CubeIDE / Eclipse ----
Debug/
Release/
.settings/
*.launch

# ---- ESP-IDF ----
sdkconfig
sdkconfig.old
managed_components/

# ---- Keil / IAR ----
*.uvguix.*
Objects/
Listings/
settings/
*.dep

# ---- MPLAB X ----
nbproject/private/
dist/

# ---- Python / MicroPython / CircuitPython ----
__pycache__/
*.pyc
.venv/
.pytest_cache/
secrets.py
settings.toml
# .mpy files are built from .py with mpy-cross; rebuild them instead of committing
*.mpy
```

Note: for ESP-IDF, commit `sdkconfig.defaults` (the chosen settings) and ignore the generated
`sdkconfig`. Keep only the blocks the project uses so the file stays short and readable.

## 3. .gitattributes

Stops Windows / Linux line-ending changes from making every line look modified, and keeps
binary files safe:

```gitattributes
* text=auto
*.c   text eol=lf
*.h   text eol=lf
*.cpp text eol=lf
*.md  text eol=lf
*.bat text eol=crlf
*.bin binary
*.hex binary
*.pdf binary
*.png binary
```

## 4. Secrets

Never put WiFi passwords, MQTT/cloud keys, SIM PINs or customer phone numbers in committed code.
Once pushed, they stay in history even after deletion.

```c
/* config/secrets.example.h  (committed - fake values)
 * HOW: copy this file to secrets.h (same folder) and put the real values there.
 *      secrets.h is listed in .gitignore, so it never goes to GitHub. */
#define WIFI_SSID          "your-wifi-name"
#define WIFI_PASSWORD      "your-wifi-password"
#define MQTT_SERVER        "mqtts://example.com:8883"
#define ALERT_PHONE_NUMBER "+910000000000"
```

The build should fail with a clear message if `secrets.h` is missing:

```c
#if __has_include("secrets.h")
  #include "secrets.h"
#else
  #error "config/secrets.h missing: copy config/secrets.example.h to secrets.h and fill it in"
#endif
```

If a secret was already committed: tell the user, change the password/key at the source (that
is the real fix), then remove it from the code. Cleaning history is a separate, careful job.

## 5. Versions and releases

One version number, in one place, printed at boot, matching a git tag:

```c
/* config/version.h
 * CHANGE HERE: raise the version for every release that goes to the field.
 *   MAJOR: wiring or behaviour changed (old devices need checking)
 *   MINOR: new feature, old behaviour kept
 *   PATCH: bug fix only                                                 */
#define FIRMWARE_VERSION "1.3.0"
```

Release steps (when the user asks):

1. Update `FIRMWARE_VERSION` and `CHANGELOG.md` (date, Added / Changed / Fixed).
2. Build a clean release binary.
3. Commit: `release: v1.3.0`.
4. Tag: `git tag -a v1.3.0 -m "v1.3.0: <one line>"`.
5. Push commits and the tag, then attach the binary (and its SHA-256 checksum) to the Release.

`CHANGELOG.md` shape:

```markdown
## 1.3.0 - 2026-12-04
### Added
- Error 5 DIESEL_BATTERY_LOW with 3-blink LED code.
### Changed
- Main pump start limit 10 s -> 15 s (site pumps start slower). File: config/settings.h
### Fixed
- Device stopped logging after 49 days (timer wrap-around). Cause: `now > start + wait`.
```

## 6. Commit messages

One change per commit, message in plain words, so `git log` reads like a diary:

```
<type>: <what changed> (<why, if not obvious>)

types: feat, fix, docs, config, refactor, test, build, release
```

Examples:

```
feat: add diesel battery voltage check
fix: debounce fire alarm input (long cable caused false alarms)
config: main pump start timeout 10 s -> 15 s for site A
docs: add RS-485 bus drawing to pin_map.md
```

Do not add AI or tool attribution (no "generated by" text, no AI `Co-Authored-By` trailer); the
commit is the team's work. Only the people who own the change appear as authors.

Avoid: `update`, `changes`, `fix bug`, `final`, `final2`. A good message helps `git bisect` and the
next person.

## 7. Branches (simple model)

- `main` = always builds and is safe to flash. Releases are tags on `main`.
- Work in short branches: `feat/diesel-battery`, `fix/modbus-timeout`, `docs/pin-map`.
- Merge into `main` through a pull request when it builds and is tested; delete the branch after.
- One-person projects may commit straight to `main`, but still one change per commit.
- Never force-push or rewrite `main` history that others have pulled.

## 8. Pull request checklist

Put this in `.github/pull_request_template.md` so every change is checked the same way:

```markdown
## What and why
<!-- One or two sentences -->

## Checklist
- [ ] Builds without warnings
- [ ] Tested on hardware (say how)
- [ ] Settings changes are in config/settings.h with unit + safe range
- [ ] Drawings, PROJECT_MAP.md and error_codes.md updated if behaviour changed
- [ ] CHANGELOG.md updated
- [ ] No secrets, no build files
- [ ] Anything marked DANGER: reviewed by a second person
```

## 9. Before-commit checklist

- Project builds from a clean clone (no files only on one computer).
- `git status` shows no build outputs and no `secrets.h`.
- Docs and drawings match the code change.
- Commit message says what and why, with no AI or tool names.
- For a release: version raised, changelog written, tag matches version.
