# Networking

How the parts reach each other. This page states what the system **requires of a network**. The development topology that satisfies those requirements, slice by slice, is in the contributor guide's [Dev Topology](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/development-environment/index.md#dev-topology>).

## Production

The production topology is the subject of the [deployment](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/delivery/deployment/index.md>) page (6.4). What the system requires of it:

- **Every path TLS with certificate verification** against the deployment's own CA ([data encryption](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/architecture/platform/security/data-encryption/index.md>)). The plaintext listeners developers see exist only in the development arrangement, as named relaxations.
- **Discovery by DNS name, with the service names present in the certificates.** Services reach each other by name, not IP. Verification uses the name in the certificate, so an address that connects can still be rejected.
- **The catalogue service reaches the store and the signal collector. Browsers reach the catalogue service** for the API and the UI, **and the identity provider** for sign-in. Nothing else needs a path: the store serves only the catalogue service, and the collector receives signals without the system calling back through it. Reaching the collector's ingest ports is not enough to write to them. The browser leg accepts only Keycloak user tokens. The service leg accepts only the shared ingest token (DD-193).

## Development and CI

The development arrangement is one compose project per infrastructure slice, each on its own network. The app's containers join the networks of the slices they use. This exercises the service-name rule above locally, exactly as a deployment must satisfy it. The published host ports, network names, and per-slice commands are in [Dev Topology](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/development-environment/index.md#dev-topology>) and each slice's README. Certificates are development material issued per project ([TLS Certificates](<https://aureliusenterprise.github.io/aurelius-atlas/dependabot-pre_commit-https--github.com-igorshubovych-markdownlint-cli-0.50.1/contributor-guide/tls-certificates/index.md>)).

> [!WARNING]
>
> **The store is reachable only by service name**
>
> Pointing a client at `localhost` or an IP address fails certificate verification, not connectivity. The store's certificate is issued for its service name. Join the slice's compose network and use the name, as the server's e2e container does.
