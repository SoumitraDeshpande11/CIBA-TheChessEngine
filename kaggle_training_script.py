#!/usr/bin/env python3
"""
Kaggle Training Script for Project Arceus
Copy this entire script into a Kaggle notebook cell and run it
"""

# ============================================================================
# CELL 1: Setup and Imports
# ============================================================================

import os
import sys
import json
import torch
import time
import logging
from pathlib import Path

# Add dataset to path
sys.path.append('/kaggle/input/arceus-chess-ai/src')

print("🚀 Project Arceus - Chess AI Training on Kaggle")
print("=" * 60)

# Check GPU availability
print(f"PyTorch version: {torch.__version__}")
print(f"CUDA available: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"GPU: {torch.cuda.get_device_name(0)}")
    print(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
else:
    print("⚠️  No GPU detected - training will be very slow!")

# Create working directories
os.makedirs('/kaggle/working/outputs', exist_ok=True)
os.makedirs('/kaggle/working/checkpoints', exist_ok=True)
os.makedirs('/kaggle/working/logs', exist_ok=True)
os.makedirs('/kaggle/working/models', exist_ok=True)

print("✅ Directories created")

# ============================================================================
# CELL 2: Load Configuration
# ============================================================================

# Load Kaggle configuration
config_path = '/kaggle/input/arceus-chess-ai/config/kaggle_config.json'
try:
    with open(config_path, 'r') as f:
        config = json.load(f)
    print("✅ Configuration loaded")
    print(f"Training config: {config['training_config']}")
except Exception as e:
    print(f"⚠️  Could not load config: {e}")
    # Fallback configuration
    config = {
        'training_config': {
            'device': 'cuda' if torch.cuda.is_available() else 'cpu',
            'mixed_precision': True,
            'num_workers': 2,
            'batch_size': 256,
            'games_per_iteration': 50,
            'self_play_iterations': 20,
            'mcts_simulations': 200,
            'supervised_epochs': 10,
            'evaluation_frequency': 5,
            'save_frequency': 5
        }
    }
    print("✅ Using fallback configuration")

# ============================================================================
# CELL 3: Import AI Components
# ============================================================================

try:
    from ai_neural_network import ArceusNeuralNetwork, ArceusNeuralConfig
    from ai_self_play_trainer import ArceusTrainer, TrainingConfig
    from ai_training_pipeline import TrainingPipeline, PipelineConfig
    print("✅ All AI components imported successfully")
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure your dataset is properly uploaded and selected as input")
    raise

# ============================================================================
# CELL 4: Create Training Configuration
# ============================================================================

# Create optimized training configuration for Kaggle
training_config = PipelineConfig()

# Apply Kaggle optimizations
training_config.device = config['training_config']['device']
training_config.mixed_precision = config['training_config']['mixed_precision']
training_config.num_workers = config['training_config']['num_workers']
training_config.batch_size = config['training_config']['batch_size']
training_config.games_per_iteration = config['training_config']['games_per_iteration']
training_config.self_play_iterations = config['training_config']['self_play_iterations']
training_config.mcts_simulations = config['training_config']['mcts_simulations']

# Set paths for Kaggle environment
training_config.project_root = '/kaggle/working/outputs'
training_config.experiment_name = f"arceus_kaggle_session_{int(time.time())}"

# Enable features for Kaggle
training_config.enable_data_preparation = False  # Skip to save time
training_config.enable_supervised_pretraining = False  # Skip to save time
training_config.enable_self_play_training = True
training_config.enable_fine_tuning = True
training_config.enable_evaluation = True

print("✅ Training configuration created for Kaggle")
print(f"   Device: {training_config.device}")
print(f"   Batch size: {training_config.batch_size}")
print(f"   Games per iteration: {training_config.games_per_iteration}")
print(f"   Self-play iterations: {training_config.self_play_iterations}")
print(f"   MCTS simulations: {training_config.mcts_simulations}")

# ============================================================================
# CELL 5: Initialize Training Pipeline
# ============================================================================

print("🚀 Initializing Arceus training pipeline...")

# Create training pipeline
pipeline = TrainingPipeline(training_config)

# Setup directories
pipeline.setup_directories()
print("✅ Training pipeline initialized")

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/kaggle/working/logs/training.log'),
        logging.StreamHandler()
    ]
)

print("✅ Logging configured")

# ============================================================================
# CELL 6: Training Session with Time Management
# ============================================================================

print("🎯 Starting training session...")
print("⏰ Kaggle session time limit: 30 minutes")

# Time management for Kaggle
session_start = time.time()
session_limit = 1800  # 30 minutes in seconds
checkpoint_interval = 300  # 5 minutes

# Training statistics
training_stats = {
    'start_time': session_start,
    'iterations_completed': 0,
    'games_played': 0,
    'checkpoints_saved': 0,
    'errors_encountered': 0
}

