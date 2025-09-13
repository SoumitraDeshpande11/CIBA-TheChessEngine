# Installation Guide - CIBA Chess Engine

This guide provides detailed installation instructions for CIBA - The Chess Engine across different platforms and use cases.

## 📋 System Requirements

### Minimum Requirements
- **OS**: Windows 10, macOS 10.14, or Linux (Ubuntu 18.04+)
- **Python**: 3.8 or higher
- **RAM**: 4 GB
- **Storage**: 2 GB free space
- **CPU**: Multi-core processor recommended

### Recommended Requirements
- **OS**: Windows 11, macOS 12+, or Linux (Ubuntu 20.04+)
- **Python**: 3.9 or higher
- **RAM**: 8 GB or more
- **Storage**: 5 GB free space
- **CPU**: 8+ core processor
- **GPU**: CUDA-compatible GPU (for neural network acceleration)

## 🚀 Quick Installation

### Option 1: Standard Installation
```bash
# Clone the repository
git clone https://github.com/SoumitraDeshpande11/CIBA-TheChessEngine.git
cd CIBA-TheChessEngine

# Install dependencies
pip install -r requirements.txt

# Test the installation
python main.py
```

### Option 2: Development Installation
```bash
# Clone and setup for development
git clone https://github.com/SoumitraDeshpande11/CIBA-TheChessEngine.git
cd CIBA-TheChessEngine

# Create virtual environment
python -m venv ciba-env
source ciba-env/bin/activate  # On Windows: ciba-env\Scripts\activate

# Install all dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Run tests to verify installation
python run_tests.py
```

## 🔧 Detailed Installation Steps

### Step 1: Python Setup

