# Pygame Chess Engine Integration

## Overview

This integration combines your advanced chess engine with a visual pygame interface, allowing you to watch AI engines battle against each other in real-time. The system seamlessly integrates the pygame-chess repository with your existing engine infrastructure.

## Features

### 🎮 Visual Chess Interface
- Professional chess board with piece graphics
- Real-time move visualization
- Game state indicators (check, checkmate, thinking)
- Move history and statistics tracking

### 🤖 Multiple Engine Support
- **Basic Engine**: Fast classical evaluation
- **Advanced Engine**: Neural network + MCTS hybrid
- **CIBA Engine**: Tournament-level play
- **ArceusAI Engine**: Deep learning integration

### 🏆 Game Modes
- **AI vs AI**: Watch engines battle automatically
- **Human vs AI**: Play against the engine
- **Human vs Human**: Two-player mode

### 📊 Battle Analytics
- Move-by-move game logging
- Engine performance statistics
- Thinking time tracking
- Game outcome analysis

## Quick Start

### 1. Basic Battle
```bash
python3 start_chess_battle.py
```
Choose option 1 for a quick 2-second thinking time battle.

### 2. Advanced Integration
```bash
python3 pygame_engine_integration.py
```
Full interface with engine selection and customization.

### 3. Test System
```bash
python3 test_pygame_integration.py
```
Verify all components are working correctly.

## Installation Requirements

### Required Packages
```bash
pip install pygame chess
```

### Existing Dependencies
Your project already includes:
- `chess` library for game logic
- Advanced AI engines (ArceusAI, CIBA)
- Neural network components
- Search algorithms

### Resources
The integration uses assets from the pygame-chess repository:
- `pygame-chess/res/board.png` - Chess board graphics
- `pygame-chess/res/pieces.png` - Piece sprites
- `pygame-chess/res/chess_icon.png` - Window icon

## File Structure

```
ChessEngine-main/
├── pygame_engine_integration.py    # Main visual interface
├── start_chess_battle.py           # Simple launcher
├── chess_ai_battle.py              # Advanced battle arena
├── test_pygame_integration.py      # Test suite
├── pygame-chess/                   # Downloaded pygame-chess repo
│   ├── res/                        # Graphics resources
│   └── ...
├── game_logs/                      # Automatically created
│   └── chess_game_*.json          # Game records
└── existing engine files...
```

## Usage Guide

### Starting a Battle

#### Option 1: Simple Launcher
```bash
python3 start_chess_battle.py
```
- Choose battle intensity (1-3)
- Watch engines play automatically
- Games are logged automatically

#### Option 2: Advanced Interface
```bash
python3 pygame_engine_integration.py
```
- Select specific engine types
- Customize thinking time
- Access full feature set

### Game Controls

During gameplay:
- **SPACE**: Start new game
- **A**: Toggle auto-play mode
- **ESC**: Exit to menu
- **Mouse Click**: Make moves (human mode)

### Engine Configuration

The system supports three engine levels:

1. **Basic Engine** (`engine_type="basic"`)
   - Fast classical evaluation
   - Good for quick games
   - 2-4 second thinking time

2. **Advanced Engine** (`engine_type="advanced"`)
   - ArceusAI with neural networks
   - MCTS integration
   - 5-10 second thinking time

3. **CIBA Engine** (`engine_type="ciba"`)
   - Tournament-level play
   - Advanced search techniques
   - 10+ second thinking time

## Integration Details

### Core Components

#### PygameChessUI Class
- Main visual interface
- Handles rendering and user input
- Manages engine coordination
- Provides game state management

#### Engine Integration
```python
# Example: Custom engine battle
game = PygameChessUI(engine_type="advanced")
game.thinking_time = 5.0
game.auto_play = True
game.run()
```

#### Threaded Engine Calls
- Engines run in separate threads
- UI remains responsive during thinking
- Graceful handling of engine errors

### Visual Features

#### Board Rendering
- 640x640 pixel chess board
- Classic light/dark square pattern
- Professional piece graphics
- Square highlighting for moves

#### Game Information Panel
- Current player indicator
- Move counter
- Engine thinking status
- Game outcome display

