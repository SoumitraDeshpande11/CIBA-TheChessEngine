# Chess Search Tree Visualizer 🚀

A real-time, interactive visualization system for chess engine search trees. Watch your chess engine think as it explores moves, prunes branches, and finds the best line of play.

![Chess Search Tree Visualizer](docs/screenshot.png)

## Features ✨

### 🌳 Real-Time Search Tree Visualization
- **Live updates**: Watch nodes appear as the engine explores them
- **Interactive tree**: Click to expand/collapse branches
- **Color-coded states**: Different colors for exploring, evaluated, pruned, and cutoff nodes
- **Smooth animations**: Configurable animation speeds from instant to slow
- **Principal Variation highlighting**: See the best line found so far

### 📊 Advanced Engine Insights
- **Search statistics**: Nodes per second, depth reached, evaluation scores
- **Pruning events**: Visualize alpha-beta cutoffs, late move pruning, etc.
- **Transposition table hits**: See when the engine reuses previous calculations
- **Move ordering**: Watch how the engine prioritizes moves

### 🎮 Interactive Chess Board
- **Live position display**: See the current position being analyzed
- **Move highlighting**: Best moves are highlighted on the board
- **Position input**: Enter any FEN position to analyze
- **Move history**: Navigate through the game with arrow keys

### ⚙️ Configurable Engine Settings
- **Search algorithms**: Toggle advanced search, pruning techniques
- **Depth control**: Set maximum search depth
- **Time limits**: Configure thinking time
- **Real-time adjustments**: Change settings without restarting

## Quick Start 🏃‍♂️

### 1. Installation

```bash
# Clone the repository (if not already done)
git clone <your-repo-url>
cd ChessEngine-main/search_tree_visualizer

# Install dependencies
pip install -r requirements.txt
```

### 2. Start the Visualizer

```bash
# Simple start
python start_visualizer.py

# With options
python start_visualizer.py --port 8080 --dev
```

### 3. Open in Browser

Navigate to `http://localhost:8000` in your web browser.

### 4. Start Analyzing

1. **Set up position**: Enter a FEN string or use the default starting position
2. **Configure search**: Set depth (1-15) and time limit
3. **Start search**: Click "Start Search" and watch the tree grow!
4. **Interact**: Click nodes to expand/collapse, hover for details

## Installation Guide 📋

### Prerequisites

- Python 3.8+ 
- Modern web browser (Chrome, Firefox, Safari, Edge)
- 2GB+ RAM recommended for deep searches

### Dependencies

The system will automatically check and install dependencies, but you can install manually:

```bash
# Core backend dependencies
pip install fastapi uvicorn websockets python-chess pydantic

# Optional: Development dependencies
pip install pytest pytest-asyncio httpx
```

### Automatic Setup

```bash
# Check dependencies and engine
python start_visualizer.py --check-only

# Auto-install missing dependencies
python start_visualizer.py --install-deps

# Start in development mode with auto-reload
python start_visualizer.py --dev
```

## Usage Guide 🎯

### Basic Usage

1. **Start the server**:
   ```bash
   python start_visualizer.py
   ```

2. **Access the interface**: Open `http://localhost:8000`

3. **Configure your search**:
   - **Position**: Enter FEN or use the interactive board
   - **Depth**: Choose search depth (6 is good for most positions)
   - **Time**: Set maximum thinking time
   - **Engine settings**: Toggle advanced features

4. **Start searching**: Click "Start Search" and watch the magic happen!

### Advanced Features

#### Engine Configuration
- **Advanced Search**: Enables LMR (Late Move Reduction) and NMP (Null Move Pruning)
- **Advanced Pruning**: Multi-cut, probcut, and enhanced pruning techniques
- **IID**: Internal Iterative Deepening for better move ordering

#### Visualization Options
- **Show Evaluations**: Display position scores on nodes
- **Show Pruned**: Include pruned branches in the visualization
- **Auto Expand**: Automatically expand new nodes as they're created
- **Animation Speed**: Control update speed (instant to slow)

#### Keyboard Shortcuts
- **Arrow Keys**: Navigate move history on the board
- **F**: Flip the board
- **R**: Reset to starting position
- **Space**: Start/stop search (when focused on page)

### Understanding the Visualization

