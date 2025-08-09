"""
Historical Backtesting Engine for ML Trading Bot
Tests trading strategies against historical data with period selection
"""

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta
import logging
import json
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import matplotlib.pyplot as plt
import seaborn as sns

@dataclass
class BacktestResult:
    strategy_name: str
    symbol: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return: float
    total_return_pct: float
    max_drawdown: float
    max_drawdown_pct: float
    sharpe_ratio: float
    win_rate: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    avg_win: float
    avg_loss: float
    profit_factor: float
    trades: List[Dict]

@dataclass
class Trade:
    entry_date: str
    exit_date: str
    symbol: str
    side: str  # BUY or SELL
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    pnl_pct: float
    strategy: str
    duration_hours: float

class HistoricalBacktester:
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.logger = logging.getLogger(__name__)
        
    def download_historical_data(self, symbol: str, start_date: str, end_date: str, interval: str = "1h") -> pd.DataFrame:
        """Download historical data for backtesting"""
        try:
            ticker = yf.Ticker(symbol)
            data = ticker.history(start=start_date, end=end_date, interval=interval)
            
            if not data.empty:
                # Add technical indicators
                data = self.add_technical_indicators(data)
                
            return data
            
        except Exception as e:
            self.logger.error(f"Error downloading data for {symbol}: {e}")
            return pd.DataFrame()
    
    def add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add comprehensive technical indicators for backtesting"""
        if len(df) < 50:
            return df
            
        try:
            # Moving Averages
            for period in [10, 20, 50, 100, 200]:
                df[f'SMA_{period}'] = df['Close'].rolling(window=period).mean()
                df[f'EMA_{period}'] = df['Close'].ewm(span=period).mean()
            
            # Bollinger Bands
            bb_period = 20
            df['BB_Middle'] = df['Close'].rolling(window=bb_period).mean()
            bb_std = df['Close'].rolling(window=bb_period).std()
            df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
            df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)
            df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle']
            df['BB_Position'] = (df['Close'] - df['BB_Lower']) / (df['BB_Upper'] - df['BB_Lower'])
            
            # RSI
            df['RSI'] = self.calculate_rsi(df['Close'])
            
            # MACD
            df['MACD'] = df['EMA_12'] - df['EMA_26']
            df['MACD_Signal'] = df['MACD'].ewm(span=9).mean()
            df['MACD_Histogram'] = df['MACD'] - df['MACD_Signal']
            
            # ATR
            df['ATR'] = self.calculate_atr(df)
            
            # Stochastic
            df['Stoch_K'], df['Stoch_D'] = self.calculate_stochastic(df)
            
            # Volume indicators
            df['Volume_SMA'] = df['Volume'].rolling(window=20).mean()
            df['Volume_Ratio'] = df['Volume'] / df['Volume_SMA']
            
            # Price patterns
            df['Price_Change'] = df['Close'].pct_change()
            df['High_Low_Ratio'] = (df['High'] - df['Low']) / df['Close']
            df['Body_Size'] = abs(df['Close'] - df['Open']) / df['Close']
            
            # Volatility
            df['Volatility'] = df['Close'].rolling(window=20).std()
            df['Volatility_Ratio'] = df['Volatility'] / df['Volatility'].rolling(window=50).mean()
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error adding technical indicators: {e}")
            return df
    
    def calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate ATR"""
        high, low, close = df['High'], df['Low'], df['Close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        return tr.rolling(window=period).mean()
    
    def calculate_stochastic(self, df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> Tuple[pd.Series, pd.Series]:
        """Calculate Stochastic Oscillator"""
        lowest_low = df['Low'].rolling(window=k_period).min()
        highest_high = df['High'].rolling(window=k_period).max()
        
        k_percent = 100 * ((df['Close'] - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=d_period).mean()
        
        return k_percent, d_percent
    
    def trend_following_strategy(self, df: pd.DataFrame) -> List[Dict]:
        """Trend following strategy signals"""
        signals = []
        position = None
        
        for i in range(50, len(df)):
            current = df.iloc[i]
            prev = df.iloc[i-1]
            
            # Entry conditions
            if position is None:
                # Bullish trend entry
                if (current['Close'] > current['EMA_20'] > current['EMA_50'] and
                    current['EMA_20'] > prev['EMA_20'] and
                    current['RSI'] > 50 and current['RSI'] < 70):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'BUY',
                        'price': current['Close'],
                        'strategy': 'Trend Following',
                        'stop_loss': current['EMA_20'] * 0.98,
                        'take_profit': current['Close'] * 1.04
                    })
                    position = 'LONG'
                
                # Bearish trend entry
                elif (current['Close'] < current['EMA_20'] < current['EMA_50'] and
                      current['EMA_20'] < prev['EMA_20'] and
                      current['RSI'] < 50 and current['RSI'] > 30):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'SELL',
                        'price': current['Close'],
                        'strategy': 'Trend Following',
                        'stop_loss': current['EMA_20'] * 1.02,
                        'take_profit': current['Close'] * 0.96
                    })
                    position = 'SHORT'
            
            # Exit conditions
            elif position == 'LONG':
                if (current['Close'] < current['EMA_20'] or
                    current['RSI'] > 80):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'SELL',
                        'price': current['Close'],
                        'strategy': 'Trend Following Exit'
                    })
                    position = None
            
            elif position == 'SHORT':
                if (current['Close'] > current['EMA_20'] or
                    current['RSI'] < 20):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'BUY',
                        'price': current['Close'],
                        'strategy': 'Trend Following Exit'
                    })
                    position = None
        
        return signals
    
    def mean_reversion_strategy(self, df: pd.DataFrame) -> List[Dict]:
        """Mean reversion strategy signals"""
        signals = []
        position = None
        
        for i in range(20, len(df)):
            current = df.iloc[i]
            
            # Entry conditions
            if position is None:
                # Oversold bounce
                if (current['BB_Position'] < 0.1 and
                    current['RSI'] < 30 and
                    current['Volume_Ratio'] > 1.2):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'BUY',
                        'price': current['Close'],
                        'strategy': 'Mean Reversion',
                        'stop_loss': current['BB_Lower'],
                        'take_profit': current['BB_Middle']
                    })
                    position = 'LONG'
                
                # Overbought pullback
                elif (current['BB_Position'] > 0.9 and
                      current['RSI'] > 70 and
                      current['Volume_Ratio'] > 1.2):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'SELL',
                        'price': current['Close'],
                        'strategy': 'Mean Reversion',
                        'stop_loss': current['BB_Upper'],
                        'take_profit': current['BB_Middle']
                    })
                    position = 'SHORT'
            
            # Exit conditions
            elif position == 'LONG':
                if current['BB_Position'] > 0.5 or current['RSI'] > 60:
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'SELL',
                        'price': current['Close'],
                        'strategy': 'Mean Reversion Exit'
                    })
                    position = None
            
            elif position == 'SHORT':
                if current['BB_Position'] < 0.5 or current['RSI'] < 40:
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'BUY',
                        'price': current['Close'],
                        'strategy': 'Mean Reversion Exit'
                    })
                    position = None
        
        return signals
    
    def momentum_strategy(self, df: pd.DataFrame) -> List[Dict]:
        """Momentum strategy signals"""
        signals = []
        position = None
        
        for i in range(26, len(df)):
            current = df.iloc[i]
            prev = df.iloc[i-1]
            
            # Entry conditions
            if position is None:
                # Bullish momentum
                if (current['MACD'] > current['MACD_Signal'] and
                    prev['MACD'] <= prev['MACD_Signal'] and
                    current['RSI'] > 55 and current['RSI'] < 70 and
                    current['Volume_Ratio'] > 1.5):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'BUY',
                        'price': current['Close'],
                        'strategy': 'Momentum',
                        'stop_loss': current['Close'] - (current['ATR'] * 2),
                        'take_profit': current['Close'] + (current['ATR'] * 3)
                    })
                    position = 'LONG'
                
                # Bearish momentum
                elif (current['MACD'] < current['MACD_Signal'] and
                      prev['MACD'] >= prev['MACD_Signal'] and
                      current['RSI'] < 45 and current['RSI'] > 30 and
                      current['Volume_Ratio'] > 1.5):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'SELL',
                        'price': current['Close'],
                        'strategy': 'Momentum',
                        'stop_loss': current['Close'] + (current['ATR'] * 2),
                        'take_profit': current['Close'] - (current['ATR'] * 3)
                    })
                    position = 'SHORT'
            
            # Exit conditions
            elif position == 'LONG':
                if (current['MACD'] < current['MACD_Signal'] or
                    current['RSI'] > 80):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'SELL',
                        'price': current['Close'],
                        'strategy': 'Momentum Exit'
                    })
                    position = None
            
            elif position == 'SHORT':
                if (current['MACD'] > current['MACD_Signal'] or
                    current['RSI'] < 20):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'BUY',
                        'price': current['Close'],
                        'strategy': 'Momentum Exit'
                    })
                    position = None
        
        return signals
    
    def breakout_strategy(self, df: pd.DataFrame) -> List[Dict]:
        """Breakout strategy signals"""
        signals = []
        position = None
        
        for i in range(50, len(df)):
            current = df.iloc[i]
            recent_high = df['High'].iloc[i-20:i].max()
            recent_low = df['Low'].iloc[i-20:i].min()
            
            # Entry conditions
            if position is None:
                # Upward breakout
                if (current['High'] > recent_high and
                    current['Volume_Ratio'] > 2.0 and
                    current['BB_Width'] > 0.03):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'BUY',
                        'price': current['Close'],
                        'strategy': 'Breakout',
                        'stop_loss': recent_high * 0.99,
                        'take_profit': current['Close'] + (current['Close'] - recent_high) * 2
                    })
                    position = 'LONG'
                
                # Downward breakout
                elif (current['Low'] < recent_low and
                      current['Volume_Ratio'] > 2.0 and
                      current['BB_Width'] > 0.03):
                    
                    signals.append({
                        'timestamp': current.name,
                        'signal': 'SELL',
                        'price': current['Close'],
                        'strategy': 'Breakout',
                        'stop_loss': recent_low * 1.01,
                        'take_profit': current['Close'] - (recent_low - current['Close']) * 2
                    })
                    position = 'SHORT'
            
            # Exit conditions (time-based or profit target)
            # Implement exit logic based on your requirements
        
        return signals
    
    def run_backtest(self, symbol: str, start_date: str, end_date: str, 
                    strategies: List[str] = None, interval: str = "1h") -> Dict[str, BacktestResult]:
        """Run comprehensive backtest"""
        if strategies is None:
            strategies = ['trend_following', 'mean_reversion', 'momentum', 'breakout']
        
        # Download historical data
        df = self.download_historical_data(symbol, start_date, end_date, interval)
        
        if df.empty:
            self.logger.error(f"No data available for {symbol}")
            return {}
        
        results = {}
        
        for strategy_name in strategies:
            self.logger.info(f"Running {strategy_name} strategy backtest...")
            
            # Generate signals
            if strategy_name == 'trend_following':
                signals = self.trend_following_strategy(df)
            elif strategy_name == 'mean_reversion':
                signals = self.mean_reversion_strategy(df)
            elif strategy_name == 'momentum':
                signals = self.momentum_strategy(df)
            elif strategy_name == 'breakout':
                signals = self.breakout_strategy(df)
            else:
                continue
            
            # Execute trades and calculate performance
            result = self.calculate_performance(signals, df, strategy_name, symbol, start_date, end_date)
            results[strategy_name] = result
        
        return results
    
    def calculate_performance(self, signals: List[Dict], df: pd.DataFrame, 
                            strategy_name: str, symbol: str, start_date: str, end_date: str) -> BacktestResult:
        """Calculate performance metrics from signals"""
        capital = self.initial_capital
        position = None
        entry_price = 0
        entry_date = None
        trades = []
        equity_curve = []
        
        for signal in signals:
            signal_time = signal['timestamp']
            price = signal['price']
            
            if signal['signal'] == 'BUY':
                if position is None or position == 'SHORT':
                    # Close short position if any
                    if position == 'SHORT':
                        pnl = (entry_price - price) * (capital * 0.1 / entry_price)  # 10% position size
                        capital += pnl
                        
                        trade = Trade(
                            entry_date=entry_date,
                            exit_date=str(signal_time),
                            symbol=symbol,
                            side='SHORT',
                            entry_price=entry_price,
                            exit_price=price,
                            quantity=int(capital * 0.1 / entry_price),
                            pnl=pnl,
                            pnl_pct=(pnl / (capital * 0.1)) * 100,
                            strategy=strategy_name,
                            duration_hours=(signal_time - pd.to_datetime(entry_date)).total_seconds() / 3600
                        )
                        trades.append(trade.__dict__)
                    
                    # Open long position
                    position = 'LONG'
                    entry_price = price
                    entry_date = str(signal_time)
            
            elif signal['signal'] == 'SELL':
                if position is None or position == 'LONG':
                    # Close long position if any
                    if position == 'LONG':
                        pnl = (price - entry_price) * (capital * 0.1 / entry_price)  # 10% position size
                        capital += pnl
                        
                        trade = Trade(
                            entry_date=entry_date,
                            exit_date=str(signal_time),
                            symbol=symbol,
                            side='LONG',
                            entry_price=entry_price,
                            exit_price=price,
                            quantity=int(capital * 0.1 / entry_price),
                            pnl=pnl,
                            pnl_pct=(pnl / (capital * 0.1)) * 100,
                            strategy=strategy_name,
                            duration_hours=(signal_time - pd.to_datetime(entry_date)).total_seconds() / 3600
                        )
                        trades.append(trade.__dict__)
                    
                    # Open short position
                    position = 'SHORT'
                    entry_price = price
                    entry_date = str(signal_time)
            
            equity_curve.append({'timestamp': signal_time, 'equity': capital})
        
        # Calculate performance metrics
        total_return = capital - self.initial_capital
        total_return_pct = (total_return / self.initial_capital) * 100
        
        # Calculate additional metrics
        if trades:
            pnl_values = [trade['pnl'] for trade in trades]
            winning_trades = [trade for trade in trades if trade['pnl'] > 0]
            losing_trades = [trade for trade in trades if trade['pnl'] < 0]
            
            win_rate = (len(winning_trades) / len(trades)) * 100
            avg_win = sum(trade['pnl'] for trade in winning_trades) / len(winning_trades) if winning_trades else 0
            avg_loss = sum(trade['pnl'] for trade in losing_trades) / len(losing_trades) if losing_trades else 0
            
            # Calculate max drawdown
            running_max = self.initial_capital
            max_drawdown = 0
            for equity_point in equity_curve:
                if equity_point['equity'] > running_max:
                    running_max = equity_point['equity']
                drawdown = (running_max - equity_point['equity']) / running_max
                max_drawdown = max(max_drawdown, drawdown)
            
            # Calculate Sharpe ratio (simplified)
            returns = [trade['pnl_pct'] for trade in trades]
            sharpe_ratio = (np.mean(returns) / np.std(returns)) if np.std(returns) > 0 else 0
            
            # Profit factor
            total_wins = sum(trade['pnl'] for trade in winning_trades)
            total_losses = abs(sum(trade['pnl'] for trade in losing_trades))
            profit_factor = total_wins / total_losses if total_losses > 0 else 0
        else:
            win_rate = 0
            avg_win = 0
            avg_loss = 0
            max_drawdown = 0
            sharpe_ratio = 0
            profit_factor = 0
        
        return BacktestResult(
            strategy_name=strategy_name,
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            initial_capital=self.initial_capital,
            final_capital=capital,
            total_return=total_return,
            total_return_pct=total_return_pct,
            max_drawdown=max_drawdown * self.initial_capital,
            max_drawdown_pct=max_drawdown * 100,
            sharpe_ratio=sharpe_ratio,
            win_rate=win_rate,
            total_trades=len(trades),
            winning_trades=len(winning_trades) if trades else 0,
            losing_trades=len(losing_trades) if trades else 0,
            avg_win=avg_win,
            avg_loss=avg_loss,
            profit_factor=profit_factor,
            trades=trades
        )
    
    def save_backtest_results(self, results: Dict[str, BacktestResult], filepath: str = 'shared/backtest_results.json'):
        """Save backtest results to file"""
        try:
            results_data = {}
            
            for strategy_name, result in results.items():
                results_data[strategy_name] = {
                    'strategy_name': result.strategy_name,
                    'symbol': result.symbol,
                    'start_date': result.start_date,
                    'end_date': result.end_date,
                    'initial_capital': result.initial_capital,
                    'final_capital': result.final_capital,
                    'total_return': result.total_return,
                    'total_return_pct': result.total_return_pct,
                    'max_drawdown': result.max_drawdown,
                    'max_drawdown_pct': result.max_drawdown_pct,
                    'sharpe_ratio': result.sharpe_ratio,
                    'win_rate': result.win_rate,
                    'total_trades': result.total_trades,
                    'winning_trades': result.winning_trades,
                    'losing_trades': result.losing_trades,
                    'avg_win': result.avg_win,
                    'avg_loss': result.avg_loss,
                    'profit_factor': result.profit_factor,
                    'trades': result.trades
                }
            
            with open(filepath, 'w') as f:
                json.dump(results_data, f, indent=2)
                
            self.logger.info(f"Backtest results saved to {filepath}")
            
        except Exception as e:
            self.logger.error(f"Error saving backtest results: {e}")
    
    def generate_backtest_report(self, results: Dict[str, BacktestResult]) -> str:
        """Generate a comprehensive backtest report"""
        report = "TRADING STRATEGY BACKTEST REPORT\n"
        report += "=" * 50 + "\n\n"
        
        for strategy_name, result in results.items():
            report += f"Strategy: {result.strategy_name.upper()}\n"
            report += f"Symbol: {result.symbol}\n"
            report += f"Period: {result.start_date} to {result.end_date}\n"
            report += f"Initial Capital: ${result.initial_capital:,.2f}\n"
            report += f"Final Capital: ${result.final_capital:,.2f}\n"
            report += f"Total Return: ${result.total_return:,.2f} ({result.total_return_pct:.2f}%)\n"
            report += f"Max Drawdown: ${result.max_drawdown:,.2f} ({result.max_drawdown_pct:.2f}%)\n"
            report += f"Sharpe Ratio: {result.sharpe_ratio:.2f}\n"
            report += f"Total Trades: {result.total_trades}\n"
            report += f"Win Rate: {result.win_rate:.2f}%\n"
            report += f"Average Win: ${result.avg_win:.2f}\n"
            report += f"Average Loss: ${result.avg_loss:.2f}\n"
            report += f"Profit Factor: {result.profit_factor:.2f}\n"
            report += "-" * 30 + "\n\n"
        
        return report