## ADDED Requirements

### Requirement: Dedicated cluster administration

Enrolled Hermes SHALL use guest `kubectl` with a dedicated Kubernetes User
and default `cluster-admin` access. Provisioning SHALL NOT install credentials.

#### Scenario: GitOps reconciles access

- **WHEN** the Hermes application syncs
- **THEN** ClusterRoleBinding `hermes-workstation-admin` binds only User `hermes-workstation` to ClusterRole `cluster-admin`
- **AND** no pod or ServiceAccount receives the grant

### Requirement: Operator-controlled certificate enrollment

The Mac operator SHALL enroll and renew through a fresh client key and certificate
without transferring administrator credentials or using ServiceAccount tokens.

#### Scenario: Enroll after sync

- **WHEN** the operator runs the enrollment command with verified SSH and `admin@homelab`
- **THEN** the CSR requests 90 days from `kubernetes.io/kube-apiserver-client` with CN `hermes-workstation` and no groups in the subject
- **AND** the operator can see the issuer's actual expiry
- **AND** only the dedicated kubeconfig with embedded CA, client key and certificate travels over SSH stdin to `~/.kube/config` owned by `hermes` at mode `0600`
- **AND** context `hermes@homelab` uses `https://kubernetes.default.svc.cluster.local:443` with TLS verification

#### Scenario: Unsafe replacement

- **WHEN** the destination contains unrelated configuration or enrollment fails before installation
- **THEN** the existing configuration remains intact and no private material appears in diagnostics

#### Scenario: Renew or rebuild

- **WHEN** the operator repeats enrollment on the enrolled guest or a rebuilt SSD
- **THEN** Hermes uses fresh credentials and recovery archives contain no kubeconfig or private key

#### Scenario: Withdraw and restore authorization

- **WHEN** GitOps removes the binding and there are no other grants
- **THEN** administrative checks fail even with a valid Hermes certificate
- **AND** the runbook warns that renewal leaves old certificates valid and rebinding the username restores access for all unexpired copies
