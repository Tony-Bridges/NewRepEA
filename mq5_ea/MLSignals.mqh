//+------------------------------------------------------------------+
//|                                                    MLSignals.mqh |
//|                                  Copyright 2025, MetaQuotes Ltd. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2025, MetaQuotes Ltd."
#property link      "https://www.mql5.com"

//--- ML Signal structure
struct MLSignal
{
   string   symbol;
   string   type;          // "BUY" or "SELL"
   double   strength;      // Signal strength 0-1
   double   price;         // Entry price
   double   stopLoss;      // Stop loss level
   double   takeProfit;    // Take profit level
   double   positionSize;  // Position size from risk management
   double   riskScore;     // Risk score 0-1
   string   strategy;      // Strategy name
   string   timestamp;     // Signal timestamp
};

//+------------------------------------------------------------------+
//| ML Signal Reader Class                                           |
//+------------------------------------------------------------------+
class MLSignalReader
{
private:
   string   signalsFile;
   string   riskFile;
   datetime lastSignalUpdate;
   datetime lastRiskUpdate;
   MLSignal activeSignals[];
   int      signalCount;
   string   currentRiskLevel;

public:
   //--- Constructor
   MLSignalReader()
   {
      signalsFile = "shared/signals.json";
      riskFile = "shared/risk_params.json";
      lastSignalUpdate = 0;
      lastRiskUpdate = 0;
      signalCount = 0;
      currentRiskLevel = "MEDIUM";
   }
   
   //--- Initialize the reader
   bool Initialize()
   {
      //--- Create shared directory if it doesn't exist
      if(!FileIsExist("shared", FILE_COMMON))
      {
         FolderCreate("shared", FILE_COMMON);
      }
      
      Print("ML Signal Reader initialized");
      return true;
   }
   
   //--- Update signals from file
   bool UpdateSignals()
   {
      //--- Check if signals file exists and is newer
      if(!FileIsExist(signalsFile, FILE_COMMON))
      {
         return false;
      }
      
      datetime fileTime = (datetime)FileGetInteger(signalsFile, FILE_MODIFY_DATE, FILE_COMMON);
      if(fileTime <= lastSignalUpdate)
      {
         return false; // No new data
      }
      
      //--- Read and parse signals file
      if(ReadSignalsFile())
      {
         lastSignalUpdate = fileTime;
         UpdateRiskParameters();
         return true;
      }
      
      return false;
   }
   
   //--- Get active signals
   int GetActiveSignals(MLSignal &signals[])
   {
      ArrayResize(signals, signalCount);
      
      for(int i = 0; i < signalCount; i++)
      {
         signals[i] = activeSignals[i];
      }
      
      return signalCount;
   }
   
   //--- Get current risk level
   string GetCurrentRiskLevel()
   {
      return currentRiskLevel;
   }
   
