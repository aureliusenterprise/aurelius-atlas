import nx from "@nx/eslint-plugin";
import baseConfig from "../../eslint.config.mjs";

/**
 * The member order of a class (22.8, ORD-01, DD-935): a reader meets the class
 * from its outside in — the static constants, then the state (the injected
 * doors, then the public signals and inputs, then the protected display
 * fields), then the constructor, then the methods the template calls before
 * the private helpers. Every band runs public before protected before private,
 * with one exception: the private injected doors lead the field band, because
 * a field initializer runs top to bottom and a public signal commonly reads
 * the door it reads through (`readonly loading = this.read.loading`). The
 * guard test ORD-04 names any initializer that would end up reading downward.
 */
const CLASS_MEMBER_ORDER = [
    "public-static-field",
    "protected-static-field",
    "private-static-field",
    "public-static-method",
    "protected-static-method",
    "private-static-method",
    "private-instance-field",
    "public-instance-field",
    "protected-instance-field",
    "constructor",
    "public-instance-get",
    "public-instance-set",
    "public-instance-method",
    "protected-instance-get",
    "protected-instance-set",
    "protected-instance-method",
    "private-instance-get",
    "private-instance-set",
    "private-instance-method",
];

export default [
    ...baseConfig,
    ...nx.configs["flat/angular"],
    ...nx.configs["flat/angular-template"],
    {
        files: ["**/*.ts"],
        rules: {
            // Classes only: `default: "never"` keeps the rule from inheriting
            // its stock order for interfaces and type literals, whose member
            // order says nothing about a class (ORD-03).
            "@typescript-eslint/member-ordering": ["error", { classes: CLASS_MEMBER_ORDER, default: "never" }],
        },
    },
    {
        files: ["**/*.ts"],
        rules: {
            "@angular-eslint/directive-selector": [
                "error",
                {
                    type: "attribute",
                    prefix: "aurelius-atlas-webapp",
                    style: "kebab-case",
                },
            ],
            "@angular-eslint/component-selector": [
                "error",
                {
                    type: "element",
                    prefix: "aurelius-atlas-webapp",
                    style: "kebab-case",
                },
            ],
        },
    },
];
