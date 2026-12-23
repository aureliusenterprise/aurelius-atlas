import { leaveSearchRankingGuard } from "./search-ranking-leave.guard";

/** The Search ranking tab's leave guard (16.9b, RKW-08). */

type GuardArguments = Parameters<typeof leaveSearchRankingGuard>;

describe("leaveSearchRankingGuard (16.9b)", () => {
    it("RKW-08: asks the tab whether it may be left", () => {
        const run = (answer: boolean) =>
            leaveSearchRankingGuard(
                { confirmLeave: () => answer },
                {} as GuardArguments[1],
                {} as GuardArguments[2],
                {} as GuardArguments[3],
            );

        expect(run(true)).toBe(true);
        expect(run(false)).toBe(false);
    });
});
