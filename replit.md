# Overview

The ML Trading Bot is a comprehensive automated trading system that combines machine learning predictions with federated learning simulation to generate forex trading signals. The system features a multi-layered architecture with an ML engine for data analysis and prediction, a web-based dashboard for monitoring and visualization, and sophisticated risk management capabilities. The bot collects market data from yfinance and fallback sources, applies multiple trading strategies including the integrated Solarwinds strategy, 3-way moving average crossover, breakout, mean reversion, support/resistance, pullback, and scalping strategies, and provides real-time performance metrics through an intuitive Flask-based dashboard running on port 5000.

**Latest Enhancement**: Complete system upgrade with real-time signal generation based on current market conditions, comprehensive historical backtesting with period selection, and 100% complete documentation including financial documentation, user manual, and technical guide (August 2025)

**Status**: Fully operational and deployed with MT5 trading capabilities

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Core System Design

**Multi-Process Architecture**: The system uses a main orchestrator (`run_system.py`) that manages separate processes for the ML engine and dashboard, enabling parallel execution and fault isolation. This design allows the trading engine to continue analyzing markets even if the dashboard experiences issues.

**Component Separation**: The architecture separates concerns into distinct modules:
- ML Engine: Handles data collection, model training, and signal generation
- Dashboard: Provides web-based monitoring and visualization
- Shared Data Layer: JSON files for inter-process communication

## ML Engine Components

**Data Collection Strategy**: Uses `yfinance` as the primary data source with fallback to CSV files. The collector enriches raw market data with technical indicators, volume analysis, and session indicators to provide comprehensive feature sets for ML models.

**Machine Learning Pipeline**: Implements multiple ML models using scikit-learn:
- Random Forest Classifier for trend prediction
- Gradient Boosting Regressor for price forecasting  
- Logistic Regression for signal classification
All models use standardized feature scaling and support model persistence through joblib.

**Federated Learning Simulation**: Simulates distributed learning by creating multiple data perspectives and model variants, then aggregating predictions using weighted consensus. This approach aims to improve prediction reliability by combining diverse model viewpoints.

**Advanced Strategy Collection**: Comprehensive trading strategy library including:
- Trend Following: 3-way EMA crossover with pullback entries
- Breakout: Range breakout with volume confirmation
- Mean Reversion: Bollinger Bands and RSI-based mean reversion
- Support/Resistance: Price action rejection at key levels
- Pullback: Fibonacci-based trend continuation entries
- Scalping: High-frequency momentum trades
Each strategy includes full technical analysis with manual indicator calculations.

**MT5 Trading Engine**: Real-time MetaTrader 5 integration featuring:
- Automated signal processing and order execution
- Position sizing based on risk percentage
- Stop loss and take profit management
- Trading hours and market selection controls
- Performance tracking and trade history
- Risk management with margin and drawdown limits

**Strategy Analysis Framework**: Implements multiple trading strategies including moving average crossovers, breakout patterns, and ML-hybrid approaches. The system dynamically selects the best-performing strategy based on historical performance metrics.

**Risk Management Layer**: Comprehensive risk controls including:
- Position sizing based on portfolio percentage
- Maximum drawdown limits
- Daily loss limits
- Correlation analysis to prevent over-exposure
- Volatility-based position adjustments
- Real-time margin monitoring

## Dashboard Architecture

**Flask Web Framework**: Simple, lightweight web server providing RESTful API endpoints for data access and real-time status updates.

**Visualization Strategy**: Uses Plotly.js for interactive charts and graphs, enabling dynamic updates without page refreshes. Bootstrap provides responsive UI components for mobile and desktop compatibility.

**Real-time Updates**: Implements client-side polling to fetch updated trading signals, performance metrics, and system status at regular intervals.

**MT5 Trading Dashboard**: Dedicated real-time trading interface with:
- Market selection and configuration panel
- Live position monitoring and management
- Active orders and signal tracking
- Strategy performance analytics
- Risk metrics and margin monitoring
- Trade history with detailed execution records
- Real-time P&L and portfolio tracking

## Data Flow Architecture

**File-based IPC**: Uses JSON files in a shared directory for inter-process communication:
- `signals.json`: Current trading signals and market analysis
- `risk_params.json`: Risk management parameters and portfolio status  
- `performance.json`: Historical performance and strategy metrics

**Logging Strategy**: Centralized logging with both file and console output, enabling debugging and system monitoring across all components.

## Model Management

**Persistent Storage**: ML models are saved using joblib for quick loading and consistency across system restarts. Model training occurs incrementally with new market data.

**Performance Tracking**: Each strategy and model maintains performance metrics including win/loss ratios, accuracy scores, and profitability measures for continuous optimization.

# External Dependencies

## Data Sources
- **yfinance**: Primary market data provider for real-time and historical forex/stock data
- **CSV files**: Backup data source for offline or custom datasets

## Machine Learning Stack
- **scikit-learn**: Core ML library providing classification, regression, and preprocessing tools
- **pandas**: Data manipulation and analysis framework
- **numpy**: Numerical computing foundation for ML operations

## Web Technologies
- **Flask**: Lightweight web framework for dashboard backend
- **Bootstrap 5**: Frontend CSS framework for responsive UI design
- **Plotly.js**: Interactive charting and visualization library
- **Font Awesome**: Icon library for dashboard interface elements

## System Infrastructure
- **joblib**: Model persistence and parallel processing
- **JSON**: Data serialization for inter-process communication
- **Python logging**: System monitoring and debugging
- **multiprocessing**: Parallel execution of ML engine and dashboard

## Configuration Management
- **configparser**: INI-based configuration file handling
- **Environment variables**: Runtime configuration and deployment settings

The system is designed to run independently without external database dependencies, using file-based storage for simplicity and portability.