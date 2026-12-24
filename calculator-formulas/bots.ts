export type GridMode = 'arithmetic' | 'geometric';
export interface GridRow { buy: number; sell: number; netProfit: number; netPct: number }
export interface GridResult {
  levels: number[];
  perGridQuote: number;
  minNetPct: number;
  maxNetPct: number;
  allGridsProfitable: boolean;
  /** Intervals whose completed round trip does not cover both fees (net profit zero or below). */
  unprofitableGrids: number;
  /** Most intervals for this range where every one still covers its fees; Infinity without fees. */
  maxProfitableGrids: number;
  breakevenSpacingPct: number;
  rows: GridRow[];
}

/** Grid bot: `grids` intervals (grids+1 levels), investment split equally in quote per interval.
 * Profit per completed round trip (buy level i → sell level i+1), fee on both sides. */
export function gridBot(lower: number, upper: number, grids: number, investment: number, feeRate: number, mode: GridMode = 'arithmetic'): GridResult {
  const levels: number[] = [];
  if (mode === 'arithmetic') {
    const d = (upper - lower) / grids;
    for (let i = 0; i <= grids; i++) levels.push(lower + i * d);
  } else {
    const r = (upper / lower) ** (1 / grids);
    for (let i = 0; i <= grids; i++) levels.push(lower * r ** i);
    levels[grids] = upper;
  }
  const perGridQuote = investment / grids;
  const rows: GridRow[] = [];
  for (let i = 0; i < grids; i++) {
    const buy = levels[i], sell = levels[i + 1];
    const qty = perGridQuote / buy;
    const net = qty * (sell - buy) - feeRate * qty * (buy + sell);
    rows.push({ buy, sell, netProfit: net, netPct: (net / perGridQuote) * 100 });
  }
  const pcts = rows.map((r) => r.netPct);
  const minNetPct = Math.min(...pcts);
  // Float noise must not turn an exact break-even interval into a profitable one.
  const unprofitableGrids = pcts.filter((p) => p <= 1e-9).length;
  return {
    levels, perGridQuote, minNetPct, maxNetPct: Math.max(...pcts), allGridsProfitable: unprofitableGrids === 0,
    unprofitableGrids, maxProfitableGrids: maxProfitableGrids(lower, upper, feeRate, mode),
    breakevenSpacingPct: ((2 * feeRate) / (1 - feeRate)) * 100, rows,
  };
}

/** The step of the tightest interval must exceed break-even b = 2f/(1 − f).
 * Arithmetic: the top interval is tightest, d/(U − d) > b. Geometric: all are equal, r − 1 > b. */
export function maxProfitableGrids(lower: number, upper: number, feeRate: number, mode: GridMode): number {
  if (feeRate <= 0) return Infinity;
  const b = (2 * feeRate) / (1 - feeRate);
  const bound = mode === 'arithmetic' ? ((upper - lower) * (1 + b)) / (b * upper) : Math.log(upper / lower) / Math.log(1 + b);
  return Math.max(0, Math.ceil(bound - 1e-9) - 1);
}

/** What an exchange's minimum order, in quote currency, allows. The smallest order of a grid is its share of the
 * investment: a buy costs exactly that, and the coins are always sold higher. */
export function gridMinimum(investment: number, grids: number, minOrder: number) {
  return { maxGrids: Math.floor(investment / minOrder + 1e-9), investment: grids * minOrder, tooSmall: investment / grids < minOrder * (1 - 1e-12) };
}

/** A price typed as 0.15 meets a level computed as 0.15000000000000002. */
const above = (a: number, b: number) => a > b * (1 + 1e-12);

export interface GridExit {
  price: number;
  /** Result of the bot and of buying and holding with the whole investment, fees included, unsold coins valued at `price`. */
  bot: number; hold: number;
  coins: number; quote: number;
}

/** What a spot grid is worth after a straight move from `start` to `price`, with no completed cycles on the way.
 *
 * Launch: an interval whose sell level is above `start` buys its coins at `start`; the others wait with a buy
 * order at their lower level. Every interval gets investment / grids. Fees are paid on top of each trade.
 * Holding pays one entry fee. Matches the example Bitsgap publishes (see formulas.test.ts). */
