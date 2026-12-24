import { mulberry32 } from './prop.ts';
import { kelly } from './risk.ts';

/** Wilson score interval for a win rate observed over n trades (z = 1.96 for 95%). */
export function wilson(p: number, n: number, z = 1.96): [number, number] {
  const z2 = z * z;
  const d = 1 + z2 / n;
  const centre = (p + z2 / (2 * n)) / d;
  const half = (z * Math.sqrt((p * (1 - p)) / n + z2 / (4 * n * n))) / d;
  return [Math.max(0, centre - half), Math.min(1, centre + half)];
}

/** Full Kelly at both ends of the win rate interval. The payoff ratio is treated as known exactly. */
export function kellyRange(winRate: number, payoff: number, trades: number): [number, number] {
  const [lo, hi] = wilson(winRate, trades);
  return [kelly(lo, payoff).fullKelly, kelly(hi, payoff).fullKelly];
}

export interface DrawdownOdds { median: number; hitLimit: number }

const TRADES = 200, PATHS = 4000;

/** Simulated trades, 1 for a win: independent, seeded, `PATHS` runs of `TRADES` in a row. */
export function outcomes(winRate: number, seed = 42): Uint8Array {
  const rand = mulberry32(seed);
  return new Uint8Array(PATHS * TRADES).map(() => (rand() < winRate ? 1 : 0));
}

/** Drawdowns when a fixed `fraction` of current capital is lost on every losing trade. */
export function drawdownOf(wins: Uint8Array, payoff: number, fraction: number, limit: number): DrawdownOdds {
  const factor = new Float64Array([Math.max(0, 1 - fraction), 1 + fraction * payoff]);
  const worst = new Float64Array(PATHS);
  let hits = 0;
  for (let i = 0; i < PATHS; i++) {
    // Equity as a share of its peak: all that a drawdown needs, and it cannot overflow.
    let level = 1, low = 1;
    for (let t = i * TRADES, end = t + TRADES; t < end; t++) {
      // No branches: the outcomes are random, so the processor cannot predict them.
      level = Math.min(1, level * factor[wins[t]]);
      low = Math.min(low, level);
    }
    worst[i] = 1 - low;
    if (1 - low >= limit - 1e-12) hits++;
  }
  worst.sort();
  return { median: (worst[PATHS / 2 - 1] + worst[PATHS / 2]) / 2, hitLimit: hits / PATHS };
}

/** One row per fraction. Every fraction sees the same trades, so rows compare fairly. */
export function drawdownOdds(winRate: number, payoff: number, fractions: number[], limit: number): DrawdownOdds[] {
  const wins = outcomes(winRate);
  return fractions.map((fraction) => drawdownOf(wins, payoff, fraction, limit));
}
