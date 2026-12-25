/** Checks the formulas against a separate Python version, published examples and independent simulations. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { dcaBot, dcaStop, gridBot, gridExit, gridRecovery } from './bots.ts';
import { conversionPair, lotSize, pipValue, quoteToUsd, swapCost } from './forex.ts';
import { goldLot, goldPips, goldPipValue, goldTrade } from './gold.ts';
import { drawdownOdds, kellyRange } from './kelly.ts';
import { type ChallengeParams, mulberry32, propDrawdown, ruinPassProb, simulateChallenge } from './prop.ts';
import { kelly, leverageAtLiquidation, liquidationPrice, maxSafeLeverage, positionSize, stopFill, targetResult } from './risk.ts';

const near = (actual: number, expected: number, within: number, what = '') =>
  assert.ok(Math.abs(actual - expected) <= within, `${what} ${actual} is not within ${within} of ${expected}`);

/** Every value of the Python result (snake_case) equals the TypeScript one (camelCase) to 1e-9, relative above 1. */
function same(ts: any, py: any, path: string) {
  if (typeof py === 'number') near(ts, py, 1e-9 * Math.max(1, Math.abs(py)), path);
  else if (Array.isArray(py)) {
    assert.equal(ts.length, py.length, path);
    py.forEach((value, i) => same(ts[i], value, `${path}[${i}]`));
  } else if (py && typeof py === 'object') {
    for (const [key, value] of Object.entries(py)) same(ts[key.replace(/_([a-z])/g, (_, c) => c.toUpperCase())], value, `${path}.${key}`);
  } else assert.equal(ts, py, path);
}

const functions: Record<string, (...args: any[]) => unknown> = {
  pip_value: pipValue, lot_size: lotSize, position_size: positionSize, kelly, grid_bot: gridBot,
  dca_bot: dcaBot, prop_drawdown: propDrawdown, ruin_pass_prob: ruinPassProb, swap: swapCost,
};
const vectors: Record<string, { case: string; in: unknown[]; out: unknown }[]> =
  JSON.parse(readFileSync(new URL('./reference/golden_vectors.json', import.meta.url), 'utf8'));

test('every case of the Python reference', async (t) => {
  assert.deepEqual(Object.keys(vectors).sort(), Object.keys(functions).sort());
  for (const [name, cases] of Object.entries(vectors))
    for (const c of cases) await t.test(`${name}: ${c.case}`, () => same(functions[name](...c.in), c.out, name));
});

test('a lot size never risks more than planned', () => {
  for (let stop = 1; stop < 300; stop += 7) assert.ok(lotSize(10_000, 1, stop, 10).actualRisk <= 100 + 1e-9);
  // 100 of risk, 200 lost at the stop and 7 of commission per lot: 0.483 lots before rounding.
  assert.equal(lotSize(10_000, 1, 20, 10, 0.01, 0.01, 100, 7).lots, 0.48);
});

test('conversion to dollars uses the pair as it is quoted', () => {
  assert.deepEqual([conversionPair('USD'), conversionPair('JPY'), conversionPair('GBP')], [null, 'USDJPY', 'GBPUSD']);
  near(quoteToUsd('JPY', 150), 1 / 150, 1e-12);
  assert.equal(quoteToUsd('GBP', 1.27), 1.27);
});

test('gold: exact lot steps are kept, a size below the minimum shows what it would take', () => {
  assert.equal(goldLot({ balance: 2_900, riskPct: 1, stop: 1, ounces: 100 })!.lots, 0.29);
  const small = goldLot({ balance: 500, riskPct: 1, stop: 15, ounces: 100 })!;
  assert.equal(small.lots, 0);
  near(small.minimum!.balanceNeeded, 1_500, 1e-9);
  assert.equal(goldPips(15, 0.1), 150);
  near(goldPipValue(0.5, 100, 0.1), 5, 1e-12);
  const sell = goldTrade({ side: 'short', entry: 4_100, exit: 4_099.7, lots: 0.1, ounces: 100 })!;
  assert.equal(sell.move, 0.3);
  near(sell.profit, 3, 1e-12);
});

