#!/usr/bin/env python3
"""
Scan a firmware project for common security mistakes.

Finds:
  ERROR  private keys, cloud access keys, hard-coded passwords / tokens / WiFi passwords,
         disabled TLS certificate checks, gets()
  WARN   default passwords, plain-text protocols (http://, MQTT 1883, telnet, FTP), weak crypto
         (MD5, SHA-1, DES, RC4, ECB), unbounded C string functions, secrets printed to logs,
         secret files (secrets.h, .env, *.pem, *.key) not ignored by git

Usage:
    python security_scan.py path/to/project
    python security_scan.py path/to/project --exclude Drivers Middlewares third_party
Add  security-scan: ignore  in a comment on a line to accept it (write the reason next to it).

Exit code: 0 = no errors (warnings allowed), 1 = errors found, 2 = bad input.
Standard library only.
"""

import argparse
import os
import re
import subprocess
import sys

TEXT_EXT = {".c", ".h", ".cpp", ".hpp", ".cc", ".ino", ".py", ".js", ".ts", ".json", ".yaml", ".yml",
            ".ini", ".cfg", ".conf", ".txt", ".csv", ".env", ".properties", ".cmake", ".mk", ".toml",
            ".pem", ".key", ".crt", ".sh", ".ps1", ".xml", ".defaults"}
TEXT_NAMES = {"Makefile", "CMakeLists.txt", "Kconfig", "sdkconfig", "platformio.ini", ".env"}
DEFAULT_EXCLUDE = {".git", "build", ".pio", "node_modules", "managed_components", "__pycache__",
                   "venv", ".venv", "dist", "out"}
SECRET_FILES = re.compile(r"(^secrets?\.(h|py|json|ya?ml|ini)$|^\.env$|\.pem$|\.key$|\.p12$|\.pfx$)", re.I)
PLACEHOLDER = re.compile(r"^(|x+|\*+|\.+|-+|changeme|change_me|change-me|your[_ -]?\w*|<[^>]*>|\$\{?\w+\}?|"
                         r"todo|tbd|example|placeholder|dummy|test|none|null|password_here|secret_here)$", re.I)

# (severity, rule id, regex, hint). Regexes run per line.
RULES = [
    ("ERROR", "private-key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"),
     "Private key in the project. Remove it, rotate the key, keep keys in an HSM / secure storage."),
    ("ERROR", "cloud-access-key", re.compile(r"\b(AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{35}|ghp_[0-9A-Za-z]{36}|xox[baprs]-[0-9A-Za-z-]{10,})\b"),
     "Cloud / service access key. Remove it, revoke it, load credentials at provisioning time."),
    ("ERROR", "tls-verify-disabled", re.compile(
        r"setInsecure\s*\(|MBEDTLS_SSL_VERIFY_NONE|SSL_VERIFY_NONE\b|verify\s*=\s*False|CERT_NONE\b|"
        r"InsecureSkipVerify\s*:\s*true|CURLOPT_SSL_VERIFY(?:PEER|HOST)\s*,\s*0|skip_cert_common_name_check\s*=\s*true|"
        r"rejectUnauthorized\s*:\s*false", re.I),
     "Certificate checking is disabled: the connection can be intercepted. Validate the server certificate."),
    ("ERROR", "gets", re.compile(r"\bgets\s*\("), "gets() cannot be used safely. Use fgets() with the buffer size."),
    ("WARN", "plain-http", re.compile(r"\bhttp://(?!localhost|127\.0\.0\.1|0\.0\.0\.0|www\.w3\.org|schemas\.)[\w.-]+", re.I),
     "Plain HTTP: use HTTPS with certificate validation (unless it is only documentation)."),
    ("WARN", "mqtt-plain", re.compile(r"\bmqtt://|\b(?:port|PORT)\w*\s*[=:]\s*1883\b|,\s*1883\s*\)"),
     "MQTT without TLS (port 1883). Use 8883 with TLS and certificate checking."),
    ("WARN", "telnet-ftp", re.compile(r"\btelnet\b|\bftp://", re.I), "Telnet / FTP send passwords in clear text."),
    ("WARN", "weak-crypto", re.compile(r"\b(?:MD5|md5)\w*\s*\(|mbedtls_md5|\bSHA1\w*\s*\(|mbedtls_sha1|\bDES_|\bRC4\b|_ECB\b|MODE_ECB|MBEDTLS_CIPHER_AES_\d+_ECB"),
     "Weak or misused cryptography (MD5, SHA-1, DES, RC4, ECB). Use SHA-256, AES-GCM, ECDSA P-256 / Ed25519."),
    ("WARN", "unsafe-c-string", re.compile(r"\b(?:strcpy|strcat|sprintf|vsprintf)\s*\("),
     "Unbounded copy: use snprintf / strncpy with explicit size and check lengths."),
    ("WARN", "scanf-s", re.compile(r"scanf\s*\(\s*\"[^\"]*%s"), "scanf %s without a width can overflow."),
    ("WARN", "secret-in-log", re.compile(
        r"(printf|ESP_LOG\w|LOG_\w+|Serial\.print\w*|print|logger\.\w+|log_\w+)\s*\(.*\b(password|passwd|pwd|secret|token|api_?key|private_?key|psk)\b", re.I),
     "A secret may be written to the log. Never log credentials or keys."),
]

