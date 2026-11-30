/**
 * The class member order (22.8, ORD-01..04).
 *
 * A class is read top to bottom for two questions — where is the state, and
 * what can I call — and 22.8 gave the webapp one answer: statics, then the
 * fields with the injected doors first, then the constructor, then methods
 * public to private. Every band runs public before protected before private,
 * and the doors are the field band's one exception.
 * The ESLint rule `@typescript-eslint/member-ordering` holds it, and this
 * spec walks the same ground from three sides:
 *
 * - ORD-01: the webapp config ships the rule as `error`, with the load-bearing
 *   directions intact — public fields before protected ones, public methods
 *   before private ones, and the injections above the signals that read them.
 * - ORD-02: every file under `src` passes the rule as configured. The suite
 *   runs the real rule through ESLint's linting API, so a class written out
 *   of order fails here one commit before `nx lint` would; a harness test
 *   proves the walk is not a no-op (the DD-932 reasoning for THM-01/APC-07).
 * - ORD-03: the rule covers classes only (`default: "never"`), so an
 *   interface may keep any member order — and a probe shows it does.
 * - ORD-04: no field initializer reads `this.X` of something declared after
 *   it. Field order is the one thing in a class that executes top to bottom,
 *   so it is the reorder's only real hazard (DD-935); the walk names any
 *   downward read, field or getter.
 *
 * The walk is anchored at process.cwd() for the reason APC-07 gives: Vitest
 * virtualises import.meta.url, and `nx test` runs from the repo root.
 */
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { Linter } from "eslint";
import tseslint from "@typescript-eslint/eslint-plugin";
import { parser } from "typescript-eslint";
import ts from "typescript";
// @ts-expect-error -- the webapp's ESLint config is plain JavaScript: no declarations to import
import webappEslintConfig from "../../eslint.config.mjs";

const RULE_ID = "@typescript-eslint/member-ordering";

/** The shape of the one rule entry this spec reads. */
type RuleEntry = [string, { classes: string[]; default?: string }];

/** The rule entry the webapp config actually ships (ORD-01 reads it). */
function shippedEntry(): RuleEntry {
    for (const config of webappEslintConfig as { rules?: Record<string, RuleEntry> }[]) {
        if (config.rules && RULE_ID in config.rules) return config.rules[RULE_ID];
    }
    throw new Error(`${RULE_ID} is not in apps/aurelius-atlas-webapp/eslint.config.mjs`);
}

const entry = shippedEntry();

/** Every `.ts` file under the webapp's `src/`, production and spec alike —
 *  `nx lint` lints both, so ORD-02 must walk both. */
function webappSources(): { path: string; text: string }[] {
    const srcDir = join(process.cwd(), "apps/aurelius-atlas-webapp/src");
    return readdirSync(srcDir, { recursive: true })
        .filter((entry): entry is string => typeof entry == "string")
        .filter((entry) => entry.endsWith(".ts"))
        .map((entry) => ({ path: entry.split("\\").join("/"), text: readFileSync(join(srcDir, entry), "utf8") }));
}

const sources = webappSources();

/** The shipped rule, run through ESLint's linting API (not the CLI): the
 *  suite then enforces the same order `nx lint` does, from the same config. */
const linter = new Linter();
const flatConfig = [
    {
        files: ["**/*.ts"],
        plugins: { "@typescript-eslint": tseslint as never },
        languageOptions: { parser: parser as never },
        rules: { [RULE_ID]: entry as never },
    },
];

/** The member-ordering complaints about one file's text. */
function orderComplaints(text: string, path = "probe.ts"): string[] {
    return linter
        .verify(text, flatConfig as never, path)
        .filter((message) => message.ruleId === RULE_ID)
        .map((message) => `${path}:${message.line} ${message.message}`);
}