test('liquidation price: published examples', () => {
  // Bybit help center, Liquidation Process, example 1 (read 2026-12-22): 3,000 USDT of margin added, taker fee 0.055%.
  near(liquidationPrice('long', 40_000, 50, 0.005, 3000 / (1 - 0.00055))!, 36_380.25, 0.005);
  // Bitsgap (read 2026-12-22): long at 50,000 with a 0.4% maintenance rate.
  for (const [leverage, price] of [[5, 40_160.64], [10, 45_180.72], [20, 47_690.76]])
    near(liquidationPrice('long', 50_000, leverage, 0.004)!, price, 0.005);
  near(leverageAtLiquidation(50_000, 48_000, 0.004), 22.81, 0.05);
  assert.equal(liquidationPrice('long', 100, 200, 0.005), null);
});

test('liquidation price: exactly the maintenance margin is left, long and short', () => {
  const random = mulberry32(6);
  for (let i = 0; i < 2000; i++) {
    const entry = 10 ** (random() * 10 - 5), rate = random() * 0.05, leverage = 1 + random() * (1 / (rate + 0.001) - 1);
    for (const side of ['long', 'short'] as const) {
      const price = liquidationPrice(side, entry, leverage, rate)!;
      const left = entry / leverage + (side === 'long' ? price - entry : entry - price);
      near((left - price * rate) / entry, 0, 1e-10, side);
    }
  }
});

test('the highest leverage keeps liquidation beyond the stop, one step more does not', () => {
  const random = mulberry32(7);
  for (let i = 0; i < 2000; i++) {
    const entry = 10 ** (random() * 10 - 5), rate = random() * 0.03, stop = entry * (0.3 + random() * 1.6);
    const survives = (leverage: number) => entry / leverage - Math.abs(entry - stop) > stop * rate;
    const max = maxSafeLeverage(entry, stop, rate);
    if (max >= 1) assert.ok(survives(max));
    assert.ok(!survives(max + 1));
  }
});

test('position size: the loss at a slipped stop with fees equals the planned risk', () => {
  const random = mulberry32(8);
  for (let i = 0; i < 2000; i++) {
    const entry = 10 ** (random() * 10 - 5), stop = entry * (1 + (0.001 + random() * 0.3) * (i % 2 ? 1 : -1)), fee = random() * 0.01;
    const exit = stopFill(entry, stop, random() * 0.05);
    const { units } = positionSize(10_000, 1, entry, exit, fee);
    near(units * (Math.abs(entry - exit) + fee * (entry + exit)), 100, 1e-8);
  }
});

test('target: published Bitsgap example (read 2026-12-22)', () => {
  const position = positionSize(10_000, 1, 50_000, 48_000, 0.0005, 5);
  near(position.margin, 488.04, 0.005);
  const target = targetResult(position, 50_000, 54_000, 0.0005)!;
  near(target.netProfit, 192.68, 0.005);
  near(target.breakEvenWinRate! * target.netProfit, (1 - target.breakEvenWinRate!) * position.riskAmount, 1e-9);
});

test('grid bot outside its range: published Bitsgap example (read 2026-12-22)', () => {
  const { levels } = gridBot(45_000, 55_000, 20, 1_000, 0.001, 'geometric');
  near(gridExit(levels, 1_000, 0.001, 50_000, 55_000).bot, 24.91, 0.005);
  near(gridExit(levels, 1_000, 0.001, 50_000, 40_500).bot, -165.69, 0.005);
  const back = gridRecovery(levels, 1_000, 0.001, 50_000, 40_500)!;
  near(back.heldPrice, 48_533, 0.5);
  near(back.cycles!, 411, 1);
  // A bot that keeps selling on the way up ends at zero at its own, higher price.
  assert.ok(back.runningPrice! > back.heldPrice);
  const per = 1_000 / 20;
  let result = 0;
  levels.slice(0, -1).forEach((buy, i) => {
    const sell = levels[i + 1], bought = sell > 50_000 ? 50_000 : buy;
    result += (per / bought) * (back.runningPrice! >= sell ? sell * 0.999 : back.runningPrice!) - per * 1.001;
  });
  near(result, 0, 1e-6);
});

test('grid bot: one more grid than the maximum no longer covers its fees', () => {
  for (const mode of ['arithmetic', 'geometric'] as const) {
    const max = gridBot(50_000, 70_000, 20, 10_000, 0.001, mode).maxProfitableGrids;
    assert.ok(gridBot(50_000, 70_000, max, 10_000, 0.001, mode).allGridsProfitable);
    assert.ok(!gridBot(50_000, 70_000, max + 1, 10_000, 0.001, mode).allGridsProfitable);
  }
});

