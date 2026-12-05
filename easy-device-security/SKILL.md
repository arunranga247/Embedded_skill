---
name: easy-device-security
description: Make connected embedded and IoT devices secure the way experienced product-security engineers do, following the published standards and laws - ETSI EN 303 645 (consumer IoT baseline), IEC 62443-4-1 / 4-2 (industrial secure development and component requirements), EU Cyber Resilience Act and EN 18031 (RED cybersecurity), NIST IR 8259A, NIST SP 800-193 (firmware protect / detect / recover), RFC 9019 (SUIT firmware updates), ISO/IEC 29147 / 30111 (vulnerability disclosure and handling), SPDX / CycloneDX SBOMs and the OWASP IoT guides. Covers threat modelling, secure boot, signed and rollback-safe firmware updates, unique device credentials and provisioning, TLS done right, key storage, locking debug ports (STM32 RDP, ESP32 secure boot and flash encryption, nRF APPROTECT), secure coding, security testing, SBOM and vulnerability handling, with a scanner that finds hard-coded secrets and insecure code. Explains everything simply. Use this skill whenever the user mentions security, secure boot, signed firmware, OTA security, encryption, TLS / certificates, passwords or keys in firmware, provisioning, JTAG / SWD lock, read-out protection, flash encryption, eFuses, penetration test, vulnerability, CVE, SBOM, IEC 62443, ETSI EN 303 645, Cyber Resilience Act, RED / EN 18031, or making an IoT product pass a security requirement, even if they do not say "security".
---

# Easy Device Security

A connected device is a small computer on someone else's network for ten years or more.
Attackers look for the same few mistakes: default passwords, unsigned updates, open debug
ports, secrets in the firmware, and certificates not checked. This skill closes those first,
then builds the rest of the security a standard or a customer asks for, in plain steps a small
team can keep up.

Goals, in order:

1. **Safety first.** A security feature must never stop a safety function (a fire pump must start
   even if the cloud is down or a certificate has expired). Decide this explicitly.
2. **No easy wins for attackers.** No default or shared passwords, no secrets in source code,
   debug ports locked in production, every update signed, every connection authenticated.
3. **Recoverable.** A failed or malicious update never bricks the device; it falls back to a
   known good image and can be fixed remotely.
4. **Standard and provable.** Requirements mapped to ETSI EN 303 645 / IEC 62443-4-2 / CRA, with
   evidence, so certification and customer questionnaires are paperwork, not redesign.
5. **Maintainable.** Simple, documented choices; a key management plan; an SBOM; a way for people
   to report vulnerabilities and a process to fix them.

Write all code, documents and commit messages as the user's own engineering work: no
assistant, AI or tool names in the deliverables. Never put real keys, passwords or certificates
in examples, logs or commits.

## Which reference to read

| Task | Read |
|---|---|
| Which standard or law applies, what each requires, dates, mapping table | `references/standards.md` |
| Root of trust, secure boot, signed / encrypted / rollback-safe updates, keys, debug lock per chip | `references/secure-boot-and-update.md` |
| Credentials, provisioning, TLS, storage of secrets, interfaces, secure coding, logging | `references/hardening.md` |
| Threat model, security requirements, testing, SBOM, vulnerability handling, CRA duties, release checklist | `references/process-and-compliance.md` |

Script (Python 3, no extra packages):

- `scripts/security_scan.py` - scans a firmware project for private keys, hard-coded passwords
  and tokens, disabled certificate checks, plain-text protocols, weak cryptography, unsafe C
  functions, secrets printed to logs, and secret files not ignored by git.

---

## Workflow

### Step 1: Decide what applies

Where is the product sold and used (EU, India, US), is it consumer or industrial, does it have a
radio, does it process personal data? This decides the standards (`references/standards.md`
section 2). Write it in `docs/security/scope.md`. If unknown, write `ASSUMPTION:` and ask.

### Step 2: Threat model (one or two pages)

Draw the device and its connections (data flow diagram), list what must be protected (assets),
who could attack and how (STRIDE per connection), and the risk of each. Template in
`references/process-and-compliance.md` section 1. Mark safety-related functions and how they
keep working when security checks fail or the network is gone.

### Step 3: Security requirements

Turn the threat model and the applicable standard into numbered requirements
(`SEC-001: Firmware images are verified with ECDSA P-256 before boot and before install`).
Use the mapping table in `references/standards.md` section 7 so each requirement shows which
clause it satisfies.

### Step 4: Root of trust, secure boot and updates

Immutable boot code verifies a signature on every image before running it; updates are signed,
checked, installed to a second slot, tested at boot, and rolled back if they fail; an
anti-rollback counter blocks old vulnerable versions. Keys are generated and stored offline (HSM
or at least an offline machine). Chip-specific steps: `references/secure-boot-and-update.md`.

### Step 5: Harden the device

Unique credentials per device (no default passwords), TLS 1.2+ with certificate checking,
secrets in protected storage, only needed interfaces enabled, inputs validated, debug ports
locked in production, security events logged. Details: `references/hardening.md`.

### Step 6: Scan and test

- Run `python scripts/security_scan.py <project>` on every change (add it to CI).
- Static analysis (CERT C / MISRA rules), fuzz the parsers (Modbus, MQTT payloads, command
  interface), test the update path with bad images, check debug ports are really locked on a
  production unit, and a penetration test for higher-risk products.
Test list: `references/process-and-compliance.md` section 3.

### Step 7: SBOM, vulnerability handling and support period

Produce an SBOM (SPDX or CycloneDX) for each release, watch the components for new CVEs, publish
a vulnerability disclosure contact (`security.txt`, ISO/IEC 29147), and define how long security
updates are provided. Process and CRA duties: `references/process-and-compliance.md`.

### Step 8: Release checklist and documentation

Security release checklist (`references/process-and-compliance.md` section 7), user security
guidance (how to change credentials, update, decommission, reset), and the evidence file for the
standard or customer. Commit / tag / push only when the user asks.

---

## Explaining security to a non-expert

- Secure boot is a seal on a medicine bottle: the device only takes firmware with an unbroken
  seal from the maker.
- A unique password per device is like giving each house its own key instead of one key for the
  whole street.
- Locking the debug port is removing the service door handle before the product leaves the
  factory; it can only be reopened by erasing everything.
- TLS with certificate checking is checking the ID card of the server, not just talking in code.

## Final checklist

- [ ] Scope and applicable standards written; safety functions independent of security failures.
- [ ] Threat model and numbered security requirements mapped to the standard.
- [ ] Secure boot from an immutable root of trust; images signed; keys offline with a key plan.
- [ ] Updates signed, A/B with rollback, anti-rollback counter, power-cut safe.
- [ ] No default or shared passwords; unique per-device identity provisioned in the factory.
- [ ] TLS 1.2 or 1.3 with certificate validation everywhere data leaves the device.
- [ ] Debug ports and bootloader serial access locked on production units (checked on a real unit).
- [ ] `security_scan.py` clean; parsers fuzzed; update path tested with bad images.
- [ ] SBOM per release; vulnerability contact published; support period stated.
- [ ] Security release checklist signed off; no secrets and no AI names in any file or commit.
