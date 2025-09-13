# Project Arceus - Kaggle Training Setup

## Overview
This guide helps you set up Project Arceus for training on Kaggle's free GPU environment.

## Prerequisites
- Kaggle account with phone verification
- Basic familiarity with Kaggle notebooks

## Setup Steps

### 1. Create Dataset
1. Navigate to Kaggle Datasets
2. Click "New Dataset"
3. Upload the contents of the `kaggle_training/dataset/` directory
4. Set title: "Arceus Chess AI Training Dataset"
5. Set visibility to "Private" (recommended)
6. Click "Create"

### 2. Create Training Notebook
1. Go to Kaggle Notebooks
2. Click "New Notebook"
3. Enable GPU in settings (T4 or P100)
4. Add your dataset as input
5. Copy the contents of `arceus_training.ipynb`
6. Run the notebook

### 3. Training Sessions
- Each session runs for up to 30 minutes
- Automatic checkpointing every 5 minutes
- Download outputs after each session
- Use resume notebook for continuing training

## Training Strategy

### Session 1-2: Foundation Training
- Neural network initialization
- Basic self-play training
- Establish baseline performance

### Session 3-5: Self-Play Training
- Extended self-play games
- MCTS optimization
- Policy and value network training

### Session 6-8: Fine-tuning
- Hyperparameter optimization
- Advanced training techniques
- Performance evaluation

### Session 9-10: Evaluation
- Strength testing
- Final model optimization
- Performance benchmarking

## Tips for Success

### Memory Management
- Use batch size 256 for T4 GPU
- Use batch size 512 for P100 GPU
- Enable mixed precision training

### Time Management
- Sessions auto-stop at 25 minutes
- Download outputs immediately
- Use resume notebook for continuation

### Monitoring
- Watch memory usage
- Monitor training loss
- Check GPU utilization

## Expected Results
- Training time: 10-15 sessions
- Final strength: 2000-2500 ELO
- Total GPU time: 5-7 hours

## Troubleshooting

### Common Issues
1. **Out of Memory**: Reduce batch size
2. **Slow Training**: Check GPU is enabled
3. **Import Errors**: Verify dataset upload
4. **Resume Issues**: Check checkpoint files

### Support
- Check training logs in outputs
- Review error messages carefully
- Ensure all files are uploaded correctly

## File Structure
```
kaggle_training/
├── dataset/
│   ├── src/           # AI source code
│   ├── config/        # Configuration files
│   ├── requirements.txt
│   └── dataset-metadata.json
├── notebooks/
│   ├── arceus_training.ipynb
│   └── arceus_resume_training.ipynb
└── README.md
```

## Next Steps
1. Upload dataset to Kaggle
2. Create training notebook
3. Start first training session
4. Monitor progress and adjust as needed

Good luck with your AI training! 🚀
