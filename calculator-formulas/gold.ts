/** Gold (XAUUSD) sizing from a stop given as a price distance in USD per ounce. No rounding except the lot step. */

export interface GoldInput {
  balance: number;
  riskPct: number;
  /** Stop distance in USD of gold price. */
  stop: number;
  /** Troy ounces in one lot. */
  ounces: number;
  minLot?: number;
  lotStep?: number;
}

export interface GoldResult {
  budget: number;
  rawLots: number;
  lots: number;
  ouncesHeld: number;
  /** Money lost at the stop with the rounded size, before spread, commission and slippage. */
  risk: number;
  riskPct: number;
  /** Set when even the smallest lot costs more than the budget. */
  minimum: { risk: number; riskPct: number; balanceNeeded: number; maxStop: number } | null;
}

const positive = (...xs: number[]) => xs.every((x) => Number.isFinite(x) && x > 0);

/** Beyond this, cents and lot steps fall below double precision. */
const LARGEST = 1e13;

/** Null for a missing, zero or negative input and for results too large to be exact. */
export function goldLot({ balance, riskPct, stop, ounces, minLot = 0.01, lotStep = 0.01 }: GoldInput): GoldResult | null {
  if (!positive(balance, riskPct, stop, ounces, minLot, lotStep)) return null;
  const budget = (balance * riskPct) / 100;
  const lossPerLot = stop * ounces;
  const rawLots = budget / lossPerLot;
  // Valid sizes are the minimum plus whole steps. Tolerance keeps exact multiples (0.29 / 0.01 = 28.999…) from losing a step.
  const steps = Math.floor((rawLots - minLot) / lotStep + 1e-9);
  const lots = steps >= 0 ? Number((minLot + steps * lotStep).toPrecision(12)) : 0;
  const risk = lots * lossPerLot;
  const minRisk = minLot * lossPerLot;
  const balanceNeeded = (minRisk / riskPct) * 100;
  const maxStop = budget / (minLot * ounces);
  if ([budget, lossPerLot, rawLots, risk, lots * ounces, balanceNeeded, maxStop].some((x) => !(x < LARGEST))) return null;
  return {
    budget, rawLots, lots, ouncesHeld: lots * ounces, risk, riskPct: (risk / balance) * 100,
    minimum: lots > 0 ? null : {
      risk: minRisk, riskPct: (minRisk / balance) * 100,
      balanceNeeded, maxStop,
    },
  };
}

/** Number of pips in a price move. Gold has no universal pip: 0.01, 0.10 and 1.00 are all in use. */
export const goldPips = (move: number, pipSize: number) => Number((move / pipSize).toPrecision(12));
/** USD value of one pip for a position. */
export const goldPipValue = (lots: number, ounces: number, pipSize: number) => lots * ounces * pipSize;
