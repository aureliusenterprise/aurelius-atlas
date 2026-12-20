/**
 * The store naming contract (22.6, NMG-01..03; 22.7, SYM-01..02).
 *
 * A store is a file that owns mutable state: an `@Injectable` whose fields are
 * signals the file writes. The suffix `*.store.ts` is how a file says so, and it
 * is also the handle the purity gate uses to scope its state question (SHL-01,
 * NMG-02). This spec walks the source tree and fails on a name that breaks the
 * convention, the same shape 22.5's THM-01 scan and 7.3's APC-07 scan use.
 *
 * The rules, each one a walk:
 *
 * - NMG-01: no file carries a retired state suffix (`-state.ts`, `.state.ts`).
 * - NMG-02: no `*.store.ts` file constructs an RxJS Subject. That is the gate's
 *   own rule, and `scripts/check-webapp-purity.sh` enforces it in CI through the
 *   `test` target's `dependsOn`. This copy exists because the gate has no test of
 *   its own (DD-932): a pattern that stopped matching would keep CI green, and the
 *   BehaviorSubject check beside it is untested for the same reason.
 * - NMG-03: the store set is the twelve the increment spec names, and the
 *   two 7.66 added (CLD-02, CLD-05).
 * - SYM-01: the class a store file exports carries the file's own name, so
 *   grepping either half finds the other (DD-934).
 * - SYM-02: no class is named `*State`. The name said "state holder" while the
 *   files said `store`, and it also fits types that hold no state at all.
 *
 * The gate also walks the `src` tree of every Angular library (DD-131, DD-137).
 * This walk covers only the webapp, because the store set is webapp-only and the
 * libraries own no file with the suffix.
 *
 * The BehaviorSubject check greps every `*.ts`, specs included, so this file
 * builds its violation strings from pieces: a spec cannot contain that literal or
 * the gate it tests fails on the spec.
 */
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

/** A production or spec file under `src/`, with its text. */
interface Source {
    /** Path relative to `src/`, always with forward slashes. */
    path: string;
    text: string;
}

/** Every `.ts` file under the webapp's `src/`, specs included. */
function webappSources(): Source[] {
    // Anchored at process.cwd() for the reason APC-07 gives: Vitest virtualises
    // import.meta.url and __dirname is the Vite root, so either would walk
    // node_modules. `nx test` runs from the repo root.
    const srcDir = join(process.cwd(), "apps/aurelius-atlas-webapp/src");
    return readdirSync(srcDir, { recursive: true })
        .filter((entry): entry is string => typeof entry == "string")
        .filter((entry) => entry.endsWith(".ts"))
        .map((entry) => ({ path: entry.split("\\").join("/"), text: readFileSync(join(srcDir, entry), "utf8") }));
}

/** The seventeen stores, as paths relative to `src/app` (NMG-03; 7.66 added two, 7.71 and 7.73 added one each, 7.73 added the type alias editor). */
const STORES = [
    "admin/type-alias-editor.store.ts",
    "alerts/alerts.store.ts",
    "classifications/classification-editor.store.ts",
    "classifications/classifications-page.store.ts",
    "lineage/lineage-read.store.ts",
    "lineage/lineage.store.ts",
    "search/details/details-breadcrumb.store.ts",
    "search/details/details.store.ts",
    "search/details/sections/gov-quality.store.ts",
    "search/details/sections/layout.store.ts",
    "search/details/sections/related-sections.store.ts",
    "search/details/sections/rule-verdicts.store.ts",
    "search/editor/editor.store.ts",
    "search/editor/history/audit.store.ts",
    "search/meta/classification-names.store.ts",
    "search/meta/type-aliases.store.ts",
    "search/search.store.ts",
] as const;

/**
 * A line of *code* that names `Subject`, `BehaviorSubject`, or `ReplaySubject`.
 * The leading character class skips a comment line, so prose in a doc comment
 * stays allowed the way the gate's own patterns allow it. This is the gate's
 * pattern, copied on purpose (DD-932): the two copies must agree.
 */
