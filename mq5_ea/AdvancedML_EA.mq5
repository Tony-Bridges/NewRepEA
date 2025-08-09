//+------------------------------------------------------------------+
//|                                               AdvancedML_EA.mq5 |
//|                                  Advanced ML Trading Expert     |
//|                                           Real-time Integration |
//+------------------------------------------------------------------+
#property copyright "AI Trading Bot"
#property version   "2.00"
#property description "Advanced ML Expert Advisor with Real-time Strategy Integration"

#include "MLSignals.mqh"

//+------------------------------------------------------------------+
//| Input Parameters                                                 |
//+------------------------------------------------------------------+
input group "==== ML Strategy Settings ===="
input bool EnableTrendFollowing = true;          // Enable Trend Following Strategy
input bool EnableBreakout = true;               // Enable Breakout Strategy
input bool EnableMeanReversion = true;          // Enable Mean Reversion Strategy
input bool EnableSupportResistance = true;     // Enable Support/Resistance Strategy
input bool EnablePullback = true;              // Enable Pullback Strategy
input bool EnableScalping = false;             // Enable Scalping Strategy

input group "==== Risk Management ===="
input double MaxRiskPercent = 2.0;             // Maximum Risk Per Trade (%)
input double MinRiskReward = 1.5;              // Minimum Risk/Reward Ratio
input int MaxPositions = 3;                    // Maximum Concurrent Positions
input double MaxDailyLoss = 5.0;               // Maximum Daily Loss (%)
input double TrailingStopPercent = 1.0;        // Trailing Stop (%)

input group "==== Trading Hours ===="
input bool LimitTradingHours = true;           // Limit Trading Hours
input int StartHour = 8;                       // Start Hour (Server Time)
input int EndHour = 17;                        // End Hour (Server Time)

input group "==== Position Management ===="
input double FixedLotSize = 0.0;               // Fixed Lot Size (0 = Auto)
input int MagicNumber = 12345;                 // Magic Number
input int Slippage = 10;                       // Slippage (Points)

input group "==== ML Model Settings ===="
input string DataFilePath = "C:\\Trading\\ML_Data\\";  // Path to ML Data Files
input int SignalRefreshSeconds = 60;           // Signal Refresh Interval (Seconds)
input double MinConfidence = 0.7;              // Minimum Signal Confidence

//+------------------------------------------------------------------+
//| Global Variables                                                 |
//+------------------------------------------------------------------+
MLSignals *mlSignals;
datetime lastSignalCheck = 0;
double dailyStartBalance = 0;
int totalTradesToday = 0;
double dailyProfit = 0;

struct TradeSignal
{
    string symbol;
    string strategy;
    string signalType;    // BUY, SELL, CLOSE
    double entryPrice;
    double stopLoss;
    double takeProfit;
    double confidence;
    double riskReward;
    string timeframe;
    double volume;
    string comment;
    datetime timestamp;
};

struct PositionInfo
{
    ulong ticket;
    string symbol;
    double volume;
    double openPrice;
    double currentPrice;
    double profit;
    double stopLoss;
    double takeProfit;
    datetime openTime;
    string comment;
};

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
    // Initialize ML Signals
    mlSignals = new MLSignals();
    
    // Initialize daily tracking
    dailyStartBalance = AccountInfoDouble(ACCOUNT_BALANCE);
    
    Print("Advanced ML EA initialized successfully");
    Print("Magic Number: ", MagicNumber);
    Print("Max Risk: ", MaxRiskPercent, "%");
    Print("Min R/R: ", MinRiskReward);
    
    // Create data directory if needed
    string dataDir = DataFilePath + "signals\\";
    if(!FileIsExist(dataDir, FILE_COMMON))
    {
        FolderCreate(dataDir, FILE_COMMON);
    }
    
    return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
    delete mlSignals;
    Print("Advanced ML EA deinitialized. Reason: ", reason);
}

//+------------------------------------------------------------------+
//| Expert tick function                                            |
//+------------------------------------------------------------------+
void OnTick()
{
    // Check if it's time to refresh signals
    if(TimeCurrent() - lastSignalCheck >= SignalRefreshSeconds)
    {
        ProcessMLSignals();
        lastSignalCheck = TimeCurrent();
    }
    
    // Update existing positions
    UpdatePositions();
    
    // Check daily limits
    CheckDailyLimits();
}

