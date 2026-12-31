# Frequently Asked Questions

Short answers to the questions people ask first, each with the page that answers in full. Start here when you
are not sure which page you need.

## Trying it

??? QUESTION "Is there an online demo?"

    Yes: [google.aurelius-atlas.com/demo/atlas/](https://google.aurelius-atlas.com/demo/atlas/). Sign in with a
    Google account. To run the whole system on your own machine instead, see
    [Standalone Server](standalone-server.md).

??? QUESTION "Is Aurelius Atlas the same as Apache Atlas?"

    It answers the same REST API, so tools written for Apache Atlas 2.4.0 work against it, and it ships the Apache
    Atlas dashboards. Underneath it is a new system: a Python server on Elasticsearch alone, with its own webapp.
    Where it answers differently from Apache Atlas, [Deviations from Apache
    Atlas](../architecture/conversion/deviations.md) says so.
    [Components & Interfaces](../architecture/platform/components-and-interfaces.md) shows what replaced what.

??? QUESTION "Which languages does it speak?"

    The webapp ships English and Dutch: switch in [Settings](settings-and-alerts.md). Search by meaning
    understands both. This documentation is in English only.

??? QUESTION "Which license does it use?"

    The [Elastic License 2.0](https://github.com/aureliusenterprise/aurelius-atlas/blob/main/LICENSE). You may
    use, copy, change and redistribute it. You may not offer it to others as a hosted or managed service that
    gives them its features, and you may not remove its license notices. The vendored Apache Atlas dashboards keep their Apache License 2.0.

## Running it

??? QUESTION "What does it need to run?"

    The reference install runs on one Kubernetes node with 8 vCPUs and 32 GiB of memory.
    Search by meaning adds 2 to 4 GiB for the embedder, which is optional. To choose how to run it, see
    [Standalone Server](standalone-server.md) for one machine, [Deploy to Kubernetes](deployment.md) for minikube
    or GKE, and [Deploy to AKS](deployment-aks.md) for Azure.

??? QUESTION "The install fails. Where do I look?"

    Each install guide ends with its own troubleshooting: [Kubernetes](deployment.md#troubleshooting) and
    [AKS](deployment-aks.md#troubleshooting). A client that cannot sign in is covered in
    [Add a Client to a Tenant](tenant-clients.md#when-it-fails), and an AI assistant that cannot connect in
    [Connect Claude](connect-claude.md#when-it-fails).

??? QUESTION "How do people sign in with their company account?"

    Keycloak sends them on to their company's sign-in. [Sign In to a Tenant with Entra
    ID](tenant-sign-in-entra-id.md) sets it up for Microsoft Entra ID and names the steps for other providers.

## Using it

??? QUESTION "How do I load my data?"

    Three ways, all in [Integrate with Aurelius Atlas](integrate.md): upload a CSV file of entities, write
    entities through the REST API, or let a scanner register a database or a Kafka cluster. The legacy Excel
    data-dictionary import is not ported.

??? QUESTION "Why can I not edit a record?"

    Editing needs write rights in the tenant, for example the role `steward` or `atlas`. With read rights only,
    the webapp shows no pencil and no plus button. [Change Data](change-data.md) lists who may do what.

??? QUESTION "Search does not find a record I know is there. Why?"

    [Find Data](find-data.md#when-nothing-comes-back) walks through the usual causes. If a record is found but
    ranks too low, an administrator can tune the ranking in the admin menu's Search ranking tab.

??? QUESTION "Where do I manage business terms?"

    Not in the webapp yet. The server holds the whole glossary API and a record can carry terms, but the webapp
    has no screen to assign them. A save leaves the terms already on a record untouched
    ([Change Data](change-data.md)).

??? QUESTION "Can an AI assistant use the catalogue?"

    Yes, through MCP, with your own rights. See [Connect Claude to Aurelius Atlas](connect-claude.md).
