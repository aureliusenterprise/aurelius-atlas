import {
    ChangeDetectionStrategy,
    Component,
    ElementRef,
    HostListener,
    effect,
    inject,
    signal,
    viewChild,
} from "@angular/core";
import { FontAwesomeModule } from "@fortawesome/angular-fontawesome";
import { faBell, faBook, faGear, faScrewdriverWrench } from "@fortawesome/free-solid-svg-icons";
import { RouterLink, RouterLinkActive } from "@angular/router";
import { Badge, Header } from "aurelius-atlas-ui";
import Keycloak from "keycloak-js";

import { AlertsStore } from "../alerts/alerts.store";
import { canManageClassifications } from "../atlas-roles";
import { type AppConfig } from "../config";
import { signInOnce } from "../keycloak-login";
import { realmUrl } from "../settings/account-language.service";
import { SIGN_IN_SCOPE, TENANCY } from "../tenancy";
import { APP_CONFIG } from "../tokens";
import { DashboardsService } from "./dashboards.service";
import { Session } from "./session.service";
import { SignOut } from "./sign-out";

/**
 * The documentation site's root (DD-886): mike publishes one folder per
 * branch or tag under it (`main/` for the trunk, `v0.1.0-rc.11/` for a
 * released tag), so a {@link AppConfig.docsRef} that names a folder opens
 * this root plus that folder.
 */
const DOCUMENTATION_BASE = "https://aureliusenterprise.github.io/aurelius-atlas/";

/** The version folder a config without `docsRef` opens: the trunk docs (DD-886). */
const DEFAULT_DOCS_REF = "main";

/**
 * The header's Documentation link target (SHC-03, DD-886).
 *
 * The deployment's `docsRef` names either one folder of the published site
 * or a whole URL for a site served elsewhere (a developer's `zensical serve`
 * on `http://localhost:8000/`). A whole URL carries its own trailing slash;
 * the folder form gets one here, because GitHub Pages serves each folder at
 * its directory URL.
 *
 * @param config the runtime configuration
 * @returns the docs site's URL for this deployment
 */
function documentationUrl(config: AppConfig): string {
    const ref = config.docsRef ?? DEFAULT_DOCS_REF;

    // A version folder never holds a scheme, so "://" separates the two forms.
    return ref.includes("://") ? ref : `${DOCUMENTATION_BASE}${ref}/`;
}

/**
 * The bell's ring (ALR-02a): a pendulum swing from the handle, decaying
 * over five half-swings. Keyframes, not an angle — Web Animations
 * interpolates the transform lists.
 */
const BELL_SWING: Keyframe[] = [
    { transform: "rotate(0deg)" },
    { transform: "rotate(14deg)" },
    { transform: "rotate(-12deg)" },
    { transform: "rotate(9deg)" },
    { transform: "rotate(-5deg)" },
    { transform: "rotate(0deg)" },
];

/**
 * The Aurelius Atlas navbar chrome (SHC-02, SHC-03, SHC-05, SPL-01): the 7.2
 * ui-lib header with the app name brand, and on the right the Documentation
 * link, the settings gear, and the account dropdown.
 *
 * The navbar is search-free by design (DD-145): the global search bar and
 * nav buttons join 7.4. The login button the legacy navbar shows when signed
 * out is not ported — the root guard (APC-05) makes that state unreachable
 * (SHC-05). The language dropdown (SHC-04) moved into the settings panel
 * (SPL-01, SPL-06): switching language stays a full-page navigation into the
 * locale tree, since the locale builds are separate bundles (DD-128).
 *
 * Left of the gear, the Admin button opens a menu of the admin pages (ADN-01,
 * DD-1030), today the Classifications overview; it shows only for a person who
 * may use one of them (ADN-02).
 *
 * The gear opens the settings panel by navigating the `drawer` aux outlet
 * (SPL-01, SPL-14, DD-166) — the open state lives in the URL, so a locale
 * switch's full-page reload keeps the panel open on the same page.
 */