try:
    last_checkpoint = time.time()

    print(f"🏁 Starting {training_config.self_play_iterations} training iterations...")

    for iteration in range(training_config.self_play_iterations):
        current_time = time.time()
        elapsed = current_time - session_start

        # Check if we need to stop soon (5 minutes before limit)
        if elapsed > session_limit - 300:
            print(f"⏰ Approaching time limit ({elapsed/60:.1f} minutes), stopping gracefully...")
            break

        print(f"\n📈 Training iteration {iteration + 1}/{training_config.self_play_iterations}")
        print(f"⏱️  Elapsed time: {elapsed/60:.1f} minutes")

        try:
            # Run self-play training iteration
            print("🎮 Running self-play training...")
            pipeline.run_self_play_training()

            # Update statistics
            training_stats['iterations_completed'] = iteration + 1
            training_stats['games_played'] += training_config.games_per_iteration

            print(f"✅ Iteration {iteration + 1} completed")
            print(f"   Games played this iteration: {training_config.games_per_iteration}")
            print(f"   Total games played: {training_stats['games_played']}")

            # Checkpoint if needed
            if current_time - last_checkpoint > checkpoint_interval:
                print("💾 Saving checkpoint...")
                try:
                    pipeline.save_training_history()
                    pipeline.save_final_model()
                    training_stats['checkpoints_saved'] += 1
                    last_checkpoint = current_time
                    print("✅ Checkpoint saved")
                except Exception as e:
                    print(f"⚠️  Checkpoint save failed: {e}")
                    training_stats['errors_encountered'] += 1

            # Show remaining time
            remaining = session_limit - elapsed
            print(f"⏳ Remaining time: {remaining/60:.1f} minutes")

        except Exception as e:
            print(f"❌ Error in iteration {iteration + 1}: {e}")
            training_stats['errors_encountered'] += 1

            # Continue training unless too many errors
            if training_stats['errors_encountered'] >= 3:
                print("🛑 Too many errors, stopping training")
                break

    print("🎉 Training session completed!")

except KeyboardInterrupt:
    print("🛑 Training interrupted by user")
except Exception as e:
    print(f"❌ Training failed with error: {e}")
    import traceback
    traceback.print_exc()
finally:
    # Always save final state
    print("💾 Saving final training state...")
    try:
        pipeline.save_training_history()
        pipeline.save_final_model()

        # Save training statistics
        with open('/kaggle/working/outputs/training_statistics.json', 'w') as f:
            json.dump(training_stats, f, indent=2)

        print("✅ Final state saved")
    except Exception as e:
        print(f"⚠️  Could not save final state: {e}")

# ============================================================================
# CELL 7: Generate Final Report
# ============================================================================

print("📊 Generating training report...")

# Calculate final statistics
total_time = time.time() - session_start
training_stats['total_time'] = total_time
training_stats['end_time'] = time.time()

try:
    # Get pipeline statistics
    pipeline_stats = pipeline.get_training_statistics()

    print("\n" + "=" * 60)
    print("📈 TRAINING SESSION SUMMARY")
    print("=" * 60)

    print(f"⏱️  Total training time: {total_time/60:.1f} minutes")
    print(f"🔄 Iterations completed: {training_stats['iterations_completed']}")
    print(f"🎮 Games played: {training_stats['games_played']}")
    print(f"💾 Checkpoints saved: {training_stats['checkpoints_saved']}")
    print(f"❌ Errors encountered: {training_stats['errors_encountered']}")

    if pipeline_stats:
        print(f"\n📊 Pipeline Statistics:")
        for key, value in pipeline_stats.items():
            print(f"   {key}: {value}")

    # List output files
    output_dir = Path('/kaggle/working/outputs')
    if output_dir.exists():
        print(f"\n📁 Output files created:")
        for file_path in output_dir.rglob('*'):
            if file_path.is_file():
                size_mb = file_path.stat().st_size / (1024 * 1024)
                print(f"   {file_path.name} ({size_mb:.1f} MB)")

    print(f"\n🎯 Training Results:")
    if training_stats['iterations_completed'] > 0:
        print(f"   ✅ Successfully completed {training_stats['iterations_completed']} iterations")
        print(f"   ✅ Generated {training_stats['games_played']} training games")
        print(f"   ✅ Saved {training_stats['checkpoints_saved']} checkpoints")
        print(f"   📈 Average time per iteration: {total_time/training_stats['iterations_completed']:.1f} seconds")
    else:
        print("   ⚠️  No iterations completed - check for errors above")

    print(f"\n📥 Next Steps:")
    print("   1. Download all files from /kaggle/working/outputs")
    print("   2. Save them for the next training session")
    print("   3. Use the resume notebook to continue training")
    print("   4. Upload the outputs as a new dataset for session 2")

    print("\n✅ Training session completed successfully!")
    print("=" * 60)

except Exception as e:
    print(f"⚠️  Could not generate complete report: {e}")
    print("Check /kaggle/working/outputs for available files")

# ============================================================================
# CELL 8: File Download Instructions
# ============================================================================

print("📥 DOWNLOAD INSTRUCTIONS")
print("=" * 40)
print("1. In Kaggle, go to the 'Output' tab on the right")
print("2. Click 'Download' to get all training files")
print("3. Save the downloaded files for the next session")
print("4. For session 2, upload these files as a new dataset")
print("5. Use the resume notebook to continue training")
print("\n🔄 Repeat this process for 10-15 sessions to get a strong AI!")