//+------------------------------------------------------------------+
//| Process ML Signals                                              |
//+------------------------------------------------------------------+
void ProcessMLSignals()
{
    // Check trading hours
    if(LimitTradingHours && !IsWithinTradingHours())
    {
        return;
    }
    
    // Read signals from Python ML engine
    string signalsFile = DataFilePath + "signals\\mt5_orders.json";
    
    if(FileIsExist(signalsFile, FILE_COMMON))
    {
        string jsonContent = ReadFileContent(signalsFile);
        if(jsonContent != "")
        {
            ProcessSignalJson(jsonContent);
        }
    }
    
    // Also check for individual strategy signals
    ProcessStrategySignals();
}

//+------------------------------------------------------------------+
//| Process Strategy Signals                                        |
//+------------------------------------------------------------------+
void ProcessStrategySignals()
{
    string symbol = _Symbol;
    
    // Get current market data
    MqlRates rates[];
    if(CopyRates(symbol, PERIOD_H1, 0, 200, rates) < 200)
        return;
    
    // Process each enabled strategy
    if(EnableTrendFollowing)
        ProcessTrendFollowing(rates);
    
    if(EnableBreakout)
        ProcessBreakout(rates);
    
    if(EnableMeanReversion)
        ProcessMeanReversion(rates);
    
    if(EnableSupportResistance)
        ProcessSupportResistance(rates);
    
    if(EnablePullback)
        ProcessPullback(rates);
    
    if(EnableScalping && PERIOD_CURRENT <= PERIOD_M15)
        ProcessScalping(rates);
}

//+------------------------------------------------------------------+
//| Process Trend Following Strategy                                |
//+------------------------------------------------------------------+
void ProcessTrendFollowing(const MqlRates &rates[])
{
    if(ArraySize(rates) < 200) return;
    
    // Calculate EMAs
    double ema20[], ema50[], ema200[];
    int ema20Handle = iMA(_Symbol, PERIOD_H1, 20, 0, MODE_EMA, PRICE_CLOSE);
    int ema50Handle = iMA(_Symbol, PERIOD_H1, 50, 0, MODE_EMA, PRICE_CLOSE);
    int ema200Handle = iMA(_Symbol, PERIOD_H1, 200, 0, MODE_EMA, PRICE_CLOSE);
    
    if(CopyBuffer(ema20Handle, 0, 0, 3, ema20) < 3 ||
       CopyBuffer(ema50Handle, 0, 0, 3, ema50) < 3 ||
       CopyBuffer(ema200Handle, 0, 0, 3, ema200) < 3)
        return;
    
    double currentPrice = rates[ArraySize(rates)-1].close;
    
    // Check for bullish trend following setup
    if(ema20[1] > ema50[1] && ema50[1] > ema200[1] && 
       currentPrice > ema20[1] && 
       MathAbs(currentPrice - ema50[1]) / currentPrice < 0.02)
    {
        // Calculate trade parameters
        double entryPrice = currentPrice;
        double stopLoss = FindRecentSwingLow(rates, 20) * 0.999;
        double takeProfit = entryPrice + 3 * (entryPrice - stopLoss);
        double riskReward = (takeProfit - entryPrice) / (entryPrice - stopLoss);
        
        if(riskReward >= MinRiskReward)
        {
            ExecuteTradeSignal("TrendFollowing", "BUY", entryPrice, stopLoss, takeProfit, 0.8);
        }
    }
    
    // Check for bearish trend following setup
    if(ema20[1] < ema50[1] && ema50[1] < ema200[1] && 
       currentPrice < ema20[1] && 
       MathAbs(currentPrice - ema50[1]) / currentPrice < 0.02)
    {
        double entryPrice = currentPrice;
        double stopLoss = FindRecentSwingHigh(rates, 20) * 1.001;
        double takeProfit = entryPrice - 3 * (stopLoss - entryPrice);
        double riskReward = (entryPrice - takeProfit) / (stopLoss - entryPrice);
        
        if(riskReward >= MinRiskReward)
        {
            ExecuteTradeSignal("TrendFollowing", "SELL", entryPrice, stopLoss, takeProfit, 0.8);
        }
    }
}

