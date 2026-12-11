# Security policy

The XRechnung command rejects DOCTYPE and XInclude, disables Java's external
XML resource access, and uses per-invoice size and batch time limits. It
runs a verified KoSIT release locally. This process is intended for trusted
inputs in an approved workspace and does not provide a sandbox. Raw
KoSIT reports can contain source invoice data.

LocaleGuard executes trusted built-in functions and reviewed, digest-checked source fixtures. The source calibration uses a temporary directory to replay its fixed patch catalog, then evaluates the resulting code in the host process. Arbitrary agent-written patches, remote code and untrusted modules require a separately approved isolation boundary. Do not process real invoices, SAP credentials or proprietary source. Never pass secrets to agents or commit .env files, private logs, tokens or local holdout data. Real agent experiments require disposable environments with no secrets or network and bounded resources. Report security issues privately to the repository maintainer through an available private channel.
