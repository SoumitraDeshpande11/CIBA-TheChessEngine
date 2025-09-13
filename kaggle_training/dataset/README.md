# Arceus Chess AI Training Dataset

This dataset contains all the components needed to train the Arceus chess AI on Kaggle's GPU environment.

## Dataset Contents

### `/src/` - Core AI Components
- `ai_neural_network.py` - Neural network architecture (44M parameters)
- `ai_self_play_trainer.py` - Self-play training system
- `ai_training_pipeline.py` - Complete training orchestration
- `ai_mcts.py` - Monte Carlo Tree Search implementation
- `ai_engine_integration.py` - Engine integration utilities
- `constants.py` - Configuration constants
- `requirements.txt` - Python dependencies
- `*.hpp` - C++ header files for optimization

### `/config/` - Configuration Files
- `kaggle_config.json` - Optimized settings for Kaggle training

### `/models/` - Model Storage
- Empty folder where trained models will be saved
- `.gitkeep` - Placeholder file (can be deleted after training starts)

### `/data/` - Training Data
- Empty folder where training data will be generated
- `.gitkeep` - Placeholder file (can be deleted after training starts)

## Usage Instructions

1. **Create Kaggle Notebook** with GPU enabled (T4 or P100)
2. **Add this dataset** as input to your notebook
3. **Copy training script** from the main repository
4. **Run training** - models and data will be generated automatically
5. **Download outputs** after each session to continue training

## Training Configuration

The dataset is optimized for Kaggle's 30-minute GPU sessions:
- **Batch Size**: 256 (T4) / 512 (P100)
- **Games per Iteration**: 50
- **MCTS Simulations**: 200
- **Self-play Iterations**: 20 per session
- **Automatic Checkpointing**: Every 5 minutes

## Expected Results

- **Session 1-2**: Foundation training, basic chess rules
- **Session 3-5**: Tactical improvements, better moves
- **Session 6-10**: Strategic play, opening knowledge
- **Session 10+**: Strong chess AI (2000-2500 ELO)

## Technical Specifications

- **Neural Network**: 44.3M parameters
- **Architecture**: Dual-head (value + policy networks)
- **Training Method**: Self-play with MCTS
- **Memory Usage**: ~2GB GPU memory
- **Training Speed**: ~50 games per iteration

## Support

For issues or questions:
1. Check the training logs in `/kaggle/working/logs/`
2. Review error messages in notebook output
3. Ensure GPU is enabled in notebook settings
4. Verify all dataset files are properly uploaded

## License

This dataset is part of Project Arceus and is provided for educational and research purposes.