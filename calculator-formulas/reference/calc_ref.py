"""Reference implementation of the site calculators (stdlib only).
It is the source of truth for the formulas: the TypeScript modules must reproduce
golden_vectors.json to within 1e-9 (relative). Run: python3 calc_ref.py > golden_vectors.json"""
import json, math

# ---------- Forex: pip value ----------
def pip_value(lots, pip_size, contract_size, quote_to_account):
    """Value of one pip in account currency.
    quote_to_account: how many account-currency units one unit of the quote currency is worth
    (USD account: EURUSD -> 1; USDJPY @150 -> 1/150; EURGBP with GBPUSD 1.27 -> 1.27)."""
    return lots * contract_size * pip_size * quote_to_account

# ---------- Forex: lot size from risk ----------
def lot_size(balance, risk_pct, stop_pips, pip_value_per_lot, lot_step=0.01, min_lot=0.01, max_lot=100.0):
    risk_amount = balance * risk_pct / 100
    raw = risk_amount / (stop_pips * pip_value_per_lot)
    lots = math.floor(raw / lot_step + 1e-9) * lot_step          # always round DOWN: never exceed the risk
    lots = round(min(max_lot, lots), 8)
    below_min = lots < min_lot
    actual_risk = 0.0 if below_min else lots * stop_pips * pip_value_per_lot
    return {"risk_amount": risk_amount, "raw_lots": raw, "lots": 0.0 if below_min else lots,
            "actual_risk": actual_risk, "actual_risk_pct": actual_risk / balance * 100, "below_min_lot": below_min}

# ---------- Generic position size (crypto/stocks, any asset with a price) ----------
def position_size(balance, risk_pct, entry, stop, fee_rate=0.0, leverage=1.0):
    """fee_rate = taker fee per side as a fraction (0.00055 = 0.055%). Long if stop<entry, short otherwise."""
    risk_amount = balance * risk_pct / 100
    per_unit = abs(entry - stop) + fee_rate * (entry + stop)        # loss per unit incl. entry+exit fees
    units = risk_amount / per_unit
    notional = units * entry
    return {"side": "long" if stop < entry else "short", "risk_amount": risk_amount, "loss_per_unit": per_unit,
            "units": units, "notional": notional, "margin": notional / leverage,
            "notional_to_balance": notional / balance}

# ---------- Kelly ----------
def kelly(win_rate, payoff_ratio, fraction=1.0):
    """win_rate in [0,1]; payoff_ratio = avg win / avg loss. Returns share of capital to risk per trade."""
    f = win_rate - (1 - win_rate) / payoff_ratio
    return {"full_kelly": f, "applied": max(0.0, f) * fraction, "edge_positive": f > 0}

# ---------- Grid bot ----------
def grid_bot(lower, upper, grids, investment, fee_rate, mode="arithmetic"):
    """grids = number of intervals N (N+1 price levels). Investment split equally in quote per interval.
    Profit per round trip (buy at level i, sell at level i+1), fees on both sides."""
    if mode == "arithmetic":
        d = (upper - lower) / grids
        levels = [lower + i * d for i in range(grids + 1)]
    else:
        r = (upper / lower) ** (1 / grids)
        levels = [lower * r ** i for i in range(grids + 1)]
    per_grid_quote = investment / grids
    rows = []
    for i in range(grids):
        buy, sell = levels[i], levels[i + 1]
        qty = per_grid_quote / buy
        gross = qty * (sell - buy)
        fees = fee_rate * qty * (buy + sell)
        rows.append({"buy": buy, "sell": sell, "net_profit": gross - fees, "net_pct": (gross - fees) / per_grid_quote * 100})
    net = [r["net_pct"] for r in rows]
    return {"levels": levels, "per_grid_quote": per_grid_quote, "min_net_pct": min(net), "max_net_pct": max(net),
            "all_grids_profitable": min(net) > 0,
            "breakeven_spacing_pct": 2 * fee_rate / (1 - fee_rate) * 100, "rows": rows}

