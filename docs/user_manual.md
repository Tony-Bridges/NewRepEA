# ML Trading Bot - User Manual

## Table of Contents
1. [Getting Started](#getting-started)
2. [System Navigation](#system-navigation)
3. [Trading Dashboard](#trading-dashboard)
4. [MT5 Trading Interface](#mt5-trading-interface)
5. [Signal Generation](#signal-generation)
6. [Historical Backtesting](#historical-backtesting)
7. [Risk Management](#risk-management)
8. [Troubleshooting](#troubleshooting)

## Getting Started

### System Requirements

**Minimum Requirements**
- Modern web browser (Chrome, Firefox, Safari, Edge)
- Internet connection (broadband recommended)
- 1GB available disk space
- 2GB RAM minimum

**Recommended Setup**
- High-speed internet connection
- Multiple monitors for comprehensive market monitoring
- Backup internet connection for reliability
- UPS (Uninterruptible Power Supply) for continuous operation

### Initial Setup

1. **Access the System**
   - Navigate to `http://localhost:5000`
   - The system will automatically start all required services
   - Wait for the green "System Operational" indicator

2. **First-Time Configuration**
   - The system runs with default settings out of the box
   - No complex configuration required
   - All strategies are pre-configured and ready to use

## System Navigation

### Main Dashboard

The main dashboard provides an overview of your trading system's status:

**Status Indicators**
- **Portfolio Value**: Current total portfolio value
- **Daily P&L**: Profit/Loss for the current trading day
- **Active Signals**: Number of current trading signals
- **Risk Level**: Current risk assessment (LOW/MEDIUM/HIGH)

**Navigation Menu**
- **Dashboard**: Main overview and system status
- **MT5 Trading**: Advanced real-time trading interface
- **Documentation**: Access to all system documentation

### Real-Time Updates

The system automatically updates information every:
- 5 seconds: Position and risk data
- 30 seconds: Trading signals and market data
- 60 seconds: Performance metrics and strategy analysis

## Trading Dashboard

### Portfolio Overview

**Key Metrics Display**
- Current account balance and equity
- Total unrealized profit/loss
- Daily performance statistics
- Monthly and yearly returns

**Market Status**
- Current market session (Asian/European/American)
- Active market conditions (Trending/Ranging/High Volatility)
- Economic news impact assessment
- System health indicators

### Signal Monitoring

**Current Signals Panel**
- Live trading signals from all strategies
- Signal strength indicators (Weak/Moderate/Strong)
- Entry price recommendations
- Stop-loss and take-profit levels
- Real-time signal updates

**Signal Types**
- **BUY Signals**: Green indicators with upward arrows
- **SELL Signals**: Red indicators with downward arrows
- **HOLD Signals**: Yellow indicators for no action

## MT5 Trading Interface

### Accessing MT5 Features

Click on "MT5 Trading" in the navigation menu to access the advanced trading interface.

### Market Selection Panel

**Available Markets**
- **EURUSD**: Euro vs US Dollar
- **GBPUSD**: British Pound vs US Dollar
- **BTCUSD**: Bitcoin vs US Dollar
- **SPY**: S&P 500 ETF

**Market Configuration**
1. Click on any market card to open settings
2. Configure trading parameters:
   - **Trading Enabled**: Enable/disable trading for this market
   - **Timeframe**: 5m, 15m, 1h, 4h, Daily
   - **Max Positions**: Maximum simultaneous positions (1-10)
   - **Risk Per Trade**: Percentage of account risked per trade (0.1% - 5%)
   - **Min Risk/Reward**: Minimum risk-to-reward ratio (1.0 - 5.0)

### Active Positions Management

**Positions Tab**
- View all open positions in real-time
- Monitor current profit/loss
- Close positions manually with one click
- View entry prices and current market prices

**Orders Tab**
- Monitor pending orders
- View order types and trigger prices
- Cancel orders as needed
- Track order execution status

### Trading Signals Tab

**Real-Time Signals**
- View signals from all active strategies
- Signal confidence levels and market conditions
- Recommended entry, stop-loss, and take-profit levels
- Strategy attribution for each signal

## Signal Generation

### How Signals Work

The system generates trading signals by analyzing:
- **Technical Indicators**: RSI, MACD, Bollinger Bands, Moving Averages
- **Market Conditions**: Trend direction, volatility levels, volume analysis
- **ML Predictions**: Machine learning model outputs
- **Risk Assessment**: Portfolio impact and correlation analysis

### Signal Strength Levels

**Signal Classifications**
- **WEAK (1)**: Low confidence, small position sizes
- **MODERATE (2)**: Medium confidence, standard position sizes
- **STRONG (3)**: High confidence, increased position sizes
- **VERY_STRONG (4)**: Very high confidence, maximum position sizes

### Understanding Signal Information

Each signal provides:
- **Symbol**: The trading instrument
- **Direction**: BUY or SELL
- **Entry Price**: Recommended entry level
- **Stop Loss**: Risk management exit level
- **Take Profit**: Profit target level
- **Strategy**: Which trading strategy generated the signal
- **Confidence**: Probability of success (0-100%)

## Historical Backtesting

### Accessing Backtesting

1. Navigate to the MT5 Trading interface
2. Click on the "Backtest" tab in the positions panel
3. Configure your backtest parameters

### Backtest Configuration

**Required Parameters**
- **Symbol**: Choose from EURUSD, GBPUSD, BTCUSD, or SPY
- **Start Date**: Beginning of backtest period
- **End Date**: End of backtest period
- **Strategies**: Select which strategies to test

**Available Strategies**
- ☑️ **Trend Following**: EMA-based trend continuation
- ☑️ **Mean Reversion**: Bollinger Bands mean reversion
- ☐ **Momentum**: MACD and volume momentum
- ☐ **Breakout**: Range breakout strategies

### Running a Backtest

1. **Set Time Period**
   - Default: Last 3 months
   - Recommended minimum: 1 month
   - Maximum recommended: 1 year

2. **Select Strategies**
   - Choose at least one strategy
   - Multiple strategies will be tested separately
   - Results shown for each strategy individually

3. **Execute Backtest**
   - Click "Run Backtest"
   - Wait for processing (typically 10-60 seconds)
   - View results in the results panel

### Understanding Backtest Results

**Performance Metrics**
- **Return**: Total percentage return over the period
- **Win Rate**: Percentage of winning trades
- **Trades**: Total number of trades executed
- **Sharpe**: Risk-adjusted return ratio
- **Max DD**: Maximum drawdown percentage

**Result Interpretation**
- **Green Numbers**: Positive performance indicators
- **Red Numbers**: Negative performance indicators
- **Yellow Numbers**: Neutral or warning indicators

## Risk Management

### Automated Risk Controls

**Position Sizing**
- Automatic calculation based on account percentage
- Maximum position size limits
- Correlation-based adjustments
- Volatility-adjusted sizing

**Stop Loss Management**
- Dynamic stop-loss placement
- Trailing stop functionality
- Emergency stop-all feature
- Maximum daily loss limits

### Risk Monitoring

**Risk Metrics Panel**
- **Account Balance**: Total account value
- **Equity**: Account value including open positions
- **Margin Used**: Amount tied up in open positions
- **Free Margin**: Available trading capital
- **Margin Level**: Health indicator for account safety
- **Total Risk**: Maximum potential loss from all positions

**Risk Level Indicators**
- **LOW (Green)**: Safe trading levels
- **MEDIUM (Yellow)**: Moderate risk, monitor closely
- **HIGH (Red)**: High risk, reduce exposure

### Manual Risk Controls

**Emergency Controls**
- Close all positions immediately
- Disable all new trading
- Set maximum daily loss limits
- Adjust position sizes manually

## Troubleshooting

### Common Issues

**System Not Responding**
1. Refresh your browser page
2. Check internet connection
3. Wait 30 seconds for system restart
4. Contact support if issues persist

**No Trading Signals**
1. Check if markets are open
2. Verify market conditions (extremely low volatility can reduce signals)
3. Ensure at least one market is enabled in MT5 settings
4. Check system logs for error messages

**Positions Not Updating**
1. Check internet connectivity
2. Verify market hours
3. Refresh the browser
4. Check system status indicators

### Error Messages

**"Error loading positions"**
- Temporary data loading issue
- Usually resolves automatically
- Refresh browser if persistent

**"Error loading risk metrics"**
- Risk calculation temporary failure
- Check system status
- Contact support if frequent

**"Backtest failed"**
- Invalid date range or symbol
- Check input parameters
- Try shorter time periods

### Getting Help

**Documentation**
- Complete technical documentation available
- Financial risk disclosures
- Strategy explanations and theory

**System Status**
- Real-time system health monitoring
- Error logs and diagnostic information
- Performance metrics and alerts

### Best Practices

**Daily Routine**
1. Check system status before market open
2. Review overnight positions and P&L
3. Monitor risk levels throughout the day
4. Review end-of-day performance

**Weekly Reviews**
1. Analyze strategy performance
2. Adjust risk parameters if needed
3. Review market condition changes
4. Plan for upcoming economic events

**Risk Management**
1. Never risk more than you can afford to lose
2. Monitor correlation between positions
3. Keep emergency contact information handy
4. Maintain adequate account balance for margin requirements

---

*This user manual covers the essential functions of the ML Trading Bot. For advanced features and technical details, please refer to the Technical Documentation. Always remember that trading involves substantial risk, and past performance does not guarantee future results.*