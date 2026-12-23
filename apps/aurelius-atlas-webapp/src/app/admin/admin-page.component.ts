import { ChangeDetectionStrategy, Component, computed, inject } from "@angular/core";
import { toSignal } from "@angular/core/rxjs-interop";
import { NavigationEnd, PRIMARY_OUTLET, Router, RouterLink, RouterLinkActive, RouterOutlet } from "@angular/router";
import { Hero } from "aurelius-atlas-ui";
import { filter, map } from "rxjs";

import { canManageClassifications, canManageTypeAliases, canTuneSearchRanking } from "../atlas-roles";

/** One admin tab: its route segment, label, and whether the person may use it. */
export interface AdminTab {
    /** The route segment under `/admin`. */
    readonly id: string;
    /** The tab's label. */
    readonly label: string;
    /** Whether the person may use this tab. */
    readonly allowed: boolean;
}

/**
 * The admin panel page (7.71): a primary page at `/admin` with URL-driven
 * tabs. Each tab is a child route rendered in the page's `router-outlet`.
 * The tab list is filtered by the person's roles, so a tab the server would
 * refuse is not shown. The active tab comes from the URL, so a reload or a
 * shared link opens the same tab.
 */
@Component({
    imports: [Hero, RouterLink, RouterLinkActive, RouterOutlet],
    selector: "aurelius-atlas-webapp-admin-page",
    templateUrl: "./admin-page.component.html",
    styleUrl: "./admin-page.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AdminPage {
    private readonly router = inject(Router);

    /** Whether the person may manage classifications (CLD-03, CLD-14). */
    private readonly canManageClassifications = canManageClassifications();

    /** Whether the person may manage type aliases (7.73, TAL-06). */
    private readonly canManageTypeAliases = canManageTypeAliases();

    /** Whether the person may tune the search ranking (16.9b, RKW-01). */
    private readonly canTuneSearchRanking = canTuneSearchRanking();

    /** The current URL, so the active tab follows navigation. */
    private readonly url = toSignal(
        this.router.events.pipe(
            filter((event): event is NavigationEnd => event instanceof NavigationEnd),
            map((event) => event.urlAfterRedirects),
        ),
        { initialValue: this.router.url },
    );

    /** Every admin tab, in display order. */
    protected readonly tabs = computed<readonly AdminTab[]>(() => {
        const tabs: AdminTab[] = [
            {
                id: "classifications",
                label: $localize`:@@admin.tab.classifications:Classifications`,
                allowed: this.canManageClassifications(),
            },
            {
                id: "type-aliases",
                label: $localize`:@@admin.tab.typeAliases:Type aliases`,
                allowed: this.canManageTypeAliases(),
            },
            {
                id: "search-ranking",
                label: $localize`:@@admin.tab.searchRanking:Search ranking`,
                allowed: this.canTuneSearchRanking(),
            },
        ];

        return tabs.filter((tab) => tab.allowed);
    });

    /** The active tab's id, read from the URL's primary outlet. */
    protected readonly activeTab = computed(() => {
        const primary = this.router.parseUrl(this.url()).root.children[PRIMARY_OUTLET];

        return primary?.segments[1]?.path ?? "";
    });

    /** The page heading. */
    protected readonly title = $localize`:@@admin.title:Admin`;

    /** The hero foot tab strip's accessible name. */
    protected readonly navigationLabel = $localize`:@@admin.navigation:Admin sections`;
}
