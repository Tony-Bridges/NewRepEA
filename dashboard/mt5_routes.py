from flask import Blueprint, jsonify, request
import json
import os
import logging
from datetime import datetime
import sys
sys.path.append('../ml_engine')

try:
    from ml_engine.historical_backtester import HistoricalBacktester
    BACKTESTER_AVAILABLE = True
except ImportError:
    BACKTESTER_AVAILABLE = False

# Create Blueprint for MT5 routes
mt5_bp = Blueprint('mt5', __name__)

@mt5_bp.route('/api/mt5/markets', methods=['GET'])
def get_markets():
    """Get available markets and their settings"""
    try:
        settings_file = os.path.join('shared', 'market_settings.json')
        if os.path.exists(settings_file):
            with open(settings_file, 'r') as f:
                settings = json.load(f)
        else:
            # Default markets
            settings = {
                "EURUSD": {
                    "symbol": "EURUSD=X",
                    "timeframe": "1h",
                    "enabled": True,
                    "max_positions": 2,
                    "risk_percent": 1.5,
                    "min_rr_ratio": 1.5,
                    "max_spread": 3.0
                },
                "GBPUSD": {
                    "symbol": "GBPUSD=X", 
                    "timeframe": "1h",
                    "enabled": True,
                    "max_positions": 2,
                    "risk_percent": 1.5,
                    "min_rr_ratio": 1.5,
                    "max_spread": 3.0
                },
                "BTCUSD": {
                    "symbol": "BTC-USD",
                    "timeframe": "1h",
                    "enabled": True,
                    "max_positions": 1,
                    "risk_percent": 2.0,
                    "min_rr_ratio": 1.5,
                    "max_spread": 10.0
                },
                "SPY": {
                    "symbol": "SPY",
                    "timeframe": "1h", 
                    "enabled": True,
                    "max_positions": 2,
                    "risk_percent": 1.0,
                    "min_rr_ratio": 1.5,
                    "max_spread": 0.1
                }
            }
        
        return jsonify({"success": True, "markets": settings})
    
    except Exception as e:
        logging.error(f"Error getting markets: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/update_market', methods=['POST'])
def update_market():
    """Update market settings"""
    try:
        data = request.get_json()
        symbol = data.get('symbol')
        settings = data.get('settings')
        
        if not symbol or not settings:
            return jsonify({"success": False, "error": "Missing symbol or settings"})
        
        # Load current settings
        settings_file = os.path.join('shared', 'market_settings.json')
        if os.path.exists(settings_file):
            with open(settings_file, 'r') as f:
                all_settings = json.load(f)
        else:
            all_settings = {}
        
        # Update settings for symbol
        all_settings[symbol] = settings
        
        # Save updated settings
        with open(settings_file, 'w') as f:
            json.dump(all_settings, f, indent=2)
        
        return jsonify({"success": True, "message": f"Updated settings for {symbol}"})
    
    except Exception as e:
        logging.error(f"Error updating market: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/positions', methods=['GET'])
def get_positions():
    """Get active positions"""
    try:
        positions_file = os.path.join('shared', 'mt5_trading.json')
        if os.path.exists(positions_file):
            with open(positions_file, 'r') as f:
                data = json.load(f)
            return jsonify({"success": True, "data": data})
        else:
            return jsonify({
                "success": True, 
                "data": {
                    "active_positions": 0,
                    "pending_orders": 0,
                    "unrealized_profit": 0.0,
                    "positions": [],
                    "orders": []
                }
            })
    
    except Exception as e:
        logging.error(f"Error getting positions: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/trade_history', methods=['GET'])
def get_trade_history():
    """Get trade history"""
    try:
        history_file = os.path.join('shared', 'trade_history.json')
        if os.path.exists(history_file):
            with open(history_file, 'r') as f:
                history = json.load(f)
        else:
            history = []
        
        # Get recent trades (last 50)
        recent_trades = history[-50:] if len(history) > 50 else history
        
        return jsonify({"success": True, "trades": recent_trades})
    
    except Exception as e:
        logging.error(f"Error getting trade history: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/signals', methods=['GET'])
def get_current_signals():
    """Get current trading signals from all strategies"""
    try:
        signals_file = os.path.join('shared', 'mt5_signals.json')
        if os.path.exists(signals_file):
            with open(signals_file, 'r') as f:
                signals = json.load(f)
        else:
            signals = {"signals": [], "timestamp": datetime.now().isoformat()}
        
        return jsonify({"success": True, "data": signals})
    
    except Exception as e:
        logging.error(f"Error getting signals: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/close_position', methods=['POST'])
def close_position():
    """Close a specific position"""
    try:
        data = request.get_json()
        ticket = data.get('ticket')
        
        if not ticket:
            return jsonify({"success": False, "error": "Missing ticket number"})
        
        # Create close order command for MT5
        close_command = {
            "action": "close_position",
            "ticket": ticket,
            "timestamp": datetime.now().isoformat()
        }
        
        # Save close command for MT5 to process
        command_file = os.path.join('shared', 'mt5_commands.json')
        commands = []
        if os.path.exists(command_file):
            with open(command_file, 'r') as f:
                commands = json.load(f)
        
        commands.append(close_command)
        
        with open(command_file, 'w') as f:
            json.dump(commands, f, indent=2)
        
        return jsonify({"success": True, "message": f"Close order sent for position {ticket}"})
    
    except Exception as e:
        logging.error(f"Error closing position: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/strategy_performance', methods=['GET'])
def get_strategy_performance():
    """Get performance metrics for each strategy"""
    try:
        # Calculate strategy performance from trade history
        history_file = os.path.join('shared', 'trade_history.json')
        if not os.path.exists(history_file):
            return jsonify({
                "success": True,
                "strategies": {},
                "total_trades": 0
            })
        
        with open(history_file, 'r') as f:
            trades = json.load(f)
        
        strategy_stats = {}
        
        for trade in trades:
            strategy = trade.get('comment', 'Unknown').split('|')[0].strip()
            if strategy not in strategy_stats:
                strategy_stats[strategy] = {
                    "total_trades": 0,
                    "winners": 0,
                    "losers": 0,
                    "total_profit": 0.0,
                    "win_rate": 0.0,
                    "avg_profit": 0.0
                }
            
            stats = strategy_stats[strategy]
            stats["total_trades"] += 1
            stats["total_profit"] += trade.get('profit', 0)
            
            if trade.get('profit', 0) > 0:
                stats["winners"] += 1
            else:
                stats["losers"] += 1
            
            # Calculate derived metrics
            if stats["total_trades"] > 0:
                stats["win_rate"] = (stats["winners"] / stats["total_trades"]) * 100
                stats["avg_profit"] = stats["total_profit"] / stats["total_trades"]
        
        return jsonify({
            "success": True,
            "strategies": strategy_stats,
            "total_trades": len(trades)
        })
    
    except Exception as e:
        logging.error(f"Error getting strategy performance: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/risk_metrics', methods=['GET'])
def get_risk_metrics():
    """Get current risk metrics and limits"""
    try:
        # Get current positions and calculate risk metrics
        trading_file = os.path.join('shared', 'mt5_trading.json')
        risk_metrics = {
            "account_balance": 10000.0,
            "equity": 10000.0,
            "margin_used": 0.0,
            "free_margin": 10000.0,
            "margin_level": 0.0,
            "daily_profit": 0.0,
            "max_drawdown": 0.0,
            "risk_per_trade": 2.0,
            "total_risk": 0.0
        }
        
        if os.path.exists(trading_file):
            with open(trading_file, 'r') as f:
                trading_data = json.load(f)
            
            # Update with real data
            risk_metrics["daily_profit"] = trading_data.get('daily_stats', {}).get('profit_today', 0.0)
            risk_metrics["unrealized_profit"] = trading_data.get('unrealized_profit', 0.0)
            risk_metrics["equity"] = risk_metrics["account_balance"] + risk_metrics["unrealized_profit"]
            
            # Calculate total risk from active positions
            positions = trading_data.get('positions', [])
            total_risk = 0
            for pos in positions:
                if 'stop_loss' in pos and 'open_price' in pos and 'volume' in pos:
                    position_risk = abs(pos['open_price'] - pos['stop_loss']) * pos['volume'] * 100
                    total_risk += position_risk
            
            risk_metrics["total_risk"] = total_risk
            risk_metrics["margin_used"] = total_risk * 0.1
            risk_metrics["free_margin"] = risk_metrics["equity"] - risk_metrics["margin_used"]
            
            if risk_metrics["margin_used"] > 0:
                risk_metrics["margin_level"] = (risk_metrics["equity"] / risk_metrics["margin_used"]) * 100
        
        return jsonify({"success": True, "risk_metrics": risk_metrics})
    
    except Exception as e:
        logging.error(f"Error getting risk metrics: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/real_time_signals', methods=['GET'])
def get_real_time_signals():
    """Get current real-time generated signals"""
    try:
        signals_file = os.path.join('shared', 'real_time_signals.json')
        if os.path.exists(signals_file):
            with open(signals_file, 'r') as f:
                signals = json.load(f)
        else:
            signals = {"signals": [], "timestamp": datetime.now().isoformat()}
        
        return jsonify({"success": True, "data": signals})
    
    except Exception as e:
        logging.error(f"Error getting real-time signals: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/backtest', methods=['POST'])
def run_backtest():
    """Run historical backtest"""
    try:
        if not BACKTESTER_AVAILABLE:
            return jsonify({"success": False, "error": "Backtester not available"})
        
        data = request.get_json()
        symbol = data.get('symbol', 'EURUSD=X')
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        strategies = data.get('strategies', ['trend_following', 'mean_reversion'])
        interval = data.get('interval', '1h')
        
        if not start_date or not end_date:
            return jsonify({"success": False, "error": "Start and end dates are required"})
        
        # Run backtest
        backtester = HistoricalBacktester()
        results = backtester.run_backtest(symbol, start_date, end_date, strategies, interval)
        
        # Save results
        backtester.save_backtest_results(results)
        
        # Convert results to JSON-serializable format
        results_json = {}
        for strategy_name, result in results.items():
            results_json[strategy_name] = {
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
                'profit_factor': result.profit_factor
            }
        
        return jsonify({"success": True, "results": results_json})
    
    except Exception as e:
        logging.error(f"Error running backtest: {e}")
        return jsonify({"success": False, "error": str(e)})

@mt5_bp.route('/api/mt5/backtest_results', methods=['GET'])
def get_backtest_results():
    """Get stored backtest results"""
    try:
        results_file = os.path.join('shared', 'backtest_results.json')
        if os.path.exists(results_file):
            with open(results_file, 'r') as f:
                results = json.load(f)
        else:
            results = {}
        
        return jsonify({"success": True, "results": results})
    
    except Exception as e:
        logging.error(f"Error getting backtest results: {e}")
        return jsonify({"success": False, "error": str(e)})