"""
Strategy Analysis Module
Analyzes multiple trading strategies and selects the best performer
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class StrategyAnalyzer:
    def __init__(self):
        self.strategies = {
            'solarwinds': self._solarwinds_strategy,
            'ma_crossover': self._ma_crossover_strategy,
            'ml_hybrid': self._ml_hybrid_strategy,
            'breakout': self._breakout_strategy
        }
        
        self.strategy_performance = {name: {'wins': 0, 'losses': 0, 'total_pnl': 0.0} 
                                   for name in self.strategies.keys()}
        
        self.best_strategy = 'ml_hybrid'  # Default
        
    def analyze_strategies(self, market_data, ml_predictions, federated_predictions):
        """Analyze all strategies and return combined signals"""
        try:
            if market_data is None or market_data.empty:
                return []
            
            all_signals = []
            strategy_scores = {}
            
            # Analyze each strategy
            for name, strategy_func in self.strategies.items():
                try:
                    signals = strategy_func(market_data, ml_predictions, federated_predictions)
                    
                    if signals:
                        # Calculate strategy score
                        score = self._calculate_strategy_score(name, signals, market_data)
                        strategy_scores[name] = score
                        
                        # Add strategy identifier to signals
                        for signal in signals:
                            signal['strategy'] = name
                            signal['score'] = score
                        
                        all_signals.extend(signals)
                        
                        logger.info(f"Strategy {name}: {len(signals)} signals, score: {score:.3f}")
                        
                except Exception as e:
                    logger.error(f"Error in strategy {name}: {str(e)}")
            
            # Update best strategy
            if strategy_scores:
                self.best_strategy = max(strategy_scores, key=strategy_scores.get)
                logger.info(f"Best strategy: {self.best_strategy} (score: {strategy_scores[self.best_strategy]:.3f})")
            
            # Filter and rank signals
            ranked_signals = self._rank_signals(all_signals)
            
            return ranked_signals[:10]  # Return top 10 signals
            
        except Exception as e:
            logger.error(f"Error in strategy analysis: {str(e)}")
            return []

    def _solarwinds_strategy(self, market_data, ml_predictions, federated_predictions):
        """Implement Solarwinds strategy from provided MQL4 code"""
        signals = []
        
        try:
            if market_data is None or len(market_data) < 2:
                return signals
            
            latest_data = market_data.iloc[-1]
            prev_data = market_data.iloc[-2] if len(market_data) > 1 else latest_data
            
            # Simulate Solarwinds indicator signals
            # In the original code, it uses iCustom() to get indicator values
            # Here we simulate based on price action and technical indicators
            
            signal_strength = 0.0
            signal_type = None
            
            # Use RSI and MACD for signal generation (simulating custom indicator)
            if 'RSI' in latest_data and 'MACD' in latest_data:
                rsi = latest_data['RSI']
                macd = latest_data['MACD']
                macd_signal = latest_data.get('MACD_Signal', 0)
                
                # Buy signal conditions
                if rsi < 30 and macd > macd_signal and macd > 0:
                    signal_type = 'BUY'
                    signal_strength = 0.8
                
                # Sell signal conditions  
                elif rsi > 70 and macd < macd_signal and macd < 0:
                    signal_type = 'SELL'
                    signal_strength = 0.8
            
            # Volume confirmation
            if signal_type and 'Volume' in latest_data:
                volume_ratio = latest_data['Volume'] / latest_data.get('Volume_MA', latest_data['Volume'])
                if volume_ratio > 1.2:  # Higher than average volume
                    signal_strength *= 1.1
            
            if signal_type:
                signal = {
                    'symbol': 'EURUSD',  # Default symbol
                    'type': signal_type,
                    'strength': min(signal_strength, 1.0),
                    'timestamp': datetime.now().isoformat(),
                    'price': latest_data.get('Close', 0),
                    'stop_loss': self._calculate_stop_loss(latest_data, signal_type),
                    'take_profit': self._calculate_take_profit(latest_data, signal_type)
                }
                signals.append(signal)
            
        except Exception as e:
            logger.error(f"Error in Solarwinds strategy: {str(e)}")
        
        return signals

    def _ma_crossover_strategy(self, market_data, ml_predictions, federated_predictions):
        """3-way Moving Average Crossover Strategy"""
        signals = []
        
        try:
            if market_data is None or len(market_data) < 2:
                return signals
            
            # Check if we have the required moving averages
            required_mas = ['MA_Fast', 'MA_Medium', 'MA_Slow']
            if not all(ma in market_data.columns for ma in required_mas):
                return signals
            
            latest_data = market_data.iloc[-1]
            prev_data = market_data.iloc[-2]
            
            # Current MA positions
            ma_fast = latest_data['MA_Fast']
            ma_medium = latest_data['MA_Medium']
            ma_slow = latest_data['MA_Slow']
            
            # Previous MA positions
            prev_ma_fast = prev_data['MA_Fast']
            prev_ma_medium = prev_data['MA_Medium']
            prev_ma_slow = prev_data['MA_Slow']
            
            signal_type = None
            signal_strength = 0.0
            
            # Bullish crossover: Fast > Medium > Slow
            if (ma_fast > ma_medium > ma_slow and 
                not (prev_ma_fast > prev_ma_medium > prev_ma_slow)):
                signal_type = 'BUY'
                signal_strength = 0.9
            
            # Bearish crossover: Fast < Medium < Slow
            elif (ma_fast < ma_medium < ma_slow and 
                  not (prev_ma_fast < prev_ma_medium < prev_ma_slow)):
                signal_type = 'SELL'
                signal_strength = 0.9
            
            # Partial signals
            elif ma_fast > ma_medium and prev_ma_fast <= prev_ma_medium:
                signal_type = 'BUY'
                signal_strength = 0.6
            elif ma_fast < ma_medium and prev_ma_fast >= prev_ma_medium:
                signal_type = 'SELL'
                signal_strength = 0.6
            
            if signal_type:
                signal = {
                    'symbol': 'EURUSD',
                    'type': signal_type,
                    'strength': signal_strength,
                    'timestamp': datetime.now().isoformat(),
                    'price': latest_data.get('Close', 0),
                    'stop_loss': self._calculate_stop_loss(latest_data, signal_type),
                    'take_profit': self._calculate_take_profit(latest_data, signal_type)
                }
                signals.append(signal)
                
        except Exception as e:
            logger.error(f"Error in MA crossover strategy: {str(e)}")
        
        return signals

    def _ml_hybrid_strategy(self, market_data, ml_predictions, federated_predictions):
        """ML-enhanced hybrid strategy"""
        signals = []
        
        try:
            if not ml_predictions or market_data is None or market_data.empty:
                return signals
            
            latest_data = market_data.iloc[-1]
            
            # Get ML predictions
            trend = ml_predictions.get('trend', 1)
            price_change = ml_predictions.get('price_change', 0.0)
            signal_strength = ml_predictions.get('signal_strength', 0.5)
            
            # Combine with federated learning if available
            if federated_predictions:
                federated_trend = federated_predictions.get('trend', trend)
                # Ensemble prediction
                trend = (trend + federated_trend) / 2
                signal_strength *= 1.1  # Boost strength with federated confirmation
            
            signal_type = None
            
            # Strong buy signal
            if trend > 1.5 and price_change > 0.001 and signal_strength > 0.7:
                signal_type = 'BUY'
            
            # Strong sell signal
            elif trend < 0.5 and price_change < -0.001 and signal_strength > 0.7:
                signal_type = 'SELL'
            
            # Add technical confirmation
            if signal_type and 'RSI' in latest_data:
                rsi = latest_data['RSI']
                if signal_type == 'BUY' and rsi > 80:
                    signal_strength *= 0.7  # Reduce strength if overbought
                elif signal_type == 'SELL' and rsi < 20:
                    signal_strength *= 0.7  # Reduce strength if oversold
            
            if signal_type:
                signal = {
                    'symbol': 'EURUSD',
                    'type': signal_type,
                    'strength': min(signal_strength, 1.0),
                    'timestamp': datetime.now().isoformat(),
                    'price': latest_data.get('Close', 0),
                    'stop_loss': self._calculate_stop_loss(latest_data, signal_type),
                    'take_profit': self._calculate_take_profit(latest_data, signal_type),
                    'ml_confidence': signal_strength
                }
                signals.append(signal)
                
        except Exception as e:
            logger.error(f"Error in ML hybrid strategy: {str(e)}")
        
        return signals

    def _breakout_strategy(self, market_data, ml_predictions, federated_predictions):
        """Breakout strategy using Bollinger Bands"""
        signals = []
        
        try:
            if market_data is None or len(market_data) < 20:
                return signals
            
            latest_data = market_data.iloc[-1]
            
            if not all(col in latest_data for col in ['Close', 'BB_Upper', 'BB_Lower']):
                return signals
            
            close = latest_data['Close']
            bb_upper = latest_data['BB_Upper']
            bb_lower = latest_data['BB_Lower']
            
            signal_type = None
            signal_strength = 0.0
            
            # Breakout above upper band
            if close > bb_upper:
                signal_type = 'BUY'
                signal_strength = 0.7
            
            # Breakout below lower band
            elif close < bb_lower:
                signal_type = 'SELL'
                signal_strength = 0.7
            
            # Volume confirmation
            if signal_type and 'Volume' in latest_data:
                volume_ratio = latest_data['Volume'] / latest_data.get('Volume_MA', latest_data['Volume'])
                if volume_ratio > 1.5:
                    signal_strength *= 1.2
            
            if signal_type:
                signal = {
                    'symbol': 'EURUSD',
                    'type': signal_type,
                    'strength': min(signal_strength, 1.0),
                    'timestamp': datetime.now().isoformat(),
                    'price': close,
                    'stop_loss': self._calculate_stop_loss(latest_data, signal_type),
                    'take_profit': self._calculate_take_profit(latest_data, signal_type)
                }
                signals.append(signal)
                
        except Exception as e:
            logger.error(f"Error in breakout strategy: {str(e)}")
        
        return signals

    def _calculate_stop_loss(self, data, signal_type):
        """Calculate stop loss based on ATR"""
        try:
            atr = data.get('ATR', 0.01)  # Default ATR
            price = data.get('Close', 0)
            
            if signal_type == 'BUY':
                return price - (2 * atr)
            else:  # SELL
                return price + (2 * atr)
                
        except Exception:
            return 0.0

    def _calculate_take_profit(self, data, signal_type):
        """Calculate take profit based on ATR"""
        try:
            atr = data.get('ATR', 0.01)
            price = data.get('Close', 0)
            
            if signal_type == 'BUY':
                return price + (3 * atr)
            else:  # SELL
                return price - (3 * atr)
                
        except Exception:
            return 0.0

    def _calculate_strategy_score(self, strategy_name, signals, market_data):
        """Calculate strategy performance score"""
        try:
            # Base score from historical performance
            perf = self.strategy_performance[strategy_name]
            total_trades = perf['wins'] + perf['losses']
            
            if total_trades > 0:
                win_rate = perf['wins'] / total_trades
                base_score = win_rate * 0.6 + (perf['total_pnl'] / max(total_trades, 1)) * 0.4
            else:
                base_score = 0.5  # Neutral for new strategies
            
            # Adjust based on signal strength
            if signals:
                avg_strength = sum(s.get('strength', 0.5) for s in signals) / len(signals)
                base_score = (base_score + avg_strength) / 2
            
            return max(0.0, min(1.0, base_score))
            
        except Exception:
            return 0.5

    def _rank_signals(self, signals):
        """Rank signals by strategy score and strength"""
        try:
            return sorted(signals, 
                         key=lambda x: (x.get('score', 0) * x.get('strength', 0)), 
                         reverse=True)
        except Exception:
            return signals

    def update_strategy_performance(self, strategy_name, is_win, pnl):
        """Update strategy performance tracking"""
        try:
            if strategy_name in self.strategy_performance:
                perf = self.strategy_performance[strategy_name]
                if is_win:
                    perf['wins'] += 1
                else:
                    perf['losses'] += 1
                perf['total_pnl'] += pnl
                
        except Exception as e:
            logger.error(f"Error updating strategy performance: {str(e)}")

    def get_best_strategy(self):
        """Get the name of the best performing strategy"""
        return self.best_strategy

    def get_strategy_stats(self):
        """Get performance statistics for all strategies"""
        return self.strategy_performance.copy()
