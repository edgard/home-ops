# Forgejo mail

## ADDED Requirements

### Requirement: Private account mail

With mail enabled, Forgejo SHALL send eligible notifications and existing
account address verification messages through `smtp.mail.me.com` on port 587
using authenticated SMTP with mandatory STARTTLS and certificate verification.

#### Scenario: Repository notification

- **WHEN** another user triggers a watched issue event eligible for email
- **THEN** the subscribed user receives a notification from the authorized sender
- **AND** links use `https://git.edgard.org/` and private content still requires authorized sign-in over the LAN or tailnet

#### Scenario: Verify an additional address

- **WHEN** a signed-in user requests verification of an unverified address
- **THEN** the address receives a verification link on the private HTTPS origin
- **AND** following it verifies the address without enabling registration, unlocking the installer or exposing a public route

#### Scenario: Unsafe SMTP connection

- **WHEN** STARTTLS is unavailable or the server certificate fails validation
- **THEN** Forgejo sends neither credentials nor message content and makes no plaintext fallback

### Requirement: Independent mail credentials

Forgejo SHALL obtain the full iCloud login address, authorized From address
and app-specific password through a dedicated 1Password item and ESO target.
Mail credentials MUST stay out of Git, logs, persistent server configuration
and enrollment evidence.

#### Scenario: Mail password rotation

- **WHEN** the operator replaces the mail password and reloads verified delivery
- **THEN** a test message succeeds with the replacement and the six server keys, installation identity and recovery record remain unchanged

#### Scenario: Missing or unsafe mail input

- **WHEN** an otherwise healthy server starts with an absent mail Secret or any missing, empty or unsafe field
- **THEN** mail stays disabled with a sanitized diagnostic and private sign-in and Git remain available
- **AND** an absent or mismatched enrollment key still prevents startup

#### Scenario: Mail service failure

- **WHEN** mail credentials disappear during service or iCloud rejects submission
- **THEN** Git continues serving without a forced restart or a failing health probe
- **AND** operators can distinguish the delivery problem without exposing credentials

### Requirement: Mail isolation

Forgejo SHALL enable SMTP only in explicitly enabled production `serve` mode.
Enrollment, verification, private checks and restore drills MUST remain independent of mail.

#### Scenario: Non-serving modes and drills

- **WHEN** Forgejo runs in `enroll`, `verify`, `private` or any recovery drill, even with mail inputs available
- **THEN** it reads no mail credentials and makes no SMTP connection
- **AND** enrollment and drill pods receive no mail Secret or additional vault access

#### Scenario: Withdraw mail

- **WHEN** the operator disables mail and restarts in `serve` with a previously valid Secret still present
- **THEN** no messages are submitted and authorized HTTPS and SSH Git access still work
