//+------------------------------------------------------------------+
//| SimpleCrossEA.mq5                                                |
//| A teaching example: signal, stop and size in one short file.     |
//| It has no proven edge. Test it, do not trade it.                 |
//+------------------------------------------------------------------+
#property copyright "AutoTradeKit"
#property link      "https://autotradekit.com"
#property version   "1.00"

#include <Trade/Trade.mqh>

input int    FastPeriod  = 20;        // Fast EMA, bars
input int    SlowPeriod  = 50;        // Slow EMA, bars
input int    AtrPeriod   = 14;        // ATR, bars
input double StopAtr     = 2.0;       // Stop distance, in ATR
input double RiskPercent = 0.5;       // Risk per trade, % of balance
input ulong  Magic       = 20261225;  // Marks the trades of this EA

CTrade   trade;
int      fastHandle = INVALID_HANDLE;
int      slowHandle = INVALID_HANDLE;
int      atrHandle  = INVALID_HANDLE;
datetime lastBar    = 0;

int OnInit()
  {
   if(FastPeriod < 1 || SlowPeriod <= FastPeriod || AtrPeriod < 1 || StopAtr <= 0 || RiskPercent <= 0)
      return(INIT_PARAMETERS_INCORRECT);
   fastHandle = iMA(_Symbol, _Period, FastPeriod, 0, MODE_EMA, PRICE_CLOSE);
   slowHandle = iMA(_Symbol, _Period, SlowPeriod, 0, MODE_EMA, PRICE_CLOSE);
   atrHandle  = iATR(_Symbol, _Period, AtrPeriod);
   if(fastHandle == INVALID_HANDLE || slowHandle == INVALID_HANDLE || atrHandle == INVALID_HANDLE)
      return(INIT_FAILED);
   trade.SetExpertMagicNumber(Magic);
   trade.SetTypeFillingBySymbol(_Symbol);
   lastBar = iTime(_Symbol, _Period, 0);   // wait for the next bar after the start
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   IndicatorRelease(fastHandle);
   IndicatorRelease(slowHandle);
   IndicatorRelease(atrHandle);
  }

void OnTick()
  {
   // Work once per bar, on its first tick.
   datetime bar = iTime(_Symbol, _Period, 0);
   if(bar == 0 || bar == lastBar)
      return;

   // Read the last two closed bars: [0] is the older one, [1] the newer one.
   double fast[], slow[], atr[];
   if(CopyBuffer(fastHandle, 0, 1, 2, fast) != 2 ||
      CopyBuffer(slowHandle, 0, 1, 2, slow) != 2 ||
      CopyBuffer(atrHandle,  0, 1, 1, atr)  != 1)
      return;   // data is not ready, try again on the next tick
   lastBar = bar;

   // 1. Signal: the averages cross.
   bool crossUp =
      fast[0] <= slow[0] &&
      fast[1] > slow[1];
   bool crossDown =
      fast[0] >= slow[0] &&
      fast[1] < slow[1];
   if(!crossUp && !crossDown)
      return;
   if(!CloseOwnPosition())
      return;
   OpenTrade(crossUp ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, StopAtr * atr[0]);
  }

void OpenTrade(const ENUM_ORDER_TYPE type, const double distance)
  {
   // 2. Stop: a multiple of ATR from the entry price.
   bool   buy   = (type == ORDER_TYPE_BUY);
   double price = SymbolInfoDouble(
      _Symbol, buy ? SYMBOL_ASK
                   : SYMBOL_BID);
   double stop = NormalizeDouble(
      buy ? price - distance
          : price + distance, _Digits);

   // 3. Size: the lots that lose RiskPercent of the balance at the stop.
   double lots = LotsForRisk(type, price, stop);
   if(lots <= 0)
     {
      if(lots < 0)
         Print("No trade: the loss at the stop could not be calculated");
      else
         Print("No trade: the smallest lot would risk more than RiskPercent");
      return;
     }
   if(!trade.PositionOpen(_Symbol, type, lots, price, stop, 0))
      Print("Order failed: ", trade.ResultRetcodeDescription());
  }

// Returns 0 if the smallest lot risks too much, -1 if the loss cannot be calculated.
double LotsForRisk(const ENUM_ORDER_TYPE type, const double price, const double stop)
  {
   // Profit of 1 lot at the stop,
   // in account currency.
   double result;
   if(!OrderCalcProfit(type, _Symbol, 1.0,
         price, stop, result) || result >= 0)
      return(-1);
   double risk = AccountInfoDouble(
      ACCOUNT_BALANCE) * RiskPercent / 100.0;
   double step = SymbolInfoDouble(
      _Symbol, SYMBOL_VOLUME_STEP);
   // Always round down.
   double lots = MathFloor(
      risk / -result / step) * step;
   double minimum = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maximum = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(lots < minimum)
      return(0);
   return(NormalizeDouble(MathMin(lots, maximum), 8));
  }

bool CloseOwnPosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol ||
         PositionGetInteger(POSITION_MAGIC) != (long)Magic)
         continue;
      if(!trade.PositionClose(ticket))
        {
         Print("Close failed: ", trade.ResultRetcodeDescription());
         return(false);
        }
     }
   return(true);
  }
//+------------------------------------------------------------------+
