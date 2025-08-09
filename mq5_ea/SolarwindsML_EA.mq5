//+------------------------------------------------------------------+
//|                                              SolarwindsML_EA.mq5 |
//|                                  Copyright 2025, MetaQuotes Ltd. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, MetaQuotes Ltd."
#property link      "https://www.mql5.com"
#property version   "1.00"

#include "MLSignals.mqh"

//--- Input Parameters
input int      MagicNumber = 12345;           // Unique identifier for this EA
input double   LotSize = 0.1;                 // Fixed lot size to trade
input int      StopLoss = 50;                 // Stop loss in points
input int      TakeProfit = 100;              // Take profit in points
input int      Slippage = 3;                  // Allowed slippage in points
input bool     UseTrailingStop = true;        // Enable trailing stop
input int      TrailingStopDistance = 30;     // Trailing stop distance
input int      TrailingStep = 5;              // Trailing step size
input bool     UseMLSignals = true;           // Use ML signals from Python
input int      SignalCheckInterval = 60;      // Signal check interval in seconds
input double   MinSignalStrength = 0.6;       // Minimum signal strength to trade
input string   RiskLevel = "MEDIUM";          // Risk level filter
input bool     EnableRiskManagement = true;   // Enable advanced risk management

//--- Global Variables
datetime lastTradeTime = 0;
datetime lastSignalCheck = 0;
MLSignalReader mlSignals;
int totalTrades = 0;
double totalPnL = 0.0;
double maxDrawdown = 0.0;
double peakBalance = 0.0;

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Check input parameters
   if(LotSize <= 0 || StopLoss < 0 || TakeProfit < 0)
   {
      Print("Invalid input parameters!");
      return(INIT_PARAMETERS_INCORRECT);
   }
   
   //--- Initialize ML signals reader
   if(UseMLSignals)
   {
      if(!mlSignals.Initialize())
      {
         Print("Failed to initialize ML signals reader!");
         return(INIT_FAILED);
      }
   }
   
   //--- Initialize performance tracking
   peakBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   
   Print("SolarwindsML EA initialized successfully");
   Print("Using ML Signals: ", UseMLSignals ? "Yes" : "No");
   Print("Risk Level: ", RiskLevel);
   
   //--- Create timer for regular signal checking
   EventSetTimer(SignalCheckInterval);
   
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   EventKillTimer();
   mlSignals.Cleanup();
   
   Print("SolarwindsML EA deinitialized with reason code: ", reason);
   PrintPerformanceReport();
}

//+------------------------------------------------------------------+
//| Expert tick function                                             |
//+------------------------------------------------------------------+
void OnTick()
{
   //--- Update performance metrics
   UpdatePerformanceMetrics();
   
   //--- Check for emergency stop conditions
   if(EnableRiskManagement && CheckEmergencyStop())
   {
      CloseAllPositions();
      return;
   }
   
   //--- Don't trade if it's not a new bar (optional)
   if(!IsNewBar()) return;
   
   //--- Check for ML signals
   if(UseMLSignals)
   {
      CheckMLSignals();
   }
   else
   {
      //--- Use traditional Solarwinds strategy
      CheckTraditionalSignals();
   }
   
   //--- Manage open positions
   ManagePositions();
}

//+------------------------------------------------------------------+
//| Timer function for regular signal updates                        |
//+------------------------------------------------------------------+
void OnTimer()
{
   //--- Update ML signals from file
   if(UseMLSignals)
   {
      mlSignals.UpdateSignals();
   }
   
   //--- Log current status
   LogCurrentStatus();
}

//+------------------------------------------------------------------+
//| Check for ML-based trading signals                               |
//+------------------------------------------------------------------+
void CheckMLSignals()
{
   MLSignal signals[];
   int signalCount = mlSignals.GetActiveSignals(signals);
   
   if(signalCount <= 0) return;
   
   for(int i = 0; i < signalCount; i++)
   {
      MLSignal signal = signals[i];
      
      //--- Validate signal
      if(!ValidateMLSignal(signal)) continue;
      
      //--- Check if we already have a position for this symbol
      if(HasPosition(signal.symbol)) continue;
      
      //--- Execute trade based on ML signal
      if(signal.type == "BUY")
      {
         ExecuteMLTrade(ORDER_TYPE_BUY, signal);
      }
      else if(signal.type == "SELL")
      {
         ExecuteMLTrade(ORDER_TYPE_SELL, signal);
      }
   }
}

