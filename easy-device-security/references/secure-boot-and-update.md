# Root of trust, secure boot, updates and debug lock

Contents
1. The chain of trust
2. Choosing algorithms
3. Keys: generation, storage, rotation
4. Secure boot
5. Secure updates (OTA and local)
6. Anti-rollback
7. Locking debug and boot interfaces, per chip family
8. Factory steps and their order
9. Tests

---

## 1. The chain of trust

```
  ROM / immutable bootloader          (cannot be changed: the root of trust)
        | verifies signature of
        v
  Bootloader (e.g. MCUboot)           (can be updated only by a signed image, if supported)
        | verifies signature + version of
        v
  Application slot A  /  slot B       (one running, one for the update)
        | verifies signature of
        v
  Downloaded update image
```

- The public key (or its hash) lives in immutable memory: OTP / eFuse / write-protected boot
  sector. The private key never touches the device.
- Each stage checks the next **before** running it. If the check fails: try the other slot, then
  stay in a safe recovery mode (and keep safety functions in a defined state).

## 2. Choosing algorithms

| Use | Recommended | Avoid |
|---|---|---|
| Image signature | ECDSA P-256 with SHA-256, or Ed25519 (RSA-3072 also fine where hardware supports it) | Unsigned images, CRC or plain hash "signatures", RSA-1024, SHA-1, MD5 |
| Image encryption (optional, protects IP) | AES-128/256 (GCM or CTR + separate signature) with per-product key | ECB mode, keys in the update file |
| Transport | TLS 1.3 or 1.2 (ECDHE + AES-GCM / ChaCha20-Poly1305) | SSL, TLS 1.0/1.1, no certificate check |
| Random numbers | Hardware TRNG feeding a DRBG (mbedTLS / PSA Crypto `ctr_drbg`) | `rand()`, time-based seeds |
| Libraries | Tested libraries: mbedTLS / PSA Crypto (TF-M), wolfSSL, the vendor's crypto with hardware acceleration | Self-written cryptography |

## 3. Keys: generation, storage, rotation

- Generate signing keys on an offline machine or, better, in an HSM / cloud KMS. Never in CI logs,
  never in the repository. Back up securely (two people, two places).
- Separate keys per product line and per purpose (signing, encryption, device identity CA).
- **Development keys** for engineering builds; **production keys** only on the release signing
  system. Production devices must reject images signed with development keys.
- Plan for a compromised key: the bootloader can hold more than one key slot or a key-revocation
  mechanism (many MCUs allow revoking keys via eFuses / OTP). Write the procedure down.
- Device secrets (identity private keys) are generated on the device or in the factory station
  and stored in protected storage (secure element, TrustZone secure storage, encrypted flash with
  a hardware key); they are never in the firmware image.

Key management plan (one page, `docs/security/keys.md`): each key, purpose, algorithm, where it
is stored, who can use it, backup, rotation and revocation steps.

## 4. Secure boot

| Chip family | Mechanism (check the current reference manual) |
|---|---|
| ESP32 family | **Secure Boot V2** (RSA-PSS or ECDSA depending on chip) with the public key digest in eFuses; combine with **flash encryption** in release mode. eFuse settings are **permanent** |
| STM32 with TrustZone (U5, L5, H5) | TF-M / ST secure boot (SBSFU or STM32 secure firmware), product state / RDP, HDP for boot code |
| Other STM32 | ST's SBSFU / X-CUBE-SBSFU or MCUboot, with write protection (WRP) of the boot area and RDP |
| Nordic nRF52 / nRF53 / nRF91 | MCUboot, optionally behind Nordic's immutable first-stage bootloader (NSIB); **APPROTECT** to lock debug |
| NXP i.MX RT / LPC55 | HAB / secure boot ROM, eFuse / PFR keys |
| Raspberry Pi RP2350 | Boot signing with OTP keys; RP2040 has no secure boot |
| Linux (embedded) | U-Boot verified boot (FIT signatures) or vendor ROM secure boot, dm-verity for the root file system |

