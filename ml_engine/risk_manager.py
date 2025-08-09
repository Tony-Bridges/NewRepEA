"""
Risk Management Module
Handles position sizing, drawdown limits, and risk assessment
"""

import json
import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class RiskManager:
    def __init__(self):
        self.config = self._load_risk_config()
        self.portfolio_value = 10000.0  # Default portfolio value
        self.max_drawdown = 0.20  # 20% maximum drawdown
        self.current_drawdown = 0.0
        self.open_positions = {}
        self.daily_loss_limit = 0.05  # 5% daily loss limit
        self.max_positions = 5  # Maximum concurrent positions
        
        # Risk metrics
        self.risk_metrics = {
            'total_risk': 0.0,
            'risk_per_trade': 0.02,  # 2% per trade
            'correlation_limit': 0.7,
            'volatility_threshold': 0.03
        }
        
    def _load_risk_config(self):
        """Load risk configuration"""
        try:
            with open('shared/risk_params.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            # Default configuration
            return {
                'max_risk_per_trade': 0.02,
                'max_portfolio_risk': 0.10,
                'max_drawdown': 0.20,
                'correlation_threshold': 0.7,
                'volatility_multiplier': 1.5
            }

    def evaluate_signals(self, signals, market_data):
        """Evaluate and filter signals based on risk criteria"""
        if not signals:
            return []
        
        risk_adjusted_signals = []
        
        try:
            for signal in signals:
                # Risk assessment for each signal
                risk_score = self._calculate_signal_risk(signal, market_data)
                
                if risk_score <= 1.0:  # Acceptable risk
                    # Calculate position size
                    position_size = self._calculate_position_size(signal, market_data)
                    
                    # Add risk parameters to signal
                    signal['position_size'] = position_size
                    signal['risk_score'] = risk_score
                    signal['max_loss'] = self._calculate_max_loss(signal)
                    
                    risk_adjusted_signals.append(signal)
                    
                    logger.info(f"Signal approved - Type: {signal['type']}, Risk: {risk_score:.3f}, Size: {position_size}")
                else:
                    logger.warning(f"Signal rejected due to high risk: {risk_score:.3f}")
            
            # Portfolio level risk checks
            risk_adjusted_signals = self._portfolio_risk_filter(risk_adjusted_signals)
            
        except Exception as e:
            logger.error(f"Error in risk evaluation: {str(e)}")
        
        return risk_adjusted_signals

    def _calculate_signal_risk(self, signal, market_data):
        """Calculate risk score for a trading signal"""
        try:
            risk_factors = []
            
            # 1. Volatility risk
            if market_data is not None and not market_data.empty:
                latest_data = market_data.iloc[-1]
                volatility = latest_data.get('ATR', 0.01) / latest_data.get('Close', 1.0)
                volatility_risk = min(volatility / self.risk_metrics['volatility_threshold'], 2.0)
                risk_factors.append(volatility_risk)
            
            # 2. Signal strength risk (inverse)
            signal_strength = signal.get('strength', 0.5)
            strength_risk = max(0.1, 1.0 - signal_strength)
            risk_factors.append(strength_risk)
            
            # 3. Market session risk
            session_risk = self._get_session_risk()
            risk_factors.append(session_risk)
            
            # 4. Correlation risk
            correlation_risk = self._calculate_correlation_risk(signal)
            risk_factors.append(correlation_risk)
            
            # 5. Drawdown risk
            drawdown_risk = min(self.current_drawdown / self.max_drawdown, 2.0)
            risk_factors.append(drawdown_risk)
            
            # Weighted average of risk factors
            weights = [0.25, 0.25, 0.15, 0.20, 0.15]
            risk_score = sum(w * r for w, r in zip(weights, risk_factors))
            
            return risk_score
            
        except Exception as e:
            logger.error(f"Error calculating signal risk: {str(e)}")
            return 1.0  # High risk as default

    def _calculate_position_size(self, signal, market_data):
        """Calculate appropriate position size based on risk"""
        try:
            # Base position size based on portfolio value
            base_size = self.portfolio_value * self.risk_metrics['risk_per_trade']
            
            # Adjust for signal strength
            signal_strength = signal.get('strength', 0.5)
            strength_multiplier = 0.5 + (signal_strength * 0.5)  # 0.5 to 1.0 range
            
            # Adjust for volatility
            if market_data is not None and not market_data.empty:
                latest_data = market_data.iloc[-1]
                volatility = latest_data.get('ATR', 0.01) / latest_data.get('Close', 1.0)
                volatility_multiplier = max(0.5, 1.0 - (volatility * 2))
            else:
                volatility_multiplier = 1.0
            
            # Calculate final position size
            position_size = base_size * strength_multiplier * volatility_multiplier
            
            # Apply position size limits
            min_size = self.portfolio_value * 0.001  # 0.1% minimum
            max_size = self.portfolio_value * 0.05   # 5% maximum
            position_size = max(min_size, min(position_size, max_size))
            
            return round(position_size, 2)
            
        except Exception as e:
            logger.error(f"Error calculating position size: {str(e)}")
            return self.portfolio_value * 0.01  # 1% default

    def _calculate_max_loss(self, signal):
        """Calculate maximum loss for a signal"""
        try:
            position_size = signal.get('position_size', 0)
            entry_price = signal.get('price', 0)
            stop_loss = signal.get('stop_loss', 0)
            
            if entry_price > 0 and stop_loss > 0:
                price_diff = abs(entry_price - stop_loss)
                max_loss = (price_diff / entry_price) * position_size
                return round(max_loss, 2)
                
        except Exception as e:
            logger.error(f"Error calculating max loss: {str(e)}")
            
        return signal.get('position_size', 0) * 0.02  # 2% default

    def _get_session_risk(self):
        """Calculate risk based on current trading session"""
        current_hour = datetime.now().hour
        
        # Lower risk during major trading sessions
        if 8 <= current_hour <= 17:  # European session
            return 0.7
        elif 13 <= current_hour <= 22:  # US session
            return 0.8
        elif 21 <= current_hour or current_hour <= 6:  # Asian session
            return 0.9
        else:
            return 1.2  # Off-hours higher risk

    def _calculate_correlation_risk(self, signal):
        """Calculate risk based on correlation with existing positions"""
        try:
            symbol = signal.get('symbol', 'EURUSD')
            signal_type = signal.get('type', 'BUY')
            
            correlation_risk = 0.5  # Base correlation risk
            
            # Check correlation with existing positions
            for pos_symbol, pos_info in self.open_positions.items():
                if pos_symbol == symbol:
                    # Same symbol risk
                    if pos_info['type'] == signal_type:
                        correlation_risk += 0.3  # Same direction increases risk
                    else:
                        correlation_risk += 0.1  # Opposite direction slight risk
                else:
                    # Different symbols - simplified correlation
                    base_correlation = self._get_symbol_correlation(symbol, pos_symbol)
                    correlation_risk += base_correlation * 0.2
            
            return min(correlation_risk, 2.0)
            
        except Exception:
            return 0.5

    def _get_symbol_correlation(self, symbol1, symbol2):
        """Get simplified correlation between currency pairs"""
        # Simplified correlation matrix
        correlations = {
            ('EURUSD', 'GBPUSD'): 0.7,
            ('EURUSD', 'AUDUSD'): 0.6,
            ('GBPUSD', 'AUDUSD'): 0.5,
            ('USDCHF', 'EURUSD'): -0.8,
            ('USDJPY', 'EURUSD'): -0.3
        }
        
        pair = tuple(sorted([symbol1, symbol2]))
        return abs(correlations.get(pair, 0.2))  # Default low correlation

    def _portfolio_risk_filter(self, signals):
        """Apply portfolio-level risk filters"""
        try:
            # Limit number of positions
            if len(self.open_positions) >= self.max_positions:
                logger.warning("Maximum positions reached, filtering signals")
                return []
            
            # Limit total portfolio risk
            total_risk = sum(s.get('risk_score', 0) for s in signals)
            if total_risk > self.config.get('max_portfolio_risk', 0.10):
                # Keep only the lowest risk signals
                signals.sort(key=lambda x: x.get('risk_score', 1.0))
                signals = signals[:3]  # Keep top 3 lowest risk
            
            # Daily loss limit check
            if self._check_daily_loss_limit():
                logger.warning("Daily loss limit reached, blocking new signals")
                return []
            
            return signals
            
        except Exception as e:
            logger.error(f"Error in portfolio risk filter: {str(e)}")
            return signals

    def _check_daily_loss_limit(self):
        """Check if daily loss limit is reached"""
        try:
            # Simplified - would normally track actual P&L
            return self.current_drawdown > self.daily_loss_limit
        except Exception:
            return False

    def update_position(self, symbol, position_info):
        """Update position information"""
        try:
            self.open_positions[symbol] = position_info
            logger.info(f"Position updated for {symbol}: {position_info}")
        except Exception as e:
            logger.error(f"Error updating position: {str(e)}")

    def close_position(self, symbol):
        """Close a position"""
        try:
            if symbol in self.open_positions:
                del self.open_positions[symbol]
                logger.info(f"Position closed for {symbol}")
        except Exception as e:
            logger.error(f"Error closing position: {str(e)}")

    def update_portfolio_value(self, new_value):
        """Update portfolio value and calculate drawdown"""
        try:
            old_value = self.portfolio_value
            self.portfolio_value = new_value
            
            # Update drawdown
            if old_value > 0:
                change = (new_value - old_value) / old_value
                if change < 0:
                    self.current_drawdown = abs(change)
                else:
                    self.current_drawdown *= 0.9  # Reduce drawdown on gains
                    
        except Exception as e:
            logger.error(f"Error updating portfolio value: {str(e)}")

    def get_risk_score(self):
        """Get current overall risk score"""
        try:
            base_risk = len(self.open_positions) / self.max_positions
            drawdown_risk = self.current_drawdown / self.max_drawdown
            return (base_risk + drawdown_risk) / 2
        except Exception:
            return 0.5

    def get_current_risk_level(self):
        """Get current risk level as string"""
        risk_score = self.get_risk_score()
        
        if risk_score < 0.3:
            return 'LOW'
        elif risk_score < 0.7:
            return 'MEDIUM'
        else:
            return 'HIGH'

    def get_risk_summary(self):
        """Get comprehensive risk summary"""
        return {
            'portfolio_value': self.portfolio_value,
            'current_drawdown': self.current_drawdown,
            'max_drawdown': self.max_drawdown,
            'risk_score': self.get_risk_score(),
            'risk_level': self.get_current_risk_level(),
            'open_positions': len(self.open_positions),
            'max_positions': self.max_positions,
            'daily_loss_limit': self.daily_loss_limit
        }

    def save_risk_parameters(self):
        """Save current risk parameters"""
        try:
            risk_data = {
                'timestamp': datetime.now().isoformat(),
                'portfolio_value': self.portfolio_value,
                'current_drawdown': self.current_drawdown,
                'risk_level': self.get_current_risk_level(),
                'open_positions': self.open_positions,
                'risk_summary': self.get_risk_summary()
            }
            
            with open('shared/risk_params.json', 'w') as f:
                json.dump(risk_data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error saving risk parameters: {str(e)}")
