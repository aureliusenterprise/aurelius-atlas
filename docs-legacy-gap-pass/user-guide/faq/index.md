# Frequently Asked Questions

Short answers to the questions people ask first, each with the page that answers in full. Start here when you are not sure which page you need.

## Trying it

> [!NOTE]
>
> **Is there an online demo?**
>
> Yes: [google.aurelius-atlas.com/demo/atlas/](<https://google.aurelius-atlas.com/demo/atlas/>). Sign in with a Google account. To run the whole system on your own machine instead, see [Standalone Server](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/standalone-server/index.md>).

> [!NOTE]
>
> **Is Aurelius Atlas the same as Apache Atlas?**
>
> It answers the same REST API, so tools written for Apache Atlas 2.4.0 work against it, and it ships the Apache Atlas dashboards. Underneath it is a new system: a Python server on Elasticsearch alone, with its own webapp. Where it answers differently from Apache Atlas, [Deviations from Apache Atlas](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/architecture/conversion/deviations/index.md>) says so. [Components & Interfaces](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/architecture/platform/components-and-interfaces/index.md>) shows what replaced what.

> [!NOTE]
>
> **Which languages does it speak?**
>
> The webapp ships English and Dutch: switch in [Settings](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/settings-and-alerts/index.md>). Search by meaning understands both. This documentation is in English only.

> [!NOTE]
>
> **Which license does it use?**
>
> The [Elastic License 2.0](<https://github.com/aureliusenterprise/aurelius-atlas/blob/main/LICENSE>). You may use, copy, change and redistribute it. You may not offer it to others as a hosted or managed service that gives them its features, and you may not remove its license notices. The vendored Apache Atlas dashboards keep their Apache License 2.0.

## Running it

> [!NOTE]
>
> **What does it need to run?**
>
> The reference install runs on one Kubernetes node with 8 vCPUs and 32 GiB of memory. Search by meaning adds 2 to 4 GiB for the embedder, which is optional. To choose how to run it, see [Standalone Server](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/standalone-server/index.md>) for one machine, [Deploy to Kubernetes](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/deployment/index.md>) for minikube or GKE, and [Deploy to AKS](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/deployment-aks/index.md>) for Azure.

> [!NOTE]
>
> **The install fails. Where do I look?**
>
> Each install guide ends with its own troubleshooting: [Kubernetes](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/deployment/index.md#troubleshooting>) and [AKS](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/deployment-aks/index.md#troubleshooting>). A client that cannot sign in is covered in [Add a Client to a Tenant](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/tenant-clients/index.md#when-it-fails>), and an AI assistant that cannot connect in [Connect Claude](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/connect-claude/index.md#when-it-fails>).

> [!NOTE]
>
> **How do people sign in with their company account?**
>
> Keycloak sends them on to their company's sign-in. [Sign In to a Tenant with Entra ID](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/tenant-sign-in-entra-id/index.md>) sets it up for Microsoft Entra ID and names the steps for other providers.

## Using it

> [!NOTE]
>
> **How do I load my data?**
>
> Three ways, all in [Integrate with Aurelius Atlas](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/integrate/index.md>): upload a CSV file of entities, write entities through the REST API, or let a scanner register a database or a Kafka cluster. The legacy Excel data-dictionary import is not ported.

> [!NOTE]
>
> **Why can I not edit a record?**
>
> Editing needs write rights in the tenant, for example the role `steward` or `atlas`. With read rights only, the webapp shows no pencil and no plus button. [Change Data](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/change-data/index.md>) lists who may do what.

> [!NOTE]
>
> **Search does not find a record I know is there. Why?**
>
> [Find Data](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/find-data/index.md#when-nothing-comes-back>) walks through the usual causes. If a record is found but ranks too low, an administrator can tune the ranking in the admin menu's Search ranking tab.

> [!NOTE]
>
> **Where do I manage business terms?**
>
> Not in the webapp yet. The server holds the whole glossary API and a record can carry terms, but the webapp has no screen to assign them. A save leaves the terms already on a record untouched ([Change Data](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/change-data/index.md>)).

> [!NOTE]
>
> **Can an AI assistant use the catalogue?**
>
> Yes, through MCP, with your own rights. See [Connect Claude to Aurelius Atlas](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/connect-claude/index.md>).
