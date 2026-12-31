# User Guide

Aurelius Atlas is a data catalogue. A catalogue answers four questions about the data that your
organization holds: where a dataset lives, who is accountable for it, whether you can trust it, and
what breaks if you change it. This guide shows a data steward, an analyst, or a data scientist how
to answer those questions in the Aurelius Atlas webapp. It does not cover the Apache Atlas dashboard
or the REST API.

## The four questions

Each question has a page. Start with [Quick Start](quick-start.md), which signs you in and walks you
to one dataset page in about twenty minutes.

| Your question                               | Page                                        |
| ------------------------------------------- | ------------------------------------------- |
| Where is this data, and how do I find it?   | [Find data](find-data.md)                   |
| What does this record say, and who owns it? | [Understand data](understand-data.md)       |
| Can I trust this data, and why or why not?  | [Check data quality](check-data-quality.md) |
| What breaks if I change this data?          | [Follow lineage](follow-lineage.md)         |

The guide also covers the jobs around those questions: [Write quality rules](write-quality-rules.md) for
the checks the scores come from, [Change data](change-data.md) for creating, editing and deleting records,
and [Settings and Alerts](settings-and-alerts.md) for the choices on the header.

## The three ways in

You reach the catalogue one of three ways.

- The online demo: [google.aurelius-atlas.com/demo/atlas/](https://google.aurelius-atlas.com/demo/atlas/),
  with a Google account. Nothing to install.
- Your own stack: [Standalone Server](standalone-server.md) runs the whole system on your machine so
  you can try it by hand. To run it for several teams, add a tenant
  ([Add a Tenant to the Standalone Server](standalone-tenants.md)).
- Your organization's deployment: an operator installed the system for you, usually on Kubernetes
  ([Deploy to Kubernetes](deployment.md) documents that install). Sign in at the address your operator
  gives you and start at [Quick Start](quick-start.md).

!!! NOTE "The guide is in English"

    The webapp ships English and Dutch, so you can switch its language in the Settings panel. This
    guide ships in English only.

## Beyond the webapp

Other tools reach the catalogue too: a script that loads entities, a pipeline that records lineage, an AI
assistant. [Integrate with Aurelius Atlas](integrate.md) names each way in. Short answers to the first
questions people ask are in the [FAQ](faq.md).

## Support

Aurelius Atlas is made by [Aurelius Enterprise](https://aureliusenterprise.com/), in Amsterdam.

- Questions and support: [info@aureliusenterprise.com](mailto:info@aureliusenterprise.com).
- Bugs and feature requests: the
  [issue tracker](https://github.com/aureliusenterprise/aurelius-atlas/issues).
- Product news: [aureliusatlas.org](https://aureliusatlas.org).

Aurelius Atlas is licensed under the
[Elastic License 2.0](https://github.com/aureliusenterprise/aurelius-atlas/blob/main/LICENSE).