const STORE_SUBJECT = /^\s*[^/*\s].*\b(?:Behavior|Replay)?Subject\b/m;

/** Walked once: every test below reads the same tree. */
const sources = webappSources();

describe("the store naming contract (22.6, 22.7)", () => {
    it("no file carries a retired state suffix (NMG-01)", () => {
        const retired = sources
            .filter(({ path }) => /-state\.ts$/.test(path) || /\.state\.ts$/.test(path))
            .map(({ path }) => path);
        expect(retired).toEqual([]);
    });

    it("every store in the named set exists (NMG-01)", () => {
        const present = new Set(sources.map(({ path }) => path.replace(/^app\//, "")));
        expect(STORES.filter((store) => !present.has(store))).toEqual([]);
    });

    it("no store constructs an RxJS Subject (NMG-02)", () => {
        const offenders = sources
            .filter(({ path }) => path.endsWith(".store.ts"))
            .filter(({ text }) => STORE_SUBJECT.test(text))
            .map(({ path }) => path);
        expect(offenders).toEqual([]);
    });

    it("the store set is exactly the named seventeen (NMG-03, CLD-02, CLD-05, 7.71, 7.73)", () => {
        const stores = sources
            .filter(({ path }) => path.endsWith(".store.ts") && !path.endsWith(".store.spec.ts"))
            .map(({ path }) => path.replace(/^app\//, ""))
            .sort();
        expect(stores).toEqual([...STORES].sort());
    });

    it("a file outside the store set does not claim the suffix (NMG-03)", () => {
        // The suffix is a claim about the file. A store that is not on the list
        // means the list moved without this spec, so a reader of NMG-03 is told a
        // falsehood about the tree.
        const named = new Set<string>(STORES);
        const extras = sources
            .filter(({ path }) => path.endsWith(".store.ts") && !path.endsWith(".store.spec.ts"))
            .map(({ path }) => path.replace(/^app\//, ""))
            .filter((path) => !named.has(path));
        expect(extras).toEqual([]);
    });

    it("the gate carries the store rule (NMG-02)", () => {
        // DD-932: the script and this walk hold one fact in two copies. Pin the
        // script's half, so an edit that drops or widens it fails here too.
        const script = readFileSync(
            join(process.cwd(), "apps/aurelius-atlas-webapp/scripts/check-webapp-purity.sh"),
            "utf8",
        );
        expect(script).toMatch(/\.store\.ts/);
        expect(script).toMatch(/Subject/);
    });

    it("a store's class carries the file's name (SYM-01)", () => {
        // The pair is the fact a reader greps for: the file names the class and
        // the class names the file, so no index sits between them (DD-934).
        const pascal = (stem: string) =>
            stem
                .split("-")
                .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
                .join("");
        const drifted = sources
            .filter(({ path }) => path.endsWith(".store.ts") && !path.endsWith(".store.spec.ts"))
            .map(({ path, text }) => {
                const stem = path.replace(/^.*\//, "").replace(/\.store\.ts$/, "");
                const expected = `${pascal(stem)}Store`;
                const declared = [...text.matchAll(/^export class (\w+)/gm)].map((m) => m[1]);
                // Name the pair in the failure so a reader learns the rule from
                // the red test, the way the other walks do.
                return declared.includes(expected)
                    ? null
                    : `${path} declares ${declared.join(", ")}, expected ${expected}`;
            })
            .filter((offence): offence is string => offence !== null);
        expect(drifted).toEqual([]);
    });

    it("no class is named *State (SYM-02)", () => {
        // The name belongs to types that describe a state shape
        // (`AuditState`, `GovFilterState`). A class carrying it was a store
        // wearing 22.6's retired spelling.
        const classes = sources.filter(({ text }) => /^export class \w*State\b/gm.test(text)).map(({ path }) => path);
        expect(classes).toEqual([]);
    });

    it("only the named files hold module-level state (DD-1028)", () => {
        // "Where state lives" says every mutable value sits in a named place. A
        // module-level `let` is a sixth place: it belongs to no DI scope and
        // dies only with the bundle. Two files are allowed one each, and this
        // walk is what makes the allowance a decision rather than an accident —
        // `alerts.store.ts`'s group counter, and `keycloak-login.ts`'s in-flight
        // sign-in lock, which two callers outside any component tree must share.
        const holders = sources
            .filter(({ path }) => !path.endsWith(".spec.ts"))
            .filter(({ text }) => /^(?:let|var)\s/m.test(text))
            .map(({ path }) => path.replace(/^app\//, ""))
            .sort();
        expect(holders).toEqual(["alerts/alerts.store.ts", "keycloak-login.ts"]);
    });

    it("the scan is not a no-op: it flags a store that holds a Subject (NMG-02)", () => {
        // The regex is the whole rule, so it is the thing worth testing. Without
        // this, a widened pattern passes the tree while enforcing nothing.
        const construct = (name: string) => `private s = new ${name}<Mode>(null);`;
        expect(STORE_SUBJECT.test('import { Observable, Subject } from "rxjs";')).toBe(true);
        expect(STORE_SUBJECT.test("private readonly changes = new Subject<Mode>();")).toBe(true);
        expect(STORE_SUBJECT.test(construct("Behavior" + "Subject"))).toBe(true);
        expect(STORE_SUBJECT.test(construct("Replay" + "Subject"))).toBe(true);
        // A doc comment naming the class in prose stays allowed, and so does
        // unrelated code.
        expect(STORE_SUBJECT.test(" * A store holds state in signals, not a Subject.")).toBe(false);
        expect(STORE_SUBJECT.test("// an event stream belongs in a service")).toBe(false);
        expect(STORE_SUBJECT.test("readonly rows = signal<Row[]>([]);")).toBe(false);
    });
});
