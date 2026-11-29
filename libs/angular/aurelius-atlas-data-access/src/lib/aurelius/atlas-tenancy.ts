/**
 * The two answers of the Aurelius tenancy routes (`routes/tenancy.py`, TNW-01,
 * TDL-01). The library ships the wire shape only: the webapp decides what a
 * readable tenancy answer must contain (TNW-02, DD-916), so the validation and
 * the injection token stay there.
 */

/** The tenancy answer of `GET /aurelius/v1/tenancy` (TNW-01). */
export type TenancyAnswer = {
    /** Whether the server serves tenants. */
    enabled: boolean;
    /** The organization whose members run the platform, only with tenancy on (TNW-01). */
    operatorOrganization?: string;
    /** The realm role that marks an operator, only with tenancy on (TNW-01). */
    operatorRole?: string;
};

/** The dashboards answer of `GET /aurelius/v1/tenancy/dashboards` (TDL-01). */
export type DashboardsAnswer = {
    /** The link to the tenant's catalogue dashboard in Grafana. */
    url: string;
};
