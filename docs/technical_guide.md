# ML Trading Bot - Technical Guide

## Architecture Overview

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                    ML Trading Bot System                     │
├─────────────────────────────────────────────────────────────┤
│  Web Dashboard (Flask)         MT5 Integration Engine       │
│  ├── Main Dashboard            ├── Real-time Data Manager   │
│  ├── MT5 Trading Interface     ├── Position Manager         │
│  ├── Backtesting UI           ├── Order Execution          │
│  └── API Routes               └── Risk Controls            │
├─────────────────────────────────────────────────────────────┤
│                    ML Engine Core                           │
│  ├── Signal Generator          ├── Strategy Collection      │
│  ├── Historical Backtester     ├── Risk Manager            │
│  ├── ML Predictor             ├── Federated Learning       │
│  └── Data Collector           └── Performance Tracker      │
├─────────────────────────────────────────────────────────────┤
│                   External Integrations                     │
│  ├── yfinance (Market Data)    ├── MetaTrader 5           │
│  ├── Shared JSON Storage       ├── Expert Advisor (.mq5)   │
│  └── Real-time Data Feeds     └── Trade Execution         │
└─────────────────────────────────────────────────────────────┘
```

### Technology Stack

**Backend Framework**
- **Python 3.11+**: Core language and runtime
- **Flask 2.3+**: Web framework for API and dashboard
- **Pandas 2.0+**: Data manipulation and analysis
- **NumPy 1.24+**: Numerical computing foundation
- **Scikit-learn 1.3+**: Machine learning algorithms

**Data Processing**
- **yfinance**: Real-time market data acquisition
- **JSON**: Inter-process communication format
- **CSV**: Historical data storage and backup
- **Joblib**: Model serialization and persistence

**Web Technologies**
- **Bootstrap 5**: Responsive UI framework
- **Plotly.js**: Interactive charting and visualization
- **JavaScript ES6+**: Client-side functionality
- **HTML5/CSS3**: Modern web standards

## Installation and Setup

### Environment Setup

```bash
# Clone or create project directory
mkdir ml_trading_bot
cd ml_trading_bot

# Python environment (recommended)
python -m venv trading_env
source trading_env/bin/activate  # Linux/Mac
# trading_env\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

### Required Dependencies

```python
# requirements.txt
flask==2.3.3
pandas==2.1.1
numpy==1.24.3
scikit-learn==1.3.0
yfinance==0.2.18
plotly==5.15.0
joblib==1.3.1
python-dateutil==2.8.2
requests==2.31.0
```

### Directory Structure

```
ml_trading_bot/
├── ml_engine/
│   ├── __init__.py
│   ├── main.py                    # Main engine orchestrator
│   ├── data_collector.py          # Market data collection
│   ├── ml_models.py              # ML prediction models
│   ├── strategy_analyzer.py      # Traditional strategy analysis
│   ├── strategy_collection.py    # Advanced strategy library
│   ├── risk_manager.py           # Risk management system
│   ├── federated_learning.py     # Federated learning simulation
│   ├── mt5_integration.py        # MetaTrader 5 integration
│   ├── signal_generator.py       # Real-time signal generation
│   ├── historical_backtester.py  # Backtesting engine
│   └── config.ini               # Configuration file
├── dashboard/
│   ├── __init__.py
│   ├── app.py                    # Flask application
│   ├── mt5_routes.py            # MT5-specific API routes
│   ├── static/                  # Static assets (CSS, JS, images)
│   └── templates/               # HTML templates
│       ├── index.html           # Main dashboard
│       └── mt5_trading.html     # MT5 trading interface
├── shared/                       # Inter-process communication
│   ├── signals.json             # Trading signals
│   ├── risk_params.json         # Risk parameters
│   ├── performance.json         # Performance metrics
│   ├── mt5_trading.json         # MT5 trading data
│   ├── real_time_signals.json   # Real-time generated signals
│   └── backtest_results.json    # Historical test results
├── logs/                        # System logs
├── models/                      # ML model storage
├── data/                        # Market data cache
├── docs/                        # Documentation
├── mq5_ea/                     # MetaTrader 5 Expert Advisor
├── run_system.py               # System launcher
├── replit.md                   # Project documentation
└── pyproject.toml              # Project configuration
```