#### Node Colors
- 🟡 **Yellow (Exploring)**: Currently being searched
- 🟢 **Green (Evaluated)**: Search completed with final score
- 🔴 **Red (Pruned)**: Branch was cut off due to alpha-beta pruning
- 🟣 **Purple (Cutoff)**: Beta cutoff occurred at this node
- 🔷 **Teal (Transposition)**: Position found in transposition table
- ⚫ **Dark Gray (Quiescence)**: Quiescence search node

#### Tree Structure
- **Root**: Starting position
- **Branches**: Possible moves from each position
- **Depth**: How many moves ahead the engine is looking
- **PV Line**: The best variation found so far (highlighted)

## API Reference 📚

The visualizer provides a REST API and WebSocket interface for advanced users:

### REST Endpoints

#### Start Search
```http
POST /api/search
Content-Type: application/json

{
    "fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    "depth": 6,
    "time_limit": 5.0
}
```

#### Get Legal Moves
```http
GET /api/legal_moves/{fen}
```

#### Engine Configuration
```http
GET /api/engine/config
POST /api/engine/config
```

### WebSocket Events

Connect to `/ws` for real-time events:

#### Search Events
- `search_start`: Search begins
- `node_enter`: Engine enters a new node
- `node_exit`: Engine finishes evaluating a node
- `cutoff`: Alpha-beta cutoff occurs
- `search_end`: Search completes

#### Example Event
```json
{
    "type": "search_events",
    "events": [
        {
            "event_type": "node_enter",
            "node_id": "node_123",
            "timestamp": 1699123456.789,
            "data": {
                "depth": 3,
                "move": {"from": "e2", "to": "e4"},
                "alpha": -50,
                "beta": 50,
                "state": "exploring"
            }
        }
    ]
}
```

## Configuration ⚙️

### Server Configuration

```bash
# Host and port
python start_visualizer.py --host 0.0.0.0 --port 8080

# Development mode with auto-reload
python start_visualizer.py --dev

# Logging level
python start_visualizer.py --log-level debug
```

### Engine Configuration

Settings are persisted in the browser's localStorage:

```javascript
// Default settings
{
    "showEvaluations": true,
    "showPruned": true,
    "autoExpand": true,
    "animationSpeed": "medium",
    "engineConfig": {
        "useAdvancedSearch": true,
        "useAdvancedPruning": true,
        "useIID": true
    }
}
```

### Performance Tuning

For optimal performance with deep searches:

1. **Limit tree display**: Disable "Show Pruned" for very deep searches
2. **Reduce animations**: Set animation speed to "fast" or "instant"
3. **Close other browser tabs**: Free up memory and CPU
4. **Use modern browser**: Chrome/Firefox perform best

## Deployment 🚀

### Local Development

```bash
# Start with hot reload
python start_visualizer.py --dev --log-level debug
```

### Production Deployment

#### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["python", "start_visualizer.py", "--host", "0.0.0.0"]
```

```bash
docker build -t chess-visualizer .
docker run -p 8000:8000 chess-visualizer
```

#### Manual Production Setup

```bash
# Install production dependencies
pip install -r requirements.txt gunicorn

# Start with Gunicorn (more robust for production)
cd backend
gunicorn server:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

#### Nginx Configuration

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Cloud Deployment

#### Heroku

```bash
# Create Procfile
echo "web: python start_visualizer.py --host 0.0.0.0 --port \$PORT" > Procfile

# Deploy
git add .
git commit -m "Add chess visualizer"
heroku create your-app-name
git push heroku main
```

#### Railway

```bash
# Install Railway CLI
npm install -g @railway/cli

# Deploy
railway login
railway init
railway up
```

## Architecture 🏗️

### System Components

```
┌─────────────────┐    WebSocket    ┌─────────────────┐
│   Frontend      │◄──────────────►│   Backend       │
│                 │                 │                 │
│ • D3.js Tree    │    REST API     │ • FastAPI       │
│ • Chessboard.js │◄──────────────►│ • WebSocket     │
│ • WebSocket     │                 │ • Event Buffer  │
└─────────────────┘                 └─────────────────┘
                                             │
                                             ▼
                                    ┌─────────────────┐
                                    │ Chess Engine    │
                                    │                 │
                                    │ • Search Logic  │
                                    │ • Evaluation    │
                                    │ • Move Gen      │
                                    └─────────────────┘
```

