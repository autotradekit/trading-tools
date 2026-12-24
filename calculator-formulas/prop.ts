/** Prop firm math. Source of truth: reference/calc_ref.py (golden vectors). */

export type DdMode = 'static' | 'trailing';
export type DailyBasis = 'initial' | 'day_start';
export interface PropDrawdownResult {
  overallFloor: number; dailyFloor: number | null; floor: number;
  binding: 'daily' | 'overall'; room: number; losingTradesLeft: number;
}

/** Binding loss floor of a prop account and the room left before a breach. */
export function propDrawdown(
  account: number, maxLossPct: number, mode: DdMode, peak: number, balance: number, dayStart: number,
  dailyLossPct: number, dailyBasis: DailyBasis = 'initial', lockAtInitial = true, riskPerTrade = 0,
): PropDrawdownResult {
  const dd = (account * maxLossPct) / 100;
  let overall = mode === 'static' ? account - dd : peak - dd;
  if (mode === 'trailing' && lockAtInitial) overall = Math.min(overall, account);
  const base = dailyBasis === 'initial' ? account : dayStart;
  const daily = dailyLossPct > 0 ? dayStart - (base * dailyLossPct) / 100 : -Infinity;
  const floor = Math.max(overall, daily);
  const room = balance - floor;
  return {
    overallFloor: overall, dailyFloor: dailyLossPct > 0 ? daily : null, floor,
    binding: daily > overall ? 'daily' : 'overall', room,
    losingTradesLeft: riskPerTrade > 0 && room > 0 ? Math.floor(room / riskPerTrade) : 0,
  };
}

/** Probability that a ±1 walk with P(+1)=p reaches +up before −down (gambler's ruin). */
export function ruinPassProb(p: number, up: number, down: number): number {
  if (p === 0.5) return down / (up + down);
  const r = (1 - p) / p;
  return (1 - r ** down) / (1 - r ** (up + down));
}

/** Small fast seeded PRNG so results are reproducible (same inputs + seed → same numbers). */
export function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export interface ChallengeParams {
  targetPct: number;      // profit target, % of initial balance
  maxLossPct: number;     // overall loss limit, % of initial
  mode: DdMode | 'eod';
  lockAtInitial?: boolean; // false: the trailing floor keeps rising above the initial balance (default true)
  bestDayPct?: number;   // 0 disables the best day share test
  strict?: boolean;
  passAtTarget?: boolean; // an end-of-day account passes as soon as the balance reaches the target, not at the close
  minDays?: number;
  dailyEffect?: 'fail' | 'pause' | 'conditional';
  dailyFits?: boolean; // the day ends when the loss of the next trade would go past the daily limit
  dailyLossPct: number;   // 0 = no daily limit; measured from day-start balance, % of initial
  winRate: number;        // 0..1
  rewardRisk: number;     // average win ÷ average loss
  riskPct: number;        // loss per losing trade, % of initial (fixed-dollar risk)
  tradesPerDay: number;
  maxDays: number;        // 0 = no time limit (capped at 2000 days)
  sims?: number;
  seed?: number;
  /** Called once per simulated attempt with its result and the trading days it took. */
  onRun?: (passed: boolean, days: number) => void;
  maxTrades?: number;     // safety cap per simulated challenge; runs that reach it count as timeout
}
export interface ChallengeResult {
  pass: number; failOverall: number; failDaily: number; timeout: number;
  medianDaysToPass: number | null; sims: number;
}

/** Monte Carlo of a prop challenge. Amounts in % of the initial balance. Each trade either wins
 * riskPct×rewardRisk or loses riskPct. Breaches are checked after every trade. */
export function simulateChallenge(p: ChallengeParams): ChallengeResult {
  const sims = p.sims ?? 10000;
  const rand = mulberry32(p.seed ?? 42);
  const win = p.riskPct * p.rewardRisk, loss = p.riskPct;
  const days = p.maxDays > 0 ? p.maxDays : 2000;
  const cap = p.maxTrades ?? 1000;
  const atClose = p.mode === 'eod' || !!p.bestDayPct || !!p.minDays;
  let pass = 0, fo = 0, fd = 0, to = 0;
  const passDays: number[] = [];
  for (let s = 0; s < sims; s++) {
    let eq = 0, peak = 0, outcome = 0, n = 0, best = 0, last = 0;
    for (let d = 1; d <= days && !outcome; d++) {
      last = d;
      const dayStart = eq;
      for (let t = 0; t < p.tradesPerDay; t++) {
        if (p.dailyFits && eq - loss < dayStart - p.dailyLossPct - 1e-12) break;
        if (++n > cap) { outcome = 4; break; }
        eq += rand() < p.winRate ? win : -loss;
        if (p.mode === 'trailing' && eq > peak) peak = eq;
        const floor = p.mode === 'static' ? -p.maxLossPct : Math.min(peak - p.maxLossPct, p.lockAtInitial === false ? Infinity : 0);
        if (eq <= floor + 1e-12) { outcome = 2; break; }
        if (p.dailyLossPct > 0 && dayStart - eq >= p.dailyLossPct - 1e-12) {
          if (p.dailyEffect !== 'pause' && !(p.dailyEffect === 'conditional' && eq >= -1e-12)) outcome = 3;
          break;
        }
        if ((!atClose || p.passAtTarget) && eq >= p.targetPct - 1e-12) { outcome = 1; passDays.push(d); break; }
      }
      if (!outcome && atClose) {
        if (p.mode === 'eod') peak = Math.max(peak,eq);
        best = Math.max(best,eq-dayStart);
        if (d < (p.minDays ?? 0) || eq < p.targetPct - 1e-12) continue;
        const allowed = eq * (p.bestDayPct ?? 0) / 100;
        if (p.bestDayPct && (p.strict ? best >= allowed - 1e-12 : best > allowed + 1e-12)) continue;
        outcome = 1;
        passDays.push(d);
      }
    }
    p.onRun?.(outcome === 1, last);
    if (outcome === 1) pass++; else if (outcome === 2) fo++; else if (outcome === 3) fd++; else to++; // 0 or 4 = undecided
  }
  passDays.sort((a, b) => a - b);
  return {
    pass: pass / sims, failOverall: fo / sims, failDaily: fd / sims, timeout: to / sims,
    medianDaysToPass: passDays.length ? passDays[Math.floor(passDays.length / 2)] : null, sims,
  };
}