@Component({
    imports: [Badge, FontAwesomeModule, Header, RouterLink, RouterLinkActive],
    selector: "aurelius-atlas-webapp-header",
    templateUrl: "./header.component.html",
    styleUrl: "./header.component.scss",
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ShellHeader {
    private readonly config = inject(APP_CONFIG);

    /** The bell's icon element, the ring animation's target (ALR-02a). */
    private readonly bellIcon = viewChild<ElementRef<HTMLElement>>("bellIcon");

    /** The Admin button: focus returns here when Escape closes the panel (ADN-04). */
    private readonly adminTrigger = viewChild<ElementRef<HTMLButtonElement>>("adminTrigger");

    private readonly keycloak = inject(Keycloak);

    /** The in-memory stores the sign-out empties (CCH-04, DD-918). */
    private readonly signOut = inject(SignOut);

    protected readonly appName = this.config.appName;

    /** The Aurelius Atlas brand mark (SHM-02): the legacy navbar logo, served from public/. */
    protected readonly appLogo = "assets/aurelius-atlas-logo.png";

    protected readonly session = inject(Session);

    /** The tenant's dashboards link, shown under "Switch tenant" when the server gives one (TDL-08). */
    protected readonly dashboards = inject(DashboardsService);

    /** The alerts store, behind the bell's badge and ring (ALR-02, ALR-02a). */
    protected readonly alerts = inject(AlertsStore);

    protected readonly faBook = faBook;

    protected readonly faGear = faGear;

    protected readonly faBell = faBell;

    /** The docs site for this deployment's version folder (SHC-03, DD-886). */
    protected readonly documentationUrl = documentationUrl(this.config);

    /** Whether the server serves tenants: the menu then shows the tenant and switching (TNW-06). */
    protected readonly tenancy = inject(TENANCY);

    protected readonly faScrewdriverWrench = faScrewdriverWrench;

    /**
     * Whether the Admin menu offers the Classifications page (CLD-03, CLD-14, ADN-02):
     * `atlas-classifications` or `atlas-types`. While it is the menu's only entry, it
     * is also whether the Admin button shows.
     */
    protected readonly canManageClassifications = canManageClassifications();

    /** Whether the Admin menu's panel is open (ADN-04). */
    protected readonly adminOpen = signal(false);

    constructor() {
        // A new alert group rings the bell once (ALR-02a). The effect
        // watches the arrival counter — merges (ALR-03) do not move it,
        // so a burst rings once. The first pass records the starting
        // count without ringing; reduced motion skips the animation
        // (the store is unchanged). Web Animations, not a CSS class:
        // `animate` restarts cleanly mid-swing, where a class toggle
        // needs a reflow hack to re-trigger. The optional call is for
        // jsdom, which ships no WAAPI.
        let seen = this.alerts.newGroups();
        effect(() => {
            const arrivals = this.alerts.newGroups();
            if (arrivals === seen) {
                return;
            }
            seen = arrivals;
            if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
                return;
            }
            this.bellIcon()?.nativeElement.animate?.(BELL_SWING, { duration: 650, easing: "ease-in-out" });
        });
    }

    /**
     * Keycloak's account console for the configured realm — the legacy
     * `accountManagement()` (keycloak-js dropped its `accountManager`, so the
     * port composes the URL from the runtime config, SHC-05). It speaks the
     * webapp's language, which the session saves with the user (SHC-10).
     */
    protected get accountUrl(): string {
        return realmUrl(this.config.keycloak, "account");
    }

    /**
     * Sign in again for the organization scope, without signing out, back to the
     * page shown: Keycloak asks the person to choose an organization (TNW-06,
     * DD-635).
     */
    /** Open or close the Admin menu's panel (ADN-04). */
    protected toggleAdmin(): void {
        this.adminOpen.update((open) => !open);
    }

    /** Close the Admin menu's panel behind a followed entry (ADN-04). */
    protected closeAdmin(): void {
        this.adminOpen.set(false);
    }

    /** A click outside the open Admin menu closes it (ADN-04). */
    @HostListener("document:click", ["$event"])
    protected onDocumentClick(event: MouseEvent): void {
        if (!this.adminOpen()) {
            return;
        }
        const menu = this.adminTrigger()?.nativeElement.closest(".aurelius-admin-menu");
        if (menu instanceof HTMLElement && !menu.contains(event.target as Node)) {
            this.adminOpen.set(false);
        }
    }

    /** Escape closes the open Admin menu and returns focus to its button (ADN-04). */
    @HostListener("document:keydown.escape")
    protected onEscape(): void {
        if (!this.adminOpen()) {
            return;
        }
        this.adminOpen.set(false);
        this.adminTrigger()?.nativeElement.focus();
    }

    protected switchTenant(): void {
        // The navigation starts at once; the promise resolves on Keycloak's page.
        // Shared with the root guard and the expired-session door so the three
        // cannot abort each other (DD-1028).
        void signInOnce(this.keycloak, { redirectUri: globalThis.location.href, scope: SIGN_IN_SCOPE });
    }

    /** End the Keycloak session (SHC-05), returning to the sign-in page. */
    protected logout(): void {
        // The in-memory answers go first (CCH-04): the view cache and the
        // dashboards link belong to this person, and the next sign-in must
        // read them again. The navigation starts immediately; the promise
        // resolves on the sign-in page, where this context is gone — nothing
        // left to await.
        this.signOut.clearAll();
        void this.keycloak.logout();
    }
}