//+------------------------------------------------------------------+
//| Check for traditional Solarwinds signals                         |
//+------------------------------------------------------------------+
void CheckTraditionalSignals()
{
   //--- Implement traditional Solarwinds strategy
   //--- This is based on the original MQL4 code provided
   
   //--- Get indicator values (simulated with built-in indicators)
   double rsi = iRSI(_Symbol, PERIOD_CURRENT, 14, PRICE_CLOSE, 1);
   double macdMain[], macdSignal[];
   ArraySetAsSeries(macdMain, true);
   ArraySetAsSeries(macdSignal, true);
   
   int macdHandle = iMACD(_Symbol, PERIOD_CURRENT, 12, 26, 9, PRICE_CLOSE);
   if(macdHandle == INVALID_HANDLE) return;
   
   if(CopyBuffer(macdHandle, 0, 0, 2, macdMain) <= 0) return;
   if(CopyBuffer(macdHandle, 1, 0, 2, macdSignal) <= 0) return;
   
   //--- Trading logic similar to original Solarwinds
   bool buySignal = false;
   bool sellSignal = false;
   
   //--- Buy conditions
   if(rsi < 30 && macdMain[0] > macdSignal[0] && macdMain[0] > 0)
   {
      buySignal = true;
   }
   
   //--- Sell conditions
   if(rsi > 70 && macdMain[0] < macdSignal[0] && macdMain[0] < 0)
   {
      sellSignal = true;
   }
   
   //--- Execute trades
   if(buySignal && !HasPosition(_Symbol))
   {
      ClosePositionsByType(POSITION_TYPE_SELL);
      ExecuteTraditionalTrade(ORDER_TYPE_BUY);
   }
   else if(sellSignal && !HasPosition(_Symbol))
   {
      ClosePositionsByType(POSITION_TYPE_BUY);
      ExecuteTraditionalTrade(ORDER_TYPE_SELL);
   }
   
   //--- Clean up handle
   IndicatorRelease(macdHandle);
}

//+------------------------------------------------------------------+
//| Validate ML signal                                               |
//+------------------------------------------------------------------+
bool ValidateMLSignal(MLSignal &signal)
{
   //--- Check signal strength
   if(signal.strength < MinSignalStrength)
   {
      return false;
   }
   
   //--- Check risk level compatibility
   if(RiskLevel == "LOW" && signal.riskScore > 0.5)
   {
      return false;
   }
   else if(RiskLevel == "MEDIUM" && signal.riskScore > 0.8)
   {
      return false;
   }
   
   //--- Check if signal is not too old
   datetime signalTime = StringToTime(signal.timestamp);
   if(TimeCurrent() - signalTime > 300) // 5 minutes old
   {
      return false;
   }
   
   //--- Check price validity
   if(signal.price <= 0)
   {
      return false;
   }
   
   return true;
}

//+------------------------------------------------------------------+
//| Execute ML-based trade                                           |
//+------------------------------------------------------------------+
void ExecuteMLTrade(ENUM_ORDER_TYPE orderType, MLSignal &signal)
{
   double price = (orderType == ORDER_TYPE_BUY) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double lotSize = CalculateMLLotSize(signal);
   double sl = signal.stopLoss;
   double tp = signal.takeProfit;
   
   string comment = StringFormat("SolarwindsML %s (Str:%.2f Risk:%.2f)", signal.type, signal.strength, signal.riskScore);
   
   MqlTradeRequest request = {};
   MqlTradeResult result = {};
   
   request.action = TRADE_ACTION_DEAL;
   request.symbol = _Symbol;
   request.volume = lotSize;
   request.type = orderType;
   request.price = price;
   request.deviation = Slippage;
   request.sl = sl;
   request.tp = tp;
   request.comment = comment;
   request.magic = MagicNumber;
   
   if(OrderSend(request, result))
   {
      if(result.retcode == TRADE_RETCODE_DONE)
      {
         lastTradeTime = TimeCurrent();
         totalTrades++;
         Print("ML Trade executed: ", comment, " at price: ", price);
      }
      else
      {
         Print("ML Trade failed with error: ", result.retcode);
      }
   }
}

