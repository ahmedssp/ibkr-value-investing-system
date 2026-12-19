# PHASE 1 REPORT — Secure Paper connection and diagnostics

**Date:** 2026-12-19 · **Authorization:** the owner accepted Phase 0 and authorized Phase 1 on 2026-12-19.
**Exit gate (Master Plan 6.0):** Paper connection with server time and `nextValidId` diagnostics; safety tests prove Live configuration is rejected.
**Gate status: PARTIALLY MET.** The safety half is proven by tests. The live half (a real run against your TWS Paper) has **not** been run; it needs your machine. See "What you need to run".

## 1. What was built (new files only)

The two diagnostic scripts and everything under `evidence/` are **unchanged**.

| Path | Purpose | Gap closed |
|---|---|---|
| `src/ibkr_value/config.py` | One configuration source: defaults, `IBKR_*` environment variables, validation | G5 |
| `src/ibkr_value/guards.py` | Paper-only guard (environment exactly `PAPER`, port `7497`, local host; Live ports refused), account-type guard from the two-character prefix, order-method blockers | G1 |
| `src/ibkr_value/errors.py` | Classification by code **and** message text; both meanings of 162; 366; both `error()` signatures | G2, G3 |
| `src/ibkr_value/request_ids.py`, `rate_limiter.py` | Request-ID blocks per request kind; sliding-window limiter; minimum-interval pacer for scans | G4 |
| `src/ibkr_value/client_registry.py` | Lock-file registry so two open connections never share a client ID; reserved IDs 12, 13, 21, 23 refused | G5 |
| `src/ibkr_value/attestation.py`, `config/environment_attestation.json` | Manual-attestation records (17, from the 2026-12-17 screenshots); account identifiers are refused | G6 |
| `src/ibkr_value/diagnostics.py`, `connection.py` | One shared connection; handshake and account checks; report with server version, server time, account count and prefixes only | G6 |
| `scripts/phase1_diagnostics.py`, `scripts/run_phase1_diagnostics.bat` | CLI: `--dry-run` (no network) or the real run | exit gate |
| `scripts/safety_scan.py` | Order-call and live-port scan | G14 |
| `tests/` (87 tests), `pytest.ini`, `requirements*.txt` | Unit tests, an offline fake TWS, pinned dependency (provisional) | G7, G14 |

How the guards work, in order, inside `connect()`: (1) Paper-only check before any network activity; (2) client-ID validation and lease; (3) socket connect and `nextValidId` handshake; (4) the reported account prefix must be in the allowed list (default `DU`), otherwise the connection is closed. The real `ibapi` app overrides every order-related method to refuse.

## 2. Verification (real output)

| Check | Result |
|---|---|
| `python -m pytest -q` | **87 passed** (Python 3.12.3, `ibapi` 9.81.1.post1) |
| Real `ibapi` client against an offline fake TWS (`tests/test_integration_fake_tws.py`) | passed: handshake, `nextValidId`, masked accounts, server time, clean disconnect; a non-Paper account prefix is refused |
| `phase1_diagnostics.py --dry-run` with defaults | exit 0 |
| Same with `IBKR_PORT` set to the Live port | exit 2, "REFUSED: … Live-trading port" |
| Safety scan of `src`, `scripts`, `tests` | 0 findings |
| Evidence files | unchanged (`sha256sum -c SHA256SUMS`) |

The fake server proves the code path with the real client library. It does **not** prove behaviour against your actual TWS.

## 3. What you need to run (on your machine, TWS Paper logged in)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m pytest -q
python scripts\phase1_diagnostics.py --dry-run
python scripts\phase1_diagnostics.py
```

The last command writes `output\phase1_diagnostics_<time>.json` (ignored by Git). It contains the server version, server time, account **count and two-letter prefix only**, and classified messages. Send it back or paste it; it holds no account number. Exit code 0 closes the exit gate. Exit 3 means the connection or diagnostics failed; the message says why.

## 4. Provisional choices (reversible, flagged for your decision)

| Choice | Value | Why |
|---|---|---|
| Application client ID | 31; IDs 12, 13, 21, 23 refused by default | Avoid collisions with your scripts |
| `ibapi` pin | `9.81.1.post1` | Version recorded in the 2026-12-16 evidence; you have not confirmed it |
| Python | not enforced; a mismatch with 3.12.6 only warns | Your owner decision is still open |
| Allowed account prefix | `DU` | The only prefix seen in the evidence. Another Paper account type would be refused until added |
| Message rate | 40 per second | Conservative default; IBKR's documented limit should be re-checked |
| Lock files, not process checks | `.client_locks/` | Probing process IDs is unsafe on Windows; a crash can leave a stale lock, removed with `force_release` |

## 5. Not verified / `UNRESOLVED`

- Behaviour against real TWS Paper (pending your run).
- Codes in `errors.py` marked `documented_unverified` (everything except 162 variants, 366, 2104, 2106, 2158) come from general IBKR knowledge and must be confirmed when first seen in a real run.
- TWS/Gateway version, and Read-Only API state (manual attestation only; code cannot read it).
- Rate-limiter behaviour under real TWS load.

## 6. Decisions needed from you

1. Run the diagnostics (section 3) and send the JSON, or tell me you want to review the code first.
2. Confirm or change: `ibapi` pin, Python version, client ID 31, prefix `DU`.
3. **Accept Phase 1** and say whether **Phase 2 is authorized** (live scanner metadata and the capability registry; it will need TWS Paper running).

Phase 2 has not been started.