describe("the class member order (22.8)", () => {
    it("the config ships the order as an error, public fields before protected, public methods before private (ORD-01)", () => {
        expect(entry[0]).toBe("error");
        const classes = entry[1].classes;
        const at = (group: string) => classes.indexOf(group);
        // The directions that carry the weight (DD-935): a reader meets the
        // public inputs and methods first, and a template may call any method;
        // a field initializer may only read fields above it, so the private
        // injections stay at the head of the field band.
        expect(at("public-instance-field")).toBeLessThan(at("protected-instance-field"));
        expect(at("public-instance-method")).toBeLessThan(at("protected-instance-method"));
        expect(at("protected-instance-method")).toBeLessThan(at("private-instance-method"));
        expect(at("private-instance-field")).toBeLessThan(at("public-instance-field"));
        expect(at("public-instance-field")).toBeLessThan(at("constructor"));
        expect(at("constructor")).toBeLessThan(at("public-instance-method"));
    });

    it("every class under src passes the rule, and the harness bites (ORD-02)", () => {
        const complaints = sources.flatMap(({ path, text }) => orderComplaints(text, path));
        expect(complaints).toEqual([]);
        // The walk above is only worth what this proves: a class written in
        // the wrong order does get flagged by the very config it reads. The
        // probe lives in a string so the real lint of this file sees text,
        // not code — the DD-932 shape for a spec that tests a lint rule.
        const probe = orderComplaints("class Late { private helper() {} call() {} }");
        expect(probe.length).toBeGreaterThan(0);
        // The rule runs over every file under src, so on CI's runner the walk
        // takes far longer than Vitest's 5s default — raise it just for this
        // whole-tree sweep, not for the suite.
    }, 120_000);

    it("interfaces keep their own order, because the rule covers classes only (ORD-03)", () => {
        expect(entry[1].default).toBe("never");
        // Without `default: "never"` the rule would inherit its stock order
        // for interfaces and type literals and lint shapes this increment
        // says nothing about. This is out of stock order and passes:
        expect(orderComplaints("interface I { tail(): void; head: number; }")).toEqual([]);
    });

    it("no field initializer reads a member declared below it (ORD-04)", () => {
        // Field order executes: initializers run top to bottom, so a field
        // that reads `this.X` needs X declared above it (22.2 learned this
        // with `loading = this.read.loading`). Methods and the constructor
        // cannot trip this — they run later — which is why the injected doors
        // lead the field band while every band runs public first (DD-935).
        const downward: string[] = [];
        for (const { path, text } of sources) {
            const sf = ts.createSourceFile(path, text, ts.ScriptTarget.Latest, true);
            const visit = (node: ts.Node): void => {
                if (ts.isClassDeclaration(node) || ts.isClassExpression(node)) {
                    const members = node.members;
                    members.forEach((member, index) => {
                        if (!ts.isPropertyDeclaration(member) || !member.initializer) return;
                        if (ts.getModifiers(member)?.some((m) => m.kind === ts.SyntaxKind.StaticKeyword)) return;
                        const reads: string[] = [];
                        const collect = (n: ts.Node): void => {
                            // arrow/function bodies defer past construction
                            if (ts.isArrowFunction(n) || ts.isFunctionExpression(n) || ts.isFunctionDeclaration(n))
                                return;
                            if (
                                ts.isPropertyAccessExpression(n) &&
                                n.expression.kind === ts.SyntaxKind.ThisKeyword &&
                                ts.isIdentifier(n.name)
                            ) {
                                reads.push(n.name.text);
                            }
                            ts.forEachChild(n, collect);
                        };
                        collect(member.initializer);
                        for (const read of reads) {
                            const declared = members.findIndex(
                                (other) =>
                                    (ts.isPropertyDeclaration(other) || ts.isGetAccessorDeclaration(other)) &&
                                    other.name !== undefined &&
                                    other.name.getText() === read,
                            );
                            if (declared > index) {
                                const name = member.name ? member.name.getText() : "?";
                                downward.push(`${path}: '${name}' reads this.${read} declared below it`);
                            }
                        }
                    });
                }
                ts.forEachChild(node, visit);
            };
            visit(sf);
        }
        expect(downward).toEqual([]);
        // Same whole-tree sweep as ORD-02: parse every file, so the walk needs
        // more than the 5s default on a busy CI runner.
    }, 60_000);
});
