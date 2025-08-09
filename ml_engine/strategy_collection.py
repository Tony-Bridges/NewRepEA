import pandas as pd
import numpy as np
import yfinance as yf
# import talib  # Will implement manual calculations if talib not available
try:
    import talib
    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False
    print("TA-Lib not available, using manual calculations")
from typing import Dict, List, Tuple, Optional
import logging
from dataclasses import dataclass
from enum import Enum

class StrategyType(Enum):
    TREND_FOLLOWING = "trend_following"
    BREAKOUT = "breakout"
    MEAN_REVERSION = "mean_reversion"
    SUPPORT_RESISTANCE = "support_resistance"
    PULLBACK = "pullback"
    SCALPING = "scalping"

@dataclass
class TradeSignal:
    strategy: str
    symbol: str
    signal_type: str  # BUY, SELL, CLOSE
    entry_price: float
    stop_loss: float
    take_profit: float
    confidence: float
    timestamp: str
    risk_reward: float
    timeframe: str
    volume: float = 0.01
    comment: str = ""

class AdvancedStrategyCollection:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.strategies = {
            StrategyType.TREND_FOLLOWING: self.trend_following_strategy,
            StrategyType.BREAKOUT: self.breakout_strategy,
            StrategyType.MEAN_REVERSION: self.mean_reversion_strategy,
            StrategyType.SUPPORT_RESISTANCE: self.support_resistance_strategy,
            StrategyType.PULLBACK: self.pullback_strategy,
            StrategyType.SCALPING: self.scalping_strategy
        }
        
    def get_market_data(self, symbol: str, period: str = "1d", interval: str = "1h") -> pd.DataFrame:
        """Fetch real-time market data with technical indicators"""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            if data.empty:
                self.logger.warning(f"No data received for {symbol}")
                return pd.DataFrame()
            
            # Add technical indicators
            data = self.add_technical_indicators(data)
            return data
            
        except Exception as e:
            self.logger.error(f"Error fetching data for {symbol}: {e}")
            return pd.DataFrame()
    
    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add comprehensive technical indicators"""
        if len(df) < 50:
            return df
            
        try:
            if TALIB_AVAILABLE:
                # Use TA-Lib if available
                df['EMA_20'] = talib.EMA(df['Close'].values, timeperiod=20)
                df['EMA_50'] = talib.EMA(df['Close'].values, timeperiod=50)
                df['EMA_200'] = talib.EMA(df['Close'].values, timeperiod=200)
                df['SMA_20'] = talib.SMA(df['Close'].values, timeperiod=20)
                df['SMA_50'] = talib.SMA(df['Close'].values, timeperiod=50)
                df['BB_upper'], df['BB_middle'], df['BB_lower'] = talib.BBANDS(
                    df['Close'].values, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0
                )
                df['RSI'] = talib.RSI(df['Close'].values, timeperiod=14)
                df['ADX'] = talib.ADX(df['High'].values, df['Low'].values, df['Close'].values, timeperiod=14)
                df['ATR'] = talib.ATR(df['High'].values, df['Low'].values, df['Close'].values, timeperiod=14)
                df['MACD'], df['MACD_signal'], df['MACD_hist'] = talib.MACD(df['Close'].values, fastperiod=12, slowperiod=26, signalperiod=9)
            else:
                # Manual calculations
                df['EMA_20'] = df['Close'].ewm(span=20).mean()
                df['EMA_50'] = df['Close'].ewm(span=50).mean()
                df['EMA_200'] = df['Close'].ewm(span=200).mean()
                df['SMA_20'] = df['Close'].rolling(window=20).mean()
                df['SMA_50'] = df['Close'].rolling(window=50).mean()
                
                # Bollinger Bands
                sma_20 = df['Close'].rolling(window=20).mean()
                std_20 = df['Close'].rolling(window=20).std()
                df['BB_upper'] = sma_20 + (std_20 * 2)
                df['BB_lower'] = sma_20 - (std_20 * 2)
                df['BB_middle'] = sma_20
                
                # RSI
                df['RSI'] = self.calculate_rsi(df['Close'])
                
                # ADX (simplified)
                df['ADX'] = self.calculate_adx(df)
                
                # ATR
                df['ATR'] = self.calculate_atr(df)
                
                # MACD
                df['MACD'], df['MACD_signal'], df['MACD_hist'] = self.calculate_macd(df['Close'])
            
            # Volume indicators
            df['Volume_MA'] = df['Volume'].rolling(window=20).mean()
            df['Volume_Ratio'] = df['Volume'] / df['Volume_MA']
            
            # Support/Resistance levels
            df = self.calculate_support_resistance(df)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error adding technical indicators: {e}")
            return df
    
    def calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI manually"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_adx(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate ADX manually (simplified)"""
        high, low, close = df['High'], df['Low'], df['Close']
        
        # True Range
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Directional Movement
        dm_plus = high.diff()
        dm_minus = low.diff().abs()
        dm_plus = dm_plus.where((dm_plus > dm_minus) & (dm_plus > 0), 0)
        dm_minus = dm_minus.where((dm_minus > dm_plus) & (dm_minus > 0), 0)
        
        # Smoothed indicators
        atr = tr.rolling(window=period).mean()
        di_plus = 100 * (dm_plus.rolling(window=period).mean() / atr)
        di_minus = 100 * (dm_minus.rolling(window=period).mean() / atr)
        
        # ADX
        dx = 100 * abs(di_plus - di_minus) / (di_plus + di_minus)
        adx = dx.rolling(window=period).mean()
        
        return adx
    
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate ATR manually"""
        high, low, close = df['High'], df['Low'], df['Close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        return tr.rolling(window=period).mean()
    
    def calculate_macd(self, prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """Calculate MACD manually"""
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal).mean()
        histogram = macd_line - signal_line
        
        return macd_line, signal_line, histogram
    
    def calculate_support_resistance(self, df: pd.DataFrame, window: int = 20) -> pd.DataFrame:
        """Calculate dynamic support and resistance levels"""
        try:
            # Calculate pivot points
            df['Pivot'] = (df['High'] + df['Low'] + df['Close']) / 3
            df['R1'] = 2 * df['Pivot'] - df['Low']
            df['S1'] = 2 * df['Pivot'] - df['High']
            df['R2'] = df['Pivot'] + (df['High'] - df['Low'])
            df['S2'] = df['Pivot'] - (df['High'] - df['Low'])
            
            # Rolling highs/lows for dynamic levels
            df['Resistance'] = df['High'].rolling(window=window).max()
            df['Support'] = df['Low'].rolling(window=window).min()
            
            return df
        except Exception as e:
            self.logger.error(f"Error calculating support/resistance: {e}")
            return df
    
    def trend_following_strategy(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        """Enhanced Trend Following Strategy with 3-way MA crossover"""
        if len(df) < 200:
            return None
            
        try:
            current = df.iloc[-1]
            prev = df.iloc[-2]
            
            # Check trend strength
            if current['ADX'] < 25:  # Weak trend
                return None
            
            # 3-way moving average alignment
            ema_20 = current['EMA_20']
            ema_50 = current['EMA_50'] 
            ema_200 = current['EMA_200']
            price = current['Close']
            
            # Bullish setup
            if (ema_20 > ema_50 > ema_200 and 
                price > ema_20 and 
                current['Close'] > prev['Close'] and
                current['Volume_Ratio'] > 1.2):
                
                # Check for pullback to EMA_50
                if abs(price - ema_50) / price < 0.02:  # Within 2% of EMA_50
                    entry_price = price
                    stop_loss = current['Support'] * 0.99
                    take_profit = entry_price + 3 * (entry_price - stop_loss)
                    
                    return TradeSignal(
                        strategy="Trend Following",
                        symbol=symbol,
                        signal_type="BUY",
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        confidence=0.8,
                        timestamp=str(current.name),
                        risk_reward=3.0,
                        timeframe="1H",
                        comment="3-way MA bullish alignment with pullback"
                    )
            
            # Bearish setup
            elif (ema_20 < ema_50 < ema_200 and 
                  price < ema_20 and 
                  current['Close'] < prev['Close'] and
                  current['Volume_Ratio'] > 1.2):
                
                if abs(price - ema_50) / price < 0.02:  # Within 2% of EMA_50
                    entry_price = price
                    stop_loss = current['Resistance'] * 1.01
                    take_profit = entry_price - 3 * (stop_loss - entry_price)
                    
                    return TradeSignal(
                        strategy="Trend Following",
                        symbol=symbol,
                        signal_type="SELL",
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        confidence=0.8,
                        timestamp=str(current.name),
                        risk_reward=3.0,
                        timeframe="1H",
                        comment="3-way MA bearish alignment with pullback"
                    )
            
        except Exception as e:
            self.logger.error(f"Error in trend following strategy: {e}")
        
        return None
    
    def breakout_strategy(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        """Enhanced Breakout Strategy"""
        if len(df) < 50:
            return None
            
        try:
            current = df.iloc[-1]
            prev_20 = df.iloc[-20:]
            
            # Calculate consolidation range
            range_high = prev_20['High'].max()
            range_low = prev_20['Low'].min()
            range_height = range_high - range_low
            
            if range_height / current['Close'] < 0.02:  # Range too small
                return None
            
            # Bullish breakout
            if (current['Close'] > range_high and 
                current['Volume_Ratio'] > 1.5 and
                current['Close'] > current['Open']):
                
                entry_price = current['Close']
                stop_loss = (range_high + range_low) / 2  # Middle of range
                take_profit = entry_price + 2 * range_height
                
                return TradeSignal(
                    strategy="Breakout",
                    symbol=symbol,
                    signal_type="BUY",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=0.75,
                    timestamp=str(current.name),
                    risk_reward=2.0,
                    timeframe="1H",
                    comment=f"Bullish breakout above {range_high:.4f}"
                )
            
            # Bearish breakout
            elif (current['Close'] < range_low and 
                  current['Volume_Ratio'] > 1.5 and
                  current['Close'] < current['Open']):
                
                entry_price = current['Close']
                stop_loss = (range_high + range_low) / 2
                take_profit = entry_price - 2 * range_height
                
                return TradeSignal(
                    strategy="Breakout",
                    symbol=symbol,
                    signal_type="SELL",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=0.75,
                    timestamp=str(current.name),
                    risk_reward=2.0,
                    timeframe="1H",
                    comment=f"Bearish breakout below {range_low:.4f}"
                )
                
        except Exception as e:
            self.logger.error(f"Error in breakout strategy: {e}")
        
        return None
    
    def mean_reversion_strategy(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        """Mean Reversion Strategy using Bollinger Bands and RSI"""
        if len(df) < 50:
            return None
            
        try:
            current = df.iloc[-1]
            
            # Check for ranging market
            if current['ADX'] > 20:  # Too trending
                return None
            
            # Oversold condition
            if (current['RSI'] < 30 and 
                current['Close'] <= current['BB_lower'] and
                current['Close'] > current['Open']):  # Bullish candle
                
                entry_price = current['Close']
                stop_loss = current['Close'] - 2 * current['ATR']
                take_profit = current['BB_middle']
                
                return TradeSignal(
                    strategy="Mean Reversion",
                    symbol=symbol,
                    signal_type="BUY",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=0.7,
                    timestamp=str(current.name),
                    risk_reward=1.5,
                    timeframe="1H",
                    comment="Oversold bounce from lower BB"
                )
            
            # Overbought condition
            elif (current['RSI'] > 70 and 
                  current['Close'] >= current['BB_upper'] and
                  current['Close'] < current['Open']):  # Bearish candle
                
                entry_price = current['Close']
                stop_loss = current['Close'] + 2 * current['ATR']
                take_profit = current['BB_middle']
                
                return TradeSignal(
                    strategy="Mean Reversion",
                    symbol=symbol,
                    signal_type="SELL",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=0.7,
                    timestamp=str(current.name),
                    risk_reward=1.5,
                    timeframe="1H",
                    comment="Overbought rejection from upper BB"
                )
                
        except Exception as e:
            self.logger.error(f"Error in mean reversion strategy: {e}")
        
        return None
    
    def support_resistance_strategy(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        """Support and Resistance Strategy using price action"""
        if len(df) < 50:
            return None
            
        try:
            current = df.iloc[-1]
            prev = df.iloc[-2]
            
            # Check for support bounce
            support_level = current['Support']
            if (abs(current['Low'] - support_level) / current['Close'] < 0.005 and  # Near support
                current['Close'] > current['Open'] and  # Bullish candle
                current['Low'] < prev['Low'] and  # New low tested
                current['Close'] > prev['Close']):  # But closed higher
                
                entry_price = current['Close']
                stop_loss = support_level * 0.995
                take_profit = current['Resistance']
                
                return TradeSignal(
                    strategy="Support Resistance",
                    symbol=symbol,
                    signal_type="BUY",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=0.75,
                    timestamp=str(current.name),
                    risk_reward=2.5,
                    timeframe="1H",
                    comment=f"Support bounce at {support_level:.4f}"
                )
            
            # Check for resistance rejection
            resistance_level = current['Resistance']
            if (abs(current['High'] - resistance_level) / current['Close'] < 0.005 and  # Near resistance
                current['Close'] < current['Open'] and  # Bearish candle
                current['High'] > prev['High'] and  # New high tested
                current['Close'] < prev['Close']):  # But closed lower
                
                entry_price = current['Close']
                stop_loss = resistance_level * 1.005
                take_profit = current['Support']
                
                return TradeSignal(
                    strategy="Support Resistance",
                    symbol=symbol,
                    signal_type="SELL",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=0.75,
                    timestamp=str(current.name),
                    risk_reward=2.5,
                    timeframe="1H",
                    comment=f"Resistance rejection at {resistance_level:.4f}"
                )
                
        except Exception as e:
            self.logger.error(f"Error in support resistance strategy: {e}")
        
        return None
    
    def pullback_strategy(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        """Pullback Strategy using Fibonacci retracements"""
        if len(df) < 100:
            return None
            
        try:
            # Find recent swing high/low
            recent_data = df.iloc[-50:]
            swing_high = recent_data['High'].max()
            swing_low = recent_data['Low'].min()
            
            current = df.iloc[-1]
            
            # Calculate Fibonacci levels
            fib_range = swing_high - swing_low
            fib_382 = swing_high - 0.382 * fib_range
            fib_500 = swing_high - 0.500 * fib_range
            fib_618 = swing_high - 0.618 * fib_range
            
            # Bullish pullback in uptrend
            if (current['EMA_50'] > current['EMA_200'] and  # Uptrend
                fib_382 <= current['Close'] <= fib_500 and  # In pullback zone
                current['Close'] > current['Open'] and  # Bullish candle
                current['RSI'] > 40):  # Not oversold
                
                entry_price = current['Close']
                stop_loss = fib_618 * 0.995
                take_profit = swing_high
                
                return TradeSignal(
                    strategy="Pullback",
                    symbol=symbol,
                    signal_type="BUY",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=0.8,
                    timestamp=str(current.name),
                    risk_reward=2.0,
                    timeframe="1H",
                    comment="Bullish pullback to 38.2%-50% Fib"
                )
                
        except Exception as e:
            self.logger.error(f"Error in pullback strategy: {e}")
        
        return None
    
    def scalping_strategy(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        """High-frequency scalping strategy"""
        if len(df) < 20:
            return None
            
        try:
            current = df.iloc[-1]
            
            # Only trade high volume periods
            if current['Volume_Ratio'] < 1.5:
                return None
            
            # Quick RSI momentum
            if (current['RSI'] < 45 and 
                current['Close'] > current['EMA_20'] and
                current['MACD'] > current['MACD_signal']):
                
                entry_price = current['Close']
                stop_loss = entry_price - current['ATR'] * 0.5
                take_profit = entry_price + current['ATR'] * 0.5
                
                return TradeSignal(
                    strategy="Scalping",
                    symbol=symbol,
                    signal_type="BUY",
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    confidence=0.6,
                    timestamp=str(current.name),
                    risk_reward=1.0,
                    timeframe="5M",
                    volume=0.02,  # Higher volume for scalping
                    comment="Quick scalp on momentum"
                )
                
        except Exception as e:
            self.logger.error(f"Error in scalping strategy: {e}")
        
        return None
    
    def analyze_all_strategies(self, symbol: str, timeframes: Optional[List[str]] = None) -> List[TradeSignal]:
        """Analyze all strategies for a given symbol"""
        if timeframes is None:
            timeframes = ["1h", "4h", "1d"]
        
        all_signals = []
        
        for timeframe in timeframes:
            try:
                df = self.get_market_data(symbol, period="1mo", interval=timeframe)
                if df.empty:
                    continue
                
                for strategy_type, strategy_func in self.strategies.items():
                    signal = strategy_func(df, symbol)
                    if signal:
                        signal.timeframe = timeframe
                        all_signals.append(signal)
                        
            except Exception as e:
                self.logger.error(f"Error analyzing {symbol} on {timeframe}: {e}")
        
        return all_signals