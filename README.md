# DOLPHIN-PROJE

This folder contains a Dolphin Anty based browser automation suite centered around Gmail account creation, browser profile management, cookie import, and multiple execution variants for different environments.

## Stack

- Python
- Dolphin Anty automation
- Playwright and requests-based helpers
- Proxy rotation and profile management

## What This Project Does

- Creates and manages anti-detect browser profiles through Dolphin Anty.
- Automates Gmail-related signup or session workflows with proxy rotation and browser fingerprint changes.
- Supports several execution styles: full automation, no-Arduino variants, test variants, cookie import helpers, and semi-manual flows.
- Stores runtime state in MySQL-backed or local workflow files and uses JSON config files for environment settings.

## Highlights

- Supports multiple workflow variants for the same account-creation pipeline.
- Combines profile lifecycle control, proxy handling, and cookie import.
- Includes per-file documentation for the main automation branches.

## Inferred Dependencies

- `playwright`
- `aiohttp`
- `requests`
- `mysql-connector-python`
- `psutil`
- `pyserial`
- Windows-specific packages such as `pywin32`

## Python Files

### Root

- `he_proxy.py` - Main high-volume automation script that combines Dolphin profile creation, proxy handling, IP rotation, logging, and account workflow orchestration.

### BASLA

- `BASLA/he.py` - Core Gmail creation variant focused on the main account workflow, likely intended as a baseline or hardware-assisted flow.

### poxyli

- `poxyli/he_no_arduino.py` - Proxy-based workflow that removes the Arduino dependency and keeps the browser automation path simpler.

### testo

- `testo/he_proxy.py` - Test or staging version of the full proxy-enabled automation flow.
- `testo/he_no_arduino.py` - Test variant of the no-Arduino execution path.
- `testo/he.py` - Test variant of the baseline Gmail creation flow.

### GMAIL NEW METHOD

- `GMAIL NEW METHOD/cookie_importer.py` - Utility that imports saved cookie sets into Dolphin profiles so existing sessions can be reused.
- `GMAIL NEW METHOD/he.py` - Alternative Gmail workflow that emphasizes randomized user generation and a newer account/session path.
- `GMAIL NEW METHOD/he_manual.py` - Semi-manual variant for cases where the operator needs to step in during verification or recovery steps.
- `GMAIL NEW METHOD/multi_dolphin_mouse.py` - Window and mouse coordination helper for controlling multiple Dolphin instances in parallel.

## Supporting Files

- `config.json` and the nested config copies define API endpoints, device settings, and runtime options for each variant.
- `basla.sql` contains the schema used by the account pipeline.
- `proxyler.txt` stores proxy input data.

## Notes

- The folder is organized as several workflow variants rather than one polished package.
- The repeated `he*.py` files are related scripts with slightly different runtime assumptions, not unrelated projects.
- Sensitive configuration values should stay placeholder-based before publishing.

## Documentation

- [PYTHON_FILES.md](PYTHON_FILES.md) lists every Python file in this project.
- [python-docs/](python-docs/) contains one markdown explanation per Python file.