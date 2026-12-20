# 0-Architecture: `python-lib-license-parser` (`licenseparser`)

## 1. System Overview

`python-lib-license-parser` (published under the package name `licenseparser`, version `1.3.dev0`) is a Python library for decoding and parsing ISO/IEC 7811 magnetic stripe card reads—specifically Australian driver's licenses captured via hardware magnetic stripe card readers (such as the CR1300 and MSR100).

- **Repository URL:** `https://github.com/scattym/python-lib-license-parser`
- **Target Workspace:** `/home/hermes/workspace/development_team/github.com/scattym/python-lib-license-parser`
- **Baseline Commit:** `master` @ `8ce0e8b76f13625da8766399ae5e3f8bc2363d3f` ("Remove test vectors.")

---

## 2. Repository Structure & Module Responsibilities

```text
repo/
├── ai_context/
│   └── 0-Architecture.md   # Architectural baseline and system documentation
├── license/                # Core Python package
│   ├── __init__.py         # Package initializer (currently empty)
│   ├── cardreader.py       # Magnetic stripe framing, track splitting, and License parser (no serial I/O)
│   ├── exceptions.py       # Custom exception hierarchy (LicenseParserError and serial subclasses)
│   └── send_card_data.py   # Serial (RFC2217/RS232) reader with structured error propagation
├── tests/
│   ├── test_license_parser.py   # Parser tests
│   └── test_send_card_data.py   # Serial error-handling tests (mocked pyserial)
├── scripts/
│   └── send_card_data      # Auxiliary RFC2217 serial port test utility
├── AGENTS.md               # AI agent engineering standards, directory layout, and project governance
├── CHANGELOG               # Release history (1.0 -> 1.3.dev0)
├── MANIFEST.in             # Source distribution manifest rules
├── README.md               # Repository overview
├── pyproject.toml          # Modern Python packaging configuration (replaces setup.py, setup.cfg)
├── requirements.txt        # Unpinned dependency list (legacy boilerplate - partially deprecated)
├── test-requirements.txt   # Test dependency file (currently empty)
└── unittest.cfg            # nose2 unittest & coverage configuration
```

### 2.0 `AGENTS.md` & `ai_context/0-Architecture.md` (Governance & Architectural Context)
- **`AGENTS.md`**: Tracked at the repository root to define project-wide AI agent engineering guidelines, Python coding standards (PEP 8, type hinting, `pytest`, Python 3.11+ target), dependency management conventions (`pyproject.toml`, `zest.releaser`), and documentation rules under `ai_context/`.
- **`ai_context/0-Architecture.md`**: Serves as the authoritative project-specific architecture reference tracked in version control. Per `AGENTS.md` Section 1, project-specific details in `ai_context/0-Architecture.md` take precedence over generic standards in `AGENTS.md`.

### 2.1 `license/cardreader.py`
The core domain module containing all framing detection, track parsing, and field extraction logic:

- **Framing & Reader Detection Functions:**
  - `check_full_read(data: bytes) -> bool`: Verifies whether the raw byte payload constitutes a complete magnetic stripe read by inspecting start and end framing bytes:
    - Standard track framing: starts with `%` (`0x25`) and ends with `?` (`0x3F`).
    - MSR100 framing: starts with `0x25` (`%`) and ends with `0x0A` (`\n`).
    - CR1300 framing: starts with STX (`0x02`) and ends with ETX (`0x03`).
  - `is_cr1300(data: bytes) -> bool`: Checks if `data[0] == 0x02` (STX).
  - `is_msr1300` / `is_msr100(data: bytes) -> bool`: Checks if `data[0] == 0x25` and `data[-1] == 0x0A`.
- **Entry-Point Helper:**
  - `parse_card_reader_data(data: dict, line_delim='|') -> Optional[License]`: Accepts a payload dictionary containing a base64-encoded `"card_read"` string, base64-decodes it into raw bytes, instantiates `License(payload)`, and returns the `License` object (or `None` if decoding/parsing raises an exception).
