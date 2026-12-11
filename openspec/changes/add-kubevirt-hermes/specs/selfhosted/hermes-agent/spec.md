# Spec Delta: selfhosted/hermes-agent

## Purpose

The Hermes Agent virtual machine as a deployed application: the gateway
process the operator interacts with, its UI and messaging access paths, model
endpoint configuration, secret delivery, and its resource budget on the single
node.

## ADDED Requirements

### Requirement: Persistent gateway process

The guest SHALL run the Hermes gateway process as a service that survives
guest restarts and keeps its state (memories, skills, session history) on the
VM's provisioned disk.

#### Scenario: Gateway survives a guest restart

- **WHEN** the guest is stopped and started again
- **THEN** the gateway resumes with its prior memories, skills, and session
  history intact

### Requirement: Messaging and UI access

The operator SHALL be able to converse with the agent through the Telegram
gateway and through the Hermes Webapp/desktop UI. Telegram access requires
egress only. The Webapp UI SHALL be reachable from the trusted network through
an internal hostname fronted by the cluster Gateway.

#### Scenario: Telegram conversation without inbound access

- **WHEN** the operator messages the configured Telegram bot
- **THEN** the agent replies using only outbound connections from the guest

#### Scenario: Webapp UI over the internal hostname

- **WHEN** a client on the trusted network opens the hermes internal hostname
- **THEN** the Hermes Webapp loads and the operator can hold a session with
  the agent

### Requirement: Model endpoint configuration

The agent SHALL use the remote Strata OpenAI-compatible endpoint as its model
provider, with the endpoint URL supplied through configuration rather than
being baked into the guest image.

#### Scenario: Agent answers from the remote endpoint

- **WHEN** the Strata endpoint at the configured LAN address is reachable
- **THEN** agent conversations are served by that endpoint

#### Scenario: Endpoint unreachable degrades visibly

- **WHEN** the Strata endpoint is unreachable
- **THEN** the agent reports the failure to the operator instead of silently
  failing or falling back to another provider

### Requirement: Secret delivery

The Telegram bot token and Strata API key SHALL be delivered to the guest
through the repository's ExternalSecrets and 1Password pattern. Secrets SHALL
not be committed to the repository or baked into the guest image.

#### Scenario: Secrets available after provisioning

- **WHEN** the guest is provisioned on a fresh cluster
- **THEN** the gateway obtains its Telegram token and Strata key from synced
  external secrets without manual injection

### Requirement: Resource budget on the single node

The guest's declared memory and vCPU limits SHALL fit within the node's
capacity alongside existing workloads and ZFS ARC, and the reservation SHALL
be explicit in the VM manifest.

#### Scenario: Budget respected under load

- **WHEN** the guest is active while existing cluster workloads run normally
- **THEN** the node reports no memory pressure caused by the guest and no
  guest-induced eviction of cluster workloads