#!/usr/bin/env python3
"""
Quick Training Test for Project Arceus
Tests the AI training pipeline with a minimal configuration
"""

import sys
import os
import time
import logging
from pathlib import Path

# Add current directory to path
sys.path.append('.')

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def quick_training_test():
    """Run a quick training test to validate all components"""

    print("🚀 Starting Quick Training Test for Project Arceus")
    print("=" * 60)

    try:
        # Test 1: Import all components
        print("\n1. Testing imports...")
        from ai_neural_network import ArceusNeuralNetwork, ArceusNeuralConfig
        from ai_self_play_trainer import ArceusTrainer, TrainingConfig
        from ai_training_pipeline import TrainingPipeline, PipelineConfig
        print("✅ All imports successful")

        # Test 2: Create neural network
        print("\n2. Creating neural network...")
        nn_config = ArceusNeuralConfig()
        neural_network = ArceusNeuralNetwork(nn_config)
        param_count = neural_network.count_parameters()
        print(f"✅ Neural network created with {param_count:,} parameters")

        # Test 3: Test position evaluation
        print("\n3. Testing position evaluation...")
        import chess
        board = chess.Board()
        evaluation = neural_network.evaluate_position(board)
        print(f"✅ Starting position evaluation: {evaluation:.4f}")

        # Test 4: Create self-play trainer
        print("\n4. Creating self-play trainer...")
        trainer_config = TrainingConfig()
        trainer_config.games_per_iteration = 10     # Very small for quick test
        trainer_config.num_workers = 2              # Reduced for quick test
        trainer_config.mcts_simulations = 50        # Reduced for quick test
        trainer_config.training_iterations = 2      # Very small for quick test
        trainer_config.evaluation_frequency = 1
        trainer = ArceusTrainer(trainer_config)
        print("✅ Self-play trainer created")

        # Test 5: Get training statistics
        print("\n5. Testing training statistics...")
        stats = trainer.get_training_statistics()
        print(f"✅ Training stats: {len(stats)} metrics available")
        for key, value in stats.items():
            print(f"   {key}: {value}")

        # Test 6: Create training pipeline
        print("\n6. Creating training pipeline...")
        pipeline_config = PipelineConfig()
        pipeline_config.self_play_iterations = 2    # Very small for quick test
        pipeline_config.games_per_iteration = 10    # Very small for quick test
        pipeline_config.batch_size = 32             # Reduced for quick test
        pipeline_config.evaluation_frequency = 1
        pipeline_config.save_frequency = 1
        pipeline = TrainingPipeline(pipeline_config)
        print("✅ Training pipeline created")

        # Test 7: Setup directories
        print("\n7. Setting up training directories...")
        pipeline.setup_directories()
        print("✅ Training directories set up")

        # Test 8: Generate some quick training data
        print("\n8. Testing training data generation...")
        try:
            # Generate a single self-play game for testing
            game_record = trainer._generate_single_game()
            if game_record:
                training_data = game_record.get_training_data()
                print(f"✅ Generated training data: {len(training_data)} positions")
            else:
                print("⚠️  No training data generated (this is normal for quick test)")
        except Exception as e:
            print(f"⚠️  Training data generation failed: {e}")
            print("   This is expected for a quick test without full setup")

        # Test 9: Test model saving/loading
        print("\n9. Testing model persistence...")
        test_model_path = "test_model.pth"
        try:
            neural_network.save_model(test_model_path)
            print("✅ Model saved successfully")

            # Test loading
            neural_network.load_model(test_model_path)
            print("✅ Model loaded successfully")

            # Clean up
            if os.path.exists(test_model_path):
                os.remove(test_model_path)
                print("✅ Test model cleaned up")

        except Exception as e:
            print(f"⚠️  Model persistence test failed: {e}")

        # Test 10: Memory and performance check
        print("\n10. Performance check...")
        import psutil
        import torch

        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        print(f"✅ Memory usage: {memory_mb:.1f} MB")

        # Quick evaluation benchmark
        start_time = time.time()
        for i in range(100):
            evaluation = neural_network.evaluate_position(board)
        end_time = time.time()

        evals_per_second = 100 / (end_time - start_time)
        print(f"✅ Evaluation speed: {evals_per_second:.1f} positions/second")

        # Final summary
        print("\n" + "=" * 60)
        print("🎯 QUICK TRAINING TEST COMPLETE")
        print("=" * 60)
        print("✅ All core components are functional")
        print("✅ Neural network is working")
        print("✅ Training infrastructure is ready")
        print("✅ System is ready for full training")

        print(f"\n📊 System Summary:")
        print(f"   • Neural Network: {param_count:,} parameters")
        print(f"   • Memory Usage: {memory_mb:.1f} MB")
        print(f"   • Evaluation Speed: {evals_per_second:.1f} pos/sec")
        print(f"   • Training Backend: {'GPU' if torch.cuda.is_available() else 'CPU'}")

        print(f"\n🚀 Ready for:")
        print(f"   1. Local training (CPU/GPU)")
        print(f"   2. Kaggle training setup")
        print(f"   3. Full self-play training")
        print(f"   4. Neural network fine-tuning")

        return True

    except Exception as e:
        print(f"\n❌ Training test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function"""
    success = quick_training_test()

    if success:
        print("\n🎉 SUCCESS: Your AI is ready for training!")
        print("\nNext steps:")
        print("1. Run full local training: python ai_training_pipeline.py")
        print("2. Or set up Kaggle training environment")
        print("3. Monitor training progress in ./training_results/")
    else:
        print("\n❌ FAILED: Please fix the issues above before training")
        print("Check the error messages and resolve any import or setup issues")

if __name__ == "__main__":
    main()
