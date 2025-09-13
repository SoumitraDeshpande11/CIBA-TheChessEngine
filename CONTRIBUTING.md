# Contributing to CIBA - The Chess Engine

We welcome contributions to CIBA! This document provides guidelines for contributing to the project.

## 🚀 Getting Started

### Prerequisites
- Python 3.8 or higher
- Git
- Basic understanding of chess engines and algorithms

### Development Setup

1. **Fork the repository**
   ```bash
   git fork https://github.com/SoumitraDeshpande11/CIBA-TheChessEngine.git
   ```

2. **Clone your fork**
   ```bash
   git clone https://github.com/YOUR_USERNAME/CIBA-TheChessEngine.git
   cd CIBA-TheChessEngine
   ```

3. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt  # Development dependencies
   ```

5. **Run tests to ensure everything works**
   ```bash
   python run_tests.py
   ```

## 🔧 Development Workflow

### Creating a Feature Branch
```bash
git checkout -b feature/your-feature-name
```

### Making Changes
1. Write clean, documented code
2. Follow the existing code style
3. Add tests for new functionality
4. Update documentation as needed

### Testing Your Changes
```bash
# Run the full test suite
python run_tests.py

# Run specific tests
python test_basic_engine.py
python test_advanced_features.py

# Test engine strength
python test_engine_strength.py
```

### Committing Changes
```bash
git add .
git commit -m "feat: add your feature description"
```

Use conventional commit messages:
- `feat:` for new features
- `fix:` for bug fixes
- `docs:` for documentation changes
- `test:` for test additions/changes
- `refactor:` for code refactoring

### Submitting a Pull Request
1. Push your branch to your fork
2. Create a pull request from your fork to the main repository
3. Provide a clear description of your changes
4. Link any relevant issues

## 📋 Contribution Areas

### 🧠 Engine Improvements
- Search algorithm optimizations
- Evaluation function enhancements
- Neural network improvements
- Performance optimizations

### 🎯 Tactical Enhancements
- New tactical pattern recognition
- Improved position evaluation
- Advanced pruning techniques
- Opening book improvements

### 🌐 Interface Development
- Web interface enhancements
- UCI protocol improvements
- New visualization features
- API endpoint additions

### 🧪 Testing & Quality
- Additional test cases
- Performance benchmarks
- Bug fixes
- Code quality improvements

### 📚 Documentation
- Code documentation
- User guides
- Tutorial content
- API documentation

## 🎨 Code Style Guidelines

### Python Code Style
- Follow PEP 8 guidelines
- Use meaningful variable and function names
- Add docstrings to all functions and classes
- Keep functions focused and small
- Use type hints where appropriate

### Example:
```python
def evaluate_position(self, board: chess.Board) -> int:
    """
    Evaluate the current chess position.
    
    Args:
        board: The chess board position to evaluate
        
    Returns:
        int: Position evaluation score in centipawns
    """
    if board.is_checkmate():
        return -MATE_VALUE if board.turn else MATE_VALUE
    
    # Implementation...
    return score
```

### C++ Code Style (for performance-critical components)
- Use modern C++ features (C++17 or later)
- Follow consistent naming conventions
- Add comprehensive comments
- Optimize for performance while maintaining readability

## 🧪 Testing Guidelines

### Test Categories
1. **Unit Tests**: Test individual functions and classes
2. **Integration Tests**: Test component interactions
3. **Performance Tests**: Benchmark engine strength and speed
4. **Regression Tests**: Ensure changes don't break existing functionality

### Writing Tests
```python
def test_basic_search():
    """Test basic search functionality."""
    engine = ChessEngine()
    board = chess.Board()
    
    best_move, score = engine.search(board, depth=4)
    
    assert best_move is not None
    assert isinstance(score, int)
    assert best_move in board.legal_moves
```

### Test Coverage
- Aim for high test coverage on critical components
- Test edge cases and error conditions
- Include performance regression tests

## 📊 Performance Considerations

### Optimization Guidelines
- Profile before optimizing
- Focus on algorithmic improvements first
- Use appropriate data structures
- Consider memory usage and cache efficiency
- Benchmark changes against baseline performance

### Performance Testing
```bash
# Run performance benchmarks
python test_engine_strength.py

# Profile specific functions
python -m cProfile -o profile.stats your_script.py
```

## 🐛 Bug Reports

### Before Reporting
1. Check if the issue already exists
2. Try to reproduce the bug consistently
3. Test with the latest version

### Bug Report Template
```markdown
**Bug Description**
A clear description of the bug.

**Steps to Reproduce**
1. Step one
2. Step two
3. Step three

**Expected Behavior**
What you expected to happen.

**Actual Behavior**
What actually happened.

**Environment**
- OS: [e.g., Windows 10, Ubuntu 20.04]
- Python version: [e.g., 3.9.7]
- Engine version: [e.g., v1.2.3]

**Additional Context**
Any other relevant information.
```

## 💡 Feature Requests

### Feature Request Template
```markdown
**Feature Description**
A clear description of the feature you'd like to see.

**Use Case**
Explain why this feature would be useful.

**Proposed Implementation**
If you have ideas about how to implement this feature.

**Additional Context**
Any other relevant information or examples.
```

## 🏆 Recognition

Contributors will be recognized in:
- README.md contributors section
- Release notes for significant contributions
- Special recognition for major features or improvements

## 📞 Getting Help

- **GitHub Issues**: For bug reports and feature requests
- **GitHub Discussions**: For questions and general discussion
- **Code Review**: All pull requests receive thorough review

## 📜 Code of Conduct

### Our Standards
- Be respectful and inclusive
- Focus on constructive feedback
- Help others learn and grow
- Maintain professionalism in all interactions

### Unacceptable Behavior
- Harassment or discrimination
- Trolling or inflammatory comments
- Personal attacks
- Publishing private information

## 🎯 Development Roadmap

### Current Priorities
1. Performance optimization
2. Neural network improvements
3. Web interface enhancements
4. Documentation improvements

### Future Goals
- Multi-threading improvements
- GPU acceleration
- Advanced opening book
- Tournament management features

Thank you for contributing to CIBA - The Chess Engine! 🏆♟️
