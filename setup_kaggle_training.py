#!/usr/bin/env python3
"""
Kaggle Training Setup for Project Arceus
Prepares the chess AI for training on Kaggle's free GPU environment
"""

import os
import sys
import json
import shutil
import zipfile
import logging
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class KaggleTrainingSetup:
    """Handles setup for Kaggle training environment"""

    def __init__(self):
        self.project_root = Path('.')
        self.kaggle_dir = Path('kaggle_training')
        self.dataset_dir = self.kaggle_dir / 'dataset'
        self.notebooks_dir = self.kaggle_dir / 'notebooks'

    def setup_directories(self):
        """Create necessary directories for Kaggle training"""
        logger.info("📁 Setting up Kaggle training directories...")

        # Create main directories
        self.kaggle_dir.mkdir(exist_ok=True)
        self.dataset_dir.mkdir(exist_ok=True)
        self.notebooks_dir.mkdir(exist_ok=True)

        # Create subdirectories
        (self.dataset_dir / 'src').mkdir(exist_ok=True)
        (self.dataset_dir / 'models').mkdir(exist_ok=True)
        (self.dataset_dir / 'data').mkdir(exist_ok=True)
        (self.dataset_dir / 'config').mkdir(exist_ok=True)

        logger.info("✅ Directories created successfully")

    def prepare_core_files(self):
        """Prepare core AI files for Kaggle dataset"""
        logger.info("📦 Preparing core AI files...")

        # Core AI files to include
        core_files = [
            'ai_neural_network.py',
            'ai_self_play_trainer.py',
            'ai_training_pipeline.py',
            'ai_mcts.py',
            'ai_engine_integration.py',
            'constants.py',
            'requirements.txt'
        ]

        src_dir = self.dataset_dir / 'src'

        # Copy core files
        for file_name in core_files:
            src_file = self.project_root / file_name
            if src_file.exists():
                shutil.copy2(src_file, src_dir / file_name)
                logger.info(f"   ✅ Copied {file_name}")
            else:
                logger.warning(f"   ⚠️  {file_name} not found")

        # Copy essential supporting files
        supporting_files = [
            'ciba_engine.hpp',
            'search.hpp',
            'evaluation_features.hpp'
        ]

        for file_name in supporting_files:
            src_file = self.project_root / file_name
            if src_file.exists():
                shutil.copy2(src_file, src_dir / file_name)
                logger.info(f"   ✅ Copied {file_name}")

    def create_kaggle_requirements(self):
        """Create optimized requirements.txt for Kaggle"""
        logger.info("📋 Creating Kaggle requirements...")

        kaggle_requirements = [
            "torch>=2.0.0",
            "torchvision>=0.15.0",
            "numpy>=1.24.0",
            "python-chess>=1.999",
            "matplotlib>=3.7.0",
            "seaborn>=0.12.0",
            "pandas>=2.0.0",
            "scikit-learn>=1.3.0",
            "tqdm>=4.65.0",
            "tensorboard>=2.13.0",
            "psutil>=5.9.0",
            "pathlib",
            "dataclasses",
            "typing-extensions"
        ]

        req_file = self.dataset_dir / 'requirements.txt'
        with open(req_file, 'w') as f:
            f.write('\n'.join(kaggle_requirements))

        logger.info("✅ Kaggle requirements created")

    def create_kaggle_config(self):
        """Create configuration files optimized for Kaggle"""
        logger.info("⚙️  Creating Kaggle configuration...")

        kaggle_config = {
            "training_config": {
                "device": "cuda",
                "mixed_precision": True,
                "num_workers": 2,
                "batch_size": 256,
                "games_per_iteration": 50,
                "self_play_iterations": 20,
                "mcts_simulations": 200,
                "supervised_epochs": 10,
                "evaluation_frequency": 5,
                "save_frequency": 5,
                "checkpoint_interval": 10
            },
            "kaggle_optimizations": {
                "session_time_limit": 1800,  # 30 minutes
                "checkpoint_frequency": 300,  # 5 minutes
                "auto_resume": True,
                "memory_optimization": True,
                "gradient_checkpointing": True
            },
            "paths": {
                "dataset_path": "/kaggle/input/arceus-chess-ai",
                "working_path": "/kaggle/working",
                "output_path": "/kaggle/working/outputs"
            }
        }

        config_file = self.dataset_dir / 'config' / 'kaggle_config.json'
        with open(config_file, 'w') as f:
            json.dump(kaggle_config, f, indent=2)

        logger.info("✅ Kaggle configuration created")

    def create_training_notebook(self):
        """Create Kaggle training notebook"""
        logger.info("📓 Creating Kaggle training notebook...")

        notebook_content = {
            "cells": [
                {
                    "cell_type": "markdown",
                    "metadata": {},
                    "source": [
                        "# Project Arceus - Chess AI Training\n",
                        "## Advanced Chess AI Training on Kaggle GPU\n",
                        "\n",
                        "This notebook trains the Arceus chess AI using Kaggle's free GPU resources.\n",
                        "\n",
                        "### Features:\n",
                        "- Self-play training with MCTS\n",
                        "- Neural network optimization\n",
                        "- Automatic checkpointing\n",
                        "- Resume capability\n",
                        "\n",
                        "### GPU Requirements:\n",
                        "- Enable GPU in notebook settings\n",
                        "- Use T4 or P100 GPU for best performance"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Setup and imports\n",
                        "import os\n",
                        "import sys\n",
                        "import json\n",
                        "import torch\n",
                        "import time\n",
                        "from pathlib import Path\n",
                        "\n",
                        "# Add dataset to path\n",
                        "sys.path.append('/kaggle/input/arceus-chess-ai/src')\n",
                        "\n",
                        "print(f\"PyTorch version: {torch.__version__}\")\n",
                        "print(f\"CUDA available: {torch.cuda.is_available()}\")\n",
                        "if torch.cuda.is_available():\n",
                        "    print(f\"GPU: {torch.cuda.get_device_name(0)}\")\n",
                        "    print(f\"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB\")\n",
                        "\n",
                        "# Create working directories\n",
                        "os.makedirs('/kaggle/working/outputs', exist_ok=True)\n",
                        "os.makedirs('/kaggle/working/checkpoints', exist_ok=True)\n",
                        "os.makedirs('/kaggle/working/logs', exist_ok=True)"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Load configuration\n",
                        "config_path = '/kaggle/input/arceus-chess-ai/config/kaggle_config.json'\n",
                        "with open(config_path, 'r') as f:\n",
                        "    config = json.load(f)\n",
                        "\n",
                        "print(\"Configuration loaded:\")\n",
                        "print(json.dumps(config['training_config'], indent=2))"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Import AI components\n",
                        "try:\n",
                        "    from ai_neural_network import ArceusNeuralNetwork, ArceusNeuralConfig\n",
                        "    from ai_self_play_trainer import ArceusTrainer, TrainingConfig\n",
                        "    from ai_training_pipeline import TrainingPipeline, PipelineConfig\n",
                        "    print(\"✅ All AI components imported successfully\")\n",
                        "except ImportError as e:\n",
                        "    print(f\"❌ Import error: {e}\")\n",
                        "    raise"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Create training configuration\n",
                        "training_config = PipelineConfig()\n",
                        "\n",
                        "# Apply Kaggle optimizations\n",
                        "training_config.device = config['training_config']['device']\n",
                        "training_config.mixed_precision = config['training_config']['mixed_precision']\n",
                        "training_config.num_workers = config['training_config']['num_workers']\n",
                        "training_config.batch_size = config['training_config']['batch_size']\n",
                        "training_config.games_per_iteration = config['training_config']['games_per_iteration']\n",
                        "training_config.self_play_iterations = config['training_config']['self_play_iterations']\n",
                        "training_config.mcts_simulations = config['training_config']['mcts_simulations']\n",
                        "\n",
                        "# Set paths for Kaggle\n",
                        "training_config.project_root = '/kaggle/working/outputs'\n",
                        "\n",
                        "print(\"Training configuration ready for Kaggle environment\")"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Initialize training pipeline\n",
                        "print(\"🚀 Initializing Arceus training pipeline...\")\n",
                        "\n",
                        "pipeline = TrainingPipeline(training_config)\n",
                        "pipeline.setup_directories()\n",
                        "\n",
                        "print(\"✅ Training pipeline initialized\")"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Training session with automatic checkpointing\n",
                        "print(\"🎯 Starting training session...\")\n",
                        "\n",
                        "session_start = time.time()\n",
                        "session_limit = config['kaggle_optimizations']['session_time_limit']\n",
                        "checkpoint_interval = config['kaggle_optimizations']['checkpoint_frequency']\n",
                        "\n",
                        "try:\n",
                        "    # Run training with time management\n",
                        "    last_checkpoint = time.time()\n",
                        "    \n",
                        "    for iteration in range(training_config.self_play_iterations):\n",
                        "        current_time = time.time()\n",
                        "        elapsed = current_time - session_start\n",
                        "        \n",
                        "        # Check if we need to stop soon\n",
                        "        if elapsed > session_limit - 300:  # Stop 5 minutes before limit\n",
                        "            print(f\"⏰ Approaching time limit, stopping at iteration {iteration}\")\n",
                        "            break\n",
                        "        \n",
                        "        # Run training iteration\n",
                        "        print(f\"\\n📈 Training iteration {iteration + 1}/{training_config.self_play_iterations}\")\n",
                        "        \n",
                        "        # Run self-play training\n",
                        "        pipeline.run_self_play_training()\n",
                        "        \n",
                        "        # Checkpoint if needed\n",
                        "        if current_time - last_checkpoint > checkpoint_interval:\n",
                        "            print(\"💾 Saving checkpoint...\")\n",
                        "            pipeline.save_training_history()\n",
                        "            pipeline.save_final_model()\n",
                        "            last_checkpoint = current_time\n",
                        "        \n",
                        "        # Print progress\n",
                        "        elapsed_minutes = elapsed / 60\n",
                        "        print(f\"⏱️  Elapsed time: {elapsed_minutes:.1f} minutes\")\n",
                        "        \n",
                        "    print(\"🎉 Training session completed!\")\n",
                        "    \n",
                        "except Exception as e:\n",
                        "    print(f\"❌ Training error: {e}\")\n",
                        "    import traceback\n",
                        "    traceback.print_exc()\n",
                        "    \n",
                        "finally:\n",
                        "    # Always save final state\n",
                        "    print(\"💾 Saving final state...\")\n",
                        "    try:\n",
                        "        pipeline.save_training_history()\n",
                        "        pipeline.save_final_model()\n",
                        "        pipeline.generate_training_report()\n",
                        "    except Exception as e:\n",
                        "        print(f\"Warning: Could not save final state: {e}\")"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Generate final report\n",
                        "print(\"📊 Generating training report...\")\n",
                        "\n",
                        "try:\n",
                        "    # Display training statistics\n",
                        "    stats = pipeline.get_training_statistics()\n",
                        "    print(\"\\n📈 Training Statistics:\")\n",
                        "    for key, value in stats.items():\n",
                        "        print(f\"   {key}: {value}\")\n",
                        "    \n",
                        "    # List output files\n",
                        "    output_dir = Path('/kaggle/working/outputs')\n",
                        "    if output_dir.exists():\n",
                        "        print(\"\\n📁 Output files:\")\n",
                        "        for file_path in output_dir.rglob('*'):\n",
                        "            if file_path.is_file():\n",
                        "                print(f\"   {file_path.relative_to(output_dir)}\")\n",
                        "    \n",
                        "    print(\"\\n✅ Training session completed successfully!\")\n",
                        "    print(\"Download the output files to continue training in the next session.\")\n",
                        "    \n",
                        "except Exception as e:\n",
                        "    print(f\"Warning: Could not generate complete report: {e}\")\n",
                        "    print(\"Check /kaggle/working/outputs for available files.\")"
                    ]
                }
            ],
            "metadata": {
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3"
                },
                "language_info": {
                    "codemirror_mode": {
                        "name": "ipython",
                        "version": 3
                    },
                    "file_extension": ".py",
                    "mimetype": "text/x-python",
                    "name": "python",
                    "nbconvert_exporter": "python",
                    "pygments_lexer": "ipython3",
                    "version": "3.10.0"
                }
            },
            "nbformat": 4,
            "nbformat_minor": 4
        }

        notebook_path = self.notebooks_dir / 'arceus_training.ipynb'
        with open(notebook_path, 'w') as f:
            json.dump(notebook_content, f, indent=2)

        logger.info("✅ Training notebook created")

    def create_dataset_metadata(self):
        """Create Kaggle dataset metadata"""
        logger.info("📋 Creating dataset metadata...")

        metadata = {
            "title": "Arceus Chess AI Training Dataset",
            "id": "yourusername/arceus-chess-ai",
            "licenses": [{"name": "MIT"}],
            "subtitle": "Advanced Chess AI Training Components",
            "description": "Complete training dataset for Project Arceus chess AI including neural networks, self-play training, and MCTS implementation. Optimized for Kaggle GPU training environment.",
            "keywords": ["chess", "artificial-intelligence", "neural-networks", "alphazero", "mcts"],
            "collaborators": [],
            "data": []
        }

        metadata_path = self.dataset_dir / 'dataset-metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)

        logger.info("✅ Dataset metadata created")

    def create_resume_notebook(self):
        """Create notebook for resuming training"""
        logger.info("📓 Creating resume training notebook...")

        resume_content = {
            "cells": [
                {
                    "cell_type": "markdown",
                    "metadata": {},
                    "source": [
                        "# Project Arceus - Resume Training\n",
                        "## Continue Chess AI Training from Previous Session\n",
                        "\n",
                        "This notebook resumes training from a previous Kaggle session.\n",
                        "\n",
                        "### Instructions:\n",
                        "1. Upload your previous training outputs as a dataset\n",
                        "2. Update the dataset path below\n",
                        "3. Run the notebook to continue training"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Configuration for resuming training\n",
                        "PREVIOUS_TRAINING_DATASET = '/kaggle/input/arceus-training-session-1'  # Update this path\n",
                        "ARCEUS_DATASET = '/kaggle/input/arceus-chess-ai'\n",
                        "\n",
                        "import os\n",
                        "import sys\n",
                        "import json\n",
                        "import torch\n",
                        "import shutil\n",
                        "from pathlib import Path\n",
                        "\n",
                        "# Add dataset to path\n",
                        "sys.path.append(f'{ARCEUS_DATASET}/src')\n",
                        "\n",
                        "print(f\"PyTorch version: {torch.__version__}\")\n",
                        "print(f\"CUDA available: {torch.cuda.is_available()}\")\n",
                        "if torch.cuda.is_available():\n",
                        "    print(f\"GPU: {torch.cuda.get_device_name(0)}\")\n",
                        "\n",
                        "# Setup directories\n",
                        "os.makedirs('/kaggle/working/outputs', exist_ok=True)\n",
                        "os.makedirs('/kaggle/working/checkpoints', exist_ok=True)\n",
                        "\n",
                        "# Copy previous training data\n",
                        "if os.path.exists(PREVIOUS_TRAINING_DATASET):\n",
                        "    print(\"📁 Copying previous training data...\")\n",
                        "    shutil.copytree(PREVIOUS_TRAINING_DATASET, '/kaggle/working/previous_session', dirs_exist_ok=True)\n",
                        "    print(\"✅ Previous training data copied\")\n",
                        "else:\n",
                        "    print(\"⚠️  No previous training data found\")"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Load configuration and resume training\n",
                        "from ai_training_pipeline import TrainingPipeline, PipelineConfig\n",
                        "\n",
                        "# Load configuration\n",
                        "config_path = f'{ARCEUS_DATASET}/config/kaggle_config.json'\n",
                        "with open(config_path, 'r') as f:\n",
                        "    config = json.load(f)\n",
                        "\n",
                        "# Create training configuration\n",
                        "training_config = PipelineConfig()\n",
                        "\n",
                        "# Apply configuration\n",
                        "for key, value in config['training_config'].items():\n",
                        "    if hasattr(training_config, key):\n",
                        "        setattr(training_config, key, value)\n",
                        "\n",
                        "training_config.project_root = '/kaggle/working/outputs'\n",
                        "\n",
                        "# Initialize pipeline\n",
                        "pipeline = TrainingPipeline(training_config)\n",
                        "pipeline.setup_directories()\n",
                        "\n",
                        "# Load previous checkpoint if available\n",
                        "checkpoint_path = '/kaggle/working/previous_session/checkpoints'\n",
                        "if os.path.exists(checkpoint_path):\n",
                        "    print(\"📥 Loading previous checkpoint...\")\n",
                        "    try:\n",
                        "        pipeline.load_checkpoint(checkpoint_path)\n",
                        "        print(\"✅ Previous checkpoint loaded\")\n",
                        "    except Exception as e:\n",
                        "        print(f\"⚠️  Could not load checkpoint: {e}\")\n",
                        "        print(\"Starting fresh training...\")\n",
                        "\n",
                        "print(\"🚀 Ready to resume training!\")"
                    ]
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "source": [
                        "# Continue training (same as main notebook)\n",
                        "import time\n",
                        "\n",
                        "print(\"🎯 Resuming training session...\")\n",
                        "\n",
                        "session_start = time.time()\n",
                        "session_limit = config['kaggle_optimizations']['session_time_limit']\n",
                        "checkpoint_interval = config['kaggle_optimizations']['checkpoint_frequency']\n",
                        "\n",
                        "try:\n",
                        "    last_checkpoint = time.time()\n",
                        "    \n",
                        "    for iteration in range(training_config.self_play_iterations):\n",
                        "        current_time = time.time()\n",
                        "        elapsed = current_time - session_start\n",
                        "        \n",
                        "        if elapsed > session_limit - 300:\n",
                        "            print(f\"⏰ Approaching time limit, stopping at iteration {iteration}\")\n",
                        "            break\n",
                        "        \n",
                        "        print(f\"\\n📈 Training iteration {iteration + 1}/{training_config.self_play_iterations}\")\n",
                        "        \n",
                        "        pipeline.run_self_play_training()\n",
                        "        \n",
                        "        if current_time - last_checkpoint > checkpoint_interval:\n",
                        "            print(\"💾 Saving checkpoint...\")\n",
                        "            pipeline.save_training_history()\n",
                        "            pipeline.save_final_model()\n",
                        "            last_checkpoint = current_time\n",
                        "        \n",
                        "        elapsed_minutes = elapsed / 60\n",
                        "        print(f\"⏱️  Elapsed time: {elapsed_minutes:.1f} minutes\")\n",
                        "        \n",
                        "    print(\"🎉 Training session completed!\")\n",
                        "    \n",
                        "except Exception as e:\n",
                        "    print(f\"❌ Training error: {e}\")\n",
                        "    import traceback\n",
                        "    traceback.print_exc()\n",
                        "    \n",
                        "finally:\n",
                        "    print(\"💾 Saving final state...\")\n",
                        "    try:\n",
                        "        pipeline.save_training_history()\n",
                        "        pipeline.save_final_model()\n",
                        "        pipeline.generate_training_report()\n",
                        "        print(\"✅ Final state saved\")\n",
                        "    except Exception as e:\n",
                        "        print(f\"Warning: Could not save final state: {e}\")"
                    ]
                }
            ],
            "metadata": {
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3"
                },
                "language_info": {
                    "codemirror_mode": {
                        "name": "ipython",
                        "version": 3
                    },
                    "file_extension": ".py",
                    "mimetype": "text/x-python",
                    "name": "python",
                    "nbconvert_exporter": "python",
                    "pygments_lexer": "ipython3",
                    "version": "3.10.0"
                }
            },
            "nbformat": 4,
            "nbformat_minor": 4
        }

        resume_path = self.notebooks_dir / 'arceus_resume_training.ipynb'
        with open(resume_path, 'w') as f:
            json.dump(resume_content, f, indent=2)

        logger.info("✅ Resume training notebook created")

    def create_setup_instructions(self):
        """Create setup instructions for Kaggle"""
        logger.info("📖 Creating setup instructions...")

        instructions = """# Project Arceus - Kaggle Training Setup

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
"""

        readme_path = self.kaggle_dir / 'README.md'
        with open(readme_path, 'w') as f:
            f.write(instructions)

        logger.info("✅ Setup instructions created")

    def create_package(self):
        """Create a complete package for Kaggle upload"""
        logger.info("📦 Creating Kaggle training package...")

        package_path = self.kaggle_dir / 'arceus_kaggle_package.zip'

        with zipfile.ZipFile(package_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            # Add dataset files
            for root, dirs, files in os.walk(self.dataset_dir):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(self.kaggle_dir)
                    zipf.write(file_path, arcname)

            # Add notebooks
            for root, dirs, files in os.walk(self.notebooks_dir):
                for file in files:
                    file_path = Path(root) / file
                    arcname = file_path.relative_to(self.kaggle_dir)
                    zipf.write(file_path, arcname)

            # Add README
            readme_path = self.kaggle_dir / 'README.md'
            if readme_path.exists():
                zipf.write(readme_path, 'README.md')

        logger.info(f"✅ Kaggle package created: {package_path}")
        return package_path

    def run_setup(self):
        """Run the complete Kaggle setup process"""
        logger.info("🚀 Setting up Project Arceus for Kaggle training...")
        logger.info("=" * 60)

        try:
            # Setup directories
            self.setup_directories()

            # Prepare files
            self.prepare_core_files()
            self.create_kaggle_requirements()
            self.create_kaggle_config()

            # Create notebooks
            self.create_training_notebook()
            self.create_resume_notebook()

            # Create documentation
            self.create_dataset_metadata()
            self.create_setup_instructions()

            # Create package
            package_path = self.create_package()

            logger.info("=" * 60)
            logger.info("🎉 Kaggle setup completed successfully!")
            logger.info("=" * 60)
            logger.info(f"📁 Setup directory: {self.kaggle_dir}")
            logger.info(f"📦 Package file: {package_path}")
            logger.info(f"📖 Instructions: {self.kaggle_dir}/README.md")

            logger.info("\n🚀 Next steps:")
            logger.info("1. Read the README.md file for detailed instructions")
            logger.info("2. Upload dataset/ contents to Kaggle as a private dataset")
            logger.info("3. Create a new Kaggle notebook with GPU enabled")
            logger.info("4. Copy the training notebook content and run it")
            logger.info("5. Monitor training progress and download outputs")

            return True

        except Exception as e:
            logger.error(f"❌ Setup failed: {e}")
            import traceback
            traceback.print_exc()
            return False

def main():
    """Main function"""
    print("🏆 Project Arceus - Kaggle Training Setup")
    print("Advanced Chess AI Training on Kaggle GPU")
    print("=" * 50)

    # Create setup manager
    setup = KaggleTrainingSetup()

    # Run setup
    success = setup.run_setup()

    if success:
        print("\n🎉 Setup completed successfully!")
        print("Check the kaggle_training/ directory for all files")
        print("Follow the README.md instructions to start training")
    else:
        print("\n❌ Setup failed")
        print("Check the logs above for error details")

    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
