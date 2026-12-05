# Hardening the device: credentials, communication, storage, interfaces, code

Contents
1. Credentials and identity
2. Provisioning in the factory
3. Communication: TLS done right
4. Storing secrets
5. Interfaces and attack surface
6. Secure coding rules for firmware
7. Logging and monitoring
8. Safety and availability
9. Factory reset and decommissioning

---

## 1. Credentials and identity

- **No universal default passwords** (ETSI EN 303 645 5.1, law in several countries). Choose one:
  - a unique random password per device, printed on its label and stored in the factory database, or
  - the user must set a password at first setup before the device works on the network, or
  - certificate / key based authentication with no password at all.
- Each device has its own **identity key pair** and certificate (X.509 from your device CA or the
  cloud provider's provisioning service). Never share one key or token across devices: one
  extracted device must not unlock the fleet.
- Brute force: limit login attempts (delay that grows after failures), lock-out with a safe
  recovery, log failures.
- Roles: viewer, operator, admin; changing security settings needs admin; local service access
  can be allowed by a physical action (button, jumper) when that is safer for the site.

## 2. Provisioning in the factory

```
 Factory station                                   Device
 1. request ID  -------------------------------->  generates key pair in secure storage
 2.            <--------------------------------   sends public key + chip unique ID (CSR)
 3. station signs certificate with the device CA (CA key in an HSM, not on the station PC)
 4. certificate ------------------------------->   stores certificate
 5. station records serial, chip ID, certificate fingerprint, firmware version
```

- The station never sees device private keys (generated on the device or a secure element).
- The device CA key is in an HSM or cloud KMS with access logging.
- Test devices and production devices use different CAs.

## 3. Communication: TLS done right

| Rule | Why |
|---|---|
| TLS 1.2 or 1.3 only; modern cipher suites (ECDHE, AES-GCM, ChaCha20-Poly1305) | Old versions have known attacks |
| **Validate the server certificate** (chain to a pinned CA, and the host name) | Without it, encryption talks happily to an attacker |
| Pin the CA (or a small set of CAs), with a planned way to update the pin | Prevents rogue certificates; avoids bricking when the server certificate changes |
| Mutual TLS (device certificate) for device-to-cloud | Strong device authentication without passwords |
| Correct time before checking certificates (SNTP, RTC); a fallback when time is unknown | Certificate validity needs the date |
| Check certificate expiry of device certificates and plan renewal | Long-lived devices outlive certificates |
| Never "temporarily" disable verification (`setInsecure()`, `VERIFY_NONE`, `verify=False`) | Temporary code ships |
| Local protocols without security (Modbus TCP, plain MQTT) only on isolated networks | They have no authentication |

For constrained links (LoRa, RS-485 over long distance) where TLS is not possible: authenticated
encryption at the application layer (AES-CCM / GCM with per-device keys and a message counter
against replay).

## 4. Storing secrets

| Storage | Use |
|---|---|
| Secure element (ATECC608, SE050, OPTIGA Trust M) | Device identity keys that never leave the chip |
| TrustZone secure storage (TF-M Internal Trusted Storage, PSA ITS) | Keys and credentials on Armv8-M chips |
| Encrypted flash with a hardware-unique key (ESP32 NVS encryption + flash encryption) | WiFi passwords, tokens |
| Plain flash / EEPROM | Never for secrets |

- Secrets never in source code, `#define`s, or the firmware image; never in logs or crash dumps.
- Keep a `secrets.example.h` with placeholders in git; the real file is ignored and filled at
  build or provisioning time.
- Zero secret buffers after use (`mbedtls_platform_zeroize`), compare secrets with
  constant-time functions.

## 5. Interfaces and attack surface

List every interface (`docs/security/interfaces.md`) with: purpose, who may use it, authentication,
enabled in production (yes / no).

| Interface | Production rule |
|---|---|
| JTAG / SWD | Locked (see `secure-boot-and-update.md` section 7) |
| UART console / shell | Disabled, or password-protected with limited commands |
| Serial / USB bootloader | Only signed images; or disabled |
| Web server / REST | Only if needed; HTTPS; authentication; CSRF protection; no default credentials |
| Telnet, FTP, HTTP without TLS | Off |
| Modbus / BACnet / local fieldbus | Writes limited to needed registers; documented; network isolation advised |
| BLE / WiFi setup modes | Time-limited, needs a physical action, secure pairing (LE Secure Connections) |
| Unused peripherals and network ports | Disabled in firmware |

## 6. Secure coding rules for firmware

- Validate every input from outside: length, range, type, state (ETSI 5.13). Parsers must not trust
  length fields; check before copying.
- No unbounded copies: `strcpy`, `strcat`, `sprintf`, `gets` replaced by bounded versions
  (`snprintf`, explicit length checks); treat compiler warnings as errors.
- Integer overflow checks on sizes and offsets (`len + header > max`).
- No dynamic memory in long-running loops, or bounded pools.
- Enable stack protection and MPU where available (stack guard regions, no-execute RAM).
- Follow CERT C (and MISRA C for safety-related code); run static analysis and fuzz the parsers
  (`easy-firmware-testing` skill for the test setup).
- Third-party code: pinned versions, listed in the SBOM, updated when CVEs appear.

## 7. Logging and monitoring

- Log security events with time and source: login success / failure, configuration changes,
  update attempts and results, signature failures, debug / service access, resets and their reason.
- Logs are protected from easy deletion, size-limited (ring buffer), and never contain secrets.
- Send summaries to the cloud / SCADA; alert on repeated failures, unexpected reboots, failed updates.

## 8. Safety and availability

- **Safety functions must not depend on the network, cloud, certificates or time sync.** A fire
  pump controller starts the pump on a local input whatever the security state; security protects
  configuration and remote commands, not the local safety path.
- Rate-limit and validate remote commands; critical remote commands need confirmation or a local
  enable.
- Keep running locally when the cloud is unreachable (ETSI 5.9, IEC 62443 FR 7); queue data.
- A failed security check never causes a reboot loop: go to a defined, reported degraded mode.

## 9. Factory reset and decommissioning

- Factory reset erases user data, credentials set by the user, and network settings; it keeps the
  firmware, the device identity (or regenerates it) and the security state (eFuses).
- Document the reset procedure (button sequence or authenticated command) and what it erases.
- Decommissioning: revoke the device certificate / cloud registration, then reset.