#### Windows
1. Download Python from [python.org](https://www.python.org/downloads/)
2. Run installer and check "Add Python to PATH"
3. Verify installation:
   ```cmd
   python --version
   pip --version
   ```

#### macOS
```bash
# Using Homebrew (recommended)
brew install python

# Or download from python.org
# Verify installation
python3 --version
pip3 --version
```

#### Linux (Ubuntu/Debian)
```bash
# Update package list
sudo apt update

# Install Python and pip
sudo apt install python3 python3-pip python3-venv

# Verify installation
python3 --version
pip3 --version
```

### Step 2: Clone Repository
```bash
# Using HTTPS
git clone https://github.com/SoumitraDeshpande11/CIBA-TheChessEngine.git

# Using SSH (if you have SSH keys set up)
git clone git@github.com:SoumitraDeshpande11/CIBA-TheChessEngine.git

# Navigate to directory
cd CIBA-TheChessEngine
```

### Step 3: Virtual Environment (Recommended)
```bash
# Create virtual environment
python -m venv ciba-env

# Activate virtual environment
# On Windows:
ciba-env\Scripts\activate

# On macOS/Linux:
source ciba-env/bin/activate

# Verify activation (should show (ciba-env) in prompt)
which python
```

### Step 4: Install Dependencies
```bash
# Core dependencies
pip install -r requirements.txt

# For web interface
cd search_tree_visualizer
pip install -r requirements.txt
cd ..

# For development (optional)
pip install -r requirements-dev.txt
```

### Step 5: Verify Installation
```bash
# Basic engine test
python chess_engine.py

# Run comprehensive tests
python run_tests.py

# Test web interface
python run_web_chess_demo.py
```

## 🧠 Neural Network Setup

### CPU-Only Installation
The default installation works with CPU-only neural networks:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

### GPU Acceleration (NVIDIA CUDA)
For GPU acceleration with CUDA:
```bash
# Check CUDA version
nvidia-smi

# Install PyTorch with CUDA support (example for CUDA 11.8)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Verify GPU support
python -c "import torch; print(torch.cuda.is_available())"
```

### AMD GPU Support (ROCm)
For AMD GPUs with ROCm:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm5.4.2
```

## 🌐 Web Interface Setup

### Basic Web Interface
```bash
# Navigate to web interface directory
cd Web-Chess

# Install additional dependencies if needed
pip install flask flask-socketio

# Start web server
python app.py
```

### Search Tree Visualizer
```bash
# Navigate to visualizer directory
cd search_tree_visualizer

# Install dependencies
pip install -r requirements.txt

# Start visualizer server
python start_visualizer.py

# Open browser to http://localhost:8000
```

## 🎮 Chess GUI Integration

### Arena Chess GUI
1. Download Arena from [arena-chess.com](http://www.playwitharena.de/)
2. Install Arena
3. In Arena: Engines → Install New Engine
4. Browse to your CIBA directory
5. Select `ciba_uci.py`
6. Configure engine settings

### ChessBase/Fritz
1. Open ChessBase or Fritz
2. Go to Engine menu
3. Create UCI Engine
4. Point to `python ciba_uci.py`
5. Configure time controls and options

### Scid vs. PC
1. Open Scid vs. PC
2. Tools → Analysis Engines
3. New → Browse to `ciba_uci.py`
4. Set command: `python ciba_uci.py`

## 🐳 Docker Installation (Optional)

### Using Docker
```bash
# Build Docker image
docker build -t ciba-chess-engine .

# Run container
docker run -it -p 8000:8000 ciba-chess-engine

# Run with GPU support (if available)
docker run --gpus all -it -p 8000:8000 ciba-chess-engine
```

### Docker Compose
```bash
# Start all services
docker-compose up

# Start in background
docker-compose up -d

# Stop services
docker-compose down
```

## 🔍 Troubleshooting

### Common Issues

#### Import Errors
```bash
# If you get import errors:
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

#### Permission Errors (Linux/macOS)
```bash
# If you get permission errors:
sudo chown -R $USER:$USER ~/.local/lib/python3.*/site-packages/
```

#### Path Issues (Windows)
```cmd
# Add Python to PATH manually:
set PATH=%PATH%;C:\Python39;C:\Python39\Scripts
```

#### Memory Issues
```bash
# For systems with limited RAM:
export PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512
```

### Performance Issues

#### Slow Engine Performance
1. Check if neural networks are properly configured
2. Verify GPU acceleration is working
3. Adjust search depth and time limits
4. Consider disabling heavy features for testing

#### Web Interface Issues
1. Check if all ports are available (8000, 5000)
2. Verify firewall settings
3. Try different browsers
4. Check browser console for JavaScript errors

### Dependency Conflicts
```bash
# Create clean environment
python -m venv fresh-env
source fresh-env/bin/activate
pip install -r requirements.txt
```

## 📊 Performance Optimization

### CPU Optimization
```bash
# Set CPU affinity (Linux)
taskset -c 0-7 python main.py

# Adjust thread count
export OMP_NUM_THREADS=8
```

### Memory Optimization
```bash
# Adjust Python memory settings
export PYTHONMALLOC=malloc
export MALLOC_ARENA_MAX=2
```

### GPU Optimization
```python
# In your Python code:
import torch
torch.backends.cudnn.benchmark = True
torch.backends.cudnn.deterministic = False
```

## 🧪 Testing Installation

### Quick Tests
```bash
# Test basic functionality
python -c "from chess_engine import ChessEngine; print('Engine loaded successfully')"

# Test UCI interface
echo "uci" | python ciba_uci.py

# Test web interface (should start server)
timeout 10 python run_web_chess_demo.py
```

### Comprehensive Tests
```bash
# Run all tests
python run_tests.py

# Test specific components
python test_basic_engine.py
python test_advanced_features.py
python test_ai_system.py

# Performance benchmarks
python test_engine_strength.py
```

## 📞 Getting Help

If you encounter issues:

1. **Check the logs**: Look for error messages in the console output
2. **Verify dependencies**: Ensure all required packages are installed
3. **Check system requirements**: Verify your system meets minimum requirements
4. **Search existing issues**: Check GitHub issues for similar problems
5. **Create new issue**: If problem persists, create a detailed bug report

### Support Channels
- **GitHub Issues**: [Report bugs and request features](https://github.com/SoumitraDeshpande11/CIBA-TheChessEngine/issues)
- **GitHub Discussions**: [Ask questions and get help](https://github.com/SoumitraDeshpande11/CIBA-TheChessEngine/discussions)

## 🎯 Next Steps

After successful installation:

1. **Try the basic interface**: `python main.py`
2. **Play a game**: `python play_against_engine.py`
3. **Explore web interface**: `python run_web_chess_demo.py`
4. **Test engine strength**: `python test_engine_strength.py`
5. **Read the documentation**: Check out the README.md for detailed usage

Congratulations! You now have CIBA Chess Engine installed and ready to use! 🏆♟️