- **`License` Class:**
  - Encapsulates parsed magnetic stripe tracks (`track_1`, `track_2`, `track_3`) and extracted fields (`self.fields`, stored internally as `bytes` with trailing whitespace stripped).
  - `set_field(name, value)`: Stores non-empty `bytes` on a first-write-wins basis (`self.fields.get(name) is None`). When `"pan"` is set, automatically slices `pan_1` (`cleaned[0:6]`) and `id_number` (`cleaned[6:]`).
  - `get_field(name) -> Optional[str]`: Decodes the stored `bytes` value to `str` (UTF-8) on retrieval, or returns `None` if absent.
  - `get_fields() -> dict`: Returns the raw `self.fields` dictionary (`dict[str, bytes]`).
  - `get_expiration_date() -> Optional[str]`: Converts a 4-character `YYMM` `expiration_date` field into `20YYMM` format, or `'999912'` when the raw value is `'9999'` / `b'9999'`.
  - `parse_card_read(payload: bytes)`: Validates framing via `check_full_read`, strips outer reader framing (`payload[1:-1]` for CR1300, `payload[0:-1]` for MSR100), splits track segments on `b'?'`, and routes each track by its leading sentinel byte (`%` -> Track 1, `;` -> Track 2, `+` -> Track 3).
  - `parse_track_1(payload: bytes)`: Parses `^`-delimited fields (`pan`/`track1_field0`, `name`/`track1_field1` when `b"M"` is present, `expiration_date_sc_disc`/`track1_field2`, `end`/`track1_field3`) with fallback to `parse_pan_unknown_license_unknown`.
  - `parse_track_2(payload: bytes)`: Parses `=`-delimited fields (`pan`/`track2_field0`, `expiration_date` [first 4 bytes] + `date_of_birth` [remaining bytes] from `track2_field1`, and `track2_field2`).
  - `parse_track_3(payload: bytes)`: Normalizes consecutive spaces (`re.sub(b' +', b' ', payload)`) and splits on `b' '`. Supports a `^`-delimited name fallback when `len(fields) != 6`, and extracts `track3_field_0` through `track3_field_5`, `license_type`, and `license_number`.
  - `parse_pan_unknown_license_unknown(payload: bytes)`: Fallback parser for space-delimited Track 1 payloads without standard `^` delimiters; extracts `license_number` from the third token (`fields[2]`) when 4 tokens are present.

### 2.2 `scripts/send_card_data`
A standalone diagnostic script intended to connect to a remote RFC2217 serial port (`rfc2217://10.1.1.6:9990`) via `pyserial`. It is declared in `pyproject.toml` under `[project.scripts]` and can be executed as `send-card-data`.

### 2.3 `license/exceptions.py` (Exception Hierarchy)
- `LicenseParserError(Exception)`: base class for all domain errors raised by this library.
- `SerialConnectionError(LicenseParserError)`: unable to open or configure the serial device.
- `SerialReadError(LicenseParserError)`: failure while reading/writing on an already-open serial port.

### 2.4 `license/send_card_data.py` (Serial I/O & Error Propagation)
All serial I/O lives in this module; `license/cardreader.py` performs **no** serial I/O and is a pure parser of bytes already in memory.

Error propagation flow:
1. `open_rs232(speed, device) -> serial.Serial`: wraps `serial.serial_for_url`. `serial.SerialException`/`OSError` and non-baud-rate `ValueError` are re-raised as `SerialConnectionError` using `raise ... from err` (cause chain preserved). A `ValueError` containing "remote rejected value for option 'baud rate'" triggers one retry without a baud rate; a failure on that retry is also a `SerialConnectionError`.
2. `main() -> int`: the read loop catches `serial.SerialException` and raises `SerialReadError ... from err`. `KeyboardInterrupt` exits the loop cleanly (return `0`).
3. `ser.close()` runs in a `finally` block; a close failure (`SerialException`) is logged as a warning and never masks the primary error.
4. The `__main__` guard catches `LicenseParserError`, logs it, and calls `sys.exit(1)`.

Logging policy: error logs contain only the device identifier and the underlying exception text; raw card/payload bytes (PII) are never logged by this module. Exception messages are generic (e.g. "Unable to open serial device <device>").

---

## 3. Data Flow

