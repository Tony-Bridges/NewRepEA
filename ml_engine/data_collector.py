"""
Data Collection Module
Collects market data from multiple sources including yfinance
"""

import yfinance as yf
import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
import os

logger = logging.getLogger(__name__)

class DataCollector:
    def __init__(self):
        self.data_sources = {
            'yfinance': self._collect_yfinance_data,
            'csv': self._collect_csv_data
        }
        
    def collect_data(self, symbols, period='1d', interval='1h'):
        """Collect market data from multiple sources"""
        all_data = {}
        
        for symbol in symbols:
            try:
                # Primary source: yfinance
                data = self._collect_yfinance_data(symbol.strip(), period, interval)
                
                if data is not None and not data.empty:
                    # Add technical indicators
                    data = self._add_technical_indicators(data)
                    
                    # Add volume analysis
                    data = self._add_volume_indicators(data)
                    
                    # Add session indicators
                    data = self._add_session_indicators(data)
                    
                    all_data[symbol] = data
                    logger.info(f"Collected data for {symbol}: {len(data)} records")
                else:
                    logger.warning(f"No data collected for {symbol}")
                    
            except Exception as e:
                logger.error(f"Error collecting data for {symbol}: {str(e)}")
                
        return self._combine_symbol_data(all_data) if all_data else None

    def _collect_yfinance_data(self, symbol, period='1d', interval='1h'):
        """Collect data from Yahoo Finance"""
        try:
            # Convert forex symbols to Yahoo Finance format
            if '/' in symbol:
                symbol = symbol.replace('/', '') + '=X'
            
            ticker = yf.Ticker(symbol)
            data = ticker.history(period=period, interval=interval)
            
            if not data.empty:
                # Ensure we have the required columns
                required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
                if all(col in data.columns for col in required_cols):
                    return data[required_cols]
                    
        except Exception as e:
            logger.error(f"yfinance error for {symbol}: {str(e)}")
            
        return None

    def _collect_csv_data(self, symbol):
        """Collect data from CSV files as fallback"""
        try:
            csv_path = f'data/{symbol}_data.csv'
            if os.path.exists(csv_path):
                data = pd.read_csv(csv_path, index_col=0, parse_dates=True)
                return data
        except Exception as e:
            logger.error(f"CSV data error for {symbol}: {str(e)}")
            
        return None

    def _add_technical_indicators(self, data):
        """Add technical indicators to the data"""
        try:
            # Moving Averages for 3-way crossover
            data['MA_Fast'] = data['Close'].rolling(window=9).mean()
            data['MA_Medium'] = data['Close'].rolling(window=21).mean()
            data['MA_Slow'] = data['Close'].rolling(window=50).mean()
            
            # RSI
            data['RSI'] = self._calculate_rsi(data['Close'])
            
            # MACD
            data = self._calculate_macd(data)
            
            # Bollinger Bands
            data = self._calculate_bollinger_bands(data)
            
            # ATR for volatility
            data['ATR'] = self._calculate_atr(data)
            
            return data
            
        except Exception as e:
            logger.error(f"Error adding technical indicators: {str(e)}")
            return data

    def _add_volume_indicators(self, data):
        """Add volume-based indicators"""
        try:
            # Volume Moving Average
            data['Volume_MA'] = data['Volume'].rolling(window=20).mean()
            
            # Volume Rate of Change
            data['Volume_ROC'] = data['Volume'].pct_change(periods=1)
            
            # On Balance Volume
            data['OBV'] = self._calculate_obv(data)
            
            return data
            
        except Exception as e:
            logger.error(f"Error adding volume indicators: {str(e)}")
            return data

    def _add_session_indicators(self, data):
        """Add trading session indicators"""
        try:
            # Add hour of day
            data['Hour'] = data.index.hour
            
            # Add day of week
            data['DayOfWeek'] = data.index.dayofweek
            
            # Add session classification
            data['Session'] = data['Hour'].apply(self._classify_session)
            
            return data
            
        except Exception as e:
            logger.error(f"Error adding session indicators: {str(e)}")
            return data

    def _calculate_rsi(self, prices, window=14):
        """Calculate RSI indicator"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))

    def _calculate_macd(self, data):
        """Calculate MACD indicator"""
        ema_12 = data['Close'].ewm(span=12).mean()
        ema_26 = data['Close'].ewm(span=26).mean()
        data['MACD'] = ema_12 - ema_26
        data['MACD_Signal'] = data['MACD'].ewm(span=9).mean()
        data['MACD_Histogram'] = data['MACD'] - data['MACD_Signal']
        return data

    def _calculate_bollinger_bands(self, data, window=20):
        """Calculate Bollinger Bands"""
        sma = data['Close'].rolling(window=window).mean()
        std = data['Close'].rolling(window=window).std()
        data['BB_Upper'] = sma + (std * 2)
        data['BB_Lower'] = sma - (std * 2)
        data['BB_Middle'] = sma
        return data

    def _calculate_atr(self, data, window=14):
        """Calculate Average True Range"""
        high_low = data['High'] - data['Low']
        high_close = np.abs(data['High'] - data['Close'].shift())
        low_close = np.abs(data['Low'] - data['Close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = ranges.max(axis=1)
        return true_range.rolling(window=window).mean()

    def _calculate_obv(self, data):
        """Calculate On Balance Volume"""
        obv = [0]
        for i in range(1, len(data)):
            if data['Close'].iloc[i] > data['Close'].iloc[i-1]:
                obv.append(obv[-1] + data['Volume'].iloc[i])
            elif data['Close'].iloc[i] < data['Close'].iloc[i-1]:
                obv.append(obv[-1] - data['Volume'].iloc[i])
            else:
                obv.append(obv[-1])
        return obv

    def _classify_session(self, hour):
        """Classify trading session based on hour"""
        if 0 <= hour < 9:
            return 0  # Asian
        elif 9 <= hour < 16:
            return 1  # European
        elif 16 <= hour < 24:
            return 2  # American
        else:
            return 3  # Off-hours

    def _combine_symbol_data(self, all_data):
        """Combine data from multiple symbols"""
        if len(all_data) == 1:
            return list(all_data.values())[0]
        
        # For multiple symbols, create a combined dataset
        combined = pd.DataFrame()
        for symbol, data in all_data.items():
            for col in data.columns:
                combined[f"{symbol}_{col}"] = data[col]
                
        return combined

    def save_data_snapshot(self, data, filename='market_snapshot.csv'):
        """Save current data snapshot"""
        try:
            filepath = f'data/{filename}'
            data.to_csv(filepath)
            logger.info(f"Data snapshot saved to {filepath}")
        except Exception as e:
            logger.error(f"Error saving data snapshot: {str(e)}")
