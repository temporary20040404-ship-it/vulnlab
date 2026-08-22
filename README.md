# VulnLab

199 input types across 30 attack categories for cybersecurity internship prep.

## Run

```bash
python3 vuln_app.py
# Open http://localhost:8888
```

Python 3.x only. No pip installs.

## OWASP Top 10 Coverage

- A01 Broken Access Control — IDOR, BOLA, Privilege Escalation
- A02 Cryptographic Failures — Cookie manipulation, JWT attacks
- A03 Injection — SQLi(18), XSS(15), CmdInj(10), LFI(14), SSTI(8), XXE(6)
- A04 Insecure Design — Race Condition(6), Business Logic(8)
- A05 Security Misconfiguration — Headers(10), CRLF(6), Verb Tampering(6)
- A07 Auth Failures — SQLi login bypass, JWT none algorithm
- A08 Data Integrity — CSRF(6), Deserialization(5)
- A10 SSRF — 10 types

## 30 Attack Categories

SQL Injection(18) | XSS(15) | IDOR(8) | Info Leak(4) | Headers(10) | Command Injection(10) | File Upload(7) | CSRF(6) | Open Redirect(8) | LFI(14) | SSRF(10) | Cookies(8) | JWT(8) | XXE(6) | SSTI(8) | Race Condition(6) | Business Logic(8) | HTTP Smuggling(5) | GraphQL(8) | BOLA/Mass Assignment(6) | CRLF Injection(6) | Host Header(5) | Verb Tampering(6) | Clickjacking(4) | JSONP Hijacking(1) | Cache Poisoning(5) | WebSocket(4) | Prototype Pollution(5) | Deserialization(5) | ReDoS(4)

## Tools

nmap, ffuf, curl, browser DevTools

## Disclaimer

Educational purposes only. Get written permission before testing on systems you don't own.
