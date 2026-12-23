# 21.7 Plan

The steps, in the order they land. Each names the rules it proves.

1. **Settings** (MCP-44): `resource_urls: list[HttpUrl]` in `settings.py`, empty by default, `https` only.
2. **Resource selection** (MCP-42): a pure function that picks the configured URL whose host is the
   request's `Host`, else the first; and one that turns a resource URL into its RFC 9728 metadata URL.
3. **Metadata route** (MCP-41, MCP-45): a FastMCP custom route on `/.well-known/oauth-protected-resource`,
   outside the gate as `/liveness` is; `404` while no URL is configured.
4. **Challenge** (MCP-43): `BearerGate` adds `resource_metadata` and `scope` to its `401` challenge when
   URLs are configured; the `503` and the bare challenge without URLs stay as they are.
5. **Unit tests** for 1–4, each naming its function and rule.
6. **MCP chart** (MCP-47): `resourceUrls` in `apps/aurelius-atlas-mcp/helm/values.yaml`, rendered into
   `AURELIUS_ATLAS_MCP_RESOURCE_URLS`, derived from the umbrella's `global.domain` and
   `global.hosts`, the apex URL first.
7. **Webapp nginx** (MCP-46): `location = /.well-known/oauth-protected-resource/mcp` in
   `nginx.conf.template`, proxying to the MCP upstream's metadata path.
8. **Standalone stack** (MCP-46, MCP-47): the MCP piece's `RESOURCE_URLS`, and the gateway's location.
9. **Dedicated host** (MCP-48): a render test that 21.4's route carries the metadata path.
10. **Realm client** (MCP-49): `aurelius-mcp` in the production and standalone realm files; render tests.
11. **Existing realms** (MCP-51): `docs/user-guide/examples/add_mcp_client.py`.
12. **Guide** (MCP-52): `docs/user-guide/connect-claude.md` and its `mkdocs.yaml` entry; the MCP README
    and AGENTS.md.
13. **Verify**: level 0 (lint, pyright, unit and chart tests), level 2 (`nx e2e aurelius-atlas-mcp`).
14. **Deploy** to AKS, create the client with step 11's script, connect the Claude app (MCP-50).
