export interface PositionSizeResult {
  side: 'long' | 'short';
  riskAmount: number;
  lossPerUnit: number;
  units: number;
  notional: number;
  margin: number;
  notionalToBalance: number;
}

/** Units to buy/sell so that hitting the stop loses `riskPct` of balance, including entry+exit taker fees.
 * feeRate is a fraction per side (0.00055 = 0.055%). Long when stop < entry. */
export function positionSize(
  balance: number, riskPct: number, entry: number, stop: number, feeRate = 0, leverage = 1,
): PositionSizeResult {
  const riskAmount = (balance * riskPct) / 100;
  const lossPerUnit = Math.abs(entry - stop) + feeRate * (entry + stop);
  const units = riskAmount / lossPerUnit;
  const notional = units * entry;
  return {
    side: stop < entry ? 'long' : 'short', riskAmount, lossPerUnit, units, notional,
    margin: notional / leverage, notionalToBalance: notional / balance,
  };
}

/** Price a market stop is filled at. `slippage` is a fraction of the stop price, always against the trader. */
export function stopFill(entry: number, stop: number, slippage: number): number {
  return stop * (stop < entry ? 1 - slippage : 1 + slippage);
}

/** Isolated liquidation price before closing fees: long E(1 − 1/L) ÷ (1 − m), short E(1 + 1/L) ÷ (1 + m).
 * Bybit's published USDT contract formula without added margin and with a zero tier deduction
 * (https://www.bybit.com/en/help-center/article/UTA-Trading-Rules-Liquidation-Process, checked 2026-12-22).
 * `extraMargin` is per unit. 0 = a long that cannot be liquidated. Null when the leverage leaves no
 * margin above the maintenance requirement. */
export function liquidationPrice(side: 'long' | 'short', entry: number, leverage: number, maintenance: number, extraMargin = 0): number | null {
  if (!(entry > 0) || !(leverage >= 1) || !(maintenance >= 0) || maintenance >= 1 || 1 / leverage + extraMargin / entry <= maintenance) return null;
  const sign = side === 'long' ? 1 : -1;
  return Math.max(0, (entry - sign * (entry / leverage + extraMargin)) / (1 - sign * maintenance));
}

/** Leverage at which the estimated liquidation price reaches `exit`. Below 1 when no leverage keeps it farther away. */
export function leverageAtLiquidation(entry: number, exit: number, maintenance: number): number {
  return exit < entry ? 1 / (1 - (exit * (1 - maintenance)) / entry) : 1 / ((exit * (1 + maintenance)) / entry - 1);
}

/** Highest whole leverage that keeps liquidation strictly beyond `exit`; 0 when even 1x does not. */
export function maxSafeLeverage(entry: number, exit: number, maintenance: number): number {
  return Math.max(0, Math.ceil(leverageAtLiquidation(entry, exit, maintenance) - 1e-9) - 1);
}

export interface TargetResult {
  /** After entry and exit fees. */
  netProfit: number;
  /** Net profit ÷ planned loss, both after costs. */
  netRewardRisk: number;
  /** Win rate at which these wins and losses cancel out. Null when the target does not cover its fees. */
  breakEvenWinRate: number | null;
}

/** Null when the target is on the losing side of the entry. */
export function targetResult(r: PositionSizeResult, entry: number, target: number, feeRate: number): TargetResult | null {
  const move = r.side === 'long' ? target - entry : entry - target;
  if (!(move > 0) || !(target > 0)) return null;
  const netProfit = r.units * (move - feeRate * (entry + target));
  const netRewardRisk = netProfit / r.riskAmount;
  return { netProfit, netRewardRisk, breakEvenWinRate: netRewardRisk > 0 ? 1 / (1 + netRewardRisk) : null };
}

export interface KellyResult { fullKelly: number; applied: number; edgePositive: boolean }

/** Kelly fraction f* = W − (1 − W) / R. `fraction` applies fractional Kelly (0.5 = half Kelly). */
export function kelly(winRate: number, payoffRatio: number, fraction = 1): KellyResult {
  const f = winRate - (1 - winRate) / payoffRatio;
  return { fullKelly: f, applied: Math.max(0, f) * fraction, edgePositive: f > 0 };
}