export function gridExit(levels: number[], investment: number, feeRate: number, start: number, price: number): GridExit {
  const grids = levels.length - 1, per = investment / grids;
  let coins = 0, quote = investment;
  for (let i = 0; i < grids; i++) {
    const buy = levels[i], sell = levels[i + 1];
    const atLaunch = above(sell, start);
    if (!atLaunch && above(price, buy)) continue;
    const qty = per / (atLaunch ? start : buy);
    quote -= per * (1 + feeRate);
    if (atLaunch && !above(sell, price)) quote += qty * sell * (1 - feeRate);
    else coins += qty;
  }
  return { price, coins, quote, bot: quote + coins * price - investment, hold: investment * (price / start - 1 - feeRate) };
}

export interface GridRecovery {
  /** Loss at the exit price and the full round trips at the average grid profit that would cover it. */
  loss: number; cycles: number | null;
  /** Price at which the coins are worth what they cost if the bot is stopped and nothing is sold on the way. */
  heldPrice: number;
  /** The same if the bot keeps selling each grid on the way up; null when even the top of the range is not enough. */
  runningPrice: number | null;
}

/** The way back after a fall through the whole range. A running bot sells its cheapest coins first, so it
 * needs a higher price than a stopped bot that holds them all. */
export function gridRecovery(levels: number[], investment: number, feeRate: number, start: number, price: number): GridRecovery | null {
  const grids = levels.length - 1, per = investment / grids;
  const exit = gridExit(levels, investment, feeRate, start, price);
  if (above(price, levels[0]) || exit.bot >= 0) return null;
  const lots = levels.slice(0, grids).map((buy, i) => ({ sell: levels[i + 1], qty: per / (above(levels[i + 1], start) ? start : buy) }));
  // Between two levels the value of the bot is linear in price: solve in the first segment that reaches zero.
  let cash = exit.quote - investment, coins = exit.coins, runningPrice: number | null = null;
  for (const lot of lots) {
    const zero = -cash / coins;
    if (zero <= lot.sell) { runningPrice = zero; break; }
    cash += lot.qty * lot.sell * (1 - feeRate);
    coins -= lot.qty;
  }
  const average = levels.slice(0, grids).reduce((sum, buy, i) => sum + (per / buy) * (levels[i + 1] - buy - feeRate * (buy + levels[i + 1])), 0) / grids;
  return {
    loss: -exit.bot, cycles: average > 0 ? Math.ceil(-exit.bot / average - 1e-9) : null,
    heldPrice: (investment - exit.quote) / exit.coins, runningPrice,
  };
}

export interface DcaStep {
  n: number; devPct: number; price: number; quote: number;
  totalQuote: number; totalBase: number; avgPrice: number; tpPrice: number;
  bounceNeededPct: number; netProfitAtTp: number;
  /** Sell price that returns everything spent, fees on every buy and on the sale included. */
  breakEvenPrice: number;
  /** Move from this fill to the break-even price, %: up for a long bot, down for a short one. */
  bounceToBreakEvenPct: number;
  /** The same profit in coins: what the money buys at the take-profit price, fees included. */
  netCoinsAtTp: number;
}
export interface DcaResult {
  /** Planned budget and deviation of every order, including orders that cannot exist. */
  maxCapital: number; maxCoveragePct: number; steps: DcaStep[];
  /** Orders with a price above zero. A long order needs a deviation below 100%. Never empty: the base order always fits. */
  placeable: DcaStep[];
}

export type DcaSide = 'long' | 'short';
export type DcaSize = 'quote' | 'coins';

/** DCA bot with safety orders (3Commas-style conventions). Sizes in quote currency, or in coins.
 * A short bot sells first, places its safety orders above the start price and buys back below the average.
 * Its totalQuote is the money received before fees and totalBase the coins sold, which a spot account must hold.
 * SO k deviation = dev·(1 + ss + … + ss^(k−1)) from the start price; SO k size = SO·vs^(k−1).
 * TP is measured from the average entry; fees are reported in netProfitAtTp. */