## Core Components Documentation

### ML Engine (ml_engine/)

#### main.py - System Orchestrator

**Purpose**: Central coordinator for all trading system components

**Key Functions**:
```python
class MLTradingEngine:
    def __init__(self):
        """Initialize all system components"""
        
    def run_analysis_cycle(self):
        """Main trading analysis cycle"""
        
    def save_signals(self, signals):
        """Save signals for MT5 consumption"""
        
    def update_performance_metrics(self, signals, market_data):
        """Update system performance tracking"""
```

**Configuration Parameters** (config.ini):
```ini
[general]
analysis_interval = 60          # Seconds between analysis cycles
log_level = INFO                 # Logging level

[trading]
symbols = EURUSD=X,GBPUSD=X,BTC-USD,SPY  # Default trading symbols
max_positions = 5                # Maximum simultaneous positions
risk_per_trade = 2.0            # Risk percentage per trade

[ml]
model_retrain_interval = 24      # Hours between model retraining
federated_nodes = 3              # Number of federated learning nodes
```

#### signal_generator.py - Real-Time Signal Engine

**Purpose**: Generate trading signals based on current market conditions

**Signal Generation Process**:
1. **Data Collection**: Fetch real-time market data with 1-minute cache
2. **Technical Analysis**: Calculate 20+ technical indicators
3. **Market Condition Assessment**: Analyze trend, volatility, volume, momentum
4. **Multi-Strategy Analysis**: Apply 4 different trading strategies
5. **Signal Validation**: Validate signals against risk parameters
6. **Output Generation**: Create structured signal objects with full metadata

**Key Classes**:
```python
@dataclass
class MarketSignal:
    symbol: str
    signal_type: SignalType      # BUY, SELL, HOLD
    strength: SignalStrength     # WEAK, MODERATE, STRONG, VERY_STRONG
    confidence: float            # 0.0 - 1.0
    entry_price: float
    stop_loss: float
    take_profit: float
    timestamp: str
    strategy: str
    market_conditions: Dict
    technical_indicators: Dict
    risk_reward_ratio: float

class RealTimeSignalGenerator:
    def generate_signals(self, symbols: List[str]) -> List[MarketSignal]
    def analyze_market_conditions(self, df: pd.DataFrame) -> Dict
    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame
```

**Technical Indicators Implemented**:
- Moving Averages: SMA (10, 20, 50), EMA (12, 26, 200)
- Bollinger Bands: 20-period with 2 standard deviations
- RSI: 14-period Relative Strength Index
- MACD: 12/26/9 configuration with histogram
- ATR: 14-period Average True Range
- Volume Analysis: Volume ratio and moving averages
- Price Momentum: Multi-timeframe momentum analysis

#### historical_backtester.py - Strategy Testing Engine

**Purpose**: Test trading strategies against historical data

**Backtesting Process**:
1. **Data Download**: Historical data via yfinance with configurable intervals
2. **Indicator Calculation**: Full technical indicator suite
3. **Strategy Simulation**: Execute strategy logic on historical data
4. **Trade Execution**: Simulate realistic trade execution with spreads
5. **Performance Calculation**: Comprehensive performance metrics
6. **Results Storage**: JSON format with complete trade history

**Backtest Metrics Calculated**:
```python
@dataclass
class BacktestResult:
    total_return: float           # Absolute return in currency
    total_return_pct: float       # Percentage return
    max_drawdown: float           # Maximum drawdown amount
    max_drawdown_pct: float       # Maximum drawdown percentage
    sharpe_ratio: float           # Risk-adjusted return ratio
    win_rate: float               # Percentage of winning trades
    avg_win: float               # Average winning trade
    avg_loss: float               # Average losing trade
    profit_factor: float          # Gross profit / Gross loss
    total_trades: int             # Total number of trades
```

