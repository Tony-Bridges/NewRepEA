"""
Real-time Signal Generator for ML Trading Bot
Generates trading signals based on current market conditions
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import logging
import json
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

class SignalStrength(Enum):
    WEAK = 1
    MODERATE = 2
    STRONG = 3
    VERY_STRONG = 4

class SignalType(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"

@dataclass
class MarketSignal:
    symbol: str
    signal_type: SignalType
    strength: SignalStrength
    confidence: float
    entry_price: float
    stop_loss: float
    take_profit: float
    timestamp: str
    strategy: str
    market_conditions: Dict
    technical_indicators: Dict
    risk_reward_ratio: float

class RealTimeSignalGenerator:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.market_data_cache = {}
        self.last_update = {}
        
    def get_current_market_data(self, symbol: str, period: str = "1d", interval: str = "5m") -> pd.DataFrame:
        """Fetch current market data with caching"""
        cache_key = f"{symbol}_{interval}"
        current_time = datetime.now()
        
        # Check if we need to refresh data (cache for 1 minute)
        if (cache_key in self.last_update and 
            (current_time - self.last_update[cache_key]).seconds < 60):
            return self.market_data_cache.get(cache_key, pd.DataFrame())
        
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            if not data.empty:
                # Add technical indicators
                data = self.add_technical_indicators(data)
                self.market_data_cache[cache_key] = data
                self.last_update[cache_key] = current_time
                
            return data
            
        except Exception as e:
            self.logger.error(f"Error fetching data for {symbol}: {e}")
            return pd.DataFrame()
    
    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add comprehensive technical indicators"""
        if len(df) < 50:
            return df
            
        try:
            # Moving Averages
            df['SMA_10'] = df['Close'].rolling(window=10).mean()
            df['SMA_20'] = df['Close'].rolling(window=20).mean()
            df['SMA_50'] = df['Close'].rolling(window=50).mean()
            df['EMA_12'] = df['Close'].ewm(span=12).mean()
            df['EMA_26'] = df['Close'].ewm(span=26).mean()
            
            # Bollinger Bands
            bb_period = 20
            bb_std = 2
            df['BB_Middle'] = df['Close'].rolling(window=bb_period).mean()
            bb_std_dev = df['Close'].rolling(window=bb_period).std()
            df['BB_Upper'] = df['BB_Middle'] + (bb_std_dev * bb_std)
            df['BB_Lower'] = df['BB_Middle'] - (bb_std_dev * bb_std)
            df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle']
            df['BB_Position'] = (df['Close'] - df['BB_Lower']) / (df['BB_Upper'] - df['BB_Lower'])
            
            # RSI
            df['RSI'] = self.calculate_rsi(df['Close'])
            
            # MACD
            df['MACD'] = df['EMA_12'] - df['EMA_26']
            df['MACD_Signal'] = df['MACD'].ewm(span=9).mean()
            df['MACD_Histogram'] = df['MACD'] - df['MACD_Signal']
            
            # ATR (Average True Range)
            df['ATR'] = self.calculate_atr(df)
            
            # Volume indicators
            df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
            df['Volume_Ratio'] = df['Volume'] / df['Volume_SMA']
            
            # Price momentum
            df['Price_Change'] = df['Close'].pct_change()
            df['Price_Momentum_5'] = df['Close'].pct_change(periods=5)
            df['Price_Momentum_10'] = df['Close'].pct_change(periods=10)
            
            # Volatility
            df['Volatility'] = df['Close'].rolling(window=20).std()
            df['Volatility_Ratio'] = df['Volatility'] / df['Volatility'].rolling(window=50).mean()
            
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
    
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate ATR manually"""
        high, low, close = df['High'], df['Low'], df['Close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        return tr.rolling(window=period).mean()
    
    def analyze_market_conditions(self, df: pd.DataFrame) -> Dict:
        """Analyze current market conditions"""
        if df.empty or len(df) < 20:
            return {}
        
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else latest
        
        conditions = {
            'trend_direction': self.determine_trend(df),
            'volatility_level': self.assess_volatility(df),
            'volume_profile': self.analyze_volume(df),
            'support_resistance': self.find_support_resistance(df),
            'momentum': self.assess_momentum(df),
            'market_phase': self.determine_market_phase(df)
        }
        
        return conditions
    
    def determine_trend(self, df: pd.DataFrame) -> str:
        """Determine current trend direction"""
        if df.empty or len(df) < 50:
            return "UNKNOWN"
        
        latest = df.iloc[-1]
        
        # Multiple timeframe analysis
        short_trend = "BULLISH" if latest['Close'] > latest['SMA_10'] else "BEARISH"
        medium_trend = "BULLISH" if latest['SMA_10'] > latest['SMA_20'] else "BEARISH"
        long_trend = "BULLISH" if latest['SMA_20'] > latest['SMA_50'] else "BEARISH"
        
        # Consensus trend
        bullish_votes = sum([trend == "BULLISH" for trend in [short_trend, medium_trend, long_trend]])
        
        if bullish_votes >= 2:
            return "BULLISH"
        elif bullish_votes <= 1:
            return "BEARISH"
        else:
            return "SIDEWAYS"
    
    def assess_volatility(self, df: pd.DataFrame) -> str:
        """Assess current volatility level"""
        if df.empty or 'Volatility_Ratio' not in df.columns:
            return "NORMAL"
        
        latest_vol_ratio = df['Volatility_Ratio'].iloc[-1]
        
        if latest_vol_ratio > 1.5:
            return "HIGH"
        elif latest_vol_ratio > 1.2:
            return "ELEVATED"
        elif latest_vol_ratio < 0.8:
            return "LOW"
        else:
            return "NORMAL"
    
    def analyze_volume(self, df: pd.DataFrame) -> str:
        """Analyze volume profile"""
        if df.empty or 'Volume_Ratio' not in df.columns:
            return "NORMAL"
        
        latest_vol_ratio = df['Volume_Ratio'].iloc[-1]
        
        if latest_vol_ratio > 2.0:
            return "VERY_HIGH"
        elif latest_vol_ratio > 1.5:
            return "HIGH"
        elif latest_vol_ratio < 0.5:
            return "LOW"
        else:
            return "NORMAL"
    
    def find_support_resistance(self, df: pd.DataFrame, lookback: int = 50) -> Dict:
        """Find key support and resistance levels"""
        if df.empty or len(df) < lookback:
            return {"support": 0, "resistance": 0}
        
        recent_data = df.tail(lookback)
        current_price = df['Close'].iloc[-1]
        
        # Find pivot points
        highs = recent_data[recent_data['High'] == recent_data['High'].rolling(5).max()]['High']
        lows = recent_data[recent_data['Low'] == recent_data['Low'].rolling(5).min()]['Low']
        
        # Find nearest support and resistance
        resistance_levels = highs[highs > current_price].sort_values()
        support_levels = lows[lows < current_price].sort_values(ascending=False)
        
        support = support_levels.iloc[0] if not support_levels.empty else current_price * 0.98
        resistance = resistance_levels.iloc[0] if not resistance_levels.empty else current_price * 1.02
        
        return {
            "support": float(support),
            "resistance": float(resistance),
            "distance_to_support": abs(current_price - support) / current_price,
            "distance_to_resistance": abs(resistance - current_price) / current_price
        }
    
    def assess_momentum(self, df: pd.DataFrame) -> str:
        """Assess price momentum"""
        if df.empty or 'MACD_Histogram' not in df.columns:
            return "NEUTRAL"
        
        latest = df.iloc[-1]
        prev = df.iloc[-2] if len(df) > 1 else latest
        
        macd_trend = "POSITIVE" if latest['MACD_Histogram'] > prev['MACD_Histogram'] else "NEGATIVE"
        rsi_level = latest['RSI'] if 'RSI' in df.columns else 50
        
        if macd_trend == "POSITIVE" and rsi_level > 60:
            return "STRONG_BULLISH"
        elif macd_trend == "POSITIVE" and rsi_level > 50:
            return "BULLISH"
        elif macd_trend == "NEGATIVE" and rsi_level < 40:
            return "STRONG_BEARISH"
        elif macd_trend == "NEGATIVE" and rsi_level < 50:
            return "BEARISH"
        else:
            return "NEUTRAL"
    
    def determine_market_phase(self, df: pd.DataFrame) -> str:
        """Determine current market phase"""
        if df.empty or 'BB_Width' not in df.columns:
            return "UNKNOWN"
        
        latest = df.iloc[-1]
        bb_width = latest['BB_Width']
        bb_position = latest['BB_Position']
        
        # Market phases based on Bollinger Bands
        if bb_width < 0.02:  # Low volatility
            return "CONSOLIDATION"
        elif bb_position > 0.8:  # Price near upper band
            return "BREAKOUT_UP"
        elif bb_position < 0.2:  # Price near lower band
            return "BREAKOUT_DOWN"
        elif bb_width > 0.05:  # High volatility
            return "TRENDING"
        else:
            return "NORMAL"
    
    def generate_signals(self, symbols: List[str]) -> List[MarketSignal]:
        """Generate real-time trading signals for multiple symbols"""
        signals = []
        
        for symbol in symbols:
            try:
                # Get current market data
                df = self.get_current_market_data(symbol)
                
                if df.empty or len(df) < 50:
                    self.logger.warning(f"Insufficient data for {symbol}")
                    continue
                
                # Analyze market conditions
                market_conditions = self.analyze_market_conditions(df)
                
                # Generate signal for each strategy
                trend_signal = self.generate_trend_signal(df, symbol, market_conditions)
                momentum_signal = self.generate_momentum_signal(df, symbol, market_conditions)
                mean_reversion_signal = self.generate_mean_reversion_signal(df, symbol, market_conditions)
                breakout_signal = self.generate_breakout_signal(df, symbol, market_conditions)
                
                # Collect valid signals
                for signal in [trend_signal, momentum_signal, mean_reversion_signal, breakout_signal]:
                    if signal and signal.signal_type != SignalType.HOLD:
                        signals.append(signal)
                        
            except Exception as e:
                self.logger.error(f"Error generating signals for {symbol}: {e}")
        
        return signals
    
    def generate_trend_signal(self, df: pd.DataFrame, symbol: str, conditions: Dict) -> Optional[MarketSignal]:
        """Generate trend-following signal"""
        latest = df.iloc[-1]
        current_price = latest['Close']
        
        # Trend following conditions
        trend = conditions.get('trend_direction', 'UNKNOWN')
        momentum = conditions.get('momentum', 'NEUTRAL')
        
        if trend == 'BULLISH' and momentum in ['BULLISH', 'STRONG_BULLISH']:
            # Strong bullish signal
            stop_loss = latest['SMA_20'] * 0.98
            take_profit = current_price + (current_price - stop_loss) * 2
            
            return MarketSignal(
                symbol=symbol,
                signal_type=SignalType.BUY,
                strength=SignalStrength.STRONG if momentum == 'STRONG_BULLISH' else SignalStrength.MODERATE,
                confidence=0.75 if momentum == 'STRONG_BULLISH' else 0.65,
                entry_price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timestamp=datetime.now().isoformat(),
                strategy="Trend Following",
                market_conditions=conditions,
                technical_indicators={
                    'RSI': latest.get('RSI', 0),
                    'MACD': latest.get('MACD', 0),
                    'SMA_20': latest.get('SMA_20', 0)
                },
                risk_reward_ratio=(take_profit - current_price) / (current_price - stop_loss)
            )
        
        elif trend == 'BEARISH' and momentum in ['BEARISH', 'STRONG_BEARISH']:
            # Strong bearish signal
            stop_loss = latest['SMA_20'] * 1.02
            take_profit = current_price - (stop_loss - current_price) * 2
            
            return MarketSignal(
                symbol=symbol,
                signal_type=SignalType.SELL,
                strength=SignalStrength.STRONG if momentum == 'STRONG_BEARISH' else SignalStrength.MODERATE,
                confidence=0.75 if momentum == 'STRONG_BEARISH' else 0.65,
                entry_price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timestamp=datetime.now().isoformat(),
                strategy="Trend Following",
                market_conditions=conditions,
                technical_indicators={
                    'RSI': latest.get('RSI', 0),
                    'MACD': latest.get('MACD', 0),
                    'SMA_20': latest.get('SMA_20', 0)
                },
                risk_reward_ratio=(current_price - take_profit) / (stop_loss - current_price)
            )
        
        return None
    
    def generate_momentum_signal(self, df: pd.DataFrame, symbol: str, conditions: Dict) -> Optional[MarketSignal]:
        """Generate momentum-based signal"""
        if len(df) < 20:
            return None
            
        latest = df.iloc[-1]
        current_price = latest['Close']
        
        # Momentum indicators
        rsi = latest.get('RSI', 50)
        macd_hist = latest.get('MACD_Histogram', 0)
        volume_ratio = latest.get('Volume_Ratio', 1)
        
        # Buy momentum signal
        if rsi > 50 and rsi < 70 and macd_hist > 0 and volume_ratio > 1.2:
            atr = latest.get('ATR', current_price * 0.01)
            stop_loss = current_price - (atr * 2)
            take_profit = current_price + (atr * 3)
            
            return MarketSignal(
                symbol=symbol,
                signal_type=SignalType.BUY,
                strength=SignalStrength.MODERATE,
                confidence=0.70,
                entry_price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timestamp=datetime.now().isoformat(),
                strategy="Momentum",
                market_conditions=conditions,
                technical_indicators={
                    'RSI': rsi,
                    'MACD_Histogram': macd_hist,
                    'Volume_Ratio': volume_ratio
                },
                risk_reward_ratio=(take_profit - current_price) / (current_price - stop_loss)
            )
        
        # Sell momentum signal
        elif rsi < 50 and rsi > 30 and macd_hist < 0 and volume_ratio > 1.2:
            atr = latest.get('ATR', current_price * 0.01)
            stop_loss = current_price + (atr * 2)
            take_profit = current_price - (atr * 3)
            
            return MarketSignal(
                symbol=symbol,
                signal_type=SignalType.SELL,
                strength=SignalStrength.MODERATE,
                confidence=0.70,
                entry_price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timestamp=datetime.now().isoformat(),
                strategy="Momentum",
                market_conditions=conditions,
                technical_indicators={
                    'RSI': rsi,
                    'MACD_Histogram': macd_hist,
                    'Volume_Ratio': volume_ratio
                },
                risk_reward_ratio=(current_price - take_profit) / (stop_loss - current_price)
            )
        
        return None
    
    def generate_mean_reversion_signal(self, df: pd.DataFrame, symbol: str, conditions: Dict) -> Optional[MarketSignal]:
        """Generate mean reversion signal"""
        latest = df.iloc[-1]
        current_price = latest['Close']
        
        # Bollinger Bands mean reversion
        bb_position = latest.get('BB_Position', 0.5)
        rsi = latest.get('RSI', 50)
        
        # Oversold bounce
        if bb_position < 0.1 and rsi < 30:
            bb_middle = latest.get('BB_Middle', current_price)
            stop_loss = latest.get('BB_Lower', current_price * 0.98)
            take_profit = bb_middle
            
            return MarketSignal(
                symbol=symbol,
                signal_type=SignalType.BUY,
                strength=SignalStrength.MODERATE,
                confidence=0.65,
                entry_price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timestamp=datetime.now().isoformat(),
                strategy="Mean Reversion",
                market_conditions=conditions,
                technical_indicators={
                    'BB_Position': bb_position,
                    'RSI': rsi,
                    'BB_Middle': bb_middle
                },
                risk_reward_ratio=(take_profit - current_price) / (current_price - stop_loss)
            )
        
        # Overbought pullback
        elif bb_position > 0.9 and rsi > 70:
            bb_middle = latest.get('BB_Middle', current_price)
            stop_loss = latest.get('BB_Upper', current_price * 1.02)
            take_profit = bb_middle
            
            return MarketSignal(
                symbol=symbol,
                signal_type=SignalType.SELL,
                strength=SignalStrength.MODERATE,
                confidence=0.65,
                entry_price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timestamp=datetime.now().isoformat(),
                strategy="Mean Reversion",
                market_conditions=conditions,
                technical_indicators={
                    'BB_Position': bb_position,
                    'RSI': rsi,
                    'BB_Middle': bb_middle
                },
                risk_reward_ratio=(current_price - take_profit) / (stop_loss - current_price)
            )
        
        return None
    
    def generate_breakout_signal(self, df: pd.DataFrame, symbol: str, conditions: Dict) -> Optional[MarketSignal]:
        """Generate breakout signal"""
        latest = df.iloc[-1]
        current_price = latest['Close']
        
        market_phase = conditions.get('market_phase', 'NORMAL')
        support_resistance = conditions.get('support_resistance', {})
        volume_profile = conditions.get('volume_profile', 'NORMAL')
        
        # Upward breakout
        if market_phase == 'BREAKOUT_UP' and volume_profile in ['HIGH', 'VERY_HIGH']:
            resistance = support_resistance.get('resistance', current_price * 1.02)
            if current_price > resistance:
                stop_loss = resistance * 0.995  # Just below breakout level
                take_profit = current_price + (current_price - stop_loss) * 2
                
                return MarketSignal(
                    symbol=symbol,
                    signal_type=SignalType.BUY,
                    strength=SignalStrength.STRONG,
                    confidence=0.80,
                    entry_price=current_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    timestamp=datetime.now().isoformat(),
                    strategy="Breakout",
                    market_conditions=conditions,
                    technical_indicators={
                        'Resistance_Level': resistance,
                        'Volume_Profile': volume_profile,
                        'Market_Phase': market_phase
                    },
                    risk_reward_ratio=(take_profit - current_price) / (current_price - stop_loss)
                )
        
        # Downward breakout
        elif market_phase == 'BREAKOUT_DOWN' and volume_profile in ['HIGH', 'VERY_HIGH']:
            support = support_resistance.get('support', current_price * 0.98)
            if current_price < support:
                stop_loss = support * 1.005  # Just above breakout level
                take_profit = current_price - (stop_loss - current_price) * 2
                
                return MarketSignal(
                    symbol=symbol,
                    signal_type=SignalType.SELL,
                    strength=SignalStrength.STRONG,
                    confidence=0.80,
                    entry_price=current_price,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    timestamp=datetime.now().isoformat(),
                    strategy="Breakout",
                    market_conditions=conditions,
                    technical_indicators={
                        'Support_Level': support,
                        'Volume_Profile': volume_profile,
                        'Market_Phase': market_phase
                    },
                    risk_reward_ratio=(current_price - take_profit) / (stop_loss - current_price)
                )
        
        return None
    
    def save_signals_to_file(self, signals: List[MarketSignal], filepath: str = 'shared/real_time_signals.json'):
        """Save generated signals to JSON file"""
        try:
            signal_data = {
                'timestamp': datetime.now().isoformat(),
                'total_signals': len(signals),
                'signals': []
            }
            
            for signal in signals:
                signal_dict = {
                    'symbol': signal.symbol,
                    'signal_type': signal.signal_type.value,
                    'strength': signal.strength.name,
                    'confidence': signal.confidence,
                    'entry_price': signal.entry_price,
                    'stop_loss': signal.stop_loss,
                    'take_profit': signal.take_profit,
                    'timestamp': signal.timestamp,
                    'strategy': signal.strategy,
                    'market_conditions': signal.market_conditions,
                    'technical_indicators': signal.technical_indicators,
                    'risk_reward_ratio': signal.risk_reward_ratio
                }
                signal_data['signals'].append(signal_dict)
            
            with open(filepath, 'w') as f:
                json.dump(signal_data, f, indent=2)
                
            self.logger.info(f"Saved {len(signals)} signals to {filepath}")
            
        except Exception as e:
            self.logger.error(f"Error saving signals: {e}")