# Design

## Context

The running database and encrypted application data depend on the exact service values.

## Goals / Non-Goals

Adopt the per-credential naming and Password category without rotating keys, changing the personal account or introducing a new delivery mechanism.

## Decisions

Use workload-tagged Password items with the built-in password field as in Grafana's Linear mapping. Verify independent reads from all three entries before changing only the remote references. Keep the ESO target template and workload intact.

## Risks / Trade-offs

A value mismatch could break sign-in or database access. Stop on collisions or mismatched values and retain the original until fresh ESO delivery is verified.

## Migration Plan

Stage the replacements through the signed-in operator CLI. Validate the mapping and merge through the protected branch. Check that ESO and the application remain healthy before archiving the original. For rollback, restore the original item before reverting the references.
