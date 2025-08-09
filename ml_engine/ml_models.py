"""
Machine Learning Models for Trading Predictions
Uses scikit-learn for trend prediction and pattern recognition
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, precision_score, recall_score
import joblib
import logging
from datetime import datetime
import os

logger = logging.getLogger(__name__)

class MLPredictor:
    def __init__(self):
        self.models = {
            'trend_classifier': RandomForestClassifier(n_estimators=100, random_state=42),
            'price_regressor': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'signal_classifier': LogisticRegression(random_state=42)
        }
        
        self.scalers = {
            'trend_scaler': StandardScaler(),
            'price_scaler': StandardScaler(),
            'signal_scaler': StandardScaler()
        }
        
        self.is_trained = False
        self.last_accuracy = 0.0
        self.feature_columns = []
        
        # Load existing models if available
        self.load_models()

    def predict(self, market_data):
        """Generate ML predictions from market data"""
        try:
            if market_data is None or market_data.empty:
                return None
                
            # Prepare features
            features = self._prepare_features(market_data)
            
            if features is None or features.empty:
                return None
            
            # Train models if not already trained or retrain periodically
            if not self.is_trained or self._should_retrain():
                self.train_models(market_data)
            
            predictions = {}
            
            # Trend prediction (up/down/sideways)
            if 'trend_classifier' in self.models and self.is_trained:
                trend_pred = self.models['trend_classifier'].predict(
                    self.scalers['trend_scaler'].transform(features.fillna(0))
                )
                predictions['trend'] = trend_pred[-1] if len(trend_pred) > 0 else 0
            
            # Price movement prediction
            if 'price_regressor' in self.models and self.is_trained:
                price_pred = self.models['price_regressor'].predict(
                    self.scalers['price_scaler'].transform(features.fillna(0))
                )
                predictions['price_change'] = price_pred[-1] if len(price_pred) > 0 else 0.0
            
            # Trading signal strength
            if 'signal_classifier' in self.models and self.is_trained:
                signal_pred = self.models['signal_classifier'].predict_proba(
                    self.scalers['signal_scaler'].transform(features.fillna(0))
                )
                if len(signal_pred) > 0:
                    predictions['signal_strength'] = signal_pred[-1].max()
                    predictions['signal_direction'] = signal_pred[-1].argmax()
            
            logger.info(f"Generated ML predictions: {predictions}")
            return predictions
            
        except Exception as e:
            logger.error(f"Error in ML prediction: {str(e)}")
            return None

    def train_models(self, market_data):
        """Train ML models with market data"""
        try:
            logger.info("Training ML models...")
            
            # Prepare training data
            features, targets = self._prepare_training_data(market_data)
            
            if features is None or features.empty:
                logger.warning("No training data available")
                return
            
            # Store feature columns for consistency
            self.feature_columns = features.columns.tolist()
            
            # Split data
            X_train, X_test, y_trend_train, y_trend_test = train_test_split(
                features, targets['trend'], test_size=0.2, random_state=42
            )
            
            # Scale features
            X_train_scaled_trend = self.scalers['trend_scaler'].fit_transform(X_train.fillna(0))
            X_test_scaled_trend = self.scalers['trend_scaler'].transform(X_test.fillna(0))
            
            # Train trend classifier
            self.models['trend_classifier'].fit(X_train_scaled_trend, y_trend_train)
            trend_accuracy = accuracy_score(
                y_trend_test, 
                self.models['trend_classifier'].predict(X_test_scaled_trend)
            )
            
            # Train price regressor
            X_train_scaled_price = self.scalers['price_scaler'].fit_transform(X_train.fillna(0))
            self.models['price_regressor'].fit(X_train_scaled_price, targets['price_change'])
            
            # Train signal classifier
            X_train_scaled_signal = self.scalers['signal_scaler'].fit_transform(X_train.fillna(0))
            self.models['signal_classifier'].fit(X_train_scaled_signal, targets['signal'])
            
            self.last_accuracy = trend_accuracy
            self.is_trained = True
            
            # Save models
            self.save_models()
            
            logger.info(f"ML models trained successfully. Trend accuracy: {trend_accuracy:.3f}")
            
        except Exception as e:
            logger.error(f"Error training ML models: {str(e)}")

    def _prepare_features(self, data):
        """Prepare features for ML prediction"""
        try:
            if data is None or data.empty:
                return None
            
            features = pd.DataFrame()
            
            # Price-based features
            if 'Close' in data.columns:
                features['price_change'] = data['Close'].pct_change()
                features['price_momentum'] = data['Close'].pct_change(5)
                features['volatility'] = data['Close'].rolling(10).std()
            
            # Technical indicator features
            tech_indicators = ['MA_Fast', 'MA_Medium', 'MA_Slow', 'RSI', 'MACD', 
                             'MACD_Signal', 'BB_Upper', 'BB_Lower', 'ATR']
            
            for indicator in tech_indicators:
                if indicator in data.columns:
                    features[indicator] = data[indicator]
                    features[f'{indicator}_change'] = data[indicator].pct_change()
            
            # Volume features
            if 'Volume' in data.columns:
                features['volume_change'] = data['Volume'].pct_change()
                features['volume_ma_ratio'] = data['Volume'] / data.get('Volume_MA', data['Volume'])
            
            # Session features
            if 'Hour' in data.columns:
                features['hour'] = data['Hour']
            if 'DayOfWeek' in data.columns:
                features['day_of_week'] = data['DayOfWeek']
            if 'Session' in data.columns:
                features['session'] = data['Session']
            
            # Moving average crossover signals
            if all(col in data.columns for col in ['MA_Fast', 'MA_Medium', 'MA_Slow']):
                features['ma_crossover_1'] = (data['MA_Fast'] > data['MA_Medium']).astype(int)
                features['ma_crossover_2'] = (data['MA_Medium'] > data['MA_Slow']).astype(int)
                features['ma_crossover_3'] = (data['MA_Fast'] > data['MA_Slow']).astype(int)
            
            return features.dropna()
            
        except Exception as e:
            logger.error(f"Error preparing features: {str(e)}")
            return None

    def _prepare_training_data(self, data):
        """Prepare training data with targets"""
        try:
            features = self._prepare_features(data)
            if features is None or features.empty:
                return None, None
            
            targets = {}
            
            # Trend target (0=down, 1=sideways, 2=up)
            if 'Close' in data.columns:
                price_changes = data['Close'].pct_change(1).shift(-1)  # Next period change
                targets['trend'] = pd.cut(
                    price_changes, 
                    bins=[-np.inf, -0.001, 0.001, np.inf], 
                    labels=[0, 1, 2]
                ).astype(int)
                
                targets['price_change'] = price_changes
                
                # Signal target based on price movement strength
                targets['signal'] = (np.abs(price_changes) > price_changes.std()).astype(int)
            
            # Align features and targets
            min_len = min(len(features), len(targets['trend']))
            features = features.iloc[:min_len]
            for key in targets:
                targets[key] = targets[key].iloc[:min_len]
            
            # Remove NaN values
            valid_indices = ~(targets['trend'].isna() | targets['price_change'].isna())
            features = features[valid_indices]
            for key in targets:
                targets[key] = targets[key][valid_indices]
            
            return features, targets
            
        except Exception as e:
            logger.error(f"Error preparing training data: {str(e)}")
            return None, None

    def _should_retrain(self):
        """Determine if models should be retrained"""
        # Retrain daily or when accuracy drops
        return self.last_accuracy < 0.6

    def save_models(self):
        """Save trained models and scalers"""
        try:
            os.makedirs('models', exist_ok=True)
            
            for name, model in self.models.items():
                joblib.dump(model, f'models/{name}.joblib')
            
            for name, scaler in self.scalers.items():
                joblib.dump(scaler, f'models/{name}.joblib')
            
            # Save metadata
            metadata = {
                'is_trained': self.is_trained,
                'last_accuracy': self.last_accuracy,
                'feature_columns': self.feature_columns,
                'timestamp': datetime.now().isoformat()
            }
            
            import json
            with open('models/metadata.json', 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info("ML models saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving ML models: {str(e)}")

    def load_models(self):
        """Load existing trained models"""
        try:
            metadata_path = 'models/metadata.json'
            if not os.path.exists(metadata_path):
                return
            
            # Load metadata
            import json
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            
            self.is_trained = metadata.get('is_trained', False)
            self.last_accuracy = metadata.get('last_accuracy', 0.0)
            self.feature_columns = metadata.get('feature_columns', [])
            
            # Load models
            for name in self.models.keys():
                model_path = f'models/{name}.joblib'
                if os.path.exists(model_path):
                    self.models[name] = joblib.load(model_path)
            
            # Load scalers
            for name in self.scalers.keys():
                scaler_path = f'models/{name}.joblib'
                if os.path.exists(scaler_path):
                    self.scalers[name] = joblib.load(scaler_path)
            
            logger.info(f"ML models loaded. Trained: {self.is_trained}, Accuracy: {self.last_accuracy:.3f}")
            
        except Exception as e:
            logger.error(f"Error loading ML models: {str(e)}")
            self.is_trained = False

    def get_last_accuracy(self):
        """Get the last recorded model accuracy"""
        return self.last_accuracy

    def get_model_info(self):
        """Get information about trained models"""
        return {
            'is_trained': self.is_trained,
            'last_accuracy': self.last_accuracy,
            'models_count': len([m for m in self.models.values() if m is not None]),
            'feature_count': len(self.feature_columns)
        }