//+------------------------------------------------------------------+
//| Process Breakout Strategy                                       |
//+------------------------------------------------------------------+
void ProcessBreakout(const MqlRates &rates[])
{
    if(ArraySize(rates) < 50) return;
    
    // Find consolidation range
    int lookback = 20;
    double rangeHigh = rates[ArraySize(rates)-lookback].high;
    double rangeLow = rates[ArraySize(rates)-lookback].low;
    
    for(int i = ArraySize(rates)-lookback; i < ArraySize(rates)-1; i++)
    {
        rangeHigh = MathMax(rangeHigh, rates[i].high);
        rangeLow = MathMin(rangeLow, rates[i].low);
    }
    
    double rangeHeight = rangeHigh - rangeLow;
    double currentPrice = rates[ArraySize(rates)-1].close;
    double currentHigh = rates[ArraySize(rates)-1].high;
    double currentLow = rates[ArraySize(rates)-1].low;
    
    // Check for bullish breakout
    if(currentPrice > rangeHigh && 
       rangeHeight / currentPrice > 0.01)  // Range must be significant
    {
        double entryPrice = currentPrice;
        double stopLoss = (rangeHigh + rangeLow) / 2;  // Middle of range
        double takeProfit = entryPrice + 2 * rangeHeight;
        double riskReward = (takeProfit - entryPrice) / (entryPrice - stopLoss);
        
        if(riskReward >= MinRiskReward)
        {
            ExecuteTradeSignal("Breakout", "BUY", entryPrice, stopLoss, takeProfit, 0.75);
        }
    }
    
    // Check for bearish breakout
    if(currentPrice < rangeLow && 
       rangeHeight / currentPrice > 0.01)
    {
        double entryPrice = currentPrice;
        double stopLoss = (rangeHigh + rangeLow) / 2;
        double takeProfit = entryPrice - 2 * rangeHeight;
        double riskReward = (entryPrice - takeProfit) / (stopLoss - entryPrice);
        
        if(riskReward >= MinRiskReward)
        {
            ExecuteTradeSignal("Breakout", "SELL", entryPrice, stopLoss, takeProfit, 0.75);
        }
    }
}

//+------------------------------------------------------------------+
//| Process Mean Reversion Strategy                                 |
//+------------------------------------------------------------------+
void ProcessMeanReversion(const MqlRates &rates[])
{
    // Get RSI and Bollinger Bands
    double rsi[];
    double bbUpper[], bbLower[], bbMiddle[];
    
    int rsiHandle = iRSI(_Symbol, PERIOD_H1, 14, PRICE_CLOSE);
    int bbHandle = iBands(_Symbol, PERIOD_H1, 20, 0, 2, PRICE_CLOSE);
    
    if(CopyBuffer(rsiHandle, 0, 0, 3, rsi) < 3 ||
       CopyBuffer(bbHandle, 1, 0, 3, bbUpper) < 3 ||
       CopyBuffer(bbHandle, 2, 0, 3, bbLower) < 3 ||
       CopyBuffer(bbHandle, 0, 0, 3, bbMiddle) < 3)
        return;
    
    double currentPrice = rates[ArraySize(rates)-1].close;
    double atr = CalculateATR(rates, 14);
    
    // Check for oversold bounce
    if(rsi[1] < 30 && currentPrice <= bbLower[1])
    {
        double entryPrice = currentPrice;
        double stopLoss = currentPrice - 2 * atr;
        double takeProfit = bbMiddle[1];
        double riskReward = (takeProfit - entryPrice) / (entryPrice - stopLoss);
        
        if(riskReward >= MinRiskReward)
        {
            ExecuteTradeSignal("MeanReversion", "BUY", entryPrice, stopLoss, takeProfit, 0.7);
        }
    }
    
    // Check for overbought rejection
    if(rsi[1] > 70 && currentPrice >= bbUpper[1])
    {
        double entryPrice = currentPrice;
        double stopLoss = currentPrice + 2 * atr;
        double takeProfit = bbMiddle[1];
        double riskReward = (entryPrice - takeProfit) / (stopLoss - entryPrice);
        
        if(riskReward >= MinRiskReward)
        {
            ExecuteTradeSignal("MeanReversion", "SELL", entryPrice, stopLoss, takeProfit, 0.7);
        }
    }
}

