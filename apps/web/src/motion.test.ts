import { describe, expect, it } from "vitest";
import { classifySpeedChange, describeVelocityTrend, velocityAt } from "./motion";

describe("mirrored motion domain", () => {
  it("describes the graph slope without hard-coded direction", () => {
    expect(describeVelocityTrend(-2)).toBe("decreases");
    expect(describeVelocityTrend(0)).toBe("remains constant");
    expect(describeVelocityTrend(2)).toBe("increases");
  });

  it("passes the exact 2,048 sign and pre-reversal boundary cases", () => {
    const velocities = Array.from({ length: 17 }, (_, index) => index - 8).filter(Boolean);
    const accelerations = Array.from({ length: 9 }, (_, index) => index - 4).filter(Boolean);
    let cases = 0;

    for (const velocity of velocities) {
      for (const acceleration of accelerations) {
        const safeHorizon = velocity * acceleration > 0 ? 1 : 0.9 * Math.abs(velocity / acceleration);
        for (let index = 1; index <= 16; index += 1) {
          const before = Math.abs(velocity);
          const after = Math.abs(velocityAt(velocity, acceleration, safeHorizon * index / 17));
          const expected = after > before + 1e-12 ? "faster" : after < before - 1e-12 ? "slower" : "unchanged";
          expect(classifySpeedChange(velocity, acceleration)).toBe(expected);
          cases += 1;
        }
      }
    }

    expect(cases).toBe(2_048);
  });
});
