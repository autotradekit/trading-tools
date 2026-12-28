//+------------------------------------------------------------------+
//| PartialCloseSample: makes a Strategy Tester report in which      |
//| every position is closed in two parts. It is a test file for     |
//| report readers, not a trading idea: entries follow the clock.    |
//| https://github.com/autotradekit/trading-tools                    |
//+------------------------------------------------------------------+
#property version "1.00"
#include <Trade/Trade.mqh>

input double InpLots       = 1.00; // Volume of a new position
input int    InpFirstBars  = 6;    // Bars until half of it is closed
input int    InpSecondBars = 12;   // Bars until the rest is closed

CTrade   trade;
datetime last_bar  = 0;
int      bars_held = 0;
bool     next_buy  = true;

void OnTick()
  {
   datetime bar = iTime(_Symbol, _Period, 0);
   if(bar == last_bar)
      return;
   last_bar = bar;

   if(!PositionSelect(_Symbol))
     {
      bool opened = next_buy ? trade.Buy(InpLots, _Symbol) : trade.Sell(InpLots, _Symbol);
      if(opened)
        {
         next_buy  = !next_buy;
         bars_held = 0;
        }
      return;
     }

   bars_held++;
   if(bars_held >= InpSecondBars)
      trade.PositionClose(_Symbol);
   else if(bars_held == InpFirstBars)
      trade.PositionClosePartial(_Symbol, InpLots / 2);
  }