#### Move Visualization
- Valid move highlighting
- Check/checkmate indicators
- Move history tracking
- Real-time position updates

## Game Logging

### Automatic Logging
Every game is automatically saved to `game_logs/` with:
- Timestamp and engine types
- Complete move sequence
- Game outcome and statistics
- Thinking time analysis

### Log Format
```json
{
  "timestamp": "2024-01-15T14:30:00",
  "engine_white": "ChessEngine",
  "engine_black": "ArceusAIEngine",
  "moves": 45,
  "winner": "White",
  "game_mode": "ai_vs_ai",
  "final_fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
  "statistics": {
    "moves_played": 45,
    "white_thinking_time": 67.5,
    "black_thinking_time": 72.1
  }
}
```

## Troubleshooting

### Common Issues

#### Pygame Not Found
```bash
pip install pygame
```

#### Chess Library Missing
```bash
pip install chess
```

#### Engine Import Errors
- Some advanced engines may not be fully available
- System falls back to basic engine automatically
- Check engine-specific dependencies

#### Graphics Issues
- Verify pygame-chess/res/ directory exists
- System creates text-based pieces as fallback
- Check file permissions

### Performance Optimization

#### For Smooth Gameplay
- Use shorter thinking times (1-3 seconds)
- Close other applications
- Ensure adequate system memory

#### For Tournament Play
- Increase thinking time (10+ seconds)
- Use advanced engines
- Enable detailed logging

## Advanced Features

### Custom Engine Integration

You can add your own engines:

```python
class MyCustomEngine:
    def get_best_move(self, board, time_limit=5.0):
        # Your engine logic here
        return best_move
    
    def evaluate_position(self, board):
        # Your evaluation function
        return score
```

### Battle Statistics

The system tracks:
- Win/loss/draw ratios
- Average game length
- Engine performance comparison
- Thinking time analysis

### Match Replay

Games can be replayed using the logged data:
- Load saved game states
- Step through moves
- Analyze engine decisions

## Integration with Existing Engines

### Your Chess Engine Components

The integration seamlessly works with:
- `chess_engine.py` - Basic engine
- `ai_engine_integration.py` - ArceusAI system
- `ciba_main.py` - CIBA tournament engine
- Neural network components
- Advanced search algorithms

### No Code Changes Required

Your existing engines work without modification:
- Same API interfaces
- Automatic threading
- Error handling
- Graceful fallbacks

## Future Enhancements

### Planned Features
- Tournament bracket system
- Multiple simultaneous games
- Advanced statistics dashboard
- Network multiplayer support
- Engine strength adjustment

### Contributing

To add new features:
1. Extend `PygameChessUI` class
2. Add new engine interfaces
3. Enhance logging system
4. Improve visual elements

## Support

### Testing Your Setup
```bash
python3 test_pygame_integration.py
```

This comprehensive test ensures:
- All dependencies are installed
- Engines are working correctly
- Graphics resources are available
- Integration is functioning properly

### Getting Help

If you encounter issues:
1. Run the test suite first
2. Check the console output for specific errors
3. Verify all required files are present
4. Ensure proper Python/pygame installation

---

## Example Session

```bash
$ python3 start_chess_battle.py

🏆 CHESS ENGINE BATTLE ARENA 🏆
==================================================
Watch your chess engines battle each other!

Available battle modes:
1. Quick Battle (Basic engines, 2s thinking)
2. Advanced Battle (AI engines, 5s thinking)  
3. Tournament Battle (Best engines, 10s thinking)

Choose battle mode (1-3) or Enter for Quick: 2

🧠 Starting Advanced AI Battle...
Thinking time: 5.0 seconds per move

Game Controls:
- SPACE: New game
- A: Toggle auto-play
- ESC: Exit

Press Enter to launch the battle...

🚀 Battle starting! Close window to exit.
Engines initialized: ArceusAIEngine vs ArceusAIEngine
Game log saved to game_logs/chess_game_20240115_143022.json
```

The pygame window opens showing a professional chess interface with your engines battling in real-time!

---

**Enjoy watching your chess engines compete! ♟️🤖**