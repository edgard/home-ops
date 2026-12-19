# Spec Delta

## Purpose

Let the owner start coding work directly or through Hermes and continue in the same remote development environment from a paired device.

## ADDED Requirements

### Requirement: Private interactive coding

T3 Code SHALL run in Kubernetes with authenticated private HTTPS access from T3 Desktop and web clients. The owner SHALL be able to work with Codex independently of Hermes and without a running workstation server.

#### Scenario: Direct session
- **WHEN** the owner pairs Desktop over the LAN or Tailscale, selects the remote environment and starts a thread while Hermes is unavailable
- **THEN** Codex runs against the remote checkout and the owner can inspect the same thread, terminal and changes from an authorized client

#### Scenario: Unauthorized access
- **WHEN** an unpaired or revoked client attempts to inspect projects, interact with a terminal or use MCP
- **THEN** the server denies access to protected data and actions
- **AND** routine startup and access logs contain no usable pairing URLs, tokens or QR codes

### Requirement: ChatGPT-backed Codex

Interactive and delegated threads SHALL use the server's Codex CLI signed in with ChatGPT. The server SHALL have no access to the Hermes API key.

#### Scenario: Separate billing
- **WHEN** the owner runs an interactive thread and Hermes requests a delegated thread
- **THEN** both coding turns use the server's ChatGPT sign-in and only Hermes's own assistant activity uses its API project

#### Scenario: Coding access unavailable
- **WHEN** Codex needs a fresh login or reaches a plan limit
- **THEN** the owner can identify the blocked state and resume after access returns without switching to API billing or recreating the project

### Requirement: Supervised delegation

Hermes SHALL use authenticated T3 MCP access capped at Supervised to start and follow work in an explicitly selected remote project. Each independent assignment SHALL have its own thread and Git worktree.

#### Scenario: Delegated work
- **WHEN** the owner requests a coding task on a known project
- **THEN** Hermes reports the new T3 thread ID and a link when available, and can retrieve progress, pending input, completion or failure
- **AND** the task starts from the requested base or the project's remote default branch and leaves the root checkout and other worktrees unchanged

#### Scenario: Human takeover
- **WHEN** the owner opens that thread in T3 Desktop after closing the assistant client
- **THEN** the same conversation, pending requests, worktree and uncommitted changes are available without importing a session
- **AND** the owner can respond and continue directly while Hermes waits for further instructions

#### Scenario: Uncertain launch
- **WHEN** the launch response is lost or times out
- **THEN** Hermes reconciles the original request with T3 or reports the uncertainty before starting any replacement task

#### Scenario: Permission boundary
- **WHEN** an action requires owner approval or the MCP grant expires or is revoked
- **THEN** Hermes cannot bypass the approval or escalate access and reports the required user action
- **AND** the owner can still open existing work through an independently authorized T3 client

#### Scenario: Coding environment unavailable
- **WHEN** Hermes starts while T3 is unreachable or the server certificate cannot be verified
- **THEN** ordinary assistant conversations remain available and delegation reports the connection failure without weakening verification or starting work elsewhere

### Requirement: Durable development environment

The coding service SHALL retain its environment identity, projects, threads, repositories, worktrees and valid provider sessions across pod replacement. Its appdata SHALL be recoverable independently from the assistant.

#### Scenario: Replacement
- **WHEN** Kubernetes replaces the coding pod with the existing claim
- **THEN** a still-authorized client can reconnect to the same environment and continue a saved thread with its worktree and uncommitted files intact
- **AND** interrupted commands are checked before any retry and never assumed to have completed

#### Scenario: Recovery evidence
- **WHEN** a backup covering the coding service completes
- **THEN** the operator can identify the uploaded volume snapshot and verify a saved thread and matching worktree in isolation before enabling the restored service
