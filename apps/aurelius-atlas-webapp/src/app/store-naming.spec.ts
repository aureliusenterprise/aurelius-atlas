/**
 * The store naming contract (22.6, NMG-01..03).
 *
 * A store is a file that owns mutable state: an `@Injectable` whose fields are
 * signals the file writes. The suffix `*.store.ts` is how a file says so, and it
 * is also the handle the purity gate uses to scope its state question (SHL-01,
 * NMG-02). This spec walks the source tree and fails on a name that breaks the
 * convention, the same shape 22.5's THM-01 scan and 7.3's APC-07 scan use.
 *
 * Three rules, three walks:
 *
 * - NMG-01: no file carries a retired state suffix (`-state.ts`, `.state.ts`).
 * - NMG-02: no `*.store.ts` file constructs an RxJS Subject. That is the gate's
 *   own rule, and `scripts/check-webapp-purity.sh` enforces it in CI through the
 *   `test` target's `dependsOn`. This copy exists because the gate has no test of
 *   its own (DD-932): a pattern that stopped matching would keep CI green, and the
 *   BehaviorSubject check beside it is untested for the same reason.
 * - NMG-03: the store set is the twelve the increment spec names.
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

/** The twelve stores, as paths relative to `src/app` (NMG-03). */
const STORES = [
    "alerts/alerts.store.ts",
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

describe("the store naming contract (22.6)", () => {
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

    it("the store set is exactly the named twelve (NMG-03)", () => {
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
