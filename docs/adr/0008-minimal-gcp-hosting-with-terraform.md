# 0008. Keep GCP to static hosting, provisioned with Terraform

- **Status:** Rejected (see [0009](0009-v1-is-local-only-on-the-macbook.md)): there is no second viewer or device
- **Date:** 2026-10-01

## Context

The only available host is a GCP sandbox administered by others. It may expire or be reclaimed, and
its terms may not suit this use. The architecture (0002, 0004, 0006) needs only
static files and one blob.

## Options considered

Provisioning:
- **gcloud script plus a bucket:** fewest moving parts.
- **Terraform:** declarative and reproducible; more setup and a state file to manage.
- **Firebase Hosting:** easy HTTPS, but ties us closer to Google tooling and the sandbox project.
- **Manual console:** fast, but not reproducible.

## Decision

GCP only hosts static files and the blob (Cloud Storage, optionally behind a CDN). It is provisioned
with Terraform. Nothing else in the design depends on GCP.

## Consequences

- Easier: moving to another host means recreating a bucket and copying files; the setup is
  reproducible.
- Harder: Terraform state must be kept locally or in a bucket we control, and must never contain
  secrets.
- Open: confirm the sandbox's terms allow this use before deploying anything with real
  data. Until then, build and test locally.
- To revisit if: the sandbox goes away or its terms forbid this use.
