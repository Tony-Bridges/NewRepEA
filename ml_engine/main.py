"""
Main ML Engine for Forex Trading Bot
Integrates machine learning, federated learning, and risk management
"""

import os
import json
import time
import logging
import configparser
from datetime import datetime, timedelta
from data_collector import DataCollector
from ml_models import MLPredictor
from strategy_analyzer import StrategyAnalyzer
try:
    from strategy_collection import AdvancedStrategyCollection
    from mt5_integration import MT5TradingEngine, RealTimeDataManager
    from signal_generator import RealTimeSignalGenerator
    from historical_backtester import HistoricalBacktester
    MT5_AVAILABLE = True
except ImportError as e:
    print(f"MT5 integration not available: {e}")
    MT5_AVAILABLE = False
from risk_manager import RiskManager
from federated_learning import FederatedLearning

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ml_engine.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MLTradingEngine:
    def __init__(self):
        self.config = configparser.ConfigParser()
        self.config.read('ml_engine/config.ini')
        
        # Initialize components
        self.data_collector = DataCollector()
        self.ml_predictor = MLPredictor()
        self.strategy_analyzer = StrategyAnalyzer()
        self.risk_manager = RiskManager()
        self.federated_learning = FederatedLearning()
        
        # Initialize MT5 components if available
        if MT5_AVAILABLE:
            self.mt5_engine = MT5TradingEngine()
            self.real_time_manager = RealTimeDataManager(self.mt5_engine)
            self.advanced_strategies = AdvancedStrategyCollection()
            self.signal_generator = RealTimeSignalGenerator()
            self.backtester = HistoricalBacktester()
        else:
            self.mt5_engine = None
            self.real_time_manager = None
            self.advanced_strategies = None
            self.signal_generator = None
            self.backtester = None
        
        # Shared data paths
        self.signals_path = 'shared/signals.json'
        self.risk_path = 'shared/risk_params.json'
        self.performance_path = 'shared/performance.json'
        
        logger.info("ML Trading Engine initialized")

    def run_analysis_cycle(self):
        """Main analysis cycle - runs continuously"""
        try:
            # 1. Collect market data
            logger.info("Collecting market data...")
            symbols = self.config.get('trading', 'symbols').split(',')
            market_data = self.data_collector.collect_data(symbols)
            
            if market_data is None or market_data.empty:
                logger.warning("No market data collected, skipping cycle")
                return
            
            # 2. Run federated learning update
            logger.info("Running federated learning update...")
            federated_predictions = self.federated_learning.update_models(market_data)
            
            # 3. Generate ML predictions
            logger.info("Generating ML predictions...")
            ml_predictions = self.ml_predictor.predict(market_data)
            
            # 4. Analyze strategies
            logger.info("Analyzing strategies...")
            strategy_signals = self.strategy_analyzer.analyze_strategies(
                market_data, ml_predictions, federated_predictions
            )
            
            # 5. Apply risk management
            logger.info("Applying risk management...")
            risk_adjusted_signals = self.risk_manager.evaluate_signals(
                strategy_signals, market_data
            )
            
            # 6. Save signals for MQ5 EA
            self.save_signals(risk_adjusted_signals)
            
            # 7. Update performance metrics
            self.update_performance_metrics(risk_adjusted_signals, market_data)
            
            # 8. Real-time signal generation
            if self.signal_generator:
                logger.info("Generating real-time market signals...")
                try:
                    # Get active symbols
                    active_symbols = []
                    if self.mt5_engine:
                        active_symbols = [settings.symbol for symbol, settings in 
                                        self.mt5_engine.market_settings.items() if settings.enabled]
                    else:
                        # Default symbols
                        active_symbols = ['EURUSD=X', 'GBPUSD=X', 'BTC-USD', 'SPY']
                    
                    # Generate real-time signals
                    real_time_signals = self.signal_generator.generate_signals(active_symbols)
                    self.signal_generator.save_signals_to_file(real_time_signals)
                    
                    logger.info(f"Generated {len(real_time_signals)} real-time signals")
                    
                except Exception as e:
                    logger.error(f"Error in real-time signal generation: {e}")
            
            # 9. Advanced MT5 integration if available
            if self.mt5_engine:
                logger.info("Running MT5 trading cycle...")
                try:
                    # Generate advanced strategy signals
                    for symbol, settings in self.mt5_engine.market_settings.items():
                        if settings.enabled:
                            try:
                                signals_advanced = self.advanced_strategies.analyze_all_strategies(
                                    settings.symbol, [settings.timeframe]
                                )
                                
                                # Process signals through MT5 engine
                                for signal in signals_advanced:
                                    order = self.mt5_engine.process_trade_signal(signal)
                                    if order:
                                        logger.info(f"MT5 order created: {order.symbol} {order.order_type}")
                            except Exception as e:
                                logger.error(f"Error in MT5 processing for {symbol}: {e}")
                    
                    # Update positions and save trading data
                    self.mt5_engine.update_positions_with_current_prices()
                    self.mt5_engine.save_trading_data()
                except Exception as e:
                    logger.error(f"Error in MT5 integration: {e}")
            
            logger.info("Analysis cycle completed successfully")
            
        except Exception as e:
            logger.error(f"Error in analysis cycle: {str(e)}")

    def save_signals(self, signals):
        """Save trading signals for MQ5 EA consumption"""
        try:
            signal_data = {
                'timestamp': datetime.now().isoformat(),
                'signals': signals,
                'risk_level': self.risk_manager.get_current_risk_level(),
                'market_session': self.get_current_session()
            }
            
            with open(self.signals_path, 'w') as f:
                json.dump(signal_data, f, indent=2)
                
            logger.info(f"Signals saved: {len(signals)} signals")
            
        except Exception as e:
            logger.error(f"Error saving signals: {str(e)}")

    def update_performance_metrics(self, signals, market_data):
        """Update performance tracking"""
        try:
            performance = {
                'timestamp': datetime.now().isoformat(),
                'total_signals': len(signals),
                'market_volatility': self.calculate_volatility(market_data),
                'risk_score': self.risk_manager.get_risk_score(),
                'best_strategy': self.strategy_analyzer.get_best_strategy(),
                'model_accuracy': self.ml_predictor.get_last_accuracy()
            }
            
            with open(self.performance_path, 'w') as f:
                json.dump(performance, f, indent=2)
                
        except Exception as e:
            logger.error(f"Error updating performance metrics: {str(e)}")

    def calculate_volatility(self, data):
        """Calculate market volatility"""
        if 'Close' in data.columns:
            returns = data['Close'].pct_change().dropna()
            return returns.std() * 100
        return 0.0

    def get_current_session(self):
        """Determine current trading session"""
        now = datetime.now()
        hour = now.hour
        
        if 0 <= hour < 9:
            return 'Asian'
        elif 9 <= hour < 16:
            return 'European'
        elif 16 <= hour < 24:
            return 'American'
        else:
            return 'Off-hours'

    def run(self):
        """Main execution loop"""
        logger.info("Starting ML Trading Engine...")
        
        # Initialize directories
        os.makedirs('shared', exist_ok=True)
        os.makedirs('logs', exist_ok=True)
        os.makedirs('models', exist_ok=True)
        os.makedirs('data', exist_ok=True)
        
        while True:
            try:
                self.run_analysis_cycle()
                
                # Sleep based on configuration
                sleep_time = int(self.config.get('general', 'analysis_interval', fallback='60'))
                time.sleep(sleep_time)
                
            except KeyboardInterrupt:
                logger.info("Shutting down ML Trading Engine...")
                break
            except Exception as e:
                logger.error(f"Unexpected error: {str(e)}")
                time.sleep(60)  # Wait before retrying

if __name__ == "__main__":
    engine = MLTradingEngine()
    engine.run()
