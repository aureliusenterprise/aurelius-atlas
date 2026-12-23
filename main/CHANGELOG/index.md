## 0.1.0-rc.17 (2026-12-23)

### 🚀 Features

- **mcp:** serve MCP endpoint at root ([\#574](<https://github.com/aureliusenterprise/aurelius-atlas/pull/574>))
- **mcp:** 21.7 an MCP client finds where to sign in ([\#577](<https://github.com/aureliusenterprise/aurelius-atlas/pull/577>))
- **mcp:** add OAuth protected-resource discovery ([\#579](<https://github.com/aureliusenterprise/aurelius-atlas/pull/579>))

### 🩹 Fixes

- **keycloak:** keep kc.sh JVM defaults and size the heap to its use ([\#576](<https://github.com/aureliusenterprise/aurelius-atlas/pull/576>))

## 0.1.0-rc.16 (2026-12-22)

### 🩹 Fixes

- **ci:** retry Helm network operations ([\#575](<https://github.com/aureliusenterprise/aurelius-atlas/pull/575>))

## 0.1.0-rc.15 (2026-12-22)

### 🚀 Features

- the governance rule editor (7.68, 12.10, EDT-41..45, GQ-01, QRE-06..08, DD-1018..1020) ([\#549](<https://github.com/aureliusenterprise/aurelius-atlas/pull/549>))
- search by meaning on a cluster: the embedder chart, and a configurable starting search mode (10.23) ([\#564](<https://github.com/aureliusenterprise/aurelius-atlas/pull/564>))
- implement type aliases across Atlas workspace ([\#569](<https://github.com/aureliusenterprise/aurelius-atlas/pull/569>))
- **core:** the search door holds the catalogue's m4i\_ types only (16.7, AVR-14, DD-1031) ([\#559](<https://github.com/aureliusenterprise/aurelius-atlas/pull/559>))
- **core:** the search door finds a part of a word in a name (16.8, AVR-15, DD-1032) ([\#562](<https://github.com/aureliusenterprise/aurelius-atlas/pull/562>))
- **core,data,webapp,helm,docs:** a data entity uses other data entities (18.9, EUS-01..10, DD-997..1001, DV-211) ([\#543](<https://github.com/aureliusenterprise/aurelius-atlas/pull/543>))
- **helm:** the namespace denies egress too (10.19, CHT-153..159, DD-966..969) ([\#522](<https://github.com/aureliusenterprise/aurelius-atlas/pull/522>))
- **helm:** the ingress allow-lists track the stock umbrella call graph (10.20, CHT-160, DD-970) ([\#523](<https://github.com/aureliusenterprise/aurelius-atlas/pull/523>))
- **keycloak:** a tenant signs in with Entra ID, and Keycloak reaches the providers it brokers (10.22, CHT-172..174, DD-1028) ([\#551](<https://github.com/aureliusenterprise/aurelius-atlas/pull/551>))
- **server:** the docs site publishes the REST API as OpenAPI (0.7, OAS-01..04, DD-1029) ([\#554](<https://github.com/aureliusenterprise/aurelius-atlas/pull/554>))
- **webapp:** the type facet offers the aliases a catalogue carries (7.63, VSR-11..13, SDX-12..14, DD-971..974) ([\#528](<https://github.com/aureliusenterprise/aurelius-atlas/pull/528>))
- **webapp:** the entity editor opens in a modal, not a drawer (7.64, UIC-45/46, DD-985..987) ([\#541](<https://github.com/aureliusenterprise/aurelius-atlas/pull/541>))
- **webapp:** admins create, rename, and delete classifications (7.66) ([\#544](<https://github.com/aureliusenterprise/aurelius-atlas/pull/544>))
- **webapp:** editor fields ride a static order, side by side (7.67, EDT-03/13/39/40, DD-1014..1017) ([\#548](<https://github.com/aureliusenterprise/aurelius-atlas/pull/548>))
- **webapp:** editor pickers match the mockups' order and plain pills (7.69, EDT-13/14/33/34, UIC-46, DD-1022..1027) ([\#550](<https://github.com/aureliusenterprise/aurelius-atlas/pull/550>))
- **webapp:** an Admin menu left of the settings gear holds Classifications (7.70, ADN-01..05, DD-1030) ([\#557](<https://github.com/aureliusenterprise/aurelius-atlas/pull/557>))

### 🩹 Fixes

- resolve all pentest findings (9 issues) ([\#553](<https://github.com/aureliusenterprise/aurelius-atlas/pull/553>))
- the 20 audit findings (WP-01..WP-20) as one pass ([\#556](<https://github.com/aureliusenterprise/aurelius-atlas/pull/556>))
- adjust typos in Dutch localization strings ([\#565](<https://github.com/aureliusenterprise/aurelius-atlas/pull/565>))
- **aux:** address auxiliary service review findings ([\#567](<https://github.com/aureliusenterprise/aurelius-atlas/pull/567>))
- **core:** drop \_id sort from type alias list query ([\#572](<https://github.com/aureliusenterprise/aurelius-atlas/pull/572>))
- **helm:** deploy-aks.sh upgrades a changed checkout chart; propose ADR 074 ([\#524](<https://github.com/aureliusenterprise/aurelius-atlas/pull/524>))
- **helm:** deploy-aks.sh refuses a Helm older than 3.13 ([\#560](<https://github.com/aureliusenterprise/aurelius-atlas/pull/560>))
- **sonar:** close the BLOCKER issues (WP-2) ([\#533](<https://github.com/aureliusenterprise/aurelius-atlas/pull/533>))
- **sonar:** use \\d with re.ASCII in the ported Java parsers (WP-6) ([\#534](<https://github.com/aureliusenterprise/aurelius-atlas/pull/534>))
- **sonar:** clear all 68 S7503 sites via protocol bases and seam reasons (WP-4) ([\#535](<https://github.com/aureliusenterprise/aurelius-atlas/pull/535>))
- **sonar:** hoist support calls out of pytest.raises blocks (WP-3) ([\#536](<https://github.com/aureliusenterprise/aurelius-atlas/pull/536>))
- **sonar:** split complex functions into named helpers (WP-5) ([\#537](<https://github.com/aureliusenterprise/aurelius-atlas/pull/537>))
- **sonar:** fix the small SonarQube rules (WP-7) ([\#538](<https://github.com/aureliusenterprise/aurelius-atlas/pull/538>))
- **sonar:** floor certifi in the three scanned images (WP-1) ([\#539](<https://github.com/aureliusenterprise/aurelius-atlas/pull/539>))
- **webapp:** one sign-in navigation per load; firefox e2e green ([\#555](<https://github.com/aureliusenterprise/aurelius-atlas/pull/555>))
- **webapp:** the 20 review findings (WR-01..WR-20) as one pass ([\#563](<https://github.com/aureliusenterprise/aurelius-atlas/pull/563>))
- **webapp:** use grey relationship pills in the editor picker ([\#573](<https://github.com/aureliusenterprise/aurelius-atlas/pull/573>))

## 0.1.0-rc.14 (2026-12-04)

### 🚀 Features

- deploy on AKS, the Keycloak theme on the cluster (10.18), tenants on Kubernetes (15.8c) ([\#519](<https://github.com/aureliusenterprise/aurelius-atlas/pull/519>))
- **helm:** the MCP front door answers on its own host (21.4, MCP-33..37, DD-960, DD-961) ([\#518](<https://github.com/aureliusenterprise/aurelius-atlas/pull/518>))
- **mcp:** liveness answers 200 so the edge can probe it (MCP-38, DD-962) ([\#520](<https://github.com/aureliusenterprise/aurelius-atlas/pull/520>))

## 0.1.0-rc.13 (2026-12-03)

### 🚀 Features

- the History tab keeps its promises (7.59, HST-16..HST-18, DD-950..DD-952, DV-209) ([\#515](<https://github.com/aureliusenterprise/aurelius-atlas/pull/515>))
- the results sidebar keeps its filters and hides internal types (7.60, SDX-10/SDX-11, DD-953/DD-954, DV-210) ([\#516](<https://github.com/aureliusenterprise/aurelius-atlas/pull/516>))
- **ci:** unreviewed code never reaches the age key (23.1) ([\#511](<https://github.com/aureliusenterprise/aurelius-atlas/pull/511>))
- **helm:** the Keycloak database is dumped daily (10.16, CHT-137..143, DD-936/DD-937) ([\#508](<https://github.com/aureliusenterprise/aurelius-atlas/pull/508>))
- **helm:** the Keycloak dump restores and its people sign in (10.17, CHT-146..148, DD-940..942) ([\#510](<https://github.com/aureliusenterprise/aurelius-atlas/pull/510>))
- **mcp:** the catalogue answers agents through MCP (21.1) ([\#490](<https://github.com/aureliusenterprise/aurelius-atlas/pull/490>))
- **server:** passwords from a file and the samples in the image (15.8b, TKS-05..07, DD-728, DD-729) ([\#499](<https://github.com/aureliusenterprise/aurelius-atlas/pull/499>))
- **webapp:** the view cache has an owner and a sign-out clear (22.3) ([\#502](<https://github.com/aureliusenterprise/aurelius-atlas/pull/502>))
- **webapp:** the details page owns the lineage read (22.4, LGY-01..07, DD-921..926) ([\#503](<https://github.com/aureliusenterprise/aurelius-atlas/pull/503>))
- **webapp:** the persistence seam stays the only preference writer (22.5, THM-01..03, DD-927..929) ([\#504](<https://github.com/aureliusenterprise/aurelius-atlas/pull/504>))
- **webapp:** one name for a store, and a gate that can see one (22.6, NMG-01..03, DD-930..933) ([\#505](<https://github.com/aureliusenterprise/aurelius-atlas/pull/505>))
- **webapp:** a store's class carries the file's name (22.7, SYM-01..02, DD-934) ([\#506](<https://github.com/aureliusenterprise/aurelius-atlas/pull/506>))
- **webapp:** a class declares its members in one order (22.8, ORD-01..04, DD-935) ([\#507](<https://github.com/aureliusenterprise/aurelius-atlas/pull/507>))
- **webapp:** the details screen opens tidy (7.58, DET-67..DET-69, DD-948/DD-949/DD-955) ([\#514](<https://github.com/aureliusenterprise/aurelius-atlas/pull/514>))
- **webapp:** History restore follows one rule (7.62, HST-11/HST-19, DD-956..DD-959) ([\#517](<https://github.com/aureliusenterprise/aurelius-atlas/pull/517>))

### 🩹 Fixes

- **helm:** the GKE overlay keeps Keycloak dumps off the SSD tier (10.16, CHT-141, DD-939) ([\#509](<https://github.com/aureliusenterprise/aurelius-atlas/pull/509>))
- **helm:** managed-Gateway LB ranges need an ipBlock peer on the edge (atlas-dev 503) ([\#513](<https://github.com/aureliusenterprise/aurelius-atlas/pull/513>))
- **realm:** the chart realm defines every client scope it names (15.8a, TKS-01, TKS-03, DD-731) ([\#496](<https://github.com/aureliusenterprise/aurelius-atlas/pull/496>))
- **webapp:** the layout dispatch retries a failed typedef read (22.1, TYP-01..04, DD-904..906) ([\#500](<https://github.com/aureliusenterprise/aurelius-atlas/pull/500>))

## 0.1.0-rc.12 (2026-11-26)

### 🚀 Features

- **core,model,server,data-access,ui,webapp,docs:** the rules box shows each rule's score (16.5j, 7.25e) ([\#463](<https://github.com/aureliusenterprise/aurelius-atlas/pull/463>))
- **core,model,server,data-access,webapp,docs:** the cards and the box carry governance verdicts; the unread corpus rules retire (16.5h, 7.25a, 12.7g, ASG-08, AVS-11, VDR-13, VCF-19/VCF-20, DET-44..48, DV-198, DV-200, DD-838/DD-840/DD-844) ([\#458](<https://github.com/aureliusenterprise/aurelius-atlas/pull/458>))
- **core,model,server,data-access,webapp,docs:** the rule's verdicts door and its details page (16.5i, 7.25b, ASG-09, AVS-12, VDR-14, VDR-15, DET-50..55, DV-201, DD-845..850, ADR 071) ([\#459](<https://github.com/aureliusenterprise/aurelius-atlas/pull/459>))
- **core,model,server,ui,webapp,docs:** the details header marks propagated tags and names their sources (16.5b, VDR-12, DV-197, DD-834/DD-835) ([\#457](<https://github.com/aureliusenterprise/aurelius-atlas/pull/457>))
- **data,core,docs:** the demo corpus ships per-field quality scores (12.9, DD-858/DD-859, DV-206) ([\#461](<https://github.com/aureliusenterprise/aurelius-atlas/pull/461>))
- **webapp:** the Documentation link follows the deployment's docs site (SHC-03, DD-886) ([\#489](<https://github.com/aureliusenterprise/aurelius-atlas/pull/489>))
- **webapp,docs:** the data-quality scores on the seven catalogue layouts (7.25c) ([\#460](<https://github.com/aureliusenterprise/aurelius-atlas/pull/460>))
- **webapp,docs:** the score block on every card and the scored dimensions only (7.25d) ([\#462](<https://github.com/aureliusenterprise/aurelius-atlas/pull/462>))

### 🩹 Fixes

- **charts:** data2model verifies the webapp's audience ([\#456](<https://github.com/aureliusenterprise/aurelius-atlas/pull/456>))
- **webapp:** build the OTel module against auto/configure (DD-876) ([\#474](<https://github.com/aureliusenterprise/aurelius-atlas/pull/474>))
- **webapp:** the tag scenarios re-mint the token their waits outlive ([\#483](<https://github.com/aureliusenterprise/aurelius-atlas/pull/483>))
- **webapp:** the Explore buttons browse the Aurelius types the catalogue holds ([\#485](<https://github.com/aureliusenterprise/aurelius-atlas/pull/485>))
- **webapp:** the moved details boxes keep their block spacing (7.50-7.52, DD-885) ([\#488](<https://github.com/aureliusenterprise/aurelius-atlas/pull/488>))

## 0.1.0-rc.11 (2026-11-23)

### 🚀 Features

- **core,data,webapp,docs:** the data attribute states its tags only as classifications (18.6, ACA-01..05, DD-829) ([\#453](<https://github.com/aureliusenterprise/aurelius-atlas/pull/453>))
- **core,data,webapp,docs:** the field states its optional flag as a boolean (18.7, FFB-01..05, DD-830) ([\#454](<https://github.com/aureliusenterprise/aurelius-atlas/pull/454>))
- **core,data,webapp,docs:** the catalogue ships one prose attribute (18.8, SPA-01..07, DD-832/DD-833) ([\#455](<https://github.com/aureliusenterprise/aurelius-atlas/pull/455>))
- **kafka:** the scanner's tree carries its badge alias (13.1a, KSA-01..03, DD-826) ([\#450](<https://github.com/aureliusenterprise/aurelius-atlas/pull/450>))
- **webapp:** the editor builds no term-assignment picker (7.41, EDT-36, DD-828, DV-193) ([\#452](<https://github.com/aureliusenterprise/aurelius-atlas/pull/452>))

### 🩹 Fixes

- **realm:** the prod realm names its account pair (IRT-06, SHC-10) ([\#449](<https://github.com/aureliusenterprise/aurelius-atlas/pull/449>))
- **ui:** the table header sorts back to unsorted and points the right way (7.2, UIC-05, DD-827) ([\#451](<https://github.com/aureliusenterprise/aurelius-atlas/pull/451>))

## 0.1.0-rc.10 (2026-11-22)

### 🚀 Features

- a hierarchy child holds one parent, chosen from two (18.2, 18.3) ([\#418](<https://github.com/aureliusenterprise/aurelius-atlas/pull/418>))
- **12.7f:** the verdicts per tenant: a tenant's rules read with the caller's token (VET-01..05, DD-820) ([\#436](<https://github.com/aureliusenterprise/aurelius-atlas/pull/436>))
- **15.10:** the tenant's dashboards in the webapp's account menu, for stewards, administrators and trusted operators (TDL-01..11) ([\#425](<https://github.com/aureliusenterprise/aurelius-atlas/pull/425>))
- **15.7:** add a tenant with its people by command (TAD-01..13, DD-701, DD-702) ([\#399](<https://github.com/aureliusenterprise/aurelius-atlas/pull/399>))
- **15.9:** Grafana per tenant, kept by the tenant command (TGF-01..14) ([\#415](<https://github.com/aureliusenterprise/aurelius-atlas/pull/415>))
- **app-search:** the breadcrumb is there when the page reloads after a save (ASU-07, ASU-08) ([\#392](<https://github.com/aureliusenterprise/aurelius-atlas/pull/392>))
- **core,data,webapp,docs:** a parent-side save refuses a held child, or moves it with the flag (18.4, RPS-01..08) ([\#420](<https://github.com/aureliusenterprise/aurelius-atlas/pull/420>))
- **core,data,webapp,docs:** a dataset picks a collection or a parent dataset (18.5, DCP-01..09) ([\#422](<https://github.com/aureliusenterprise/aurelius-atlas/pull/422>))
- **core,server:** one owner for the shared classification and parent rules (19.3, RUL-01..06) ([\#429](<https://github.com/aureliusenterprise/aurelius-atlas/pull/429>))
- **core,server,tests:** a store the write path can be tested against (19.2, WRS-01..09) ([\#428](<https://github.com/aureliusenterprise/aurelius-atlas/pull/428>))
- **core,store-es,tests,docs:** one query semantics for the store and its fakes (19.1, QRY-01..06) ([\#427](<https://github.com/aureliusenterprise/aurelius-atlas/pull/427>))
- **core,tests:** the document modules split by job and the engine splits into three (19.4, EDS-01..05) ([\#430](<https://github.com/aureliusenterprise/aurelius-atlas/pull/430>))
- **docker:** one browser host and shipped certificates (17.2) ([\#393](<https://github.com/aureliusenterprise/aurelius-atlas/pull/393>))
- **docker:** ship the standalone release bundle (17.3) ([\#396](<https://github.com/aureliusenterprise/aurelius-atlas/pull/396>))
- **docker:** simplify the standalone stack to Docker Compose (17.4) ([\#397](<https://github.com/aureliusenterprise/aurelius-atlas/pull/397>))
- **helm:** ship an aurelius-atlas-admin service client for API admin calls ([1d40b06092](<https://github.com/aureliusenterprise/aurelius-atlas/commit/1d40b06092>))
- **helm,docs:** each browser surface answers on its own hostname (ADR 069) ([\#447](<https://github.com/aureliusenterprise/aurelius-atlas/pull/447>))
- **infra:** move the slices to infra/ and finish the stack's root pieces ([\#387](<https://github.com/aureliusenterprise/aurelius-atlas/pull/387>))
- **observability:** scrape Keycloak's metrics so its dashboard panels fill ([3e8166a7c2](<https://github.com/aureliusenterprise/aurelius-atlas/commit/3e8166a7c2>))
- **server-client,server:** the e2e suites ride the typed client (20.1, CLV-01..04, CLW-13, ECL-01..02) ([\#434](<https://github.com/aureliusenterprise/aurelius-atlas/pull/434>))
- **standalone:** the realm seeds the operator; each tenant's users come with their tenant (DD-700) ([\#398](<https://github.com/aureliusenterprise/aurelius-atlas/pull/398>))
- **webapp:** Keycloak's account page speaks the webapp's language (SHC-10, SWA-05, DD-665) ([\#386](<https://github.com/aureliusenterprise/aurelius-atlas/pull/386>))
- **webapp:** the footer's year and version leave the config (7.34, DD-725/DD-726) ([\#411](<https://github.com/aureliusenterprise/aurelius-atlas/pull/411>))
- **webapp:** the editor reports its own outcome (19.6, WFE-01..06) ([\#432](<https://github.com/aureliusenterprise/aurelius-atlas/pull/432>))
- **webapp:** the editor drawer shows its edit history (7.35, HST-01..07) ([\#437](<https://github.com/aureliusenterprise/aurelius-atlas/pull/437>))
- **webapp:** the History tab scrolls to the entity's older events (7.36) ([\#441](<https://github.com/aureliusenterprise/aurelius-atlas/pull/441>))
- **webapp:** an audit row opens to the changes it made (7.37, HST-10, DD-821) ([\#442](<https://github.com/aureliusenterprise/aurelius-atlas/pull/442>))
- **webapp:** a change list puts an attribute back (7.38, HST-11, DD-822) ([\#443](<https://github.com/aureliusenterprise/aurelius-atlas/pull/443>))
- **webapp:** a change list reads as a table (7.39, HST-12, DD-823) ([\#444](<https://github.com/aureliusenterprise/aurelius-atlas/pull/444>))
- **webapp:** a change list words a prose change (7.40, HST-15, HST-16, DD-825) ([\#445](<https://github.com/aureliusenterprise/aurelius-atlas/pull/445>))
- ⚠️ **webapp,core:** the card badge and every editor label are localized (18.1, 7.33) ([\#410](<https://github.com/aureliusenterprise/aurelius-atlas/pull/410>))
- **webapp,ui:** a relationship row prints the card's fields (7.31, 7.32, DD-711..714) ([\#409](<https://github.com/aureliusenterprise/aurelius-atlas/pull/409>))

### 🩹 Fixes

- resolve the SonarQube findings across server, core and webapp ([\#435](<https://github.com/aureliusenterprise/aurelius-atlas/pull/435>))
- **15.9:** pin Grafana to 13.3; a tenant removal survives a refused organization delete (TGF-15, DD-765) ([\#423](<https://github.com/aureliusenterprise/aurelius-atlas/pull/423>))
- **core:** sort the audit listing in Elasticsearch, on folded keys (3.5, AUD-07, DD-710) ([\#407](<https://github.com/aureliusenterprise/aurelius-atlas/pull/407>))
- **core:** a search page reads its headers over one shared reading (4.1, DD-709) ([\#405](<https://github.com/aureliusenterprise/aurelius-atlas/pull/405>))
- **core:** a propagation tell records nothing on a deleted entity (3.5, CAU-05, CAU-06, DD-818) ([\#439](<https://github.com/aureliusenterprise/aurelius-atlas/pull/439>))
- **realm:** the webapp's tokens carry the operator realm role (RLM-10, DD-770) ([\#426](<https://github.com/aureliusenterprise/aurelius-atlas/pull/426>))
- **realm:** the prod realm carries the validate-entity client (CHT-113) ([\#446](<https://github.com/aureliusenterprise/aurelius-atlas/pull/446>))
- **search:** a deep page answers 400 and a refused verdict write fails its round (DD-704, DD-705) ([\#401](<https://github.com/aureliusenterprise/aurelius-atlas/pull/401>))
- **server:** an upload past a limit answers a clean 413 (9.2, DD-708) ([\#404](<https://github.com/aureliusenterprise/aurelius-atlas/pull/404>))
- **standalone:** Account security opens the user's account page, in the Aurelius look ([\#384](<https://github.com/aureliusenterprise/aurelius-atlas/pull/384>))
- **trace:** report the gaps the checker was meant to find (0.3, DD-701..703) ([\#400](<https://github.com/aureliusenterprise/aurelius-atlas/pull/400>))
- **webapp:** the editor seeds a non-text attribute as empty text (EDT-02) ([\#391](<https://github.com/aureliusenterprise/aurelius-atlas/pull/391>))
- **webapp:** the Properties table shows the entity's own relationship attributes (16.5b, DET-11, DD-732) ([\#413](<https://github.com/aureliusenterprise/aurelius-atlas/pull/413>))
- **webapp:** sign the user in again when a session expires mid-page (7.15, DD-706) ([\#402](<https://github.com/aureliusenterprise/aurelius-atlas/pull/402>))
- **webapp:** default the nginx trust root to the chart's own Certificate (10.3, DD-707) ([\#403](<https://github.com/aureliusenterprise/aurelius-atlas/pull/403>))
- **webapp:** the image build checks its two nginx stages agree; CI pulls its bases (DD-766) ([\#424](<https://github.com/aureliusenterprise/aurelius-atlas/pull/424>))
- **webapp:** the History tab clears its rows before a re-read (7.35, HST-05, HST-06, DD-819) ([\#440](<https://github.com/aureliusenterprise/aurelius-atlas/pull/440>))
- **webapp,ui,styles:** the dark navbar takes the page's near-black (7.11, 7.12, DD-734/DD-735) ([\#416](<https://github.com/aureliusenterprise/aurelius-atlas/pull/416>))

### ⚠️ Breaking Changes

- **webapp,core:** the card badge and every editor label are localized (18.1, 7.33) ([\#410](<https://github.com/aureliusenterprise/aurelius-atlas/pull/410>))

## 0.1.0-rc.9 (2026-11-16)

### 🩹 Fixes

- **helm:** mount the Keycloak Postgres volume with fsGroupChangePolicy OnRootMismatch ([721cfd5b4](<https://github.com/aureliusenterprise/aurelius-atlas/commit/721cfd5b4>))

## 0.1.0-rc.8 (2026-11-16)

### 🚀 Features

- **helm:** move the observability mesh onto internal TLS ([a6f898272](<https://github.com/aureliusenterprise/aurelius-atlas/commit/a6f898272>))
- **helm:** read the browser hosts by role and gate the sign-ins ([5d23b0650](<https://github.com/aureliusenterprise/aurelius-atlas/commit/5d23b0650>))

## 0.1.0-rc.7 (2026-11-16)

### 🚀 Features

- **helm:** sync the backend CA with a trust-manager Bundle ([63172ad68](<https://github.com/aureliusenterprise/aurelius-atlas/commit/63172ad68>))

## 0.1.0-rc.6 (2026-11-16)

### 🩹 Fixes

- **ci:** serialise the cosign attest and sign targets ([a2bec7437](<https://github.com/aureliusenterprise/aurelius-atlas/commit/a2bec7437>))

## 0.1.0-rc.5 (2026-11-16)

### 🩹 Fixes

- **helm:** ca-sync reads its CA Secret; version-free volumeClaimTemplates ([196410cca](<https://github.com/aureliusenterprise/aurelius-atlas/commit/196410cca>))

## 0.1.0-rc.4 (2026-11-16)

### 🚀 Features

- **helm:** split edge trust, backend-CA ConfigMap, HTTPS health checks (10.13) ([4fd97adf7](<https://github.com/aureliusenterprise/aurelius-atlas/commit/4fd97adf7>))

## 0.1.0-rc.3 (2026-11-16)

### 🩹 Fixes

- **publish:** helm-publish packages into a private temp dir and pushes the exact name ([5b46c2f32](<https://github.com/aureliusenterprise/aurelius-atlas/commit/5b46c2f32>))

## 0.1.0-rc.2 (2026-11-16)

### 🩹 Fixes

- **publish:** run cosign verifies serially; chart verify names its flag right ([9d6e2e51b](<https://github.com/aureliusenterprise/aurelius-atlas/commit/9d6e2e51b>))

## 0.1.0-rc.1 (2026-11-16)

### 🚀 Features

- webapp shell, aux APIs, client libraries, and failure hardening ([\#143](<https://github.com/aureliusenterprise/aurelius-atlas/pull/143>))
- search cost and client-IP trust (ENS-11, SRV-09/10, DD-237/238, DV-87) ([\#155](<https://github.com/aureliusenterprise/aurelius-atlas/pull/155>))
- **12.7a:** scope the governance verdicts to the draft's type (VEV-07/08, DD-631..633) ([\#370](<https://github.com/aureliusenterprise/aurelius-atlas/pull/370>))
- **16.5f:** role-labelled people on the rich cards ([\#366](<https://github.com/aureliusenterprise/aurelius-atlas/pull/366>))
- **16.5g:** draw no trail when the entity has no stored parent (VDR-11, DD-630) ([\#367](<https://github.com/aureliusenterprise/aurelius-atlas/pull/367>))
- **api:** REST requests are models with GUID shape rules (DV-161, DV-162) ([\#337](<https://github.com/aureliusenterprise/aurelius-atlas/pull/337>))
- **api:** 8.23 aux API OpenAPI contracts (AUX-06/07, DD-557..559) ([\#338](<https://github.com/aureliusenterprise/aurelius-atlas/pull/338>))
- **aurelius-atlas-server:** open the view family's search and read doors ([\#358](<https://github.com/aureliusenterprise/aurelius-atlas/pull/358>))
- **aurelius-atlas-server:** open the view family's mutation door ([\#359](<https://github.com/aureliusenterprise/aurelius-atlas/pull/359>))
- **aurelius-atlas-server:** open the view family's semantic door ([\#360](<https://github.com/aureliusenterprise/aurelius-atlas/pull/360>))
- **aurelius-atlas-webapp:** 16.5b the details screen on the read door ([\#362](<https://github.com/aureliusenterprise/aurelius-atlas/pull/362>))
- **aurelius-atlas-webapp:** 16.5c the editor on the mutation door ([\#363](<https://github.com/aureliusenterprise/aurelius-atlas/pull/363>))
- **aurelius-atlas-webapp:** 16.5d one rich card on both screens ([\#364](<https://github.com/aureliusenterprise/aurelius-atlas/pull/364>))
- **aurelius-atlas-webapp:** filter the details card sections through the funnel ([\#368](<https://github.com/aureliusenterprise/aurelius-atlas/pull/368>))
- **charts:** 10.x deployment charts (whole chart track, supersedes stack \#193) ([\#205](<https://github.com/aureliusenterprise/aurelius-atlas/pull/205>), [\#193](<https://github.com/aureliusenterprise/aurelius-atlas/issues/193>))
- **ci:** publish dev container image with smoke gate for CI parity ([\#149](<https://github.com/aureliusenterprise/aurelius-atlas/pull/149>))
- **ci:** run the CI pipeline inside the dev container image ([\#150](<https://github.com/aureliusenterprise/aurelius-atlas/pull/150>))
- **client:** 8.24/8.25 client route coverage (DD-560..562) ([\#339](<https://github.com/aureliusenterprise/aurelius-atlas/pull/339>))
- **clients:** the search API client on both sides of the wire (CL-13, APC-11, DD-217) ([\#151](<https://github.com/aureliusenterprise/aurelius-atlas/pull/151>))
- **core:** 1.4 typedef store ([\#89](<https://github.com/aureliusenterprise/aurelius-atlas/pull/89>))
- **core:** 1.5 built-in models and patches ([\#90](<https://github.com/aureliusenterprise/aurelius-atlas/pull/90>))
- **core:** 2.2 entity store ([\#111](<https://github.com/aureliusenterprise/aurelius-atlas/pull/111>))
- **core:** 3.1b relationship attributes ([\#116](<https://github.com/aureliusenterprise/aurelius-atlas/pull/116>))
- **core:** 3.2 ownership cascades ([\#117](<https://github.com/aureliusenterprise/aurelius-atlas/pull/117>))
- **core:** 3.3a direct classifications ([\#118](<https://github.com/aureliusenterprise/aurelius-atlas/pull/118>))
- **core:** 3.3b bulk classifications ([\#120](<https://github.com/aureliusenterprise/aurelius-atlas/pull/120>))
- **core:** 3.4a classification propagation ([\#122](<https://github.com/aureliusenterprise/aurelius-atlas/pull/122>))
- **core:** 3.4b propagation tasks ([\#125](<https://github.com/aureliusenterprise/aurelius-atlas/pull/125>))
- **core:** 3.5a entity audit ([\#127](<https://github.com/aureliusenterprise/aurelius-atlas/pull/127>))
- **core:** 3.5b classification audit ([\#136](<https://github.com/aureliusenterprise/aurelius-atlas/pull/136>))
- **core:** 4.1a entity search ([\#140](<https://github.com/aureliusenterprise/aurelius-atlas/pull/140>))
- **core:** 4.1b classification search ([\#142](<https://github.com/aureliusenterprise/aurelius-atlas/pull/142>))
- **core:** 4.2a free text ([\#145](<https://github.com/aureliusenterprise/aurelius-atlas/pull/145>))
- **core:** 4.2b quick search and suggestions ([\#146](<https://github.com/aureliusenterprise/aurelius-atlas/pull/146>))
- **core:** 4.4a DSL search of entities ([\#164](<https://github.com/aureliusenterprise/aurelius-atlas/pull/164>))
- **core:** 4.4b DSL projections and traversals ([\#165](<https://github.com/aureliusenterprise/aurelius-atlas/pull/165>))
- **core:** 5.1 lineage ([\#167](<https://github.com/aureliusenterprise/aurelius-atlas/pull/167>))
- **core:** 5.2a glossaries and categories ([\#168](<https://github.com/aureliusenterprise/aurelius-atlas/pull/168>))
- **core:** 5.2b glossary terms ([\#180](<https://github.com/aureliusenterprise/aurelius-atlas/pull/180>))
- **core:** 5.2c term assignment ([\#181](<https://github.com/aureliusenterprise/aurelius-atlas/pull/181>))
- **core:** 5.2d glossary import ([\#185](<https://github.com/aureliusenterprise/aurelius-atlas/pull/185>))
- **core:** 4.5 saved searches and user profile ([\#194](<https://github.com/aureliusenterprise/aurelius-atlas/pull/194>))
- **core:** 6.3b1 import mode of the entity writer ([\#230](<https://github.com/aureliusenterprise/aurelius-atlas/pull/230>))
- **core:** 6.3c1 import transforms ([\#232](<https://github.com/aureliusenterprise/aurelius-atlas/pull/232>))
- **core:** 1.5b the m4i data dictionary types at start-up ([\#274](<https://github.com/aureliusenterprise/aurelius-atlas/pull/274>))
- **core:** 11.3 entity vectors, embedded in the background ([\#304](<https://github.com/aureliusenterprise/aurelius-atlas/pull/304>))
- **core:** 14.2 the derived App Search documents on the entity documents ([\#322](<https://github.com/aureliusenterprise/aurelius-atlas/pull/322>))
- **core:** 14.3 the App Search documents kept up to date (ASU-01..07, DD-518..521) ([\#328](<https://github.com/aureliusenterprise/aurelius-atlas/pull/328>))
- **core:** 14.7 the derived documents in the embedding (EMC-01..05, DD-538..540) ([\#335](<https://github.com/aureliusenterprise/aurelius-atlas/pull/335>))
- **core:** 16.1 the view shape: the card and the view (AVS-01..09, DD-580..583) ([\#357](<https://github.com/aureliusenterprise/aurelius-atlas/pull/357>))
- **dashboard:** 0.6 dashboards served ([\#85](<https://github.com/aureliusenterprise/aurelius-atlas/pull/85>))
- **data-access:** 8.22 the Angular glossary twin's category routes (stack 8.13–8.22) ([\#252](<https://github.com/aureliusenterprise/aurelius-atlas/pull/252>))
- **dsl:** 4.3 DSL parser ([\#163](<https://github.com/aureliusenterprise/aurelius-atlas/pull/163>))
- **embedder:** 11.2 the embedding service ([\#303](<https://github.com/aureliusenterprise/aurelius-atlas/pull/303>))
- **kafka:** 13.1 the Kafka cluster scanner ([\#314](<https://github.com/aureliusenterprise/aurelius-atlas/pull/314>))
- **model:** 1.1 typedef models ([\#86](<https://github.com/aureliusenterprise/aurelius-atlas/pull/86>))
- **model:** 2.1a entity models ([\#96](<https://github.com/aureliusenterprise/aurelius-atlas/pull/96>))
- **observability:** add the Elasticsearch Grafana dashboard ([\#83](<https://github.com/aureliusenterprise/aurelius-atlas/pull/83>))
- **observability:** 6.4f resilience pages and the first incident rehearsal ([\#269](<https://github.com/aureliusenterprise/aurelius-atlas/pull/269>))
- **parity:** 0.4 parity harness ([\#82](<https://github.com/aureliusenterprise/aurelius-atlas/pull/82>))
- **quality:** 12.1-12.4a the data quality track ([\#313](<https://github.com/aureliusenterprise/aurelius-atlas/pull/313>))
- **quality:** 12.5 the rule vocabulary and 7.27 the rules editor ([\#317](<https://github.com/aureliusenterprise/aurelius-atlas/pull/317>))
- **realm:** 15.5a organizations in the realm (RLM-01..09, DD-580..583) ([\#355](<https://github.com/aureliusenterprise/aurelius-atlas/pull/355>))
- **realm:** 15.5b tenants in the realm (TRM-01..12, DD-600..603) ([\#369](<https://github.com/aureliusenterprise/aurelius-atlas/pull/369>))
- **scanner:** 13.3 the relational database scanner (DBS-01..12, DD-502..507, DV-150) ([\#323](<https://github.com/aureliusenterprise/aurelius-atlas/pull/323>))
- **scanner:** 12.3/13.2/13.4 the scanner CronJob charts (CHT-114..125, DD-508..517) ([\#326](<https://github.com/aureliusenterprise/aurelius-atlas/pull/326>))
- **server:** 0.5 server skeleton with the admin endpoints ([\#84](<https://github.com/aureliusenterprise/aurelius-atlas/pull/84>))
- **server:** 1.6 types REST ([\#95](<https://github.com/aureliusenterprise/aurelius-atlas/pull/95>))
- **server:** 2.3 entity read REST ([\#112](<https://github.com/aureliusenterprise/aurelius-atlas/pull/112>))
- **server:** 2.4 entity write REST ([\#113](<https://github.com/aureliusenterprise/aurelius-atlas/pull/113>))
- **server:** 2.5 delete semantics ([\#114](<https://github.com/aureliusenterprise/aurelius-atlas/pull/114>))
- **server:** 3.1a relationship instances ([\#115](<https://github.com/aureliusenterprise/aurelius-atlas/pull/115>))
- **server:** TLS at start-up, opaque 5xx, security headers (SRV-06..08) ([\#154](<https://github.com/aureliusenterprise/aurelius-atlas/pull/154>))
- **server:** 6.1a authentication ([\#188](<https://github.com/aureliusenterprise/aurelius-atlas/pull/188>))
- **server:** 6.1b the acting user on writes ([\#192](<https://github.com/aureliusenterprise/aurelius-atlas/pull/192>))
- **server:** 6.2a authorization, types and admin ([\#204](<https://github.com/aureliusenterprise/aurelius-atlas/pull/204>))
- **server:** 6.2b authorization of entities, classifications, relationships and the glossary ([\#206](<https://github.com/aureliusenterprise/aurelius-atlas/pull/206>))
- **server:** 6.2c authorization of search, lineage and type listings ([\#207](<https://github.com/aureliusenterprise/aurelius-atlas/pull/207>))
- **server:** 5.3a labels ([\#209](<https://github.com/aureliusenterprise/aurelius-atlas/pull/209>))
- **server:** 5.3b business metadata ([\#212](<https://github.com/aureliusenterprise/aurelius-atlas/pull/212>))
- **server:** 5.3c business metadata import ([\#213](<https://github.com/aureliusenterprise/aurelius-atlas/pull/213>))
- **server:** 5.3d business metadata in search ([\#214](<https://github.com/aureliusenterprise/aurelius-atlas/pull/214>))
- **server:** 6.3a export ([\#229](<https://github.com/aureliusenterprise/aurelius-atlas/pull/229>))
- **server:** 6.3b2 import and migration ([\#231](<https://github.com/aureliusenterprise/aurelius-atlas/pull/231>))
- **server:** 6.3c2 replication and the export/import audit trail ([\#235](<https://github.com/aureliusenterprise/aurelius-atlas/pull/235>))
- **server:** 6.3c3 admin audits ([5b195ac2c](<https://github.com/aureliusenterprise/aurelius-atlas/commit/5b195ac2c>))
- **server:** 6.3c3 admin audits ([\#251](<https://github.com/aureliusenterprise/aurelius-atlas/pull/251>))
- **server:** 6.3c4 entity audit aging ([\#259](<https://github.com/aureliusenterprise/aurelius-atlas/pull/259>))
- **server:** 6.4a admin metrics ([\#260](<https://github.com/aureliusenterprise/aurelius-atlas/pull/260>))
- **server:** 6.4b metrics history ([\#261](<https://github.com/aureliusenterprise/aurelius-atlas/pull/261>))
- **server:** 6.4c observability, alerting and load test ([\#263](<https://github.com/aureliusenterprise/aurelius-atlas/pull/263>))
- **server:** 6.4d retention and index tuning ([\#264](<https://github.com/aureliusenterprise/aurelius-atlas/pull/264>))
- **server:** 6.4e snapshots and restore ([\#267](<https://github.com/aureliusenterprise/aurelius-atlas/pull/267>))
- **server:** standalone compose with an optional sample import ([\#272](<https://github.com/aureliusenterprise/aurelius-atlas/pull/272>))
- **server:** 9.5 the server under a path prefix, the standalone stack behind nginx ([\#276](<https://github.com/aureliusenterprise/aurelius-atlas/pull/276>))
- **server:** the Statistics chart shows all entity types ([\#278](<https://github.com/aureliusenterprise/aurelius-atlas/pull/278>))
- **server:** 11.4 search by meaning ([\#305](<https://github.com/aureliusenterprise/aurelius-atlas/pull/305>))
- **server:** 14.4 the App Search API /elastic (ASE-01..12, DD-523..527) ([\#330](<https://github.com/aureliusenterprise/aurelius-atlas/pull/330>))
- **server:** 14.5 the App Search API /data\_quality and the score roll-up (ASQ-01..08, DD-528..532) ([\#331](<https://github.com/aureliusenterprise/aurelius-atlas/pull/331>))
- **server:** 14.6 the App Search API /gov\_quality (ASG-01..07, DD-533..537) ([\#334](<https://github.com/aureliusenterprise/aurelius-atlas/pull/334>))
- **server:** 15.1 tenant claims (TEN-01..09, DD-563..567) ([\#351](<https://github.com/aureliusenterprise/aurelius-atlas/pull/351>))
- **server:** 15.2 tenant-scoped stores (TSS-01..09, DD-568..571) ([\#352](<https://github.com/aureliusenterprise/aurelius-atlas/pull/352>))
- **server:** 15.3 tenant provisioning (TPR-01..09, DD-572..575) ([\#353](<https://github.com/aureliusenterprise/aurelius-atlas/pull/353>))
- **server:** 15.4 workers per tenant (WPT-01..11, DD-576..579) ([\#354](<https://github.com/aureliusenterprise/aurelius-atlas/pull/354>))
- **standalone:** 9.5b the demo realm with the users atlas, steward and scientist ([\#281](<https://github.com/aureliusenterprise/aurelius-atlas/pull/281>))
- **standalone:** 9.5c the stack's own Elasticsearch, apart from the dev store ([\#282](<https://github.com/aureliusenterprise/aurelius-atlas/pull/282>))
- **standalone:** 9.5d the Aurelius Atlas webapp at the root of the stack ([\#284](<https://github.com/aureliusenterprise/aurelius-atlas/pull/284>))
- **standalone:** 9.5e the demo realm signs in on the Aurelius look ([\#291](<https://github.com/aureliusenterprise/aurelius-atlas/pull/291>))
- **standalone:** tenants demo and meyn with their own users, and a platform operator ([\#377](<https://github.com/aureliusenterprise/aurelius-atlas/pull/377>))
- **store:** 0.2 add the Elasticsearch 9.5 dev store and the store-es library ([\#78](<https://github.com/aureliusenterprise/aurelius-atlas/pull/78>))
- **trace:** 0.3 test report and traceability ([\#79](<https://github.com/aureliusenterprise/aurelius-atlas/pull/79>))
- **typesystem:** 1.2 type registry ([\#87](<https://github.com/aureliusenterprise/aurelius-atlas/pull/87>))
- **typesystem:** 1.3 type hierarchies ([\#88](<https://github.com/aureliusenterprise/aurelius-atlas/pull/88>))
- **typesystem:** 2.1b value types ([\#106](<https://github.com/aureliusenterprise/aurelius-atlas/pull/106>))
- **typesystem:** 2.1c entity validation ([\#108](<https://github.com/aureliusenterprise/aurelius-atlas/pull/108>))
- **ui:** 7.7d markdown fields in the entity editor (EDT-20, UIC-26, DD-352/353) ([\#266](<https://github.com/aureliusenterprise/aurelius-atlas/pull/266>))
- **validate-entity:** 12.7 the governance verdicts, live (VEV-01..06, DD-498..501, CHT-113, DV-149, ADR 061) ([\#321](<https://github.com/aureliusenterprise/aurelius-atlas/pull/321>))
- **webapp:** 7.4a search results — hero search, infinite scroll, browse affordances ([\#152](<https://github.com/aureliusenterprise/aurelius-atlas/pull/152>))
- **webapp:** the nginx edge exports spans on the legacy leg (ETR-01..03, DD-239) ([69f5019f8](<https://github.com/aureliusenterprise/aurelius-atlas/commit/69f5019f8>))
- **webapp:** 7.20 the details data spine (DET-08..14) ([\#257](<https://github.com/aureliusenterprise/aurelius-atlas/pull/257>))
- **webapp:** 7.7a the entity editor drawer (EDT-01..12) ([\#258](<https://github.com/aureliusenterprise/aurelius-atlas/pull/258>))
- **webapp:** 7.7c the editor picks relationships (EDT-13..18, DD-338..343) ([\#262](<https://github.com/aureliusenterprise/aurelius-atlas/pull/262>))
- **webapp:** 7.21a + 7.21c details sections and the process page ([\#285](<https://github.com/aureliusenterprise/aurelius-atlas/pull/285>))
- **webapp:** 7.22a the lineage-model data path (LDG-01..08, DD-384..387, DV-142) ([\#286](<https://github.com/aureliusenterprise/aurelius-atlas/pull/286>))
- **webapp:** 7.22b the lineage box and the SVG renderer (LDG-09..18, DD-388..392) ([\#287](<https://github.com/aureliusenterprise/aurelius-atlas/pull/287>))
- **webapp:** 7.22c the lineage quickview panel (LDG-19..26, DD-393..396, DD-401) ([\#288](<https://github.com/aureliusenterprise/aurelius-atlas/pull/288>))
- **webapp:** the lineage toolbar, the PNG, and the page entries (LDG-27..32, DD-397..400) ([\#289](<https://github.com/aureliusenterprise/aurelius-atlas/pull/289>))
- **webapp:** the lineage drawing learns the archimate shapes (LDG-33..37, DD-418) ([\#292](<https://github.com/aureliusenterprise/aurelius-atlas/pull/292>))
- **webapp:** the model viewer draws colour views (UIC-30/UIC-31, DD-420) ([\#294](<https://github.com/aureliusenterprise/aurelius-atlas/pull/294>))
- **webapp:** 7.4b the search facet sidebar (SDX-01..09, UIC-33..35, DD-424..427, DV-143) ([\#297](<https://github.com/aureliusenterprise/aurelius-atlas/pull/297>))
- **webapp:** 11.5 search by meaning in the webapp ([\#309](<https://github.com/aureliusenterprise/aurelius-atlas/pull/309>))
- **webapp:** 7.24 the field rules box and the editor governance banner ([\#307](<https://github.com/aureliusenterprise/aurelius-atlas/pull/307>))
- **webapp:** 7.29 the m4i\_person details page (DET-39..43, DD-518..522, DV-154..156) ([\#327](<https://github.com/aureliusenterprise/aurelius-atlas/pull/327>))
- **webapp:** 15.6 the webapp's tenant (TNW-01..10, DD-634..636) ([\#375](<https://github.com/aureliusenterprise/aurelius-atlas/pull/375>))

### 🩹 Fixes

- **12.7b:** the dataset rules answer as OR pairs and the verdict names both pickers (VEV-09, DD-635/DD-636) ([\#371](<https://github.com/aureliusenterprise/aurelius-atlas/pull/371>))
- **12.7c:** the field and data-entity rules answer as hierarchy pairs (DV-172, DD-637) ([\#372](<https://github.com/aureliusenterprise/aurelius-atlas/pull/372>))
- **12.7d:** the two field-flag rules retire instead of becoming toggles (DV-173, DD-638) ([\#373](<https://github.com/aureliusenterprise/aurelius-atlas/pull/373>))
- **12.7e:** the system rule answers as a collection-or-subsystem pair (DV-174, DD-639) ([\#374](<https://github.com/aureliusenterprise/aurelius-atlas/pull/374>))
- **auth:** read the JWKS again for a key the cache lacks, at most once a minute ([\#378](<https://github.com/aureliusenterprise/aurelius-atlas/pull/378>))
- **auth:** a sign-out dashboardv3 cuts short still asks for credentials at the next sign-in ([\#379](<https://github.com/aureliusenterprise/aurelius-atlas/pull/379>))
- **core:** journal writes do not wait for a refresh (DD-247) ([\#177](<https://github.com/aureliusenterprise/aurelius-atlas/pull/177>))
- **core:** 6.3d an import holds its propagation tasks until it ends ([\#273](<https://github.com/aureliusenterprise/aurelius-atlas/pull/273>))
- **dashboard:** patch 03, the Statistics chart stays open when the Entities table closes ([\#280](<https://github.com/aureliusenterprise/aurelius-atlas/pull/280>))
- **keycloak:** production realm imports on Keycloak 26.7 ([\#356](<https://github.com/aureliusenterprise/aurelius-atlas/pull/356>))
- **lint:** 0.1d make the pre-commit ESLint hook run and clear its warnings ([\#64](<https://github.com/aureliusenterprise/aurelius-atlas/pull/64>))
- **observability:** the OTLP interceptor passes calls through when telemetry is off (SPL-11, DD-158) ([\#311](<https://github.com/aureliusenterprise/aurelius-atlas/pull/311>))
- **release:** fall back to the disk version so the first release resolves ([3da3a1b1f](<https://github.com/aureliusenterprise/aurelius-atlas/commit/3da3a1b1f>))
- **server:** write the start's typedef audits in one batch (DD-316) ([\#253](<https://github.com/aureliusenterprise/aurelius-atlas/pull/253>))
- **server:** the search pseudo types read the roots, as the dashboards need ([\#277](<https://github.com/aureliusenterprise/aurelius-atlas/pull/277>))
- **tls:** stacks own the TLS material they mount (DD-216) ([\#148](<https://github.com/aureliusenterprise/aurelius-atlas/pull/148>))
- **trace:** make aurelius-atlas-trace check runnable again ([\#306](<https://github.com/aureliusenterprise/aurelius-atlas/pull/306>))
- **webapp:** 7.23 close the Sonar findings with real fixes (DD-428, CHT-112) ([\#298](<https://github.com/aureliusenterprise/aurelius-atlas/pull/298>))
- **webapp:** 7.26 retry an idempotent call whose connection died (APC-12/13, DD-449, DV-145) ([\#310](<https://github.com/aureliusenterprise/aurelius-atlas/pull/310>))
- **webapp:** 11.5b the search mode in the settings, no Similar entities box ([\#316](<https://github.com/aureliusenterprise/aurelius-atlas/pull/316>))
- **webapp:** 7.30 overlay, scheme and accessibility platform fixes ([\#336](<https://github.com/aureliusenterprise/aurelius-atlas/pull/336>))