test('grid bot outside its range: the same result as an order-by-order walk', () => {
  const random = mulberry32(9);
  for (let k = 0; k < 500; k++) {
    const lower = 1 + random() * 100, upper = lower * (1.05 + random()), fee = random() * 0.002;
    const { levels } = gridBot(lower, upper, 1 + Math.floor(random() * 60), 1_000, fee, random() < 0.5 ? 'arithmetic' : 'geometric');
    const start = lower * (0.9 + random() * 0.6), price = lower * (0.5 + random() * 2), per = 1_000 / (levels.length - 1);
    let cash = 0, coins = 0;
    levels.slice(0, -1).forEach((buy, i) => {
      const sell = levels[i + 1];
      if (sell > start) {
        cash -= per * (1 + fee);
        if (price >= sell) cash += (per / start) * sell * (1 - fee); else coins += per / start;
      } else if (price <= buy) { cash -= per * (1 + fee); coins += per / buy; }
    });
    near(gridExit(levels, 1_000, fee, start, price).bot, cash + coins * price, 1e-7);
  }
});

test('DCA bot: published Bitsgap example (read 2026-12-22) and the break-even price', () => {
  const last = dcaBot(100, 100, 100, 4, 2, 1, 1, 1.5, 0.001).steps[4];
  near(last.avgPrice, 95.92, 0.005);
  near(last.breakEvenPrice, 96.11, 0.005);
  near(last.netProfitAtTp, 6.49, 0.005);
  near(last.totalBase * last.breakEvenPrice * 0.999, last.totalQuote * 1.001, 1e-9);
  near(dcaStop(dcaBot(100, 100, 100, 4, 2, 1, 1, 1.5).steps, 15, 'start')!.loss, 56.9, 0.05);
});

test('short DCA bot: published Bitsgap example (read 2026-12-24) and the stop above the average', () => {
  const { steps } = dcaBot(100, 1, 1, 4, 2, 1, 1, 1.5, 0, 'short', 'coins'), last = steps[4];
  near(last.price, 108, 1e-9);
  near(last.avgPrice, 104, 1e-9);
  near(last.tpPrice, 102.44, 1e-9);
  near(last.totalBase + last.netCoinsAtTp, 5.0761, 0.00005);
  const stop = dcaStop(steps, 10, 'average', 0, 'short')!;
  near(stop.price, 114.4, 1e-9);
  near(stop.loss, 5 * 114.4 - 520, 1e-9);
  near(stop.lossCoins, 5 - 520 / 114.4, 1e-9);
});

test('DCA stop: the same order and price as a price that falls in small steps', () => {
  const random = mulberry32(4), STEPS = 20_000;
  for (let k = 0; k < 60; k++) {
    const { placeable } = dcaBot(100, 1 + random() * 100, 1 + random() * 100, Math.floor(random() * 8), 0.5 + random() * 5, 0.8 + random(), 0.8 + random(), 1.5);
    const pct = 1 + random() * 40, basis = k % 2 ? 'average' : 'start', stop = dcaStop(placeable, pct, basis)!;
    let coins = 0, spent = 0, filled = 0, price = 100;
    for (let i = 0; i <= STEPS; i++) {
      price = 100 * (1 - i / STEPS);
      while (filled < placeable.length && price <= placeable[filled].price) { coins += placeable[filled].quote / placeable[filled].price; spent += placeable[filled++].quote; }
      if (price <= (basis === 'average' ? spent / coins : 100) * (1 - pct / 100)) break;
    }
    assert.equal(stop.step.n + 1, filled);
    near(stop.price, price, 0.01);
    near(stop.loss, spent - coins * stop.price, 1e-9 * spent);
    assert.equal(stop.baseWins, Math.ceil(stop.loss / placeable[0].netProfitAtTp - 1e-9));
  }
});