**Strategy Implementations**:
- **Trend Following**: EMA crossover with RSI confirmation
- **Mean Reversion**: Bollinger Bands with RSI extremes
- **Momentum**: MACD signal line crossover with volume
- **Breakout**: Price breakout with volume confirmation

### Dashboard Components (dashboard/)

#### app.py - Flask Application

**Purpose**: Web server providing dashboard and API functionality

**API Endpoints**:
```python
@app.route('/')                           # Main dashboard
@app.route('/mt5')                        # MT5 trading interface
@app.route('/api/current_status')         # System status API
@app.route('/api/signals')                # Current trading signals
@app.route('/api/performance')            # Performance metrics
@app.route('/api/chart_data/<symbol>')    # Chart data for visualization
```

#### mt5_routes.py - MT5 Trading API

**Purpose**: Advanced trading interface API endpoints

**Key API Routes**:
```python
@mt5_bp.route('/api/mt5/markets')         # Get/update market settings
@mt5_bp.route('/api/mt5/positions')       # Active positions management
@mt5_bp.route('/api/mt5/trade_history')   # Historical trade data
@mt5_bp.route('/api/mt5/signals')         # Current trading signals
@mt5_bp.route('/api/mt5/backtest')        # Run historical backtests
@mt5_bp.route('/api/mt5/risk_metrics')    # Risk management metrics
@mt5_bp.route('/api/mt5/close_position')  # Manual position closing
```

**Data Flow Architecture**:
```
Frontend (HTML/JS) ↔ Flask Routes ↔ JSON Files ↔ ML Engine
                   ↔ API Endpoints ↔ Shared Data ↔ MT5 Integration
```

### MetaTrader 5 Integration (mt5_integration.py)

**Purpose**: Bridge between ML signals and MT5 trading platform

**Key Components**:
```python
@dataclass
class TradingParameters:
    symbol: str
    timeframe: str              # 1m, 5m, 15m, 1h, 4h, 1d
    enabled: bool
    max_positions: int
    risk_percent: float
    min_rr_ratio: float
    max_spread: float
    trading_hours: Optional[Dict[str, str]]

class MT5TradingEngine:
    def process_trade_signal(self, signal: TradeSignal) -> Optional[Order]
    def update_positions_with_current_prices(self)
    def calculate_position_size(self, symbol: str, risk_amount: float) -> float
    def save_trading_data(self)
```

**Order Management System**:
```python
@dataclass
class Order:
    ticket: int
    symbol: str
    order_type: str             # BUY, SELL, BUY_STOP, SELL_STOP
    volume: float
    open_price: float
    stop_loss: float
    take_profit: float
    comment: str
    timestamp: str
    status: str                 # PENDING, FILLED, CANCELLED
```

## Configuration and Customization

### Trading Parameters Configuration

**Market Settings** (shared/market_settings.json):
```json
{
  "EURUSD": {
    "symbol": "EURUSD=X",
    "timeframe": "1h",
    "enabled": true,
    "max_positions": 2,
    "risk_percent": 1.5,
    "min_rr_ratio": 1.5,
    "max_spread": 3.0
  }
}
```

**Risk Management Parameters**:
```python
# Default risk parameters
DEFAULT_RISK_PARAMS = {
    "max_daily_loss": 0.02,       # 2% daily loss limit
    "max_weekly_loss": 0.05,      # 5% weekly loss limit
    "max_drawdown": 0.10,         # 10% maximum drawdown
    "position_size": 0.02,        # 2% risk per trade
    "max_correlation": 0.7,       # Maximum position correlation
    "emergency_stop": False       # Emergency stop all trading
}
```

### Strategy Configuration

**Signal Generation Thresholds**:
```python
# Signal strength thresholds
SIGNAL_THRESHOLDS = {
    "rsi_oversold": 30,
    "rsi_overbought": 70,
    "bb_extreme": 0.1,            # Bollinger Band extreme (10%)
    "volume_surge": 1.5,          # 50% above average volume
    "trend_strength": 0.02,       # 2% trend threshold
    "breakout_volume": 2.0        # 200% volume for breakouts
}
```

