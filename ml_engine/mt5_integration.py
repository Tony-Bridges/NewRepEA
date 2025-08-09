import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
from dataclasses import dataclass, asdict
from strategy_collection import TradeSignal, AdvancedStrategyCollection
import os
import threading
from queue import Queue

@dataclass
class MT5Order:
    ticket: int = 0
    symbol: str = ""
    order_type: str = ""  # BUY, SELL
    volume: float = 0.01
    open_price: float = 0.0
    stop_loss: float = 0.0
    take_profit: float = 0.0
    open_time: str = ""
    comment: str = ""
    magic_number: int = 12345
    status: str = "PENDING"  # PENDING, FILLED, CLOSED, CANCELLED

@dataclass
class MT5Position:
    ticket: int
    symbol: str
    position_type: str  # BUY, SELL
    volume: float
    open_price: float
    current_price: float
    profit: float
    stop_loss: float
    take_profit: float
    open_time: str
    comment: str

@dataclass
class MarketSettings:
    symbol: str
    timeframe: str = "1h"
    enabled: bool = True
    max_positions: int = 3
    risk_percent: float = 2.0
    min_rr_ratio: float = 1.5
    max_spread: float = 3.0
    trading_hours: Optional[Dict[str, str]] = None

class MT5TradingEngine:
    def __init__(self, base_path: str = "."):
        self.base_path = base_path
        self.shared_dir = os.path.join(base_path, "shared")
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.strategy_collection = AdvancedStrategyCollection()
        
        # Trading state
        self.active_positions: Dict[int, MT5Position] = {}
        self.pending_orders: Dict[int, MT5Order] = {}
        self.order_counter = 1000
        
        # Market settings - configurable per symbol
        self.market_settings: Dict[str, MarketSettings] = {
            "EURUSD": MarketSettings(
                symbol="EURUSD=X",
                timeframe="1h",
                enabled=True,
                max_positions=2,
                risk_percent=1.5,
                trading_hours={"start": "08:00", "end": "17:00"}
            ),
            "GBPUSD": MarketSettings(
                symbol="GBPUSD=X",
                timeframe="1h",
                enabled=True,
                max_positions=2,
                risk_percent=1.5
            ),
            "USDJPY": MarketSettings(
                symbol="USDJPY=X", 
                timeframe="1h",
                enabled=True,
                max_positions=2,
                risk_percent=1.5
            ),
            "BTCUSD": MarketSettings(
                symbol="BTC-USD",
                timeframe="1h", 
                enabled=True,
                max_positions=1,
                risk_percent=2.0
            ),
            "SPY": MarketSettings(
                symbol="SPY",
                timeframe="1h",
                enabled=True,
                max_positions=2,
                risk_percent=1.0
            )
        }
        
        # Performance tracking
        self.trade_history: List[Dict] = []
        self.daily_stats = {
            'trades_today': 0,
            'winners': 0,
            'losers': 0,
            'profit_today': 0.0,
            'max_drawdown': 0.0
        }
        
        # Initialize directories
        self.ensure_directories()
        
    def ensure_directories(self):
        """Create necessary directories"""
        os.makedirs(self.shared_dir, exist_ok=True)
        os.makedirs(os.path.join(self.base_path, "mt5_data"), exist_ok=True)
    
    def update_market_settings(self, symbol: str, settings: Dict):
        """Update market settings for a symbol"""
        if symbol in self.market_settings:
            for key, value in settings.items():
                if hasattr(self.market_settings[symbol], key):
                    setattr(self.market_settings[symbol], key, value)
            self.save_market_settings()
    
    def save_market_settings(self):
        """Save market settings to file"""
        try:
            settings_data = {}
            for symbol, settings in self.market_settings.items():
                settings_data[symbol] = asdict(settings)
            
            with open(os.path.join(self.shared_dir, "market_settings.json"), 'w') as f:
                json.dump(settings_data, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving market settings: {e}")
    
    def load_market_settings(self):
        """Load market settings from file"""
        try:
            settings_file = os.path.join(self.shared_dir, "market_settings.json")
            if os.path.exists(settings_file):
                with open(settings_file, 'r') as f:
                    settings_data = json.load(f)
                
                for symbol, settings in settings_data.items():
                    if symbol in self.market_settings:
                        self.market_settings[symbol] = MarketSettings(**settings)
                        
        except Exception as e:
            self.logger.error(f"Error loading market settings: {e}")
    
    def calculate_position_size(self, symbol: str, entry_price: float, stop_loss: float, 
                              account_balance: float = 10000) -> float:
        """Calculate position size based on risk management"""
        try:
            settings = self.market_settings.get(symbol)
            if not settings:
                return 0.01
            
            risk_amount = account_balance * (settings.risk_percent / 100)
            price_diff = abs(entry_price - stop_loss)
            
            if price_diff == 0:
                return 0.01
            
            # For forex pairs (pips-based calculation)
            if "USD" in symbol:
                pip_value = 1  # $1 per pip for 0.01 lot
                pips_at_risk = price_diff * 10000  # Convert to pips
                position_size = risk_amount / (pips_at_risk * pip_value)
            else:
                # For stocks/crypto
                position_size = risk_amount / price_diff
            
            # Apply limits
            position_size = max(0.01, min(position_size, 1.0))
            return round(position_size, 2)
            
        except Exception as e:
            self.logger.error(f"Error calculating position size: {e}")
            return 0.01
    
    def validate_trading_hours(self, symbol: str) -> bool:
        """Check if current time is within trading hours"""
        try:
            settings = self.market_settings.get(symbol)
            if not settings or not settings.trading_hours:
                return True  # No restrictions
            
            current_time = datetime.now().time()
            start_time = datetime.strptime(settings.trading_hours["start"], "%H:%M").time()
            end_time = datetime.strptime(settings.trading_hours["end"], "%H:%M").time()
            
            return start_time <= current_time <= end_time
            
        except Exception as e:
            self.logger.error(f"Error validating trading hours: {e}")
            return True
    
    def check_position_limits(self, symbol: str) -> bool:
        """Check if we can open new positions for this symbol"""
        settings = self.market_settings.get(symbol)
        if not settings:
            return False
        
        current_positions = sum(1 for pos in self.active_positions.values() 
                              if pos.symbol == symbol)
        
        return current_positions < settings.max_positions
    
    def process_trade_signal(self, signal: TradeSignal) -> Optional[MT5Order]:
        """Process a trade signal and create MT5 order"""
        try:
            symbol = signal.symbol
            
            # Validation checks
            if not self.market_settings.get(symbol, MarketSettings(symbol)).enabled:
                self.logger.info(f"Trading disabled for {symbol}")
                return None
            
            if not self.validate_trading_hours(symbol):
                self.logger.info(f"Outside trading hours for {symbol}")
                return None
            
            if not self.check_position_limits(symbol):
                self.logger.info(f"Position limit reached for {symbol}")
                return None
            
            if signal.risk_reward < self.market_settings.get(symbol, MarketSettings(symbol)).min_rr_ratio:
                self.logger.info(f"Risk/reward ratio too low: {signal.risk_reward}")
                return None
            
            # Calculate position size
            position_size = self.calculate_position_size(
                symbol, signal.entry_price, signal.stop_loss
            )
            
            # Create MT5 order
            order = MT5Order(
                ticket=self.order_counter,
                symbol=symbol,
                order_type=signal.signal_type,
                volume=position_size,
                open_price=signal.entry_price,
                stop_loss=signal.stop_loss,
                take_profit=signal.take_profit,
                open_time=signal.timestamp,
                comment=f"{signal.strategy} | RR:{signal.risk_reward:.1f} | {signal.comment}",
                magic_number=12345,
                status="PENDING"
            )
            
            self.order_counter += 1
            self.pending_orders[order.ticket] = order
            
            self.logger.info(f"Created order {order.ticket}: {signal.signal_type} {symbol} @ {signal.entry_price}")
            
            # Export to MT5 format
            self.export_order_to_mt5(order)
            
            return order
            
        except Exception as e:
            self.logger.error(f"Error processing trade signal: {e}")
            return None
    
    def export_order_to_mt5(self, order: MT5Order):
        """Export order to MT5-compatible format"""
        try:
            mt5_data = {
                'timestamp': datetime.now().isoformat(),
                'orders': [{
                    'ticket': order.ticket,
                    'symbol': order.symbol,
                    'type': 'ORDER_TYPE_BUY' if order.order_type == 'BUY' else 'ORDER_TYPE_SELL',
                    'volume': order.volume,
                    'price': order.open_price,
                    'sl': order.stop_loss,
                    'tp': order.take_profit,
                    'comment': order.comment,
                    'magic': order.magic_number,
                    'deviation': 10,
                    'type_filling': 'ORDER_FILLING_FOK'
                }]
            }
            
            # Save to MT5 directory
            mt5_file = os.path.join(self.base_path, "mt5_data", "orders.json")
            with open(mt5_file, 'w') as f:
                json.dump(mt5_data, f, indent=2)
            
            # Also save to shared directory for dashboard
            shared_file = os.path.join(self.shared_dir, "mt5_orders.json")
            with open(shared_file, 'w') as f:
                json.dump(mt5_data, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error exporting order to MT5: {e}")
    
    def simulate_order_execution(self, order: MT5Order) -> Optional[MT5Position]:
        """Simulate order execution (for testing without real MT5)"""
        try:
            # Simulate market execution
            position = MT5Position(
                ticket=order.ticket,
                symbol=order.symbol,
                position_type=order.order_type,
                volume=order.volume,
                open_price=order.open_price,
                current_price=order.open_price,
                profit=0.0,
                stop_loss=order.stop_loss,
                take_profit=order.take_profit,
                open_time=order.open_time,
                comment=order.comment
            )
            
            self.active_positions[order.ticket] = position
            
            if order.ticket in self.pending_orders:
                del self.pending_orders[order.ticket]
            
            self.logger.info(f"Simulated execution: Position {order.ticket} opened")
            
            return position
            
        except Exception as e:
            self.logger.error(f"Error simulating order execution: {e}")
            return None
    
    def update_positions_with_current_prices(self):
        """Update positions with current market prices"""
        try:
            for ticket, position in self.active_positions.items():
                # Get current price (simplified)
                symbol_data = self.strategy_collection.get_market_data(
                    position.symbol, period="1d", interval="1m"
                )
                
                if not symbol_data.empty:
                    current_price = symbol_data['Close'].iloc[-1]
                    position.current_price = current_price
                    
                    # Calculate profit
                    if position.position_type == "BUY":
                        position.profit = (current_price - position.open_price) * position.volume * 100
                    else:
                        position.profit = (position.open_price - current_price) * position.volume * 100
                    
                    # Check stop loss / take profit
                    self.check_exit_conditions(position)
                    
        except Exception as e:
            self.logger.error(f"Error updating positions: {e}")
    
    def check_exit_conditions(self, position: MT5Position):
        """Check if position should be closed"""
        try:
            current_price = position.current_price
            
            # Check stop loss
            if position.position_type == "BUY" and current_price <= position.stop_loss:
                self.close_position(position, "Stop Loss Hit")
                return
            elif position.position_type == "SELL" and current_price >= position.stop_loss:
                self.close_position(position, "Stop Loss Hit")
                return
            
            # Check take profit
            if position.position_type == "BUY" and current_price >= position.take_profit:
                self.close_position(position, "Take Profit Hit")
                return
            elif position.position_type == "SELL" and current_price <= position.take_profit:
                self.close_position(position, "Take Profit Hit")
                return
                
        except Exception as e:
            self.logger.error(f"Error checking exit conditions: {e}")
    
    def close_position(self, position: MT5Position, reason: str = "Manual Close"):
        """Close a position"""
        try:
            # Record trade history
            trade_record = {
                'ticket': position.ticket,
                'symbol': position.symbol,
                'type': position.position_type,
                'volume': position.volume,
                'open_price': position.open_price,
                'close_price': position.current_price,
                'open_time': position.open_time,
                'close_time': datetime.now().isoformat(),
                'profit': position.profit,
                'reason': reason,
                'comment': position.comment
            }
            
            self.trade_history.append(trade_record)
            
            # Update daily stats
            self.daily_stats['trades_today'] += 1
            if position.profit > 0:
                self.daily_stats['winners'] += 1
            else:
                self.daily_stats['losers'] += 1
            self.daily_stats['profit_today'] += position.profit
            
            # Remove from active positions
            if position.ticket in self.active_positions:
                del self.active_positions[position.ticket]
            
            self.logger.info(f"Closed position {position.ticket}: {reason}, Profit: {position.profit:.2f}")
            
        except Exception as e:
            self.logger.error(f"Error closing position: {e}")
    
    def get_trading_summary(self) -> Dict:
        """Get current trading summary"""
        try:
            total_profit = sum(pos.profit for pos in self.active_positions.values())
            
            return {
                'timestamp': datetime.now().isoformat(),
                'active_positions': len(self.active_positions),
                'pending_orders': len(self.pending_orders),
                'unrealized_profit': total_profit,
                'daily_stats': self.daily_stats,
                'positions': [asdict(pos) for pos in self.active_positions.values()],
                'orders': [asdict(order) for order in self.pending_orders.values()],
                'market_settings': {k: asdict(v) for k, v in self.market_settings.items()}
            }
            
        except Exception as e:
            self.logger.error(f"Error generating trading summary: {e}")
            return {}
    
    def save_trading_data(self):
        """Save all trading data"""
        try:
            # Save trading summary
            summary = self.get_trading_summary()
            with open(os.path.join(self.shared_dir, "mt5_trading.json"), 'w') as f:
                json.dump(summary, f, indent=2)
            
            # Save trade history
            with open(os.path.join(self.shared_dir, "trade_history.json"), 'w') as f:
                json.dump(self.trade_history, f, indent=2)
                
        except Exception as e:
            self.logger.error(f"Error saving trading data: {e}")
    
    def run_trading_cycle(self):
        """Main trading cycle"""
        self.logger.info("Starting MT5 trading cycle")
        
        while True:
            try:
                # Update positions with current prices
                self.update_positions_with_current_prices()
                
                # Generate new signals for enabled symbols
                for symbol, settings in self.market_settings.items():
                    if settings.enabled:
                        # Get signals from all strategies
                        signals = self.strategy_collection.analyze_all_strategies(
                            settings.symbol, [settings.timeframe]
                        )
                        
                        # Process each signal
                        for signal in signals:
                            order = self.process_trade_signal(signal)
                            if order:
                                # Simulate execution (replace with real MT5 execution)
                                self.simulate_order_execution(order)
                
                # Save trading data
                self.save_trading_data()
                
                # Wait before next cycle
                time.sleep(60)  # 1-minute cycle
                
            except Exception as e:
                self.logger.error(f"Error in trading cycle: {e}")
                time.sleep(30)

class RealTimeDataManager:
    def __init__(self, mt5_engine: MT5TradingEngine):
        self.mt5_engine = mt5_engine
        self.logger = logging.getLogger(__name__)
        self.data_queue = Queue()
        self.running = False
        
    def start_real_time_feed(self):
        """Start real-time data feed"""
        self.running = True
        threading.Thread(target=self._data_feed_worker, daemon=True).start()
        
    def _data_feed_worker(self):
        """Background worker for real-time data"""
        while self.running:
            try:
                # Simulate real-time data updates
                for symbol, settings in self.mt5_engine.market_settings.items():
                    if settings.enabled:
                        # Get latest price data
                        data = self.mt5_engine.strategy_collection.get_market_data(
                            settings.symbol, period="1d", interval="1m"
                        )
                        
                        if not data.empty:
                            latest_data = {
                                'symbol': symbol,
                                'timestamp': datetime.now().isoformat(),
                                'price': data['Close'].iloc[-1],
                                'volume': data['Volume'].iloc[-1],
                                'high': data['High'].iloc[-1],
                                'low': data['Low'].iloc[-1]
                            }
                            self.data_queue.put(latest_data)
                
                time.sleep(5)  # Update every 5 seconds
                
            except Exception as e:
                self.logger.error(f"Error in data feed: {e}")
                time.sleep(10)
                
    def stop_real_time_feed(self):
        """Stop real-time data feed"""
        self.running = False