export function dcaBot(
  startPrice: number, baseOrder: number, safetyOrder: number, maxSo: number,
  deviationPct: number, stepScale: number, volumeScale: number, tpPct: number, feeRate = 0,
  side: DcaSide = 'long', sizeIn: DcaSize = 'quote',
): DcaResult {
  const dir = side === 'short' ? -1 : 1;
  const money = (size: number, price: number) => (sizeIn === 'coins' ? size * price : size);
  const fills = [{ n: 0, devPct: 0, price: startPrice, quote: money(baseOrder, startPrice) }];
  for (let k = 1; k <= maxSo; k++) {
    let s = 0;
    for (let j = 0; j < k; j++) s += stepScale ** j;
    const devPct = deviationPct * s;
    const price = startPrice * (1 - (dir * devPct) / 100);
    fills.push({ n: k, devPct, price, quote: money(safetyOrder * volumeScale ** (k - 1), price) });
  }
  let q = 0, b = 0;
  const steps: DcaStep[] = fills.map((f) => {
    q += f.quote; b += f.quote / f.price;
    const avgPrice = q / b, tpPrice = avgPrice * (1 + (dir * tpPct) / 100);
    const breakEvenPrice = (avgPrice * (1 + dir * feeRate)) / (1 - dir * feeRate);
    const netProfitAtTp = dir * (b * tpPrice - q) - feeRate * (q + b * tpPrice);
    return {
      ...f, totalQuote: q, totalBase: b, avgPrice, tpPrice, breakEvenPrice,
      bounceToBreakEvenPct: dir * (breakEvenPrice / f.price - 1) * 100,
      bounceNeededPct: dir * (tpPrice / f.price - 1) * 100,
      netProfitAtTp, netCoinsAtTp: netProfitAtTp / (tpPrice * (1 + feeRate)),
    };
  });
  const firstImpossible = side === 'short' ? -1 : steps.findIndex((s) => s.devPct >= 100 - 1e-9);
  return {
    maxCapital: q, maxCoveragePct: fills[fills.length - 1].devPct, steps,
    placeable: firstImpossible < 0 ? steps : steps.slice(0, firstImpossible),
  };
}

export type StopBasis = 'average' | 'start';
export interface DcaStop {
  /** Last order filled before the stop. */
  step: DcaStep;
  price: number;
  /** Money lost, with the fee on every buy and on the sale. */
  loss: number; lossPct: number;
  /** Short: coins missing after the money received buys back at the stop. */
  lossCoins: number;
  /** Take profits with only the base order filled that pay for one stop. Null when such a win earns nothing. */
  baseWins: number | null;
}

/** Where the price meets the stop: below a long bot, above a short one. It moves with the average entry after every fill, or stays at one
 * distance from the start price. A stop before the next order fires first, so that order never fills. */
export function dcaStop(steps: DcaStep[], stopPct: number, basis: StopBasis, feeRate = 0, side: DcaSide = 'long'): DcaStop | null {
  const dir = side === 'short' ? -1 : 1;
  if (!(stopPct > 0) || (dir > 0 && stopPct >= 100)) return null;
  const at = (s: DcaStep) => (basis === 'average' ? s.avgPrice : steps[0].price) * (1 - (dir * stopPct) / 100);
  const step = steps.find((s, i) => i === steps.length - 1 || (dir > 0 ? above(at(s), steps[i + 1].price) : above(steps[i + 1].price, at(s))))!;
  const price = at(step);
  const loss = dir * (step.totalQuote - step.totalBase * price) + feeRate * (step.totalQuote + step.totalBase * price);
  const win = steps[0].netProfitAtTp;
  // A zero target without fees leaves float noise, not a profit.
  const baseWins = win > steps[0].quote * 1e-9 ? Math.ceil(loss / win - 1e-9) : null;
  return { step, price, loss, lossPct: (loss / step.totalQuote) * 100, lossCoins: loss / (price * (1 + feeRate)), baseWins };
}
