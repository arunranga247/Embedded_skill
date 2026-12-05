# Threat model, requirements, testing, SBOM, vulnerability handling, release

Contents
1. Threat model template (STRIDE)
2. Security requirements
3. Security testing
4. SBOM
5. Vulnerability disclosure and handling
6. CRA duties in practice
7. Security release checklist
8. User security guidance

---

## 1. Threat model template (STRIDE)

`docs/security/threat_model.md`:

```
Product: PUMP-MON v2 (24 V pump monitor with 4G and RS-485)
Assets:  pump control behaviour (safety), configuration, device identity key, cloud credentials,
         measured data, firmware

Data flow:
  [Field inputs] --> [Device] <--RS-485 Modbus--> [Panel PLC]
                        |  \--UART service port--> [Technician laptop]
                        +--4G, MQTT over TLS------> [Cloud broker] --> [Web dashboard]
                        +--OTA over HTTPS---------> [Update server]
```

| Connection / part | STRIDE threat | Example | Risk (H/M/L) | Mitigation (requirement) |
|---|---|---|---|---|
| Cloud MQTT | Spoofing | Fake broker collects data / sends commands | H | Mutual TLS, CA pinning (SEC-004) |
| Cloud MQTT | Tampering | Commands changed in transit | H | TLS; commands validated, range-checked (SEC-005) |
| OTA | Tampering / elevation | Malicious firmware installed | H | Signed images, secure boot (SEC-001, SEC-002) |
| Service UART | Elevation | Anyone with a cable changes settings | M | Console password, disabled after 10 min idle (SEC-007) |
| Modbus RS-485 | Tampering | Writes to setpoints from the bus | M | Write-protect critical registers unless local enable (SEC-008) |
| Device flash | Information disclosure | Keys read from a stolen device | M | Flash encryption, RDP / eFuse lock (SEC-003) |
| Cloud outage | Denial of service | Pump control lost | H | Local control independent of cloud (SEC-010) |
| Logs | Repudiation | Changes cannot be traced | L | Security event log (SEC-011) |

STRIDE: **S**poofing identity, **T**ampering with data, **R**epudiation, **I**nformation
disclosure, **D**enial of service, **E**levation of privilege.

Review the model when interfaces, features or the threat landscape change.

## 2. Security requirements

```
SEC-001  Firmware images are verified (ECDSA P-256 / SHA-256) before install and before every boot.
         Maps to: ETSI 5.3, 5.7 | 62443-4-2 FR3 | CRA annex I | EN 18031-1 update mechanism
         Verified by: TC-SEC-001..004 (bad signature, modified image, old version, power cut)
SEC-002  The bootloader refuses images with a security version below the stored minimum.
SEC-003  Production units have debug read-out locked and flash encrypted.
SEC-004  The device connects to the cloud only with mutual TLS 1.2+ and a pinned CA.
...
```

Each requirement: testable, mapped to the standard clause, verified by named tests (same
traceability method as the firmware tests; `trace_matrix.py` from the testing skill works with
the `SEC-` prefix via `--pattern "SEC-\d+"`).

## 3. Security testing

| Test | Method | Tools (examples) |
|---|---|---|
| Secrets and unsafe code | Scan every commit | `scripts/security_scan.py`, gitleaks |
| Static analysis | CERT C / MISRA rules | cppcheck, clang-tidy, commercial analysers |
| Dependency vulnerabilities | Check SBOM against CVE databases | OSV-Scanner, Dependency-Track, grype |
| Parser fuzzing | Random / mutated frames into Modbus, MQTT payload, command parsers on the host | libFuzzer, AFL++ |
| Update path | Bad signature, modified image, rollback, power cut, wrong hardware | Test scripts (see `secure-boot-and-update.md` section 9) |
| Debug lock | Debugger on a production unit; serial bootloader | Probe, vendor tools |
| Network | Open ports, TLS configuration, certificate checks (try a self-signed server) | nmap, testssl.sh, a test broker with a wrong certificate |
| Web / API (if any) | Authentication, session, input handling | OWASP testing guide, OWASP ZAP |
| Physical | UART / test pads, external flash read, glitching (for high risk) | Firmware test method: OWASP FSTM |
| Penetration test | Independent team, before first release and after major changes | External lab for certification |

Fix or accept (with written reason and risk owner) every finding before release.

## 4. SBOM

- Produce an SBOM for every release in **SPDX** or **CycloneDX** format: RTOS, SDK, network stack,
  crypto library, bootloader, third-party drivers, with versions and licences.
- Generate it from the build where possible (Zephyr `west spdx`, Yocto `create-spdx`, ESP-IDF
  `esp-idf-sbom` tool); for hand-managed C libraries, keep `third_party/README.md` with name,
  version, source URL, licence, and convert it.
- Keep the SBOM with the release in git (or attach it to the release) and check it against CVE
  databases on a schedule, not only at release time.

## 5. Vulnerability disclosure and handling

ISO/IEC 29147 (disclosure) and ISO/IEC 30111 (handling), in small-team form:

1. **Publish a contact**: `security@<company>` and a `/.well-known/security.txt` (RFC 9116) on the
   company website; mention it in the product documentation.
2. **Acknowledge** reports quickly (for example within 5 working days); thank the reporter.
3. **Assess**: reproduce, score (CVSS), check which versions and products are affected.
4. **Fix and release** a signed update; for serious issues, inform customers with clear steps.
5. **Publish an advisory** (affected versions, fixed version, workaround, credit to the reporter).
6. **Learn**: add a test and, if needed, a coding rule so it does not return.

Keep a vulnerability register (ID, date, source, severity, affected versions, status, fix version).

## 6. CRA duties in practice

| Duty | What to have ready |
|---|---|
| Risk assessment | Threat model + requirements + test evidence in the technical file |
| Essential requirements | Mapping table (`standards.md` section 7) with evidence per clause |
| Support period | Stated on the product / documentation (at least 5 years in most cases) and planned in budget |
| Security updates | Signed update process; separate security updates from feature updates where possible |
| SBOM | Per release, kept in the technical file |
| Reporting (from Sep 2026) | Named person, contact with the national CSIRT / ENISA single reporting platform, 24 h / 72 h procedure tested |
| Vulnerability handling | Section 5 process, documented |
| User information | Section 8 guidance, support end date, contact point |
| Conformity assessment | Product class determined (default / important / critical); module chosen; CE marking |

## 7. Security release checklist

- [ ] Threat model reviewed for this release; new interfaces covered.
- [ ] All `SEC-` requirements verified; traceability matrix complete.
- [ ] `security_scan.py` clean; static analysis clean or justified; fuzzing run.
- [ ] SBOM generated; no known exploitable vulnerabilities (or justified with mitigation).
- [ ] Image signed with the **production** key on the signing system; security version set.
- [ ] Update tested from the previous release and from the oldest supported release.
- [ ] Debug lock and secure boot verified on a production-programmed unit.
- [ ] No default passwords; provisioning verified on a factory sample.
- [ ] User security guidance and release notes updated; support end date unchanged or extended.

## 8. User security guidance

A short document (or section in the manual):

- How to set up the device securely (change / set credentials, network placement).
- How updates are delivered and how to check the installed version.
- How to reset to factory settings and what it erases; how to decommission.
- Which ports and services the device uses (for firewall rules).
- How long security updates are provided, and how to report a vulnerability.
