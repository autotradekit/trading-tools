import { gridBot, dcaBot } from './bots.ts';
import { lotSize, pipValue } from './forex.ts';
import { kellyRange } from './kelly.ts';
import { propDrawdown, simulateChallenge } from './prop.ts';
import { kelly, liquidationPrice, positionSize } from './risk.ts';

const pip = pipValue(1, 0.0001, 100_000, 1);
console.log(`EURUSD, 1 lot: ${pip.toFixed(2)} USD per pip`);
console.log(`Risk 1% of 10,000 with a 30-pip stop: ${lotSize(10_000, 1, 30, pip).lots} lots`);

const position = positionSize(5_000, 1, 60_000, 58_800, 0.00055, 10);
console.log(`Risk 1% of 5,000, entry 60,000, stop 58,800, fee 0.055%: ${position.units.toFixed(5)} BTC`);
console.log(`Estimated liquidation at 10x, 0.5% maintenance: ${liquidationPrice('long', 60_000, 10, 0.005)?.toFixed(2)}`);

const [low, high] = kellyRange(0.55, 1.5, 100);
console.log(`Kelly for 55% wins and a payoff of 1.5: ${(kelly(0.55, 1.5).fullKelly * 100).toFixed(1)}%`);
console.log(`The same after only 100 trades: from ${(low * 100).toFixed(1)}% to ${(high * 100).toFixed(1)}%`);

const grid = gridBot(50_000, 70_000, 20, 10_000, 0.001);
console.log(`Grid 50,000 to 70,000, 20 grids, fee 0.1%: ${grid.minNetPct.toFixed(2)}% to ${grid.maxNetPct.toFixed(2)}% per grid`);
const dca = dcaBot(100, 10, 20, 5, 1, 1.5, 1.5, 1.5, 0.001);
console.log(`DCA bot, 5 safety orders: ${dca.maxCapital.toFixed(2)} in total, last order ${dca.maxCoveragePct.toFixed(2)}% below the start`);

const room = propDrawdown(50_000, 5, 'trailing', 51_200, 50_400, 50_400, 0);
console.log(`50K account, 5% trailing loss, peak 51,200, balance 50,400: ${room.room.toFixed(2)} left`);
const run = simulateChallenge({
  targetPct: 10, maxLossPct: 10, mode: 'static', dailyLossPct: 5,
  winRate: 0.45, rewardRisk: 1.5, riskPct: 1, tradesPerDay: 2, maxDays: 0,
});
console.log(`Challenge, 10% target, 10% loss limit, 5% daily, 45% wins at 1.5R, 1% risk: ${(run.pass * 100).toFixed(1)}% of runs pass`);