ASSIGN = re.compile(
    r"(?P<name>[A-Za-z_][\w.\-\[\]\"']*?(?:pass(?:word|wd)?|pwd|psk|secret|token|api_?key|auth_?key|access_?key|private_?key)(?:\[\d*\])?)"
    r"[\"']?\s*(?:=|:|\s)\s*(?:\(?\s*(?:const\s+)?char\s*\*?\s*\)?\s*)?[\"'](?P<value>[^\"']*)[\"']", re.I)
DEFAULT_PASSWORDS = {"admin", "password", "1234", "12345", "123456", "12345678", "root", "default", "guest", "pass"}


def is_text(path):
    name = os.path.basename(path)
    return name in TEXT_NAMES or os.path.splitext(name)[1].lower() in TEXT_EXT


def walk(root, exclude):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in exclude and not x.startswith(".") or x == ".github"]
        for f in files:
            yield os.path.join(d, f)


def git_ignored(root, path):
    """True / False if git can tell, None if git is not available or not a repository."""
    try:
        r = subprocess.run(["git", "-C", root, "check-ignore", "-q", path],
                           capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode in (0, 1):
        return r.returncode == 0
    return None


def scan(root, exclude):
    findings = []
    is_repo = os.path.isdir(os.path.join(root, ".git"))
    for path in walk(root, exclude):
        rel = os.path.relpath(path, root).replace("\\", "/")
        name = os.path.basename(path)
        if os.path.abspath(path) == os.path.abspath(__file__):
            continue                                   # do not scan this scanner's own rules
        example = re.search(r"example|sample|template", name, re.I)
        if SECRET_FILES.search(name) and not example:
            if is_repo:
                ignored = git_ignored(root, path)
                if ignored is False:
                    findings.append(("WARN", "secret-file-tracked", rel, 0,
                                     "Secret file is not ignored by git: add it to .gitignore and keep a *.example copy."))
            else:
                findings.append(("WARN", "secret-file", rel, 0,
                                 "Secret file in the project: make sure it is never committed (.gitignore)."))
        if not is_text(path) or os.path.getsize(path) > 2_000_000:
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
        except OSError:
            continue
        for no, line in enumerate(lines, 1):
            if "security-scan: ignore" in line:
                continue
            for sev, rule, rx, hint in RULES:
                if rx.search(line):
                    findings.append((sev, rule, rel, no, hint))
            for m in ASSIGN.finditer(line):
                value = m.group("value").strip()
                if PLACEHOLDER.match(value) or example:
                    continue
                if value.lower() in DEFAULT_PASSWORDS:
                    findings.append(("WARN", "default-password", rel, no,
                                     f"Default-looking credential '{value}': ETSI EN 303 645 5.1 forbids universal default passwords."))
                elif len(value) >= 4:
                    findings.append(("ERROR", "hardcoded-secret", rel, no,
                                     f"Hard-coded secret in '{m.group('name')}'. Load it from protected storage "
                                     "or provisioning; keep only placeholders in git."))
    return findings


def main():
    p = argparse.ArgumentParser(description="Scan a firmware project for common security mistakes.")
    p.add_argument("path")
    p.add_argument("--exclude", nargs="*", default=[], help="extra folder names to skip (vendor code)")
    a = p.parse_args()
    if not os.path.isdir(a.path):
        print(f"Not a folder: {a.path}")
        return 2
    findings = scan(a.path, DEFAULT_EXCLUDE | set(a.exclude))
    findings.sort(key=lambda f: (f[0] != "ERROR", f[2], f[3]))
    print(f"Security scan: {a.path}")
    for sev, rule, rel, no, hint in findings:
        where = f"{rel}:{no}" if no else rel
        print(f"  {sev:5}  {where}  [{rule}]\n         {hint}")
    errors = sum(f[0] == "ERROR" for f in findings)
    warns = len(findings) - errors
    print(f"\nResult: {errors} error(s), {warns} warning(s).")
    if not findings:
        print("Nothing found. This scan covers common mistakes only: also do the threat model and tests.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
