export type SpeedChange = "faster" | "slower" | "unchanged";

export function velocityAt(initialVelocity: number, acceleration: number, time: number) {
  return initialVelocity + acceleration * time;
}

export function classifySpeedChange(velocity: number, acceleration: number): SpeedChange {
  const product = velocity * acceleration;
  return product > 0 ? "faster" : product < 0 ? "slower" : "unchanged";
}

export function describeVelocityTrend(acceleration: number) {
  return acceleration > 0 ? "increases" : acceleration < 0 ? "decreases" : "remains constant";
}

export function describeMotionState(velocity: number, acceleration: number) {
  const epsilon = 1e-9;
  const signedLabel = (value: number) => Math.abs(value) < epsilon ? "zero" : value < 0 ? "negative" : "positive";
  const velocitySign = signedLabel(velocity);
  const accelerationSign = signedLabel(acceleration);
  const speedChange = classifySpeedChange(velocity, acceleration);
  return {
    velocitySign,
    accelerationSign,
    velocitySymbol: velocitySign === "zero" ? "0" : velocitySign === "negative" ? "−" : "+",
    accelerationSymbol: accelerationSign === "zero" ? "0" : accelerationSign === "negative" ? "−" : "+",
    relation: velocitySign === "zero" || accelerationSign === "zero" ? "zero boundary" : speedChange === "faster" ? "same sign" : "different signs",
    speedLabel: accelerationSign === "zero" ? "constant →" : velocitySign === "zero" ? "starting ↗" : speedChange === "faster" ? "increasing ↗" : "decreasing ↘",
    direction: velocitySign === "zero" ? "stationary" : velocitySign === "negative" ? "left" : "right"
  } as const;
}
