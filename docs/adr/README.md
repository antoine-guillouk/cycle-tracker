# Architecture decision records

One file per structural decision, numbered in order. Add new ones with the `/adr` skill.

| # | Decision | Status |
|---|----------|--------|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-encrypt-client-side-and-sync-off-gcp.md) | Encrypt client-side and run the Garmin sync off-GCP | Superseded by 0009 |
| [0003](0003-distribute-the-key-by-qr-code.md) | Distribute the encryption key by QR code | Rejected |
| [0004](0004-public-opaque-blob-with-scoped-upload.md) | Store ciphertext as a public opaque blob with a scoped upload key | Rejected |
| [0005](0005-python-sync-and-typescript-domain-logic.md) | Python sync ships facts; cycle logic runs in the browser in TypeScript | Accepted |
| [0006](0006-static-pwa-with-svelte.md) | Build the front end as a static PWA with Svelte | Accepted |
| [0007](0007-laptop-sync-with-keychain-and-daily-schedule.md) | Run the sync on the laptop with Keychain tokens and a daily schedule | Accepted |
| [0008](0008-minimal-gcp-hosting-with-terraform.md) | Keep GCP to static hosting, provisioned with Terraform | Rejected |
| [0009](0009-v1-is-local-only-on-the-macbook.md) | V1 is local-only on the MacBook, with an encrypted data file | Accepted |
| [0010](0010-serve-v2-from-a-home-pi-that-holds-only-ciphertext.md) | Serve V2 from a home Raspberry Pi that holds only ciphertext | Proposed |
| [0011](0011-reach-the-pi-over-tailscale.md) | Reach the Pi over Tailscale | Proposed |
| [0012](0012-install-on-the-iphone-home-screen-without-a-service-worker.md) | Install the app on the iPhone Home Screen, without a service worker | Proposed |