//+------------------------------------------------------------------+
//| Process Support Resistance Strategy                             |
//+------------------------------------------------------------------+
void ProcessSupportResistance(const MqlRates &rates[])
{
    if(ArraySize(rates) < 50) return;
    
    // Calculate support and resistance levels
    double support = FindSupportLevel(rates, 50);
    double resistance = FindResistanceLevel(rates, 50);
    double currentPrice = rates[ArraySize(rates)-1].close;
    double currentLow = rates[ArraySize(rates)-1].low;
    double currentHigh = rates[ArraySize(rates)-1].high;
    
    // Check for support bounce
    if(MathAbs(currentLow - support) / currentPrice < 0.005 && 
       rates[ArraySize(rates)-1].close > rates[ArraySize(rates)-1].open)
    {
        double entryPrice = currentPrice;
        double stopLoss = support * 0.995;
        double takeProfit = resistance;
        double riskReward = (takeProfit - entryPrice) / (entryPrice - stopLoss);
        
        if(riskReward >= MinRiskReward)
        {
            ExecuteTradeSignal("SupportResistance", "BUY", entryPrice, stopLoss, takeProfit, 0.75);
        }
    }
    
    // Check for resistance rejection
    if(MathAbs(currentHigh - resistance) / currentPrice < 0.005 && 
       rates[ArraySize(rates)-1].close < rates[ArraySize(rates)-1].open)
    {
        double entryPrice = currentPrice;
        double stopLoss = resistance * 1.005;
        double takeProfit = support;
        double riskReward = (entryPrice - takeProfit) / (stopLoss - entryPrice);
        
        if(riskReward >= MinRiskReward)
        {
            ExecuteTradeSignal("SupportResistance", "SELL", entryPrice, stopLoss, takeProfit, 0.75);
        }
    }
}

//+------------------------------------------------------------------+
//| Process Pullback Strategy                                       |
//+------------------------------------------------------------------+
void ProcessPullback(const MqlRates &rates[])
{
    // Implementation of pullback strategy using Fibonacci retracements
    // This is a simplified version - full implementation would include
    // more sophisticated swing point detection
}

//+------------------------------------------------------------------+
//| Process Scalping Strategy                                       |
//+------------------------------------------------------------------+
void ProcessScalping(const MqlRates &rates[])
{
    // Quick scalping strategy for short timeframes
    // Only execute during high volume periods
}

//+------------------------------------------------------------------+
//| Execute Trade Signal                                            |
//+------------------------------------------------------------------+
void ExecuteTradeSignal(string strategy, string signal, double entry, double sl, double tp, double confidence)
{
    if(confidence < MinConfidence) return;
    if(GetActivePositionsCount() >= MaxPositions) return;
    if(!CheckDailyLimits()) return;
    
    double lotSize = CalculateLotSize(entry, sl);
    if(lotSize <= 0) return;
    
    MqlTradeRequest request = {};
    MqlTradeResult result = {};
    
    request.action = TRADE_ACTION_DEAL;
    request.symbol = _Symbol;
    request.volume = lotSize;
    request.type = (signal == "BUY") ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
    request.price = (signal == "BUY") ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
    request.sl = sl;
    request.tp = tp;
    request.deviation = Slippage;
    request.magic = MagicNumber;
    request.comment = strategy + " | Conf:" + DoubleToString(confidence, 2);
    
    if(OrderSend(request, result))
    {
        Print("Order executed: ", strategy, " ", signal, " at ", entry, " SL:", sl, " TP:", tp);
        totalTradesToday++;
    }
    else
    {
        Print("Order failed: ", result.retcode, " - ", result.comment);
    }
}

//+------------------------------------------------------------------+
//| Calculate Lot Size                                              |
//+------------------------------------------------------------------+
double CalculateLotSize(double entry, double stopLoss)
{
    if(FixedLotSize > 0)
        return FixedLotSize;
    
    double accountBalance = AccountInfoDouble(ACCOUNT_BALANCE);
    double riskAmount = accountBalance * MaxRiskPercent / 100;
    double pipValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
    double pipsAtRisk = MathAbs(entry - stopLoss) / SymbolInfoDouble(_Symbol, SYMBOL_POINT);
    
    if(pipsAtRisk == 0) return 0;
    
    double lotSize = riskAmount / (pipsAtRisk * pipValue);
    
    // Apply lot size limits
    double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
    double maxLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
    
    lotSize = MathMax(minLot, MathMin(maxLot, lotSize));
    
    return NormalizeDouble(lotSize, 2);
}

//+------------------------------------------------------------------+
//| Update Positions                                                |
//+------------------------------------------------------------------+
void UpdatePositions()
{
    for(int i = PositionsTotal() - 1; i >= 0; i--)
    {
        if(PositionGetTicket(i) > 0)
        {
            if(PositionGetInteger(POSITION_MAGIC) == MagicNumber)
            {
                UpdateTrailingStop(PositionGetTicket(i));
            }
        }
    }
}

