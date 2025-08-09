"""
Web Dashboard for Trading Bot Monitoring and Visualization
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import logging
from flask import Flask, render_template, jsonify, request
from mt5_routes import mt5_bp

# Visualization imports
import plotly
import plotly.graph_objs as go
import plotly.express as px
from plotly.subplots import make_subplots

app = Flask(__name__)

# Register MT5 Blueprint
app.register_blueprint(mt5_bp)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Data paths
SIGNALS_FILE = 'shared/signals.json'
RISK_FILE = 'shared/risk_params.json'
PERFORMANCE_FILE = 'shared/performance.json'
LOG_FILE = 'logs/trading.log'

@app.route('/')
def dashboard():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/mt5')
def mt5_trading():
    """MT5 Trading page"""
    return render_template('mt5_trading.html')

@app.route('/api/current_status')
def get_current_status():
    """Get current system status"""
    try:
        status = {
            'timestamp': datetime.now().isoformat(),
            'system_active': True,
            'signals_count': 0,
            'risk_level': 'MEDIUM',
            'portfolio_value': 10000.0,
            'daily_pnl': 0.0,
            'open_positions': 0
        }
        
        # Load current signals
        if os.path.exists(SIGNALS_FILE):
            with open(SIGNALS_FILE, 'r') as f:
                signals_data = json.load(f)
                status['signals_count'] = len(signals_data.get('signals', []))
        
        # Load risk data
        if os.path.exists(RISK_FILE):
            with open(RISK_FILE, 'r') as f:
                risk_data = json.load(f)
                status['risk_level'] = risk_data.get('risk_level', 'MEDIUM')
                status['portfolio_value'] = risk_data.get('portfolio_value', 10000.0)
        
        # Load performance data
        if os.path.exists(PERFORMANCE_FILE):
            with open(PERFORMANCE_FILE, 'r') as f:
                perf_data = json.load(f)
                status.update(perf_data)
        
        return jsonify(status)
        
    except Exception as e:
        logger.error(f"Error getting current status: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/signals')
def get_signals():
    """Get current trading signals"""
    try:
        if not os.path.exists(SIGNALS_FILE):
            return jsonify({'signals': []})
        
        with open(SIGNALS_FILE, 'r') as f:
            signals_data = json.load(f)
        
        return jsonify(signals_data)
        
    except Exception as e:
        logger.error(f"Error getting signals: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/risk_metrics')
def get_risk_metrics():
    """Get risk management metrics"""
    try:
        if not os.path.exists(RISK_FILE):
            return jsonify({'risk_summary': {}})
        
        with open(RISK_FILE, 'r') as f:
            risk_data = json.load(f)
        
        return jsonify(risk_data)
        
    except Exception as e:
        logger.error(f"Error getting risk metrics: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/performance_chart')
def get_performance_chart():
    """Generate performance chart"""
    try:
        # Read trading log for historical data
        performance_data = []
        
        if os.path.exists(LOG_FILE):
            try:
                with open(LOG_FILE, 'r') as f:
                    lines = f.readlines()
                    
                for line in lines[-100:]:  # Last 100 entries
                    try:
                        parts = line.strip().split('\t')
                        if len(parts) >= 2:
                            timestamp = parts[0]
                            status_info = parts[1]
                            
                            # Extract equity value
                            if 'Equity=' in status_info:
                                equity_start = status_info.find('Equity=') + 7
                                equity_end = status_info.find(',', equity_start)
                                if equity_end == -1:
                                    equity_end = status_info.find(' ', equity_start)
                                
                                if equity_end > equity_start:
                                    equity_str = status_info[equity_start:equity_end]
                                    equity = float(equity_str)
                                    
                                    performance_data.append({
                                        'timestamp': timestamp,
                                        'equity': equity
                                    })
                    except:
                        continue
                        
            except Exception as e:
                logger.error(f"Error reading log file: {str(e)}")
        
        # Create performance chart
        if performance_data:
            df = pd.DataFrame(performance_data)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df['timestamp'],
                y=df['equity'],
                mode='lines+markers',
                name='Portfolio Equity',
                line=dict(color='#1f77b4', width=2)
            ))
            
            fig.update_layout(
                title='Portfolio Performance',
                xaxis_title='Time',
                yaxis_title='Equity ($)',
                template='plotly_white',
                height=400
            )
        else:
            # Empty chart
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=[], y=[], name='No Data'))
            fig.update_layout(title='Portfolio Performance - No Data Available')
        
        fig_json = fig.to_json()
        return jsonify(json.loads(fig_json))
        
    except Exception as e:
        logger.error(f"Error generating performance chart: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/strategy_comparison')
def get_strategy_comparison():
    """Get strategy performance comparison"""
    try:
        # Mock strategy performance data
        strategies = {
            'solarwinds': {'wins': 15, 'losses': 8, 'pnl': 450.0},
            'ma_crossover': {'wins': 12, 'losses': 6, 'pnl': 380.0},
            'ml_hybrid': {'wins': 18, 'losses': 7, 'pnl': 620.0},
            'breakout': {'wins': 9, 'losses': 11, 'pnl': -120.0}
        }
        
        # Create comparison chart
        strategy_names = list(strategies.keys())
        win_rates = [strategies[s]['wins'] / (strategies[s]['wins'] + strategies[s]['losses']) * 100 
                    for s in strategy_names]
        pnls = [strategies[s]['pnl'] for s in strategy_names]
        
        fig = make_subplots(
            rows=1, cols=2,
            subplot_titles=('Win Rate (%)', 'Total P&L ($)'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Win rate bar chart
        fig.add_trace(
            go.Bar(x=strategy_names, y=win_rates, name='Win Rate',
                  marker_color='lightblue'),
            row=1, col=1
        )
        
        # P&L bar chart
        colors = ['green' if pnl >= 0 else 'red' for pnl in pnls]
        fig.add_trace(
            go.Bar(x=strategy_names, y=pnls, name='P&L',
                  marker_color=colors),
            row=1, col=2
        )
        
        fig.update_layout(
            title='Strategy Performance Comparison',
            template='plotly_white',
            height=400,
            showlegend=False
        )
        
        fig_json = fig.to_json()
        return jsonify(json.loads(fig_json))
        
    except Exception as e:
        logger.error(f"Error generating strategy comparison: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/ml_predictions')
def get_ml_predictions():
    """Get ML model predictions and confidence"""
    try:
        # Load model performance data
        model_data = {
            'trend_accuracy': 0.72,
            'price_prediction_mae': 0.0015,
            'signal_precision': 0.68,
            'last_predictions': {
                'EURUSD': {'trend': 'UP', 'confidence': 0.75, 'price_target': 1.0950},
                'GBPUSD': {'trend': 'DOWN', 'confidence': 0.62, 'price_target': 1.2750},
                'USDJPY': {'trend': 'SIDEWAYS', 'confidence': 0.58, 'price_target': 149.50}
            },
            'feature_importance': {
                'RSI': 0.18,
                'MACD': 0.22,
                'MA_Crossover': 0.25,
                'Volume': 0.15,
                'Session': 0.12,
                'ATR': 0.08
            }
        }
        
        return jsonify(model_data)
        
    except Exception as e:
        logger.error(f"Error getting ML predictions: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/risk_analysis')
def get_risk_analysis():
    """Get risk analysis and recommendations"""
    try:
        risk_analysis = {
            'current_risk_score': 0.45,
            'risk_level': 'MEDIUM',
            'recommendations': [
                'Consider reducing position sizes due to increased market volatility',
                'Monitor correlation between EURUSD and GBPUSD positions',
                'Current drawdown within acceptable limits'
            ],
            'risk_breakdown': {
                'Market Risk': 0.35,
                'Concentration Risk': 0.25,
                'Liquidity Risk': 0.15,
                'Model Risk': 0.25
            },
            'var_95': 2.5,  # Value at Risk 95%
            'max_drawdown': 8.2,
            'sharpe_ratio': 1.35
        }
        
        return jsonify(risk_analysis)
        
    except Exception as e:
        logger.error(f"Error getting risk analysis: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/market_data')
def get_market_data():
    """Get current market data and indicators"""
    try:
        # Mock market data - in production this would come from live feeds
        market_data = {
            'EURUSD': {
                'price': 1.0875,
                'change': 0.0023,
                'change_pct': 0.21,
                'rsi': 58.2,
                'macd': 0.0012,
                'volume_ratio': 1.15,
                'session': 'European'
            },
            'GBPUSD': {
                'price': 1.2832,
                'change': -0.0045,
                'change_pct': -0.35,
                'rsi': 42.8,
                'macd': -0.0018,
                'volume_ratio': 1.28,
                'session': 'European'
            },
            'USDJPY': {
                'price': 149.25,
                'change': 0.15,
                'change_pct': 0.10,
                'rsi': 51.5,
                'macd': 0.08,
                'volume_ratio': 0.95,
                'session': 'European'
            }
        }
        
        return jsonify(market_data)
        
    except Exception as e:
        logger.error(f"Error getting market data: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/alerts')
def get_alerts():
    """Get current alerts and notifications"""
    try:
        alerts = [
            {
                'type': 'INFO',
                'message': 'New ML signal generated for EURUSD',
                'timestamp': datetime.now().isoformat(),
                'priority': 'medium'
            },
            {
                'type': 'WARNING',
                'message': 'Risk level increased to HIGH for GBPUSD position',
                'timestamp': (datetime.now() - timedelta(minutes=15)).isoformat(),
                'priority': 'high'
            },
            {
                'type': 'SUCCESS',
                'message': 'Take profit hit on USDJPY position (+$85)',
                'timestamp': (datetime.now() - timedelta(hours=2)).isoformat(),
                'priority': 'low'
            }
        ]
        
        return jsonify(alerts)
        
    except Exception as e:
        logger.error(f"Error getting alerts: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/federated_learning')
def get_federated_learning_info():
    """Get federated learning insights"""
    try:
        fl_info = {
            'active_sources': 3,
            'consensus_strength': 0.78,
            'last_update': datetime.now().isoformat(),
            'source_weights': {
                'primary': 0.45,
                'secondary': 0.32,
                'tertiary': 0.23
            },
            'model_diversity': 0.65,
            'prediction_stability': 0.82
        }
        
        return jsonify(fl_info)
        
    except Exception as e:
        logger.error(f"Error getting federated learning info: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('shared', exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    # Run the dashboard
    app.run(host='0.0.0.0', port=5000, debug=True)
