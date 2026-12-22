import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { retryCommand } from "./retry";

describe("retryCommand", () => {
    let dir: string;

    beforeEach(() => {
        dir = mkdtempSync(join(tmpdir(), "retry-command-"));
    });

    afterEach(() => {
        rmSync(dir, { recursive: true, force: true });
    });

    function run(command: string) {
        return spawnSync("bash", ["-euo", "pipefail", "-c", command], { encoding: "utf8" });
    }

    function failingCommand(counter: string, succeedOnAttempt: number): string {
        return `bash -c 'printf x >> "$1"; [ "$(wc -c < "$1")" -ge "$2" ]' _ ` + `"${counter}" ${succeedOnAttempt}`;
    }

    it("runs the command once when it succeeds", () => {
        const counter = join(dir, "attempts");
        const result = run(retryCommand(failingCommand(counter, 1), { label: "helm push atlas", delaySeconds: 0 }));

        expect(result.status).toBe(0);
        expect(readFileSync(counter, "utf8")).toHaveLength(1);
        expect(result.stdout).not.toContain("::warning::");
    });

    it("retries a transient failure and succeeds", () => {
        const counter = join(dir, "attempts");
        const result = run(retryCommand(failingCommand(counter, 3), { label: "helm push atlas", delaySeconds: 0 }));

        expect(result.status).toBe(0);
        expect(readFileSync(counter, "utf8")).toHaveLength(3);
        expect(result.stdout.match(/::warning::helm push atlas failed/g)).toHaveLength(2);
        expect(result.stdout).toContain("attempt 1/4");
        expect(result.stdout).toContain("attempt 2/4");
    });

    it("fails after the bounded number of attempts", () => {
        const counter = join(dir, "attempts");
        const result = run(
            retryCommand(failingCommand(counter, 10), { label: "cosign verify atlas", delaySeconds: 0 }),
        );

        expect(result.status).toBe(1);
        expect(readFileSync(counter, "utf8")).toHaveLength(4);
        expect(result.stdout.match(/::warning::cosign verify atlas failed/g)).toHaveLength(3);
        expect(result.stdout).not.toContain("attempt 4/4");
    });
});