//+------------------------------------------------------------------+
//| Update Trailing Stop                                            |
//+------------------------------------------------------------------+
void UpdateTrailingStop(ulong ticket)
{
    if(!PositionSelectByTicket(ticket)) return;
    
    double currentPrice = PositionGetDouble(POSITION_PRICE_CURRENT);
    double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
    double currentSL = PositionGetDouble(POSITION_SL);
    double profit = PositionGetDouble(POSITION_PROFIT);
    
    if(profit <= 0) return; // Only trail profitable positions
    
    ENUM_POSITION_TYPE posType = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
    double trailDistance = currentPrice * TrailingStopPercent / 100;
    double newSL = 0;
    
    if(posType == POSITION_TYPE_BUY)
    {
        newSL = currentPrice - trailDistance;
        if(newSL > currentSL && newSL > openPrice)
        {
            ModifyPosition(ticket, newSL, PositionGetDouble(POSITION_TP));
        }
    }
    else if(posType == POSITION_TYPE_SELL)
    {
        newSL = currentPrice + trailDistance;
        if((currentSL == 0 || newSL < currentSL) && newSL < openPrice)
        {
            ModifyPosition(ticket, newSL, PositionGetDouble(POSITION_TP));
        }
    }
}

//+------------------------------------------------------------------+
//| Modify Position                                                 |
//+------------------------------------------------------------------+
bool ModifyPosition(ulong ticket, double sl, double tp)
{
    MqlTradeRequest request = {};
    MqlTradeResult result = {};
    
    request.action = TRADE_ACTION_SLTP;
    request.position = ticket;
    request.sl = sl;
    request.tp = tp;
    
    return OrderSend(request, result);
}

//+------------------------------------------------------------------+
//| Utility Functions                                               |
//+------------------------------------------------------------------+
bool IsWithinTradingHours()
{
    MqlDateTime dt;
    TimeCurrent(dt);
    return (dt.hour >= StartHour && dt.hour < EndHour);
}

int GetActivePositionsCount()
{
    int count = 0;
    for(int i = 0; i < PositionsTotal(); i++)
    {
        if(PositionGetTicket(i) > 0)
        {
            if(PositionGetInteger(POSITION_MAGIC) == MagicNumber)
                count++;
        }
    }
    return count;
}

bool CheckDailyLimits()
{
    double currentBalance = AccountInfoDouble(ACCOUNT_BALANCE);
    dailyProfit = currentBalance - dailyStartBalance;
    
    double dailyLossLimit = dailyStartBalance * MaxDailyLoss / 100;
    
    if(dailyProfit < -dailyLossLimit)
    {
        Print("Daily loss limit reached: ", dailyProfit);
        return false;
    }
    
    return true;
}

double FindRecentSwingLow(const MqlRates &rates[], int period)
{
    double minLow = rates[ArraySize(rates)-1].low;
    int startIdx = MathMax(0, ArraySize(rates) - period);
    
    for(int i = startIdx; i < ArraySize(rates); i++)
    {
        minLow = MathMin(minLow, rates[i].low);
    }
    
    return minLow;
}

double FindRecentSwingHigh(const MqlRates &rates[], int period)
{
    double maxHigh = rates[ArraySize(rates)-1].high;
    int startIdx = MathMax(0, ArraySize(rates) - period);
    
    for(int i = startIdx; i < ArraySize(rates); i++)
    {
        maxHigh = MathMax(maxHigh, rates[i].high);
    }
    
    return maxHigh;
}

double FindSupportLevel(const MqlRates &rates[], int period)
{
    // Simplified support level calculation
    return FindRecentSwingLow(rates, period);
}

double FindResistanceLevel(const MqlRates &rates[], int period)
{
    // Simplified resistance level calculation
    return FindRecentSwingHigh(rates, period);
}

double CalculateATR(const MqlRates &rates[], int period)
{
    if(ArraySize(rates) < period + 1) return 0;
    
    double atrSum = 0;
    for(int i = ArraySize(rates) - period; i < ArraySize(rates) - 1; i++)
    {
        double tr1 = rates[i].high - rates[i].low;
        double tr2 = MathAbs(rates[i].high - rates[i-1].close);
        double tr3 = MathAbs(rates[i].low - rates[i-1].close);
        
        atrSum += MathMax(tr1, MathMax(tr2, tr3));
    }
    
    return atrSum / period;
}

string ReadFileContent(string filePath)
{
    int fileHandle = FileOpen(filePath, FILE_READ | FILE_TXT | FILE_COMMON);
    if(fileHandle == INVALID_HANDLE)
        return "";
    
    string content = "";
    while(!FileIsEnding(fileHandle))
    {
        content += FileReadString(fileHandle) + "\n";
    }
    
    FileClose(fileHandle);
    return content;
}

void ProcessSignalJson(string jsonContent)
{
    // Simplified JSON parsing - in real implementation would use proper JSON library
    // This is a placeholder for JSON signal processing
    Print("Processing ML signals from JSON: ", StringLen(jsonContent), " characters");
}