# ---------- DCA bot (safety orders, 3Commas-style conventions) ----------
def dca_bot(start_price, base_order, safety_order, max_so, deviation_pct, step_scale, volume_scale, tp_pct, fee_rate=0.0):
    """Long. Order sizes in quote currency. SO k deviation = dev * (1 + ss + ... + ss^(k-1)) from start price.
    TP is measured from the average entry price; fees reported separately."""
    fills = [{"n": 0, "dev_pct": 0.0, "price": start_price, "quote": base_order}]
    for k in range(1, max_so + 1):
        dev = deviation_pct * sum(step_scale ** j for j in range(k))
        fills.append({"n": k, "dev_pct": dev, "price": start_price * (1 - dev / 100), "quote": safety_order * volume_scale ** (k - 1)})
    q = b = 0.0; steps = []
    for f in fills:
        q += f["quote"]; b += f["quote"] / f["price"]
        avg = q / b; tp = avg * (1 + tp_pct / 100)
        steps.append({**f, "total_quote": q, "total_base": b, "avg_price": avg, "tp_price": tp,
                      "bounce_needed_pct": (tp / f["price"] - 1) * 100,
                      "net_profit_at_tp": b * tp - q - fee_rate * (q + b * tp)})
    return {"max_capital": q, "max_coverage_pct": fills[-1]["dev_pct"], "steps": steps}

# ---------- Swap (overnight financing) ----------
def swap_cost(lots, swap_points, point_size, contract_size, quote_to_account, nights, triple_day_included=0):
    """swap_points as published by the broker (per lot per night, sign included). Triple-swap day adds 2 extra nights each."""
    eff_nights = nights + 2 * triple_day_included
    return lots * contract_size * point_size * swap_points * quote_to_account * eff_nights

