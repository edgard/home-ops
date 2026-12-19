# Spec Delta

## Purpose

Give the owner a private assistant that can remember context, run scheduled work and browse the web independently of a workstation.

## ADDED Requirements

### Requirement: Private assistant access

The Kubernetes-hosted assistant SHALL accept authenticated Hermes Desktop and web clients over private HTTPS and accept Telegram requests only from the authorized owner's direct chat.

#### Scenario: Remote use
- **WHEN** the owner connects over the LAN or Tailscale from Desktop or a web browser
- **THEN** the owner can start a conversation and reopen a saved conversation on the same gateway

#### Scenario: Private messaging
- **WHEN** the owner messages the configured bot from the authorized direct chat with the workstation offline
- **THEN** the gateway processes the request and replies in that chat without requiring public inbound access

#### Scenario: Untrusted client
- **WHEN** an anonymous web client, an unpaired device, a group chat or another Telegram user requests private data or a tool action
- **THEN** the request cannot read conversations, control the screen, run a task or trigger coding work

### Requirement: Independent API usage

Hermes SHALL use its dedicated OpenAI API project in the organization receiving the grant for model calls, including auxiliary inference. It SHALL keep Codex credentials and alternate paid providers out of its fallback configuration.

#### Scenario: Account attribution
- **WHEN** the owner runs a general assistant task with an active eligible grant
- **THEN** the API project records the model usage and the task does not start a Codex session

#### Scenario: API refusal
- **WHEN** the API rejects a call because the key is invalid, credit is exhausted or an enforced limit is reached
- **THEN** Hermes reports the failure without revealing the key or switching to the coding account or another provider

### Requirement: Interactive browser

Hermes SHALL provide a dedicated browser profile and a screen the authenticated owner can take over and return to the agent.

#### Scenario: Sign-in assistance
- **WHEN** the agent opens a site and the owner takes control in Hermes Desktop to complete sign-in
- **THEN** the agent yields input while the owner has control and can continue on the same page and profile after handback
- **AND** the owner can disconnect while the task continues without sharing a workstation browser profile

#### Scenario: Network boundaries
- **WHEN** a page or assistant tool tries to reach an unrelated LAN host, a cluster service outside the permitted dependencies or the Kubernetes API
- **THEN** the connection is blocked while permitted public browsing and authenticated T3 access remain available
- **AND** neither browser debugging nor desktop control is exposed on a separate network listener accessible to other pods or clients

### Requirement: Durable assistant state

The assistant SHALL retain conversations, memory, schedules, the browser profile and valid authorizations in recoverable appdata. Work scheduled by the owner SHALL run while the workstation is offline.

#### Scenario: Replacement before a scheduled task
- **WHEN** Kubernetes replaces the gateway before a scheduled run and reattaches its existing claim
- **THEN** the owner can reopen the saved conversation, recall a saved fact and reuse a valid browser session
- **AND** the scheduled task runs once at its next due time without a second gateway consuming the same work

#### Scenario: Recovery evidence
- **WHEN** a backup covering the assistant completes
- **THEN** the operator can identify the uploaded volume snapshot and verify saved state on an isolated restore without delivering messages or executing scheduled work