test('challenge simulation: agrees with the exact gambler\'s ruin formula', () => {
  for (const [winRate, targetPct, maxLossPct] of [[0.5, 10, 10], [0.55, 10, 10], [0.45, 8, 5]]) {
    const run = simulateChallenge({ mode: 'static', dailyLossPct: 0, rewardRisk: 1, riskPct: 1, tradesPerDay: 1, maxDays: 0, sims: 20_000, winRate, targetPct, maxLossPct });
    near(run.pass, ruinPassProb(winRate, targetPct, maxLossPct), 0.015);
    near(run.pass + run.failOverall + run.failDaily + run.timeout, 1, 1e-12);
  }
});

/** Certain wins or losses make a run exact: 1% per trade, two trades a day, 5% target, 4% loss limit. */
const certain = (winRate: 0 | 1, rules: Partial<ChallengeParams> = {}) => {
  const run = simulateChallenge({ mode: 'static', dailyLossPct: 0, rewardRisk: 1, riskPct: 1, tradesPerDay: 2, maxDays: 30, sims: 10, winRate, targetPct: 5, maxLossPct: 4, ...rules });
  return [run.pass, run.failOverall, run.failDaily, run.timeout, run.medianDaysToPass];
};

test('challenge simulation: each rule ends a certain run where it should', () => {
  assert.deepEqual(certain(1), [1, 0, 0, 0, 3]);
  assert.deepEqual(certain(1, { minDays: 5 }), [1, 0, 0, 0, 5]);
  // The best day is 2%. It is 33% of the profit after three days and 25% after four.
  assert.deepEqual(certain(1, { bestDayPct: 30 }), [1, 0, 0, 0, 4]);
  assert.deepEqual(certain(1, { maxDays: 2 }), [0, 0, 0, 1, null]);
  assert.deepEqual(certain(0), [0, 1, 0, 0, null]);
  assert.deepEqual(certain(0, { dailyLossPct: 2 }), [0, 0, 1, 0, null]);
  assert.deepEqual(certain(0, { dailyLossPct: 2, dailyEffect: 'pause' }), [0, 1, 0, 0, null]);
  // The next trade would go past the daily limit of 0.5%, so no trade is ever opened.
  assert.deepEqual(certain(0, { dailyLossPct: 0.5, dailyFits: true }), [0, 0, 0, 1, null]);
});

test('challenge simulation: median days to pass', () => {
  // Two wins up at 60%: 36.0% pass on day 2 and 17.3% on day 4, so the median is 4.
  assert.equal(simulateChallenge({ mode: 'static', dailyLossPct: 0, rewardRisk: 1, riskPct: 1, tradesPerDay: 1, maxDays: 0, winRate: 0.6, targetPct: 2, maxLossPct: 50 }).medianDaysToPass, 4);
});

test('challenge simulation: a stricter loss limit passes less often', () => {
  const pass = (rules: Partial<ChallengeParams>) => simulateChallenge({
    mode: 'static', dailyLossPct: 0, rewardRisk: 1.5, riskPct: 0.4, tradesPerDay: 2, maxDays: 0, winRate: 0.45, targetPct: 6, maxLossPct: 4, ...rules }).pass;
  const endOfDay = pass({ mode: 'eod' });
  assert.ok(pass({}) > endOfDay);
  assert.ok(endOfDay > pass({ mode: 'trailing' }));
  assert.ok(endOfDay > pass({ mode: 'eod', lockAtInitial: false }));
});

test('trailing loss limit: the floor locks at the initial balance or keeps rising', () => {
  const floor = (lock: boolean) => propDrawdown(50_000, 4, 'trailing', 52_900, 52_500, 52_900, 0, 'initial', lock).overallFloor;
  assert.equal(floor(true), 50_000);
  assert.equal(floor(false), 50_900);
});

test('Kelly drawdowns: certain wins never draw down, certain losses lose everything', () => {
  assert.deepEqual(drawdownOdds(1, 1.5, [1], 0.1)[0], { median: 0, hitLimit: 0 });
  assert.deepEqual(drawdownOdds(0, 1.5, [1], 0.1)[0], { median: 1, hitLimit: 1 });
  // Larger wins recover a loss sooner.
  const median = (payoff: number) => drawdownOdds(0.55, payoff, [0.02], 0.1)[0].median;
  assert.ok(median(3) < median(1.5));
  const [low, high] = kellyRange(0.55, 1.5, 100);
  assert.ok(low < kelly(0.55, 1.5).fullKelly && kelly(0.55, 1.5).fullKelly < high);
});