   //--- Cleanup
   void Cleanup()
   {
      ArrayFree(activeSignals);
      signalCount = 0;
   }

private:
   //--- Read signals from JSON file
   bool ReadSignalsFile()
   {
      int handle = FileOpen(signalsFile, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
      
      if(handle == INVALID_HANDLE)
      {
         Print("Failed to open signals file: ", signalsFile);
         return false;
      }
      
      string jsonContent = "";
      while(!FileIsEnding(handle))
      {
         jsonContent += FileReadString(handle);
      }
      
      FileClose(handle);
      
      //--- Parse JSON content (simplified parsing)
      return ParseSignalsJSON(jsonContent);
   }
   
   //--- Parse JSON signals (simplified implementation)
   bool ParseSignalsJSON(string jsonContent)
   {
      //--- This is a simplified JSON parser for the specific format
      //--- In a production system, you would use a proper JSON library
      
      signalCount = 0;
      ArrayResize(activeSignals, 10); // Initial size
      
      //--- Look for signals array in JSON
      int signalsStart = StringFind(jsonContent, "\"signals\":");
      if(signalsStart < 0) return false;
      
      int arrayStart = StringFind(jsonContent, "[", signalsStart);
      int arrayEnd = StringFind(jsonContent, "]", arrayStart);
      
      if(arrayStart < 0 || arrayEnd < 0) return false;
      
      string signalsArray = StringSubstr(jsonContent, arrayStart + 1, arrayEnd - arrayStart - 1);
      
      //--- Parse individual signals
      ParseSignalObjects(signalsArray);
      
      Print("Parsed ", signalCount, " ML signals");
      return true;
   }
   
   //--- Parse signal objects from JSON array
   void ParseSignalObjects(string signalsArray)
   {
      int start = 0;
      int braceCount = 0;
      int objectStart = -1;
      
      for(int i = 0; i < StringLen(signalsArray); i++)
      {
         string char = StringSubstr(signalsArray, i, 1);
         
         if(char == "{")
         {
            if(braceCount == 0) objectStart = i;
            braceCount++;
         }
         else if(char == "}")
         {
            braceCount--;
            if(braceCount == 0 && objectStart >= 0)
            {
               string signalObject = StringSubstr(signalsArray, objectStart, i - objectStart + 1);
               ParseSingleSignal(signalObject);
               objectStart = -1;
            }
         }
      }
   }
   
   //--- Parse a single signal object
   void ParseSingleSignal(string signalObject)
   {
      if(signalCount >= ArraySize(activeSignals))
      {
         ArrayResize(activeSignals, ArraySize(activeSignals) + 10);
      }
      
      MLSignal signal;
      
      //--- Extract signal properties (simplified extraction)
      signal.symbol = ExtractStringValue(signalObject, "symbol");
      signal.type = ExtractStringValue(signalObject, "type");
      signal.strategy = ExtractStringValue(signalObject, "strategy");
      signal.timestamp = ExtractStringValue(signalObject, "timestamp");
      
      signal.strength = ExtractDoubleValue(signalObject, "strength");
      signal.price = ExtractDoubleValue(signalObject, "price");
      signal.stopLoss = ExtractDoubleValue(signalObject, "stop_loss");
      signal.takeProfit = ExtractDoubleValue(signalObject, "take_profit");
      signal.positionSize = ExtractDoubleValue(signalObject, "position_size");
      signal.riskScore = ExtractDoubleValue(signalObject, "risk_score");
      
      activeSignals[signalCount] = signal;
      signalCount++;
   }
   
   //--- Extract string value from JSON object
   string ExtractStringValue(string jsonObject, string key)
   {
      string searchPattern = "\"" + key + "\":";
      int keyPos = StringFind(jsonObject, searchPattern);
      
      if(keyPos < 0) return "";
      
      int valueStart = StringFind(jsonObject, "\"", keyPos + StringLen(searchPattern));
      if(valueStart < 0) return "";
      
      int valueEnd = StringFind(jsonObject, "\"", valueStart + 1);
      if(valueEnd < 0) return "";
      
      return StringSubstr(jsonObject, valueStart + 1, valueEnd - valueStart - 1);
   }
   
   //--- Extract double value from JSON object
   double ExtractDoubleValue(string jsonObject, string key)
   {
      string searchPattern = "\"" + key + "\":";
      int keyPos = StringFind(jsonObject, searchPattern);
      
      if(keyPos < 0) return 0.0;
      
      int valueStart = keyPos + StringLen(searchPattern);
      
      //--- Skip whitespace
      while(valueStart < StringLen(jsonObject) && 
            (StringSubstr(jsonObject, valueStart, 1) == " " || 
             StringSubstr(jsonObject, valueStart, 1) == "\n" ||
             StringSubstr(jsonObject, valueStart, 1) == "\t"))
      {
         valueStart++;
      }
      
      //--- Find end of number
      int valueEnd = valueStart;
      while(valueEnd < StringLen(jsonObject))
      {
         string char = StringSubstr(jsonObject, valueEnd, 1);
         if(char == "," || char == "}" || char == "\n" || char == " ")
            break;
         valueEnd++;
      }
      
      if(valueEnd <= valueStart) return 0.0;
      
      string valueStr = StringSubstr(jsonObject, valueStart, valueEnd - valueStart);
      return StringToDouble(valueStr);
   }
   
   //--- Update risk parameters
   void UpdateRiskParameters()
   {
      if(!FileIsExist(riskFile, FILE_COMMON)) return;
      
      int handle = FileOpen(riskFile, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
      if(handle == INVALID_HANDLE) return;
      
      string jsonContent = "";
      while(!FileIsEnding(handle))
      {
         jsonContent += FileReadString(handle);
      }
      
      FileClose(handle);
      
      //--- Extract risk level
      currentRiskLevel = ExtractStringValue(jsonContent, "risk_level");
      if(currentRiskLevel == "") currentRiskLevel = "MEDIUM";
      
      lastRiskUpdate = TimeCurrent();
   }
};