# ---------- Prop firm drawdown limits ----------
def prop_drawdown(account, max_loss_pct, mode, peak, balance, day_start, daily_loss_pct, daily_basis="initial",
                  lock_at_initial=True, risk_per_trade=0.0):
    """mode: 'static' (floor = account*(1-max)) or 'trailing' (floor = peak - account*max, locked at the
    initial balance once reached when lock_at_initial). Daily floor = day_start - daily% of (initial | day_start).
    Returns the binding floor, room left and how many full losing trades fit."""
    dd = account * max_loss_pct / 100
    if mode == "static": overall = account - dd
    else:
        overall = peak - dd
        if lock_at_initial: overall = min(overall, account)
    base = account if daily_basis == "initial" else day_start
    daily = day_start - base * daily_loss_pct / 100 if daily_loss_pct > 0 else float("-inf")
    floor = max(overall, daily)
    room = balance - floor
    return {"overall_floor": overall, "daily_floor": daily if daily_loss_pct > 0 else None, "floor": floor,
            "binding": "daily" if daily > overall else "overall", "room": room,
            "losing_trades_left": (int(room // risk_per_trade) if risk_per_trade > 0 and room > 0 else 0)}

# ---------- Gambler's ruin (analytic check for the Monte Carlo pass-probability tool) ----------
def ruin_pass_prob(p, up_steps, down_steps):
    """Probability that a +1/-1 walk with P(+1)=p reaches +up_steps before -down_steps."""
    if p == 0.5: return down_steps / (up_steps + down_steps)
    r = (1 - p) / p
    return (1 - r ** down_steps) / (1 - r ** (up_steps + down_steps))

if __name__ == "__main__":
    V = {
      "pip_value": [
        {"case": "EURUSD 1 lot, USD acct", "in": [1, 0.0001, 100000, 1], "out": pip_value(1, 0.0001, 100000, 1)},
        {"case": "USDJPY 1 lot @150, USD acct", "in": [1, 0.01, 100000, 1/150], "out": pip_value(1, 0.01, 100000, 1/150)},
        {"case": "EURGBP 0.5 lot, GBPUSD 1.27, USD acct", "in": [0.5, 0.0001, 100000, 1.27], "out": pip_value(0.5, 0.0001, 100000, 1.27)},
        {"case": "XAUUSD 1 lot, pip=0.01, 100 oz", "in": [1, 0.01, 100, 1], "out": pip_value(1, 0.01, 100, 1)},
      ],
      "lot_size": [
        {"case": "10k, 1%, SL 25 pips EURUSD", "in": [10000, 1, 25, 10], "out": lot_size(10000, 1, 25, 10)},
        {"case": "10k, 1%, SL 30 pips (rounds down)", "in": [10000, 1, 30, 10], "out": lot_size(10000, 1, 30, 10)},
        {"case": "200, 1%, SL 50 pips (below min lot)", "in": [200, 1, 50, 10], "out": lot_size(200, 1, 50, 10)},
        {"case": "USDJPY @150, 5k, 2%, SL 40", "in": [5000, 2, 40, 1000/150], "out": lot_size(5000, 2, 40, 1000/150)},
      ],
      "position_size": [
        {"case": "BTC long no fees", "in": [5000, 1, 60000, 58800, 0, 10], "out": position_size(5000, 1, 60000, 58800, 0, 10)},
        {"case": "BTC long taker 0.055%", "in": [5000, 1, 60000, 58800, 0.00055, 10], "out": position_size(5000, 1, 60000, 58800, 0.00055, 10)},
        {"case": "ETH short", "in": [2000, 2, 3000, 3090, 0.0005, 5], "out": position_size(2000, 2, 3000, 3090, 0.0005, 5)},
      ],
      "kelly": [
        {"case": "W 55%, R 1.5, full", "in": [0.55, 1.5, 1], "out": kelly(0.55, 1.5)},
        {"case": "W 40%, R 2, half", "in": [0.40, 2, 0.5], "out": kelly(0.40, 2, 0.5)},
        {"case": "negative edge", "in": [0.30, 1.5, 1], "out": kelly(0.30, 1.5)},
      ],
      "grid_bot": [
        {"case": "BTC 50-70k, 20 grids, 10k, 0.1%, arithmetic", "in": [50000, 70000, 20, 10000, 0.001, "arithmetic"],
         "out": {k: v for k, v in grid_bot(50000, 70000, 20, 10000, 0.001).items() if k != "rows"}},
        {"case": "same, geometric", "in": [50000, 70000, 20, 10000, 0.001, "geometric"],
         "out": {k: v for k, v in grid_bot(50000, 70000, 20, 10000, 0.001, "geometric").items() if k != "rows"}},
        {"case": "too many grids: 1000 grids 0.1% fee", "in": [50000, 70000, 1000, 10000, 0.001, "arithmetic"],
         "out": {k: v for k, v in grid_bot(50000, 70000, 1000, 10000, 0.001).items() if k not in ("rows", "levels")}},
      ],
      "dca_bot": [
        {"case": "P0 100, BO 10, SO 20, 5 SO, dev 1%, ss 1.5, vs 1.5, TP 1.5%, fee 0.1%", "in": [100, 10, 20, 5, 1, 1.5, 1.5, 1.5, 0.001],
         "out": dca_bot(100, 10, 20, 5, 1, 1.5, 1.5, 1.5, 0.001)},
      ],
      "prop_drawdown": [
        {"case": "100k static 10%, daily 5% of initial, balance 98k, day start 99k, risk 500",
         "in": [100000, 10, "static", 100000, 98000, 99000, 5, "initial", True, 500],
         "out": prop_drawdown(100000, 10, "static", 100000, 98000, 99000, 5, "initial", True, 500)},
        {"case": "50k trailing 2500 (5%), peak 51.2k, no daily, balance 50.4k",
         "in": [50000, 5, "trailing", 51200, 50400, 50400, 0, "initial", True, 250],
         "out": prop_drawdown(50000, 5, "trailing", 51200, 50400, 50400, 0, "initial", True, 250)},
        {"case": "50k trailing 5% locked at initial, peak 53k",
         "in": [50000, 5, "trailing", 53000, 52000, 52500, 0, "initial", True, 250],
         "out": prop_drawdown(50000, 5, "trailing", 53000, 52000, 52500, 0, "initial", True, 250)},
        {"case": "100k static 10%, daily 5% of day start, day start 104k",
         "in": [100000, 10, "static", 104000, 103000, 104000, 5, "day_start", True, 1000],
         "out": prop_drawdown(100000, 10, "static", 104000, 103000, 104000, 5, "day_start", True, 1000)},
      ],
      "ruin_pass_prob": [
        {"case": "fair coin 10 up / 10 down", "in": [0.5, 10, 10], "out": ruin_pass_prob(0.5, 10, 10)},
        {"case": "p 0.55, 10 up / 10 down", "in": [0.55, 10, 10], "out": ruin_pass_prob(0.55, 10, 10)},
        {"case": "p 0.45, 8 up / 5 down", "in": [0.45, 8, 5], "out": ruin_pass_prob(0.45, 8, 5)},
      ],
      "swap": [
        {"case": "EURUSD 1 lot long, swap -7.5 pts, point 0.00001, 3 nights incl. Wed", "in": [1, -7.5, 0.00001, 100000, 1, 3, 1],
         "out": swap_cost(1, -7.5, 0.00001, 100000, 1, 3, 1)},
      ],
    }
    print(json.dumps(V, indent=1))