//+------------------------------------------------------------------+
//| Execute traditional trade                                         |
//+------------------------------------------------------------------+
void ExecuteTraditionalTrade(ENUM_ORDER_TYPE orderType)
{
   double price = (orderType == ORDER_TYPE_BUY) ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sl = CalculateStopLoss(orderType, price);
   double tp = CalculateTakeProfit(orderType, price);
   
   string comment = StringFormat("SolarwindsTraditional %s", (orderType == ORDER_TYPE_BUY) ? "BUY" : "SELL");
   
   MqlTradeRequest request = {};
   MqlTradeResult result = {};
   
   request.action = TRADE_ACTION_DEAL;
   request.symbol = _Symbol;
   request.volume = LotSize;
   request.type = orderType;
   request.price = price;
   request.deviation = Slippage;
   request.sl = sl;
   request.tp = tp;
   request.comment = comment;
   request.magic = MagicNumber;
   
   if(OrderSend(request, result))
   {
      if(result.retcode == TRADE_RETCODE_DONE)
      {
         lastTradeTime = TimeCurrent();
         totalTrades++;
         Print("Traditional Trade executed: ", comment, " at price: ", price);
      }
      else
      {
         Print("Traditional Trade failed with error: ", result.retcode);
      }
   }
}

//+------------------------------------------------------------------+
//| Calculate lot size based on ML signal                            |
//+------------------------------------------------------------------+
double CalculateMLLotSize(MLSignal &signal)
{
   if(signal.positionSize > 0)
   {
      //--- Use position size from ML engine
      double lotSize = signal.positionSize / (AccountInfoDouble(ACCOUNT_BALANCE) * 100000); // Convert to lots
      return NormalizeDouble(MathMax(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), 
                                   MathMin(lotSize, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX))), 2);
   }
   
   //--- Fallback to fixed lot size
   return LotSize;
}

