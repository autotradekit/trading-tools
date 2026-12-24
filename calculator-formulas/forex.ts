/** Forex math. Source of truth: reference/calc_ref.py (golden vectors). */

/** Value of one pip in account currency.
 * quoteToAccount: account-currency value of one unit of the quote currency
 * (USD account: EURUSD → 1, USDJPY @150 → 1/150, EURGBP with GBPUSD 1.27 → 1.27). */
export function pipValue(lots: number, pipSize: number, contractSize: number, quoteToAccount: number): number {
  return lots * contractSize * pipSize * quoteToAccount;
}

export interface LotSizeResult {
  riskAmount: number;
  rawLots: number;
  lots: number;
  actualRisk: number;
  actualRiskPct: number;
  belowMinLot: boolean;
}

/** Lots that risk `riskPct` of `balance` with a stop of `stopPips`. Always rounds DOWN to the lot step.
 * `commissionPerLot` is the round-trip commission in account currency; it is part of the loss at the stop. */
export function lotSize(
  balance: number, riskPct: number, stopPips: number, pipValuePerLot: number,
  lotStep = 0.01, minLot = 0.01, maxLot = 100, commissionPerLot = 0,
): LotSizeResult {
  const riskAmount = (balance * riskPct) / 100;
  const lossPerLot = stopPips * pipValuePerLot + commissionPerLot;
  const rawLots = riskAmount / lossPerLot;
  let lots = Math.floor(rawLots / lotStep + 1e-9) * lotStep;
  lots = Number(Math.min(maxLot, lots).toFixed(8));
  const belowMinLot = lots < minLot;
  const actualRisk = belowMinLot ? 0 : lots * lossPerLot;
  return { riskAmount, rawLots, lots: belowMinLot ? 0 : lots, actualRisk, actualRiskPct: (actualRisk / balance) * 100, belowMinLot };
}

/** Price size of one broker point, the unit swap rates are published in. A currency pair point is a
 * tenth of a pip. Gold has no agreed pip (0.01 or 0.10), but its usual point is $0.01 either way. */
export function swapPoint(symbol: string, pipSize: number): number {
  return symbol === 'XAUUSD' ? 0.01 : pipSize / 10;
}

/** How many triple-swap days a run of weekday nights normally contains. Holidays can move the day. */
export function tripleDayRange(weekdayNights: number): { min: number; max: number } {
  return { min: Math.floor(weekdayNights / 5), max: Math.ceil(weekdayNights / 5) };
}

/** Overnight swap in account currency. swapPoints as published by the broker (per lot per night, sign included).
 * Nights are weekday nights: nothing is charged on Saturday and Sunday. Each triple-swap day inside the holding period adds 2 extra nights. */
export function swapCost(
  lots: number, swapPoints: number, pointSize: number, contractSize: number,
  quoteToAccount: number, nights: number, tripleDays = 0,
): number {
  return lots * contractSize * pointSize * swapPoints * quoteToAccount * (nights + 2 * tripleDays);
}

/** Instrument presets for a USD account. pipSize follows the most common broker convention;
 * brokers differ (e.g. gold), so the UI always lets the user override it. */
export interface Instrument { symbol: string; pipSize: number; contractSize: number; quote: string }
export const INSTRUMENTS: Instrument[] = [
  { symbol: 'EURUSD', pipSize: 0.0001, contractSize: 100_000, quote: 'USD' },
  { symbol: 'GBPUSD', pipSize: 0.0001, contractSize: 100_000, quote: 'USD' },
  { symbol: 'AUDUSD', pipSize: 0.0001, contractSize: 100_000, quote: 'USD' },
  { symbol: 'USDJPY', pipSize: 0.01, contractSize: 100_000, quote: 'JPY' },
  { symbol: 'USDCHF', pipSize: 0.0001, contractSize: 100_000, quote: 'CHF' },
  { symbol: 'USDCAD', pipSize: 0.0001, contractSize: 100_000, quote: 'CAD' },
  { symbol: 'EURGBP', pipSize: 0.0001, contractSize: 100_000, quote: 'GBP' },
  { symbol: 'EURJPY', pipSize: 0.01, contractSize: 100_000, quote: 'JPY' },
  { symbol: 'GBPJPY', pipSize: 0.01, contractSize: 100_000, quote: 'JPY' },
  { symbol: 'XAUUSD', pipSize: 0.01, contractSize: 100, quote: 'USD' },
];

/** Currencies quoted as USDxxx (rate input is USDxxx price) vs xxxUSD (rate input is xxxUSD price). */
const USD_BASE = new Set(['JPY', 'CHF', 'CAD']);
/** Pair whose price the user must enter to convert `quote` to USD, or null when quote is USD. */
export function conversionPair(quote: string): string | null {
  if (quote === 'USD') return null;
  return USD_BASE.has(quote) ? `USD${quote}` : `${quote}USD`;
}
/** USD value of one unit of `quote`, given the price of conversionPair(quote). */
export function quoteToUsd(quote: string, pairPrice: number): number {
  if (quote === 'USD') return 1;
  return USD_BASE.has(quote) ? 1 / pairPrice : pairPrice;
}
