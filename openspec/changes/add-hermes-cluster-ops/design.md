## Context

The operator approved full cluster administration for enrolled Hermes.
Git owns authorization. Provisioning installs the client without issuing credentials.

## Goals / Non-Goals

Support repeatable enrollment and renewal with a distinct audit identity.
Exclude automatic issuance, pod access, ServiceAccount tokens and copying
the Mac's administrator kubeconfig.

## Decisions

- Bind only User `hermes-workstation` to `cluster-admin` through
  `hermes-workstation-admin` in
  `apps/workstations/hermes/manifests/hermes.clusterrolebinding.yaml`.
  Omitting certificate organizations avoids granting group memberships.
- After merge and sync, run
  `python3 apps/workstations/hermes/operator/enroll_cluster.py` on the Mac.
  Use `openssl` for a fresh key and CN-only request and `kubectl` with
  `admin@homelab` to submit and approve only that CSR. Request client auth
  from `kubernetes.io/kube-apiserver-client` for 7776000 seconds.
  Check the issued identity, key match and actual expiry before delivery.
- Send only the self-contained guest kubeconfig over verified `ssh hermes`
  stdin. Keep private material out of arguments, logs and the checkout.
  Replace only a recognized Hermes config atomically. Fail closed on
  ambiguous ownership, redirected paths or incomplete delivery.

## Risks / Trade-offs

The separate username provides attribution, with full power to read Secrets,
change workloads and create persistent access. Same-user plugins and untrusted
jobs share that risk. Keep signed-in `op` tasks on the Mac. Check guest DNS
and TLS against the service name before relying on the connection.

## Migration Plan

Verify the binding, enroll and check identity and permissions. Repeat enrollment
before the issuer's expiry or after SSD replacement. Roll back by removing the
binding in Git and verifying denial after sync. Renewal leaves older certificates
valid. Regranting the name restores their access until expiry. Investigate other
grants and persistence before restoring trust after compromise.