**Strategy Weights** (for ensemble signals):
```python
STRATEGY_WEIGHTS = {
    "trend_following": 0.3,
    "mean_reversion": 0.25,
    "momentum": 0.25,
    "breakout": 0.2
}
```

## API Documentation

### REST API Specification

**Authentication**: None required (local system)
**Base URL**: `http://localhost:5000/api`
**Content-Type**: `application/json`

#### Signal API

**GET /api/mt5/real_time_signals**
```json
{
  "success": true,
  "data": {
    "timestamp": "2024-08-09T17:30:00",
    "total_signals": 2,
    "signals": [
      {
        "symbol": "EURUSD=X",
        "signal_type": "BUY",
        "strength": "STRONG",
        "confidence": 0.75,
        "entry_price": 1.0925,
        "stop_loss": 1.0895,
        "take_profit": 1.0985,
        "strategy": "Trend Following",
        "risk_reward_ratio": 2.0
      }
    ]
  }
}
```

**POST /api/mt5/backtest**
```json
{
  "symbol": "EURUSD=X",
  "start_date": "2024-05-01",
  "end_date": "2024-08-01",
  "strategies": ["trend_following", "mean_reversion"],
  "interval": "1h"
}
```

Response:
```json
{
  "success": true,
  "results": {
    "trend_following": {
      "total_return_pct": 15.4,
      "win_rate": 65.2,
      "total_trades": 47,
      "sharpe_ratio": 1.8,
      "max_drawdown_pct": 8.3
    }
  }
}
```

#### Position Management API

**GET /api/mt5/positions**
```json
{
  "success": true,
  "data": {
    "active_positions": 2,
    "pending_orders": 1,
    "unrealized_profit": 145.30,
    "positions": [
      {
        "ticket": 12345,
        "symbol": "EURUSD",
        "position_type": "BUY",
        "volume": 0.1,
        "open_price": 1.0925,
        "current_price": 1.0945,
        "profit": 200.0,
        "stop_loss": 1.0895,
        "take_profit": 1.0985
      }
    ]
  }
}
```

**POST /api/mt5/close_position**
```json
{
  "ticket": 12345
}
```

### WebSocket API (Future Enhancement)

**Real-time Data Streams** (planned):
- Live price feeds
- Signal updates
- Position changes
- Risk metric updates

## Performance Optimization

### System Performance Tuning

**Data Caching Strategy**:
```python
# Market data caching (1-minute intervals)
CACHE_SETTINGS = {
    "market_data_ttl": 60,        # 1 minute cache
    "indicator_cache_ttl": 300,   # 5 minute cache
    "signal_cache_ttl": 10,       # 10 second cache
    "performance_cache_ttl": 600  # 10 minute cache
}
```

**Memory Management**:
```python
# DataFrame optimization
def optimize_dataframe(df):
    """Optimize DataFrame memory usage"""
    # Convert float64 to float32 where appropriate
    float_cols = df.select_dtypes(include=['float64']).columns
    df[float_cols] = df[float_cols].astype('float32')
    
    # Optimize datetime columns
    datetime_cols = df.select_dtypes(include=['datetime64']).columns
    for col in datetime_cols:
        df[col] = pd.to_datetime(df[col], utc=True)
    
    return df
```

**Database Optimization** (if implemented):
```sql
-- Index optimization for trade history
CREATE INDEX idx_trades_symbol_date ON trades (symbol, timestamp);
CREATE INDEX idx_trades_strategy ON trades (strategy);
CREATE INDEX idx_positions_status ON positions (status, symbol);
```

### Monitoring and Logging

**Log Configuration**:
```python
LOGGING_CONFIG = {
    'version': 1,
    'formatters': {
        'detailed': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        },
    },
    'handlers': {
        'file': {
            'class': 'logging.FileHandler',
            'filename': 'logs/trading_system.log',
            'formatter': 'detailed',
        },
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'detailed',
        },
    },
    'root': {
        'level': 'INFO',
        'handlers': ['file', 'console']
    }
}
```

