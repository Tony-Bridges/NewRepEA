#!/usr/bin/env python3
"""
Main System Runner for ML Trading Bot
Orchestrates the entire trading system including ML engine and dashboard
"""

import os
import sys
import time
import logging
import signal
import subprocess
import threading
from datetime import datetime
import multiprocessing as mp

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/system.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

class TradingSystemRunner:
    def __init__(self):
        self.processes = {}
        self.shutdown_flag = threading.Event()
        self.ml_engine_process = None
        self.dashboard_process = None
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.shutdown()

    def create_directories(self):
        """Create necessary directories"""
        directories = [
            'shared',
            'logs',
            'models',
            'models/federated',
            'data',
            'dashboard/static',
            'dashboard/templates'
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            logger.info(f"Created directory: {directory}")

    def initialize_files(self):
        """Initialize required files with default values"""
        # Initialize shared JSON files if they don't exist
        shared_files = {
            'shared/signals.json': {
                "timestamp": datetime.now().isoformat(),
                "signals": [],
                "risk_level": "MEDIUM",
                "market_session": "European"
            },
            'shared/risk_params.json': {
                "timestamp": datetime.now().isoformat(),
                "portfolio_value": 10000.0,
                "current_drawdown": 0.0,
                "risk_level": "MEDIUM",
                "open_positions": {},
                "risk_summary": {
                    "portfolio_value": 10000.0,
                    "current_drawdown": 0.0,
                    "max_drawdown": 0.20,
                    "risk_score": 0.0,
                    "risk_level": "MEDIUM",
                    "open_positions": 0,
                    "max_positions": 5,
                    "daily_loss_limit": 0.05
                }
            },
            'shared/performance.json': {
                "timestamp": datetime.now().isoformat(),
                "total_signals": 0,
                "market_volatility": 0.0,
                "risk_score": 0.0,
                "best_strategy": "ml_hybrid",
                "model_accuracy": 0.0,
                "daily_pnl": 0.0,
                "total_trades": 0,
                "win_rate": 0.0,
                "sharpe_ratio": 0.0
            }
        }
        
        import json
        for filepath, data in shared_files.items():
            if not os.path.exists(filepath):
                with open(filepath, 'w') as f:
                    json.dump(data, f, indent=2)
                logger.info(f"Initialized file: {filepath}")

        # Initialize log files
        if not os.path.exists('logs/trading.log'):
            with open('logs/trading.log', 'w') as f:
                f.write(f"{datetime.now().isoformat()}\tSystem initialized\n")

    def start_ml_engine(self):
        """Start the ML engine process"""
        try:
            logger.info("Starting ML Engine...")
            
            # Change to ml_engine directory and run main.py
            self.ml_engine_process = subprocess.Popen(
                [sys.executable, 'ml_engine/main.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            logger.info(f"ML Engine started with PID: {self.ml_engine_process.pid}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start ML Engine: {str(e)}")
            return False

    def start_dashboard(self):
        """Start the web dashboard"""
        try:
            logger.info("Starting Web Dashboard...")
            
            # Start dashboard on port 5000
            self.dashboard_process = subprocess.Popen(
                [sys.executable, 'dashboard/app.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            
            logger.info(f"Dashboard started with PID: {self.dashboard_process.pid}")
            logger.info("Dashboard accessible at: http://localhost:5000")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start Dashboard: {str(e)}")
            return False

    def monitor_processes(self):
        """Monitor running processes and restart if needed"""
        while not self.shutdown_flag.is_set():
            try:
                # Check ML Engine
                if self.ml_engine_process and self.ml_engine_process.poll() is not None:
                    logger.warning("ML Engine process died, restarting...")
                    self.start_ml_engine()
                
                # Check Dashboard
                if self.dashboard_process and self.dashboard_process.poll() is not None:
                    logger.warning("Dashboard process died, restarting...")
                    self.start_dashboard()
                
                # Sleep before next check
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in process monitoring: {str(e)}")
                time.sleep(60)  # Wait longer on error

    def log_system_status(self):
        """Log system status periodically"""
        while not self.shutdown_flag.is_set():
            try:
                status_info = {
                    'timestamp': datetime.now().isoformat(),
                    'ml_engine_running': self.ml_engine_process and self.ml_engine_process.poll() is None,
                    'dashboard_running': self.dashboard_process and self.dashboard_process.poll() is None,
                    'ml_engine_pid': self.ml_engine_process.pid if self.ml_engine_process else None,
                    'dashboard_pid': self.dashboard_process.pid if self.dashboard_process else None
                }
                
                logger.info(f"System Status: {status_info}")
                
                # Sleep for 5 minutes before next status log
                time.sleep(300)
                
            except Exception as e:
                logger.error(f"Error logging system status: {str(e)}")
                time.sleep(60)

    def check_dependencies(self):
        """Check if required dependencies are available"""
        required_modules = [
            'yfinance',
            'pandas',
            'numpy',
            'sklearn',
            'flask',
            'plotly',
            'joblib'
        ]
        
        missing_modules = []
        
        for module in required_modules:
            try:
                __import__(module)
            except ImportError:
                missing_modules.append(module)
        
        if missing_modules:
            logger.error(f"Missing required modules: {missing_modules}")
            logger.info("Please install missing modules using:")
            logger.info(f"pip install {' '.join(missing_modules)}")
            return False
        
        logger.info("All required dependencies are available")
        return True

    def run(self):
        """Main run method"""
        try:
            logger.info("=" * 60)
            logger.info("STARTING ML TRADING BOT SYSTEM")
            logger.info("=" * 60)
            
            # Check dependencies
            if not self.check_dependencies():
                logger.error("Dependency check failed, exiting...")
                return False
            
            # Create directories and initialize files
            self.create_directories()
            self.initialize_files()
            
            # Start components
            if not self.start_ml_engine():
                logger.error("Failed to start ML Engine, exiting...")
                return False
            
            if not self.start_dashboard():
                logger.error("Failed to start Dashboard, continuing without it...")
            
            # Start monitoring threads
            monitor_thread = threading.Thread(target=self.monitor_processes, daemon=True)
            monitor_thread.start()
            
            status_thread = threading.Thread(target=self.log_system_status, daemon=True)
            status_thread.start()
            
            logger.info("=" * 60)
            logger.info("SYSTEM FULLY OPERATIONAL")
            logger.info("=" * 60)
            logger.info("Dashboard URL: http://localhost:5000")
            logger.info("Press Ctrl+C to shutdown gracefully")
            logger.info("=" * 60)
            
            # Main loop - keep the system running
            while not self.shutdown_flag.is_set():
                time.sleep(1)
            
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
        except Exception as e:
            logger.error(f"Unexpected error in main run: {str(e)}")
        finally:
            self.shutdown()

    def shutdown(self):
        """Graceful shutdown of all components"""
        logger.info("Initiating system shutdown...")
        self.shutdown_flag.set()
        
        # Terminate processes
        processes_to_terminate = [
            ('ML Engine', self.ml_engine_process),
            ('Dashboard', self.dashboard_process)
        ]
        
        for name, process in processes_to_terminate:
            if process and process.poll() is None:
                logger.info(f"Terminating {name} process...")
                try:
                    process.terminate()
                    
                    # Wait up to 10 seconds for graceful termination
                    try:
                        process.wait(timeout=10)
                        logger.info(f"{name} terminated gracefully")
                    except subprocess.TimeoutExpired:
                        logger.warning(f"{name} did not terminate gracefully, killing...")
                        process.kill()
                        process.wait()
                        
                except Exception as e:
                    logger.error(f"Error terminating {name}: {str(e)}")
        
        logger.info("System shutdown complete")

    def status(self):
        """Show current system status"""
        print("\n" + "=" * 50)
        print("ML TRADING BOT SYSTEM STATUS")
        print("=" * 50)
        
        # Check if processes are running
        ml_running = self.ml_engine_process and self.ml_engine_process.poll() is None
        dashboard_running = self.dashboard_process and self.dashboard_process.poll() is None
        
        print(f"ML Engine: {'RUNNING' if ml_running else 'STOPPED'}")
        print(f"Dashboard: {'RUNNING' if dashboard_running else 'STOPPED'}")
        
        if dashboard_running:
            print("Dashboard URL: http://localhost:5000")
        
        # Check shared files
        shared_files = ['shared/signals.json', 'shared/risk_params.json', 'shared/performance.json']
        print("\nShared Files Status:")
        for file_path in shared_files:
            exists = os.path.exists(file_path)
            print(f"  {file_path}: {'EXISTS' if exists else 'MISSING'}")
        
        print("=" * 50 + "\n")

def main():
    """Main entry point"""
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'status':
            runner = TradingSystemRunner()
            runner.status()
            return
        elif command == 'help':
            print("\nML Trading Bot System Runner")
            print("Usage:")
            print("  python run_system.py        - Start the full system")
            print("  python run_system.py status - Show system status")
            print("  python run_system.py help   - Show this help")
            print()
            return
    
    # Default: run the system
    runner = TradingSystemRunner()
    try:
        runner.run()
    except Exception as e:
        logger.error(f"System runner failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