//+------------------------------------------------------------------+
//| Calculate stop loss                                              |
//+------------------------------------------------------------------+
double CalculateStopLoss(ENUM_ORDER_TYPE orderType, double price)
{
   if(StopLoss <= 0) return 0;
   
   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   
   if(orderType == ORDER_TYPE_BUY)
   {
      return NormalizeDouble(price - StopLoss * point, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
   }
   else
   {
      return NormalizeDouble(price + StopLoss * point, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
   }
}

//+------------------------------------------------------------------+
//| Calculate take profit                                            |
//+------------------------------------------------------------------+
double CalculateTakeProfit(ENUM_ORDER_TYPE orderType, double price)
{
   if(TakeProfit <= 0) return 0;
   
   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   
   if(orderType == ORDER_TYPE_BUY)
   {
      return NormalizeDouble(price + TakeProfit * point, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
   }
   else
   {
      return NormalizeDouble(price - TakeProfit * point, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
   }
}

//+------------------------------------------------------------------+
//| Check if we have a position for symbol                           |
//+------------------------------------------------------------------+
bool HasPosition(string symbol = "")
{
   if(symbol == "") symbol = _Symbol;
   
   for(int i = 0; i < PositionsTotal(); i++)
   {
      if(PositionSelectByTicket(PositionGetTicket(i)))
      {
         if(PositionGetString(POSITION_SYMBOL) == symbol && 
            PositionGetInteger(POSITION_MAGIC) == MagicNumber)
         {
            return true;
         }
      }
   }
   return false;
}

//+------------------------------------------------------------------+
//| Close positions by type                                          |
//+------------------------------------------------------------------+
void ClosePositionsByType(ENUM_POSITION_TYPE posType)
{
   for(int i = PositionsTotal()-1; i >= 0; i--)
   {
      if(PositionSelectByTicket(PositionGetTicket(i)))
      {
         if(PositionGetString(POSITION_SYMBOL) == _Symbol && 
            PositionGetInteger(POSITION_MAGIC) == MagicNumber &&
            (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE) == posType)
         {
            MqlTradeRequest request = {};
            MqlTradeResult result = {};
            
            request.action = TRADE_ACTION_DEAL;
            request.position = PositionGetTicket(i);
            request.symbol = _Symbol;
            request.volume = PositionGetDouble(POSITION_VOLUME);
            request.type = (posType == POSITION_TYPE_BUY) ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
            request.price = (posType == POSITION_TYPE_BUY) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
            request.deviation = Slippage;
            request.magic = MagicNumber;
            
            OrderSend(request, result);
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Close all positions                                              |
//+------------------------------------------------------------------+
void CloseAllPositions()
{
   ClosePositionsByType(POSITION_TYPE_BUY);
   ClosePositionsByType(POSITION_TYPE_SELL);
}

//+------------------------------------------------------------------+
//| Manage open positions (trailing stop, etc.)                     |
//+------------------------------------------------------------------+
void ManagePositions()
{
   if(!UseTrailingStop) return;
   
   for(int i = 0; i < PositionsTotal(); i++)
   {
      if(PositionSelectByTicket(PositionGetTicket(i)))
      {
         if(PositionGetString(POSITION_SYMBOL) != _Symbol || 
            PositionGetInteger(POSITION_MAGIC) != MagicNumber) continue;
         
         ENUM_POSITION_TYPE posType = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
         double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
         double currentSL = PositionGetDouble(POSITION_SL);
         double currentPrice = (posType == POSITION_TYPE_BUY) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
         double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
         
         double newSL = 0;
         bool shouldUpdate = false;
         
         if(posType == POSITION_TYPE_BUY)
         {
            newSL = NormalizeDouble(currentPrice - TrailingStopDistance * point, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
            if(newSL > currentSL && newSL > openPrice)
            {
               shouldUpdate = true;
            }
         }
         else // POSITION_TYPE_SELL
         {
            newSL = NormalizeDouble(currentPrice + TrailingStopDistance * point, (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS));
            if((newSL < currentSL || currentSL == 0) && newSL < openPrice)
            {
               shouldUpdate = true;
            }
         }
         
         if(shouldUpdate)
         {
            MqlTradeRequest request = {};
            MqlTradeResult result = {};
            
            request.action = TRADE_ACTION_SLTP;
            request.position = PositionGetTicket(i);
            request.sl = newSL;
            request.tp = PositionGetDouble(POSITION_TP);
            
            if(OrderSend(request, result))
            {
               Print("Trailing stop updated for position ", PositionGetTicket(i), " new SL: ", newSL);
            }
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Check if this is a new bar                                       |
//+------------------------------------------------------------------+
bool IsNewBar()
{
   static datetime lastBarTime = 0;
   datetime currentBarTime = iTime(_Symbol, PERIOD_CURRENT, 0);
   
   if(lastBarTime != currentBarTime)
   {
      lastBarTime = currentBarTime;
      return true;
   }
   return false;
}

//+------------------------------------------------------------------+
//| Check for emergency stop conditions                              |
//+------------------------------------------------------------------+
bool CheckEmergencyStop()
{
   double currentBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   double currentEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   
   //--- Update peak balance
   if(currentBalance > peakBalance)
   {
      peakBalance = currentBalance;
   }
   
   //--- Calculate current drawdown
   double currentDrawdown = (peakBalance - currentEquity) / peakBalance;
   
   if(currentDrawdown > maxDrawdown)
   {
      maxDrawdown = currentDrawdown;
   }
   
   //--- Emergency stop if drawdown exceeds 20%
   if(currentDrawdown > 0.20)
   {
      Print("EMERGENCY STOP: Drawdown exceeded 20% - ", DoubleToString(currentDrawdown * 100, 2), "%");
      return true;
   }
   
   return false;
}

//+------------------------------------------------------------------+
//| Update performance metrics                                        |
//+------------------------------------------------------------------+
void UpdatePerformanceMetrics()
{
   double currentBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   double currentEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   
   //--- Calculate total P&L
   totalPnL = currentEquity - 10000.0; // Assuming starting balance of $10,000
   
   //--- Update peak balance for drawdown calculation
   if(currentBalance > peakBalance)
   {
      peakBalance = currentBalance;
   }
}

//+------------------------------------------------------------------+
//| Log current status                                               |
//+------------------------------------------------------------------+
void LogCurrentStatus()
{
   double currentEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   double currentDrawdown = (peakBalance - currentEquity) / peakBalance * 100;
   
   string status = StringFormat("Status: Equity=%.2f, Drawdown=%.2f%%, Trades=%d, PnL=%.2f",
                                currentEquity, currentDrawdown, totalTrades, totalPnL);
   
   Print(status);
   
   //--- Write to log file for Python dashboard
   int handle = FileOpen("logs/trading.log", FILE_WRITE | FILE_TXT | FILE_ANSI, '\t');
   if(handle != INVALID_HANDLE)
   {
      FileWrite(handle, TimeToString(TimeCurrent()), status);
      FileClose(handle);
   }
}

//+------------------------------------------------------------------+
//| Print performance report                                          |
//+------------------------------------------------------------------+
void PrintPerformanceReport()
{
   double currentEquity = AccountInfoDouble(ACCOUNT_EQUITY);
   double totalReturn = (currentEquity - 10000.0) / 10000.0 * 100;
   
   Print("=== PERFORMANCE REPORT ===");
   Print("Total Trades: ", totalTrades);
   Print("Total P&L: ", DoubleToString(totalPnL, 2));
   Print("Total Return: ", DoubleToString(totalReturn, 2), "%");
   Print("Max Drawdown: ", DoubleToString(maxDrawdown * 100, 2), "%");
   Print("Current Equity: ", DoubleToString(currentEquity, 2));
   Print("========================");
}
