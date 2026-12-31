# Integrate with Aurelius Atlas

Aurelius Atlas talks to other tools over HTTPS: a script that loads entities, a pipeline that records lineage, an AI assistant that answers questions about your data. This page names each way in, what it signs in as, and where its full guide is. Every way in acts in one tenant with the rights of the person or client behind it.

The examples use the install at `azure.aurelius-atlas.com`. Replace it with yours throughout.

## Pick a way in

| You want to | Way in | Signs in as | Guide |
| --- | --- | --- | --- |
| Run a loader or a service without a person | REST API | A client, with its ID and secret | [Add a Client to a Tenant](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/tenant-clients/index.md>) |
| Run a script as yourself, for example a CSV upload | REST API | You, through your browser's sign-in | [The scripts](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/tenant-clients/index.md#the-scripts>) |
| Ask an AI assistant about the catalogue, or edit it | MCP | You, through the assistant | [Connect Claude to Aurelius Atlas](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/connect-claude/index.md>) |
| Register a database or a Kafka cluster on a cadence | A scanner | The scanner's own client | [Scanner charts](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/architecture/deployment/index.md#scanner-charts-install-on-their-own>) |
| Score the data-quality rules | The quality scanner | The scanner's own client | [Check data quality](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/check-data-quality/index.md>) |

## The REST API

The server answers the Apache Atlas 2.4.0 REST API, so a tool written for Apache Atlas works against it. The webapp's own views sit beside it.

| Path | What it serves |
| --- | --- |
| `/api/atlas/v2/` | The Apache Atlas 2.4.0 API: entities, types, relationships, lineage, glossary |
| `/api/aurelius/v1/` | The Aurelius views: search, entity details, quality, type aliases, the ranking |

Every call carries a bearer token from the install's Keycloak:

```
curl -H "Authorization: Bearer $T" https://azure.aurelius-atlas.com/api/atlas/v2/types/typedefs/headers
```

The [REST API reference](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/api-reference/apps/aurelius-atlas-server-rest-api/index.md>) lists every endpoint. The Apache Atlas documentation describes the same calls. Where this server answers differently, the difference is in [Deviations from Apache Atlas](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/architecture/conversion/deviations/index.md>).

> [!NOTE]
>
> **Is there still a Kafka hook or notification topic?**
>
> No. Apache Atlas integrations could publish hook messages to Kafka and read change notifications from it. Aurelius Atlas carries no streaming plane ([DV-01](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/architecture/conversion/deviations/index.md>)): every integration is a REST call.

## Load entities from a CSV file

[`upload_entities_csv.py`](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/examples/upload_entities_csv.py>) writes one entity per row into one tenant. The columns `typeName` and `qualifiedName` are required; every other column is an attribute. A row whose `qualifiedName` exists updates that entity. You sign in as yourself and need `atlas-write` in the tenant.

```
typeName,qualifiedName,name,description
m4i_data_domain,finance,Finance,Everything about money
```

The script's own help names its options. It needs Python 3.10 or later and nothing else.

## Record lineage

Lineage is a `Process` entity, or a subtype such as `m4i_generic_process`, whose `inputs` and `outputs` name the datasets it reads and writes. Write it through `/api/atlas/v2/entity` like any other entity, from the step in your pipeline that moves the data. The webapp then draws it, and [Follow Lineage](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/follow-lineage/index.md>) shows how to read it.

> [!NOTE]
>
> **The legacy Lineage REST API is not ported**
>
> The legacy platform had a separate Lineage REST API for producers, consumers and transformations. Aurelius Atlas has no counterpart. Write the process entities through the Atlas API instead.

To read lineage from a tool, call `/api/atlas/v2/lineage/{guid}` for the graph, or the lineage-model API for the model the webapp's diagram draws:

```
curl -H "Authorization: Bearer $T" "https://azure.aurelius-atlas.com/lineage-model/?guid=<guid>&depth=3"
```

## Ask an AI assistant

The MCP front door at `https://azure.aurelius-atlas.com/mcp` lets an assistant such as Claude search the catalogue, read entities and lineage, and change records. It acts with your rights: what you cannot see or change, the assistant cannot either. [Connect Claude to Aurelius Atlas](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/connect-claude/index.md>) adds it.

## Sign in with your company account

Keycloak signs people in for every way in above. Each tenant can send its people on to their own company sign-in, for example Microsoft Entra ID. See [Sign In to a Tenant with Entra ID](<https://aureliusenterprise.github.io/aurelius-atlas/docs-legacy-gap-pass/user-guide/tenant-sign-in-entra-id/index.md>).