**Performance Metrics Monitoring**:
```python
# Key performance indicators
PERFORMANCE_METRICS = {
    "signal_generation_time": [],     # Time to generate signals
    "data_fetch_time": [],           # Time to fetch market data
    "indicator_calculation_time": [], # Time to calculate indicators
    "api_response_time": [],         # API response times
    "memory_usage": [],              # System memory usage
    "cpu_usage": []                  # CPU usage percentage
}
```

## Testing and Validation

### Unit Testing Framework

**Test Structure**:
```python
# tests/test_signal_generator.py
import unittest
from ml_engine.signal_generator import RealTimeSignalGenerator

class TestSignalGenerator(unittest.TestCase):
    def setUp(self):
        self.generator = RealTimeSignalGenerator()
    
    def test_technical_indicators(self):
        # Test technical indicator calculations
        pass
    
    def test_signal_generation(self):
        # Test signal generation logic
        pass
    
    def test_market_condition_analysis(self):
        # Test market condition assessment
        pass
```

**Integration Testing**:
```python
# tests/test_integration.py
class TestSystemIntegration(unittest.TestCase):
    def test_end_to_end_signal_flow(self):
        # Test complete signal generation to MT5 flow
        pass
    
    def test_backtesting_accuracy(self):
        # Test backtesting against known results
        pass
```

### Validation Procedures

**Signal Validation**:
1. **Historical Accuracy**: Backtest signals against historical data
2. **Risk Validation**: Ensure all signals meet risk parameters
3. **Strategy Consistency**: Verify strategy logic implementation
4. **Performance Benchmarking**: Compare against market benchmarks

**System Validation**:
1. **Load Testing**: Test system under high signal generation load
2. **Data Quality**: Validate market data accuracy and completeness
3. **Error Handling**: Test system behavior under error conditions
4. **Recovery Testing**: Test system recovery from failures

## Deployment and Maintenance

### Production Deployment

**Environment Setup**:
```bash
# Production environment
export FLASK_ENV=production
export PYTHONPATH=/path/to/ml_trading_bot
export LOG_LEVEL=WARNING

# System service configuration
sudo systemctl enable ml-trading-bot
sudo systemctl start ml-trading-bot
```

**Security Considerations**:
- Local network access only (no external exposure)
- Regular security updates for dependencies
- Log file rotation and secure storage
- Backup procedures for configuration and data

### Maintenance Procedures

**Daily Maintenance**:
- Monitor system logs for errors
- Verify market data connectivity
- Check risk metric calculations
- Review performance metrics

**Weekly Maintenance**:
- Clean up old log files
- Backup configuration and model files
- Review strategy performance
- Update market data cache

**Monthly Maintenance**:
- Full system health check
- Performance optimization review
- Security update installation
- Strategy parameter optimization

### Troubleshooting Guide

**Common Issues and Solutions**:

1. **Signal Generation Stopped**
   ```bash
   # Check ML engine process
   ps aux | grep main.py
   
   # Restart ML engine
   python ml_engine/main.py
   ```

2. **Market Data Issues**
   ```python
   # Test market data connection
   import yfinance as yf
   data = yf.download("EURUSD=X", period="1d", interval="1m")
   print(data.tail())
   ```

3. **Dashboard Not Accessible**
   ```bash
   # Check Flask process
   ps aux | grep app.py
   
   # Check port availability
   netstat -tlnp | grep 5000
   
   # Restart dashboard
   python dashboard/app.py
   ```

**Log Analysis**:
```bash
# Monitor real-time logs
tail -f logs/ml_engine.log

# Search for specific errors
grep -i "error" logs/*.log

# Analyze performance
grep "Analysis cycle completed" logs/ml_engine.log | tail -20
```

---

This technical guide provides comprehensive documentation for system architecture, implementation details, and operational procedures. For specific code examples and advanced configuration options, refer to the inline code documentation and configuration files.