### Data Flow

1. **User Input**: Position and search parameters from frontend
2. **Search Initiation**: Backend starts instrumented chess engine
3. **Event Generation**: Engine emits search tree events
4. **Event Buffering**: Backend buffers and throttles events
5. **Real-time Streaming**: WebSocket broadcasts events to frontend
6. **Visualization Update**: D3.js renders tree updates in real-time

### Key Technologies

- **Backend**: FastAPI, WebSockets, asyncio
- **Frontend**: D3.js, HTML5, CSS3, Vanilla JavaScript
- **Chess Engine**: Python chess library with custom extensions
- **Real-time Communication**: WebSocket with automatic reconnection
- **Data Format**: JSON with custom event protocol

## Troubleshooting 🔧

### Common Issues

#### Server Won't Start

```bash
# Check dependencies
python start_visualizer.py --check-only

# Install missing dependencies
python start_visualizer.py --install-deps

# Check port availability
netstat -an | grep :8000
```

#### WebSocket Connection Failed

1. **Check firewall**: Ensure port 8000 is open
2. **Browser console**: Look for WebSocket errors
3. **CORS issues**: Try accessing via `localhost` instead of IP
4. **Proxy/VPN**: Disable if causing connection issues

#### Performance Issues

1. **Reduce search depth**: Start with depth 4-6
2. **Limit time**: Set reasonable time limits (1-10 seconds)
3. **Disable features**: Turn off "Show Pruned" for deep searches
4. **Browser memory**: Close other tabs, restart browser

#### Tree Not Updating

1. **Check WebSocket**: Look for connection status in UI
2. **Browser compatibility**: Use modern browser (Chrome/Firefox)
3. **JavaScript errors**: Check browser console
4. **Server logs**: Check terminal for error messages

### Debug Mode

```bash
# Start with debug logging
python start_visualizer.py --log-level debug

# Check WebSocket messages in browser console
# Look for error messages in terminal
# Monitor network tab in browser dev tools
```

### Getting Help

1. **Check logs**: Server terminal and browser console
2. **GitHub Issues**: Report bugs with logs and steps to reproduce
3. **Debug info**: Use `--check-only` flag to verify setup
4. **Browser compatibility**: Test in different browsers

## Development 💻

### Project Structure

```
search_tree_visualizer/
├── backend/
│   ├── server.py              # FastAPI server
│   ├── protocol.py            # Event protocol definitions
│   ├── instrumented_engine.py # Engine wrapper with events
│   └── __init__.py
├── frontend/
│   ├── index.html             # Main UI
│   └── static/
│       └── js/
│           ├── app.js         # Main application
│           ├── websocket.js   # WebSocket manager
│           ├── tree-visualizer.js # D3.js tree
│           └── chessboard-handler.js # Board logic
├── requirements.txt           # Python dependencies
├── start_visualizer.py        # Startup script
└── README.md                  # This file
```

### Adding Features

#### Backend (Python)

1. **New event types**: Add to `protocol.py`
2. **Engine modifications**: Edit `instrumented_engine.py`
3. **API endpoints**: Add to `server.py`

#### Frontend (JavaScript)

1. **UI components**: Modify `index.html` and CSS
2. **Tree visualization**: Edit `tree-visualizer.js`
3. **WebSocket handling**: Modify `websocket.js`
4. **Application logic**: Update `app.js`

### Testing

```bash
# Backend tests
cd backend
python -m pytest tests/

# Frontend tests (manual)
# 1. Open browser developer tools
# 2. Test WebSocket connection
# 3. Verify event handling
# 4. Check error scenarios
```

### Contributing

1. **Fork** the repository
2. **Create** a feature branch
3. **Make** your changes
4. **Test** thoroughly
5. **Submit** a pull request

## License 📄

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments 🙏

- **Chess.js**: Chess move generation and validation
- **Chessboard.js**: Interactive chess board component
- **D3.js**: Powerful data visualization library
- **FastAPI**: Modern, fast web framework for Python
- **Python-chess**: Comprehensive chess library

---

**Happy Visualizing!** 🎉

For more information, issues, or contributions, visit the project repository.