DANGER: burning eFuses / OTP and setting permanent protection levels **cannot be undone**. Test
the full flow on sacrificial boards, write the exact steps in the factory procedure, and keep
the keys safe: losing them means no more updates for every device in the field.

## 5. Secure updates (OTA and local)

```
 download to inactive slot (B) --> verify signature, version, hardware ID --> mark B "test"
        --> reboot into B --> B runs self-test (connect, sensors, watchdog OK)
              | pass: mark B "confirmed"           | fail / crash / watchdog: bootloader
              v                                     v   returns to A automatically
         B is now the running image            report failure, keep A
```

- Image carries a **manifest**: version, target hardware, size, hash, signature (IETF SUIT, or
  MCUboot image header + TLVs).
- Check **before installing** and again **at boot**. Never execute an unverified image.
- Power-cut safe at every step: the old image stays valid until the new one is confirmed.
- Download over TLS from an authenticated server; the signature protects the image even if the
  server is compromised.
- Delta updates and compression are fine as long as the final image is verified.
- Update the bootloader only if the platform supports a safe, signed path for it.
- Local updates (USB, UART, SD card) use the **same signature check**. A serial bootloader that
  accepts unsigned images bypasses everything.

## 6. Anti-rollback

- Each release has a security version number (separate from the marketing version). The
  bootloader refuses images with a lower security version than the stored minimum.
- Store the minimum in monotonic counters / eFuses / OTP (MCUboot "security counter", ESP-IDF
  secure version in eFuse) and raise it only after the new image is confirmed and only when an
  old version has a serious vulnerability (counters are limited).

## 7. Locking debug and boot interfaces, per chip family

| Chip | Production setting | Notes |
|---|---|---|
| STM32 (most) | **RDP level 1**: flash cannot be read through debug; returning to level 0 mass-erases flash. **RDP level 2**: debug permanently disabled, irreversible | Level 2 also stops failure analysis; decide with the quality team. Also set write protection on the boot area |
| ESP32 family | Disable JTAG and the ROM download mode's read / write functions via eFuses (secure download mode), enable secure boot + flash encryption (release mode) | `idf.py` / `espefuse.py` steps; irreversible |
| Nordic nRF | **APPROTECT** enabled (hardware or software controlled depending on chip version) | Recovery = full erase |
| NXP / others | Debug authentication or disable via fuses | |
| Any board | Remove or do not fit debug headers on production boards; disable UART consoles / shells, or protect them with authentication | A console with no password is an open door |

Verify on a **real production unit**: try to connect a debugger and read flash; try the serial
bootloader; try the console.

## 8. Factory steps and their order

```
1. Program the signed bootloader and application (production signature)
2. Generate / inject the device identity (key pair on device or in the station; certificate from the device CA)
3. Write the unique credentials (not shared; recorded in the factory database by serial number)
4. Run the functional test
5. Enable secure boot / flash encryption / write the key digest to eFuses
6. Lock debug (RDP / APPROTECT / JTAG disable)
7. Verify: boot OK, debugger refused, version and security state readable over a safe interface
8. Record: serial number, device ID, firmware version, security state, test result
```

Steps 5-6 are irreversible: they come after the functional test, and the factory station checks
that the image is production-signed before burning anything.

## 9. Tests

| Test | Expected |
|---|---|
| Boot an image signed with another key | Refused, falls back / stays in recovery |
| Boot a modified image (one byte changed) | Refused |
| Install an older (lower security version) image | Refused |
| Cut power at random moments during update (100+ times) | Always boots a valid image |
| New image that crashes at start | Automatic rollback to the previous image |
| Update over serial / USB with an unsigned image | Refused |
| Debugger on a production unit | Cannot halt the core or read flash |
| Read flash chip directly (external flash) | Contents encrypted |
