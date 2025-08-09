"""
Federated Learning Simulation Module
Simulates federated learning by combining multiple data sources and model predictions
"""

import pandas as pd
import numpy as np
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
import joblib
import os
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class FederatedLearning:
    def __init__(self):
        self.data_sources = {
            'primary': {'weight': 0.4, 'model': RandomForestClassifier(n_estimators=50, random_state=42)},
            'secondary': {'weight': 0.3, 'model': LogisticRegression(random_state=42)},
            'tertiary': {'weight': 0.3, 'model': RandomForestClassifier(n_estimators=30, random_state=43)}
        }
        
        self.aggregated_model = None
        self.is_trained = False
        self.consensus_threshold = 0.6
        self.last_update = None
        
    def update_models(self, market_data):
        """Update federated learning models with new market data"""
        try:
            if market_data is None or market_data.empty:
                return None
                
            logger.info("Updating federated learning models...")
            
            # Simulate different data perspectives for each source
            source_datasets = self._create_data_perspectives(market_data)
            
            predictions = {}
            
            # Train/update each source model
            for source_name, source_info in self.data_sources.items():
                try:
                    if source_name in source_datasets:
                        dataset = source_datasets[source_name]
                        model_predictions = self._update_source_model(
                            source_name, source_info, dataset
                        )
                        
                        if model_predictions:
                            predictions[source_name] = model_predictions
                            
                except Exception as e:
                    logger.error(f"Error updating {source_name} model: {str(e)}")
            
            # Aggregate predictions
            if predictions:
                aggregated_predictions = self._aggregate_predictions(predictions)
                self.last_update = datetime.now()
                return aggregated_predictions
            
            return None
            
        except Exception as e:
            logger.error(f"Error in federated learning update: {str(e)}")
            return None

    def _create_data_perspectives(self, market_data):
        """Create different data perspectives for each federated source"""
        perspectives = {}
        
        try:
            # Primary source: Full technical analysis
            if len(market_data) >= 50:
                perspectives['primary'] = market_data.copy()
            
            # Secondary source: Price action focused
            if len(market_data) >= 20:
                price_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
                available_cols = [col for col in price_cols if col in market_data.columns]
                if available_cols:
                    perspectives['secondary'] = market_data[available_cols].copy()
            
            # Tertiary source: Indicator focused
            if len(market_data) >= 30:
                indicator_cols = [col for col in market_data.columns 
                                if any(ind in col for ind in ['MA', 'RSI', 'MACD', 'BB'])]
                if indicator_cols:
                    base_cols = ['Close']
                    available_base = [col for col in base_cols if col in market_data.columns]
                    all_cols = available_base + indicator_cols
                    perspectives['tertiary'] = market_data[all_cols].copy()
            
            logger.info(f"Created {len(perspectives)} data perspectives")
            return perspectives
            
        except Exception as e:
            logger.error(f"Error creating data perspectives: {str(e)}")
            return {}

    def _update_source_model(self, source_name, source_info, dataset):
        """Update a specific source model"""
        try:
            if dataset is None or dataset.empty:
                return None
            
            # Prepare features and targets
            features, targets = self._prepare_federated_features(dataset)
            
            if features is None or features.empty or targets is None:
                return None
            
            # Train the model
            model = source_info['model']
            model.fit(features.fillna(0), targets)
            
            # Generate predictions
            predictions = model.predict(features.fillna(0))
            probabilities = None
            
            if hasattr(model, 'predict_proba'):
                probabilities = model.predict_proba(features.fillna(0))
            
            # Save model
            self._save_source_model(source_name, model)
            
            return {
                'predictions': predictions,
                'probabilities': probabilities,
                'confidence': self._calculate_model_confidence(model, features, targets),
                'weight': source_info['weight']
            }
            
        except Exception as e:
            logger.error(f"Error updating {source_name} model: {str(e)}")
            return None

    def _prepare_federated_features(self, dataset):
        """Prepare features for federated learning"""
        try:
            features = pd.DataFrame()
            
            # Basic price features
            if 'Close' in dataset.columns:
                features['price_change'] = dataset['Close'].pct_change()
                features['price_momentum'] = dataset['Close'].pct_change(5)
                features['volatility'] = dataset['Close'].rolling(10).std()
            
            # Technical indicators
            indicator_cols = ['MA_Fast', 'MA_Medium', 'MA_Slow', 'RSI', 'MACD', 'ATR']
            for col in indicator_cols:
                if col in dataset.columns:
                    features[col] = dataset[col]
                    features[f'{col}_change'] = dataset[col].pct_change()
            
            # Volume features
            if 'Volume' in dataset.columns:
                features['volume_change'] = dataset['Volume'].pct_change()
            
            # Create targets (trend direction)
            targets = None
            if 'Close' in dataset.columns:
                future_returns = dataset['Close'].pct_change(1).shift(-1)
                targets = (future_returns > 0).astype(int)  # 1 for up, 0 for down
            
            # Clean data
            features = features.dropna()
            if targets is not None:
                targets = targets.loc[features.index]
                # Remove remaining NaN targets
                valid_idx = ~targets.isna()
                features = features[valid_idx]
                targets = targets[valid_idx]
            
            return features, targets
            
        except Exception as e:
            logger.error(f"Error preparing federated features: {str(e)}")
            return None, None

    def _calculate_model_confidence(self, model, features, targets):
        """Calculate model confidence score"""
        try:
            if len(features) < 10:  # Not enough data
                return 0.5
            
            # Use cross-validation or out-of-bag score
            if hasattr(model, 'oob_score_') and model.oob_score_ is not None:
                return model.oob_score_
            
            # Simple accuracy calculation
            predictions = model.predict(features.fillna(0))
            accuracy = (predictions == targets).mean()
            return accuracy
            
        except Exception:
            return 0.5  # Default confidence

    def _aggregate_predictions(self, predictions):
        """Aggregate predictions from multiple sources"""
        try:
            if not predictions:
                return None
            
            aggregated = {}
            
            # Weighted voting for trend prediction
            trend_votes = []
            weights = []
            
            for source_name, pred_data in predictions.items():
                if pred_data and 'predictions' in pred_data:
                    preds = pred_data['predictions']
                    weight = pred_data.get('weight', 1.0)
                    confidence = pred_data.get('confidence', 0.5)
                    
                    # Apply confidence to weight
                    effective_weight = weight * confidence
                    
                    if len(preds) > 0:
                        # Use the latest prediction
                        trend_votes.append(preds[-1])
                        weights.append(effective_weight)
            
            if trend_votes and weights:
                # Weighted average
                weighted_trend = sum(v * w for v, w in zip(trend_votes, weights)) / sum(weights)
                
                aggregated['trend'] = weighted_trend
                aggregated['consensus_strength'] = self._calculate_consensus_strength(trend_votes, weights)
                aggregated['participating_sources'] = len(trend_votes)
                
                logger.info(f"Federated prediction - Trend: {weighted_trend:.3f}, "
                           f"Consensus: {aggregated['consensus_strength']:.3f}")
            
            return aggregated if aggregated else None
            
        except Exception as e:
            logger.error(f"Error aggregating predictions: {str(e)}")
            return None

    def _calculate_consensus_strength(self, votes, weights):
        """Calculate the strength of consensus among federated models"""
        try:
            if len(votes) < 2:
                return 1.0  # Perfect consensus with single vote
            
            # Calculate weighted variance
            weighted_mean = sum(v * w for v, w in zip(votes, weights)) / sum(weights)
            weighted_variance = sum(w * (v - weighted_mean)**2 for v, w in zip(votes, weights)) / sum(weights)
            
            # Convert variance to consensus strength (lower variance = higher consensus)
            consensus_strength = 1.0 / (1.0 + weighted_variance * 10)  # Scale and invert
            
            return min(1.0, max(0.0, consensus_strength))
            
        except Exception:
            return 0.5

    def _save_source_model(self, source_name, model):
        """Save a federated source model"""
        try:
            os.makedirs('models/federated', exist_ok=True)
            model_path = f'models/federated/{source_name}_model.joblib'
            joblib.dump(model, model_path)
        except Exception as e:
            logger.error(f"Error saving {source_name} model: {str(e)}")

    def _load_source_models(self):
        """Load existing federated models"""
        try:
            for source_name in self.data_sources.keys():
                model_path = f'models/federated/{source_name}_model.joblib'
                if os.path.exists(model_path):
                    self.data_sources[source_name]['model'] = joblib.load(model_path)
            logger.info("Federated models loaded")
        except Exception as e:
            logger.error(f"Error loading federated models: {str(e)}")

    def get_federated_insights(self):
        """Get insights about federated learning performance"""
        try:
            insights = {
                'last_update': self.last_update.isoformat() if self.last_update else None,
                'sources_count': len(self.data_sources),
                'consensus_threshold': self.consensus_threshold,
                'is_trained': self.is_trained,
                'source_weights': {name: info['weight'] for name, info in self.data_sources.items()}
            }
            
            return insights
            
        except Exception as e:
            logger.error(f"Error getting federated insights: {str(e)}")
            return {}

    def simulate_data_privacy(self, market_data):
        """Simulate data privacy by adding noise to sensitive data"""
        try:
            if market_data is None or market_data.empty:
                return market_data
            
            # Add small amount of noise to simulate privacy preservation
            noisy_data = market_data.copy()
            
            for col in noisy_data.select_dtypes(include=[np.number]).columns:
                noise = np.random.normal(0, noisy_data[col].std() * 0.01, len(noisy_data))
                noisy_data[col] += noise
            
            return noisy_data
            
        except Exception as e:
            logger.error(f"Error simulating data privacy: {str(e)}")
            return market_data

    def update_source_weights(self, performance_metrics):
        """Update source weights based on performance"""
        try:
            total_performance = sum(performance_metrics.values())
            
            if total_performance > 0:
                for source_name in self.data_sources.keys():
                    if source_name in performance_metrics:
                        # Update weight based on relative performance
                        relative_performance = performance_metrics[source_name] / total_performance
                        new_weight = 0.7 * self.data_sources[source_name]['weight'] + 0.3 * relative_performance
                        self.data_sources[source_name]['weight'] = new_weight
                
                # Normalize weights
                total_weight = sum(info['weight'] for info in self.data_sources.values())
                for info in self.data_sources.values():
                    info['weight'] /= total_weight
                
                logger.info("Federated source weights updated")
                
        except Exception as e:
            logger.error(f"Error updating source weights: {str(e)}")