```text
[Input Dictionary: {"card_read": "<base64-str>"}]  OR  [Raw str / bytes payload]
                       │                                          │
                       ▼                                          │
          parse_card_reader_data(data)                            │
          base64.b64decode(data["card_read"])                     │
                       │                                          │
                       └────────────────────┬─────────────────────┘
                                            ▼
                                   License(payload)
                           (encodes str -> bytes if needed)
                                            │
                                            ▼
                                 check_full_read(payload)
                        (%...?, 0x25...0x0A, or 0x02...0x03)
                                            │
                       ┌────────────────────┴────────────────────┐
                       │ True                                    │ False
                       ▼                                         ▼
           Strip Reader Framing:                        Log error & abort
     - CR1300 (0x02..0x03) -> payload[1:-1]             (fields remain {})
     - MSR100 (0x25..0x0A) -> payload[0:-1]
     - Standard (%..?)     -> payload
                       │
                       ▼
           Split on end-sentinel b'?'
                       │
       ┌───────────────┼───────────────┐
       ▼               ▼               ▼
   Track 1 (%)     Track 2 (;)     Track 3 (+)
  parse_track_1   parse_track_2   parse_track_3
       │               │               │
       └───────────────┼───────────────┘
                       ▼
          self.set_field(name, value)
     (first-write-wins into self.fields)
     (derives pan_1 & id_number from pan)
                       │
                       ▼
     Consumer Access via get_field() / get_expiration_date()
```

---

## 4. Dependencies & Packaging

- **Core Library (`license` package):**
  - Uses **only Python Standard Library** modules (`logging`, `re`, `base64`, `traceback`, `pprint`).
  - Zero third-party runtime dependencies.
- **Auxiliary Script (`scripts/send_card_data`):**
  - Imports `serial` (`pyserial`), which is declared in `pyproject.toml` under `[project.scripts]`.
- **Modern Packaging Configuration:**
  - `pyproject.toml`: Replaces legacy `setup.py`, `setup.cfg`, and `MANIFEST.in` with modern Python packaging standards.
  - `setup.py`: Minimal file that now only calls `setuptools.setup()` (deprecated but kept for compatibility).
  - `requirements.txt`: Contains unused dependencies from legacy setup (to be removed in future cleanup).
  - `MANIFEST.in`: Still exists with basic inclusion rules, but is largely redundant with modern pyproject.toml.

---

## 5. Current Baseline Constraints & Known Issues

1. **Limited Test Suite:**
   - A `tests/` directory now exists (`test_license_parser.py`, `test_send_card_data.py`; 10 pytest tests). Parser coverage remains minimal; embedded test vectors were removed at baseline (`8ce0e8b`, `e891ff4`).
2. **Track 3 Field Indexing Bug (`license/cardreader.py:168-174`):**
   - In `parse_track_3`:
     ```python
     if len(fields) >= 3:
         license_number = fields[2]
         self.set_field("track3_field_2", fields[2])
         self.set_field("license_number", fields[3])
     if len(fields) >= 4:
         field_4 = fields[3]
         self.set_field("track3_field_3", fields[2])
     ```
   - Accessing `fields[3]` inside `if len(fields) >= 3:` will raise an `IndexError` when `len(fields) == 3`. Additionally, `track3_field_3` is assigned `fields[2]` instead of `fields[3]`.
3. **Unchecked Empty Input Indexing (`license/cardreader.py:12, 32, 38`):**
   - `check_full_read(data)`, `is_cr1300(data)`, and `is_msr100(data)` index `data[0]` and `data[-1]` without checking `if not data:`, risking `IndexError` on empty byte strings.
4. **Python 2 Exception Attribute & Unreachable Code (`scripts/send_card_data`):**
   - `scripts/send_card_data` checks `if err.message == ...` on `ValueError` (removed in Python 3; raises `AttributeError`), lacks a shebang line, and contains unreachable `ser.write(data)` after an infinite `while True:` loop.
5. **Custom Log Level (`13`):**
   - `license/cardreader.py` logs verbose track diagnostics using numeric level `13` (`logger.log(13, ...)`), situated between `logging.DEBUG` (`10`) and `logging.INFO` (`20`).
6. **Residual `__pycache__` Artifacts:**
   - Bytecode cache files generated during baseline verification exist in the working tree unless cleaned or ignored (`*.pyc` is in `.gitignore`, `__pycache__/` is not explicitly listed).

## 6. Migration Status

This repository has been migrated to modern Python packaging using `pyproject.toml`. The migration process included:

1. **Added pyproject.toml** for modern Python packaging
2. **Updated setup.py** to minimal approach that calls setuptools.setup()
3. **Fixed the send_card_data script** to be Python 3 compatible  
4. **Removed unused dependencies** from requirements.txt and MANIFEST.in

The repository now follows modern Python packaging standards while maintaining all existing functionality.
