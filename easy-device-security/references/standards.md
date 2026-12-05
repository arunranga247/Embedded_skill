# Security standards and laws for connected devices

Laws and standards change; check the current versions and official guidance before a product
decision. This file gives the map and the key requirements.

Contents
1. Which standard covers what
2. Which ones apply to my product
3. ETSI EN 303 645: the 13 provisions
4. IEC 62443-4-1 and 4-2
5. EU Cyber Resilience Act (CRA) and RED / EN 18031
6. Other useful references
7. Mapping table: one requirement, many standards
8. Where to get the documents

---

## 1. Which standard covers what

| Standard / law | Scope | What it gives you |
|---|---|---|
| ETSI EN 303 645 | Consumer IoT | 13 baseline provisions; the base of many national schemes |
| IEC 62443-4-1 | Industrial automation: product development process | Secure development lifecycle practices |
| IEC 62443-4-2 | Industrial automation: component requirements | Technical requirements per security level (SL 1-4) for devices |
| IEC 62443-3-3 | Industrial automation: system requirements | For integrators of whole systems |
| EU Cyber Resilience Act (Regulation (EU) 2024/2847) | Products with digital elements sold in the EU | Legal duties: secure by design, updates, SBOM, vulnerability reporting, CE marking |
| RED delegated act (EU) 2022/30 + EN 18031-1/-2/-3 | Radio equipment in the EU (WiFi, 4G, BLE, LoRa) | Cybersecurity for network protection, personal data, and fraud; mandatory since 1 Aug 2025 |
| NIST IR 8259 / 8259A | IoT device makers (US guidance) | Six core device capabilities |
| NIST SP 800-193 | Platform firmware resiliency | Protect, detect and recover firmware |
| RFC 9019 / RFC 9124 (IETF SUIT) | Firmware update architecture and manifest | How to build a secure update system |
| ISO/IEC 29147 / ISO/IEC 30111 | Vulnerability disclosure / handling | Process for receiving and fixing reported vulnerabilities |
| SPDX (ISO/IEC 5962) / CycloneDX (ECMA-424) | SBOM formats | Software bill of materials |
| PSA Certified (levels 1-3), SESIP | IoT chips and platforms | Certified building blocks (secure MCUs, RTOS) |
| OWASP IoT Top 10, OWASP ISVS, OWASP FSTM | Community guidance | Common weaknesses, verification checklist, firmware test method |
| India: TEC Code of Practice for Securing Consumer IoT; CERT-In directions (2022); DPDP Act 2023 | India | Baseline aligned with ETSI EN 303 645; incident reporting duties for organisations (6 hours); personal data protection |

## 2. Which ones apply to my product

| Product | Start with |
|---|---|
| Consumer device (home, personal) | ETSI EN 303 645 |
| Industrial device (PLC I/O, pump controller, gateway, meter) | IEC 62443-4-2 (target SL 1 or 2) + IEC 62443-4-1 process |
| Anything with a radio sold in the EU | RED + EN 18031 (now), then CRA (from Dec 2027) |
| Any product with software sold in the EU | CRA: reporting duties from Sep 2026, all duties from Dec 2027 |
| Safety-related function (fire, gas, machinery) | Keep the safety function independent; IEC 62443 with the safety standard (IEC 61508 / sector standard) |
| Customer gives a questionnaire | Map answers to the table in section 7 |

## 3. ETSI EN 303 645: the 13 provisions

| No. | Provision | Embedded meaning |
|---|---|---|
| 5.1 | No universal default passwords | Unique per-device password / key, or user sets one at first use |
| 5.2 | Implement a means to manage reports of vulnerabilities | Published contact and process (`security.txt`, email) |
| 5.3 | Keep software updated | Secure, signed updates; stated support period |
| 5.4 | Securely store sensitive security parameters | Keys in protected storage, never in source code or plain flash |
| 5.5 | Communicate securely | TLS / authenticated encryption; certificate validation |
| 5.6 | Minimise exposed attack surfaces | Unused ports, services and debug interfaces off |
| 5.7 | Ensure software integrity | Secure boot; detect tampering |
| 5.8 | Ensure that personal data is secure | Encrypt personal data in transit and at rest where needed |
| 5.9 | Make systems resilient to outages | Keep local function when network / cloud is down |
| 5.10 | Examine system telemetry data | Monitor for anomalies (failed logins, crashes) |
| 5.11 | Make it easy for users to delete user data | Factory reset that really erases user data |
| 5.12 | Make installation and maintenance of devices easy | Simple secure setup and update steps |
| 5.13 | Validate input data | Check all data from interfaces and networks |

## 4. IEC 62443-4-1 and 4-2

**4-1 (process), eight practices:** security management (SM), specification of security
requirements (SR), secure by design (SD), secure implementation (SI), security verification and
validation testing (SVV), management of security-related issues (DM), security update management
(SUM), security guidelines for users (SG).

**4-2 (component), seven foundational requirements:**

