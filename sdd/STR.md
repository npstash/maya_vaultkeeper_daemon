# System Test Report (STR) — maya_vaultkeeper_daemon

**SDD template version:** 2

## 1. Test run

| Item | Value |
| --- | --- |
| Commit | 936eee0aa775 |
| Version of `maya-creds-vaultkeeper-daemon` | 0.0.5 |
| Date of the test run | 2026-12-28 |

## 2. Results

| Test framework | Tests passed |
| --- | --- |
| pytest | 94 |

### 2.1 Failed tests

None.

### 2.2 Expected failures

None.

### 2.3 Skipped tests

| Test | Reason |
| --- | --- |
| `.github/workflows/release.yml`, job `install-test` | It runs only in the release workflow, for a release tag. |

## 3. Line coverage

| Scope | Line coverage |
| --- | --- |
| Project | 89 % |
| `src/vaultkeeper_daemon/` | 91 % |
| `src/main.py` | 0 % |
| `src/vaultkeeper_daemon/__init__.py` | 100 % |
| `src/vaultkeeper_daemon/admin.py` | 89 % |
| `src/vaultkeeper_daemon/audit.py` | 95 % |
| `src/vaultkeeper_daemon/config.py` | 99 % |
| `src/vaultkeeper_daemon/constants.py` | 100 % |
| `src/vaultkeeper_daemon/daemon.py` | 55 % |
| `src/vaultkeeper_daemon/secrets_get.py` | 100 % |
| `src/vaultkeeper_daemon/vault_reader.py` | 100 % |
