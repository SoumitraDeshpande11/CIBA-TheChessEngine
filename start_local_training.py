#!/usr/bin/env python3
"""
Local Training Script for Project Arceus
Starts AI training on local machine with optimized settings
"""

import sys
import os
import time
import logging
import signal
import json
from pathlib import Path
from datetime import datetime

# Add current directory to path
sys.path.append('.')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('training_log.txt'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LocalTrainingManager:
    """Manages local training session"""

    def __init__(self):
        self.training_active = False
        self.start_time = None
        self.training_pipeline = None
        self.current_iteration = 0
        self.setup_signal_handlers()

    def setup_signal_handlers(self):
        """Setup graceful shutdown handlers"""
        signal.signal(signal.SIGINT, self.handle_shutdown)
        signal.signal(signal.SIGTERM, self.handle_shutdown)

    def handle_shutdown(self, signum, frame):
        """Handle graceful shutdown"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.training_active = False
        if self.training_pipeline:
            self.save_progress()
        sys.exit(0)

    def check_system_requirements(self):
        """Check if system is ready for training"""
        logger.info("🔍 Checking system requirements...")

        # Check imports
        try:
            from ai_neural_network import ArceusNeuralNetwork, ArceusNeuralConfig
            from ai_self_play_trainer import ArceusTrainer, TrainingConfig
            from ai_training_pipeline import TrainingPipeline, PipelineConfig
            import torch
            logger.info("✅ All required modules imported successfully")
        except ImportError as e:
            logger.error(f"❌ Import error: {e}")
            return False

        # Check PyTorch
        logger.info(f"PyTorch version: {torch.__version__}")
        if torch.cuda.is_available():
            logger.info(f"✅ GPU available: {torch.cuda.get_device_name(0)}")
            logger.info(f"GPU memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
        else:
            logger.info("⚠️  No GPU available, using CPU (training will be slower)")

        # Check memory
        import psutil
        memory_gb = psutil.virtual_memory().total / 1024**3
        logger.info(f"System memory: {memory_gb:.1f} GB")

        if memory_gb < 8:
            logger.warning("⚠️  Low memory detected, consider reducing batch size")

        return True

    def create_training_config(self):
        """Create optimized training configuration for local training"""
        logger.info("⚙️  Creating training configuration...")

        # Detect available resources
        import torch
        import psutil

        device = "cuda" if torch.cuda.is_available() else "cpu"
        num_workers = min(4, psutil.cpu_count())  # Conservative for local training

        # Memory-based batch size adjustment
        memory_gb = psutil.virtual_memory().total / 1024**3
        if memory_gb >= 16:
            batch_size = 512
            games_per_iteration = 200
        elif memory_gb >= 8:
            batch_size = 256
            games_per_iteration = 100
        else:
            batch_size = 128
            games_per_iteration = 50

        # Create pipeline configuration
        config = PipelineConfig()
        config.experiment_name = f"arceus_local_training_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        config.device = device
        config.num_workers = num_workers
        config.batch_size = batch_size
        config.games_per_iteration = games_per_iteration

        # Optimize for local training
        config.self_play_iterations = 100  # Reasonable for local training
        config.supervised_epochs = 20      # Reduced for faster start
        config.evaluation_frequency = 5    # Regular evaluation
        config.save_frequency = 5          # Regular checkpoints

        # Reduce MCTS simulations for faster training
        config.mcts_simulations = 400 if device == "cuda" else 200

        logger.info(f"✅ Training configuration created:")
        logger.info(f"   Device: {device}")
        logger.info(f"   Workers: {num_workers}")
        logger.info(f"   Batch size: {batch_size}")
        logger.info(f"   Games per iteration: {games_per_iteration}")
        logger.info(f"   MCTS simulations: {config.mcts_simulations}")

        return config

    def start_training(self):
        """Start the training process"""
        logger.info("🚀 Starting Project Arceus Local Training")
        logger.info("=" * 60)

        # System check
        if not self.check_system_requirements():
            logger.error("❌ System requirements not met")
            return False

        # Create configuration
        config = self.create_training_config()

        # Import training components
        from ai_training_pipeline import TrainingPipeline

        # Create training pipeline
        logger.info("🏗️  Initializing training pipeline...")
        self.training_pipeline = TrainingPipeline(config)

        # Setup directories
        self.training_pipeline.setup_directories()
        logger.info("✅ Training directories created")

        # Start training
        self.training_active = True
        self.start_time = time.time()

        logger.info("🎯 Beginning training process...")
        logger.info("Use Ctrl+C to stop training gracefully")

        try:
            # Run complete training pipeline
            self.training_pipeline.run_complete_training()

            logger.info("🎉 Training completed successfully!")
            self.generate_training_report()

        except KeyboardInterrupt:
            logger.info("🛑 Training interrupted by user")
            self.save_progress()

        except Exception as e:
            logger.error(f"❌ Training failed: {e}")
            import traceback
            traceback.print_exc()
            self.save_progress()
            return False

        finally:
            self.training_active = False

        return True

    def save_progress(self):
        """Save current training progress"""
        if not self.training_pipeline:
            return

        logger.info("💾 Saving training progress...")

        try:
            # Save training history
            self.training_pipeline.save_training_history()

            # Save final model
            self.training_pipeline.save_final_model()

            # Generate progress report
            self.generate_training_report()

            logger.info("✅ Progress saved successfully")

        except Exception as e:
            logger.error(f"❌ Error saving progress: {e}")

    def generate_training_report(self):
        """Generate comprehensive training report"""
        logger.info("📊 Generating training report...")

        if not self.training_pipeline:
            return

        try:
            # Generate pipeline report
            report = self.training_pipeline.generate_training_report()

            # Add session information
            total_time = time.time() - self.start_time if self.start_time else 0

            session_info = {
                "session_start": datetime.fromtimestamp(self.start_time).isoformat() if self.start_time else None,
                "total_training_time": total_time,
                "training_completed": not self.training_active,
                "system_info": {
                    "device": self.training_pipeline.config.device,
                    "num_workers": self.training_pipeline.config.num_workers,
                    "batch_size": self.training_pipeline.config.batch_size
                }
            }

            # Save comprehensive report
            report_path = Path("training_results") / "local_training_report.json"
            report_path.parent.mkdir(parents=True, exist_ok=True)

            with open(report_path, 'w') as f:
                json.dump({
                    "session_info": session_info,
                    "training_report": report
                }, f, indent=2, default=str)

            logger.info(f"✅ Training report saved to: {report_path}")

            # Print summary
            self.print_training_summary(total_time)

        except Exception as e:
            logger.error(f"❌ Error generating report: {e}")

    def print_training_summary(self, total_time):
        """Print training session summary"""
        logger.info("\n" + "=" * 60)
        logger.info("📈 TRAINING SESSION SUMMARY")
        logger.info("=" * 60)

        hours = int(total_time // 3600)
        minutes = int((total_time % 3600) // 60)
        seconds = int(total_time % 60)

        logger.info(f"⏱️  Total training time: {hours}h {minutes}m {seconds}s")
        logger.info(f"🎯 Training status: {'Completed' if not self.training_active else 'In Progress'}")

        if self.training_pipeline:
            stats = self.training_pipeline.get_training_statistics()
            logger.info(f"📊 Training statistics:")
            for key, value in stats.items():
                logger.info(f"   {key}: {value}")

        logger.info(f"📁 Results saved in: training_results/")
        logger.info(f"💾 Models saved in: models/")
        logger.info("=" * 60)

def main():
    """Main function"""
    print("🏆 Project Arceus - Local Training")
    print("Advanced Chess AI Training System")
    print("=" * 40)

    # Create training manager
    manager = LocalTrainingManager()

    # Start training
    success = manager.start_training()

    if success:
        print("\n🎉 Training session completed successfully!")
        print("Check training_results/ directory for detailed results")
    else:
        print("\n❌ Training session failed")
        print("Check the logs above for error details")

    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