| FR | Name | Device examples |
|---|---|---|
| FR 1 | Identification and authentication control | Users and services authenticated; no shared accounts; strong passwords or keys |
| FR 2 | Use control | Roles (viewer / operator / admin); local vs remote rights |
| FR 3 | System integrity | Signed firmware, secure boot, input validation, integrity of communication |
| FR 4 | Data confidentiality | Encryption of secrets and sensitive data in transit and at rest |
| FR 5 | Restricted data flow | Only needed ports / protocols; segmentation support |
| FR 6 | Timely response to events | Security event logging, audit log access |
| FR 7 | Resource availability | Resist overload / DoS; keep essential functions running; backup and restore |

Security levels: **SL 1** casual or accidental misuse, **SL 2** intentional attack with simple
means, **SL 3** sophisticated means, **SL 4** state-level resources. Most field devices target
SL 1-2; pick per zone with the system integrator.

## 5. EU Cyber Resilience Act (CRA) and RED / EN 18031

**CRA timeline (Regulation (EU) 2024/2847):** in force 10 December 2024; manufacturers' reporting
duties apply from **11 September 2026**; all other duties from **11 December 2027**.

Main duties for manufacturers:
- Design, develop and produce according to the essential cybersecurity requirements (annex I):
  secure by default, no known exploitable vulnerabilities at release, access control,
  confidentiality and integrity, minimal attack surface, security updates, logging.
- Risk assessment documented in the technical file; SBOM (at least top-level dependencies).
- Vulnerability handling for the **support period** (at least 5 years unless the product's
  expected use is shorter); free security updates.
- Report **actively exploited vulnerabilities** and **severe incidents** to the CSIRT / ENISA
  single reporting platform: early warning within **24 hours**, notification within **72 hours**,
  final report afterwards.
- Conformity assessment and CE marking: self-assessment for default products (and for
  "important" class I products when harmonised standards are fully applied); third-party
  assessment for "important" class II and "critical" products. Check the product lists in the
  CRA annexes and the implementing acts.

**RED + EN 18031** (radio equipment, mandatory since **1 August 2025**):
- EN 18031-1: internet-connected radio equipment (network protection: authentication, secure
  update, secure storage, secure communication, resilience).
- EN 18031-2: equipment processing personal data (and toys, childcare, wearables).
- EN 18031-3: equipment processing virtual money or monetary value.
Check the standard's restrictions in the Official Journal: in some cases (for example, when
users may keep a default password) the standard does not give presumption of conformity and a
notified body is needed.

## 6. Other useful references

- NIST IR 8259A capabilities: device identification, device configuration, data protection,
  logical access to interfaces, software update, cybersecurity state awareness.
- NIST SP 800-193: **protect** firmware from change, **detect** corruption, **recover** to a good state.
- Cryptography: NIST SP 800-57 (key management), SP 800-90A/B (random numbers: use the hardware
  TRNG with a proper DRBG), FIPS 140-3 (validated modules, when customers require it).
- TLS 1.3: RFC 8446; TLS 1.2: RFC 5246 with modern cipher suites only.
- CVSS v4.0 for scoring vulnerabilities; CVE / NVD for tracking; `security.txt`: RFC 9116.

## 7. Mapping table: one requirement, many standards

| Requirement | ETSI EN 303 645 | IEC 62443-4-2 | CRA annex I | EN 18031-1 | NIST IR 8259A |
|---|---|---|---|---|---|
| Unique credentials, no default passwords | 5.1 | FR 1 | Secure by default, access control | Authentication mechanisms | Logical access |
| Vulnerability disclosure and handling | 5.2 | (4-1 DM) | Vulnerability handling (part II) | - | - |
| Signed, secure updates | 5.3 | FR 3 | Security updates | Update mechanism | Software update |
| Secure storage of secrets | 5.4 | FR 4 | Confidentiality | Secure storage | Data protection |
| Encrypted, authenticated communication | 5.5 | FR 3, FR 4 | Confidentiality, integrity | Secure communication | Data protection |
| Minimal attack surface, debug locked | 5.6 | FR 5, FR 7 | Limit attack surfaces | Network / attack-surface requirements | Logical access |
| Secure boot, integrity | 5.7 | FR 3 | Integrity | - | Device configuration |
| Resilience, keep local function | 5.9 | FR 7 | Availability of essential functions | Resilience | - |
| Security logging | 5.10 | FR 6 | Logging / monitoring | - | Cybersecurity state awareness |
| Data deletion / factory reset | 5.11 | FR 4 | Secure data removal | - | Data protection |
| Input validation | 5.13 | FR 3 | Integrity | - | - |
| SBOM | - | (4-1) | Annex I part II | - | - |

Use it as a starting map; the exact clause text decides compliance.

## 8. Where to get the documents

- ETSI EN 303 645 and TS 103 701 (its test specification): etsi.org (free download).
- IEC 62443: webstore.iec.ch (paid); ISA (isa.org) for the ISA/IEC 62443 series.
- CRA and RED texts: eur-lex.europa.eu (free); EN 18031: CEN-CENELEC national bodies (paid).
- NIST documents: csrc.nist.gov (free). IETF RFCs: rfc-editor.org (free).
- OWASP: owasp.org (free). PSA Certified: psacertified.org.
- India: tec.gov.in (TEC code of practice), cert-in.org.in (directions), meity.gov.in (DPDP Act).
