/**
 * Main Application Controller for Chess Search Tree Visualizer
 *
 * Coordinates all components including WebSocket communication, tree visualization,
 * chessboard display, and user interface interactions.
 */

class SearchTreeApp {
    constructor() {
        // Component references
        this.wsManager = null;
        this.treeVisualizer = null;
        this.chessboardHandler = null;

        // Application state
        this.currentSearchId = null;
        this.isSearching = false;
        this.searchStartTime = null;
        this.engineStats = {
            nodesSearched: 0,
            searchTime: 0,
            nps: 0,
            depthReached: 0,
            bestScore: 0,
            treeNodes: 0
        };

        // Settings
        this.settings = {
            showEvaluations: true,
            showPruned: true,
            autoExpand: true,
            animationSpeed: 'medium',
            engineConfig: {
                useAdvancedSearch: true,
                useAdvancedPruning: true,
                useIID: true
            }
        };

        // Event log
        this.eventLog = [];
        this.maxLogEntries = 1000;

        // Statistics tracking
        this.statsUpdateInterval = null;

        this.initialize();
    }

    /**
     * Initialize the application
     */
    initialize() {
        // Wait for DOM to be ready
        if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', () => {
                this.setupComponents();
                this.setupEventListeners();
                this.loadSettings();
                this.updateUI();
            });
        } else {
            this.setupComponents();
            this.setupEventListeners();
            this.loadSettings();
            this.updateUI();
        }
    }

    /**
     * Setup application components
     */
    setupComponents() {
        // Get component references
        this.wsManager = window.wsManager;
        this.treeVisualizer = window.treeVisualizer;
        this.chessboardHandler = window.chessboardHandler;

        // Setup WebSocket event handlers
        if (this.wsManager) {
            this.setupWebSocketHandlers();
        }

        // Setup periodic stats updates
        this.statsUpdateInterval = setInterval(() => {
            this.updateStatistics();
        }, 1000);

        console.log('Application components initialized');
    }

    /**
     * Setup WebSocket event handlers
     */
    setupWebSocketHandlers() {
        // Connection events
        this.wsManager.onConnect(() => {
            this.logEvent('Connected to server', 'info');
            this.requestEngineStatus();
        });

        this.wsManager.onDisconnect(() => {
            this.logEvent('Disconnected from server', 'warning');
        });

        // Search events
        this.wsManager.onMessage('search_start', (event) => {
            this.handleSearchStart(event);
        });

        this.wsManager.onMessage('search_end', (event) => {
            this.handleSearchEnd(event);
        });

        this.wsManager.onMessage('iterative_deepening', (event) => {
            this.handleIterativeDeepening(event);
        });

        // Engine status updates
        this.wsManager.onMessage('engine_status', (stats) => {
            this.updateEngineStats(stats);
        });

        // Generic search events for logging
        this.wsManager.onMessage('search_event', (event) => {
            this.logSearchEvent(event);
        });
    }

    /**
     * Setup UI event listeners
     */
    setupEventListeners() {
        // Search control buttons
        const startButton = document.getElementById('start-search');
        const stopButton = document.getElementById('stop-search');

        if (startButton) {
            startButton.addEventListener('click', () => this.startSearch());
        }

        if (stopButton) {
            stopButton.addEventListener('click', () => this.stopSearch());
        }

        // Settings change handlers
        this.setupSettingsHandlers();

        // FEN input handler
        const fenInput = document.getElementById('fen-input');
        if (fenInput) {
            fenInput.addEventListener('change', (e) => {
                this.updateBoardPosition(e.target.value);
            });
        }

        // Clear tree button
        const clearButton = document.querySelector('.btn-clear');
        if (clearButton) {
            clearButton.addEventListener('click', () => this.clearTree());
        }
    }

    /**
     * Setup settings change handlers
     */
    setupSettingsHandlers() {
        // Visualization settings
        const showEvaluations = document.getElementById('show-evaluations');
        const showPruned = document.getElementById('show-pruned');
        const autoExpand = document.getElementById('auto-expand');
        const animationSpeed = document.getElementById('animation-speed');

        if (showEvaluations) {
            showEvaluations.addEventListener('change', (e) => {
                this.settings.showEvaluations = e.target.checked;
                this.updateTreeVisualization();
                this.saveSettings();
            });
        }

        if (showPruned) {
            showPruned.addEventListener('change', (e) => {
                this.settings.showPruned = e.target.checked;
                this.updateTreeVisualization();
                this.saveSettings();
            });
        }

        if (autoExpand) {
            autoExpand.addEventListener('change', (e) => {
                this.settings.autoExpand = e.target.checked;
                this.updateTreeVisualization();
                this.saveSettings();
            });
        }

        if (animationSpeed) {
            animationSpeed.addEventListener('change', (e) => {
                this.settings.animationSpeed = e.target.value;
                this.updateTreeVisualization();
                this.saveSettings();
            });
        }

        // Engine settings
        const advancedSearch = document.getElementById('advanced-search');
        const advancedPruning = document.getElementById('advanced-pruning');
        const useIID = document.getElementById('use-iid');

        if (advancedSearch) {
            advancedSearch.addEventListener('change', (e) => {
                this.settings.engineConfig.useAdvancedSearch = e.target.checked;
                this.saveSettings();
            });
        }

        if (advancedPruning) {
            advancedPruning.addEventListener('change', (e) => {
                this.settings.engineConfig.useAdvancedPruning = e.target.checked;
                this.saveSettings();
            });
        }

        if (useIID) {
            useIID.addEventListener('change', (e) => {
                this.settings.engineConfig.useIID = e.target.checked;
                this.saveSettings();
            });
        }
    }

    /**
     * Start a new search
     */
    async startSearch() {
        if (this.isSearching) {
            this.logEvent('Search already in progress', 'warning');
            return;
        }

        const fenInput = document.getElementById('fen-input');
        const depthInput = document.getElementById('depth-input');
        const timeInput = document.getElementById('time-input');

        const fen = fenInput ? fenInput.value : 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
        const depth = depthInput ? parseInt(depthInput.value) : 6;
        const timeLimit = timeInput ? parseFloat(timeInput.value) : 5.0;

        // Validate FEN
        if (!this.validateFEN(fen)) {
            this.logEvent('Invalid FEN position', 'error');
            return;
        }

        // Update engine configuration
        await this.updateEngineConfig();

        // Start search
        try {
            this.isSearching = true;
            this.searchStartTime = Date.now();
            this.updateSearchControls();

            // Update board position
            if (this.chessboardHandler) {
                this.chessboardHandler.setPosition(fen);
            }

            // Clear previous tree
            this.clearTree();

            // Send search request
            const response = await fetch('/api/search', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    fen: fen,
                    depth: depth,
                    time_limit: timeLimit
                })
            });

            if (!response.ok) {
                throw new Error(`Search request failed: ${response.status}`);
            }

            const result = await response.json();
            if (result.success) {
                this.currentSearchId = result.search_id;
                this.logEvent(`Search started with ID: ${this.currentSearchId}`, 'info');

                // Subscribe to search events
                if (this.wsManager) {
                    this.wsManager.subscribeToSearch(this.currentSearchId);
                }
            } else {
                throw new Error('Search request was not successful');
            }

        } catch (error) {
            this.logEvent(`Search failed: ${error.message}`, 'error');
            this.isSearching = false;
            this.updateSearchControls();
        }
    }

    /**
     * Stop current search
     */
    stopSearch() {
        if (!this.isSearching) {
            return;
        }

        this.isSearching = false;
        this.currentSearchId = null;
        this.updateSearchControls();
        this.logEvent('Search stopped by user', 'info');
    }

    /**
     * Clear the search tree
     */
    clearTree() {
        if (this.treeVisualizer) {
            this.treeVisualizer.clear();
        }

        // Reset statistics
        this.engineStats = {
            nodesSearched: 0,
            searchTime: 0,
            nps: 0,
            depthReached: 0,
            bestScore: 0,
            treeNodes: 0
        };

        this.updateStatisticsDisplay();
        this.logEvent('Search tree cleared', 'info');
    }

    /**
     * Handle search start event
     */
    handleSearchStart(event) {
        this.logEvent('Search started on server', 'info');
        this.isSearching = true;
        this.updateSearchControls();
    }

    /**
     * Handle search end event
     */
    handleSearchEnd(event) {
        const data = event.data;
        const bestMove = data.best_move;
        const finalScore = data.final_score;
        const depthReached = data.depth_reached;
        const nodesSearched = data.nodes_searched;
        const timeElapsed = data.time_elapsed;

        this.logEvent(`Search completed: Best move: ${bestMove?.san || 'none'}, Score: ${finalScore}, Depth: ${depthReached}`, 'info');

        // Update statistics
        this.engineStats.bestScore = finalScore;
        this.engineStats.depthReached = depthReached;
        this.engineStats.nodesSearched = nodesSearched;
        this.engineStats.searchTime = timeElapsed;
        this.engineStats.nps = timeElapsed > 0 ? Math.round(nodesSearched / timeElapsed) : 0;

        this.isSearching = false;
        this.updateSearchControls();
        this.updateStatisticsDisplay();

        // Highlight best move on board
        if (bestMove && this.chessboardHandler) {
            this.highlightBestMove(bestMove);
        }
    }

    /**
     * Handle iterative deepening updates
     */
    handleIterativeDeepening(event) {
        const data = event.data;
        const depth = data.depth;
        const bestMove = data.best_move;
        const score = data.score;
        const nodes = data.nodes_searched;
        const timeElapsed = data.time_elapsed;
        const nps = data.nps;

        // Update current move display
        const currentMoveElement = document.getElementById('current-move');
        if (currentMoveElement && bestMove) {
            const moveText = bestMove.san || bestMove.uci || 'Unknown';
            const scoreText = this.formatScore(score);

            currentMoveElement.innerHTML = `
                <strong>Depth ${depth}</strong><br/>
                Best: ${moveText} (${scoreText})<br/>
                ${nodes} nodes in ${timeElapsed.toFixed(2)}s
            `;
        }

        // Update progress bar
        const progressBar = document.getElementById('search-progress');
        if (progressBar) {
            const targetDepth = parseInt(document.getElementById('depth-input')?.value || 6);
            const progress = Math.min((depth / targetDepth) * 100, 100);
            progressBar.style.width = `${progress}%`;
        }

        // Update running statistics
        this.engineStats.depthReached = depth;
        this.engineStats.nodesSearched = nodes;
        this.engineStats.searchTime = timeElapsed;
        this.engineStats.nps = nps;
        this.engineStats.bestScore = score;
    }

    /**
     * Update engine configuration
     */
    async updateEngineConfig() {
        try {
            const response = await fetch('/api/engine/config', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(this.settings.engineConfig)
            });

            if (response.ok) {
                this.logEvent('Engine configuration updated', 'info');
            } else {
                this.logEvent('Failed to update engine configuration', 'warning');
            }
        } catch (error) {
            this.logEvent(`Error updating engine config: ${error.message}`, 'error');
        }
    }

    /**
     * Request engine status from server
     */
    requestEngineStatus() {
        if (this.wsManager) {
            this.wsManager.requestEngineStatus();
        }
    }

    /**
     * Update engine statistics display
     */
    updateEngineStats(stats) {
        Object.assign(this.engineStats, stats);
        this.updateStatisticsDisplay();
    }

    /**
     * Update tree visualization settings
     */
    updateTreeVisualization() {
        if (this.treeVisualizer) {
            this.treeVisualizer.updateSettings(this.settings);
        }
    }

    /**
     * Update board position from FEN
     */
    updateBoardPosition(fen) {
        if (this.chessboardHandler) {
            if (this.chessboardHandler.setPosition(fen)) {
                this.logEvent('Board position updated', 'info');
            } else {
                this.logEvent('Invalid FEN position', 'error');
            }
        }
    }

    /**
     * Update search control buttons
     */
    updateSearchControls() {
        const startButton = document.getElementById('start-search');
        const stopButton = document.getElementById('stop-search');

        if (startButton) {
            startButton.disabled = this.isSearching;
        }

        if (stopButton) {
            stopButton.disabled = !this.isSearching;
        }
    }

    /**
     * Update statistics display
     */
    updateStatisticsDisplay() {
        const stats = this.engineStats;

        // Update stat cards
        this.updateStatCard('nodes-searched', stats.nodesSearched.toLocaleString());
        this.updateStatCard('search-time', `${stats.searchTime.toFixed(2)}s`);
        this.updateStatCard('nodes-per-second', stats.nps.toLocaleString());
        this.updateStatCard('depth-reached', stats.depthReached);
        this.updateStatCard('best-score', this.formatScore(stats.bestScore));

        if (this.treeVisualizer) {
            const treeStats = this.treeVisualizer.getStats();
            this.updateStatCard('tree-nodes', treeStats.totalNodes);
        }
    }

    /**
     * Update a specific stat card
     */
    updateStatCard(id, value) {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    }

    /**
     * Update periodic statistics
     */
    updateStatistics() {
        if (this.isSearching && this.searchStartTime) {
            const elapsed = (Date.now() - this.searchStartTime) / 1000;
            this.engineStats.searchTime = elapsed;

            if (this.engineStats.nodesSearched > 0) {
                this.engineStats.nps = Math.round(this.engineStats.nodesSearched / elapsed);
            }
        }

        this.updateStatisticsDisplay();
    }

    /**
     * Log an event
     */
    logEvent(message, level = 'info') {
        const timestamp = new Date().toLocaleTimeString();
        const entry = {
            timestamp: timestamp,
            message: message,
            level: level
        };

        this.eventLog.push(entry);

        // Limit log size
        if (this.eventLog.length > this.maxLogEntries) {
            this.eventLog.shift();
        }

        // Add to UI log
        this.addLogEntry(entry);

        // Console logging
        console.log(`[${timestamp}] ${level.toUpperCase()}: ${message}`);
    }

    /**
     * Log search events
     */
    logSearchEvent(event) {
        const eventType = event.event_type;
        const nodeId = event.node_id;

        let message = `${eventType}`;
        if (nodeId) {
            message += ` (node: ${nodeId})`;
        }

        this.logEvent(message, 'info');
    }

    /**
     * Add entry to UI event log
     */
    addLogEntry(entry) {
        const logElement = document.getElementById('event-log');
        if (!logElement) return;

        const logEntry = document.createElement('div');
        logEntry.className = `log-entry log-${entry.level}`;
        logEntry.innerHTML = `
            <span class="log-timestamp">[${entry.timestamp}]</span>
            <span class="log-message">${entry.message}</span>
        `;

        logElement.appendChild(logEntry);

        // Auto scroll to bottom
        logElement.scrollTop = logElement.scrollHeight;

        // Remove old entries to prevent memory leaks
        while (logElement.children.length > 100) {
            logElement.removeChild(logElement.firstChild);
        }
    }

    /**
     * Highlight best move on chessboard
     */
    highlightBestMove(move) {
        // Implementation depends on chessboard library
        if (move.from && move.to) {
            setTimeout(() => {
                this.chessboardHandler.highlightSquare(move.from, '#90EE90');
                this.chessboardHandler.highlightSquare(move.to, '#90EE90');
            }, 500);
        }
    }

    /**
     * Format score for display
     */
    formatScore(score) {
        if (score === null || score === undefined) return '0.0';

        // Handle mate scores
        if (Math.abs(score) > 9000) {
            const mateIn = Math.ceil((10000 - Math.abs(score)) / 2);
            return score > 0 ? `M${mateIn}` : `-M${mateIn}`;
        }

        // Regular scores (in centipawns)
        const pawns = score / 100;
        return (pawns >= 0 ? '+' : '') + pawns.toFixed(1);
    }

    /**
     * Validate FEN string
     */
    validateFEN(fen) {
        // Basic FEN validation regex
        const fenRegex = /^([rnbqkpRNBQKP1-8]+\/){7}[rnbqkpRNBQKP1-8]+\s[bw]\s[KQkq-]+\s[a-h1-8-]+\s\d+\s\d+$/;
        return fenRegex.test(fen);
    }

    /**
     * Save settings to localStorage
     */
    saveSettings() {
        try {
            localStorage.setItem('chess_visualizer_settings', JSON.stringify(this.settings));
        } catch (error) {
            console.error('Error saving settings:', error);
        }
    }

    /**
     * Load settings from localStorage
     */
    loadSettings() {
        try {
            const saved = localStorage.getItem('chess_visualizer_settings');
            if (saved) {
                const parsedSettings = JSON.parse(saved);
                this.settings = { ...this.settings, ...parsedSettings };
                this.applySettings();
            }
        } catch (error) {
            console.error('Error loading settings:', error);
        }
    }

    /**
     * Apply loaded settings to UI
     */
    applySettings() {
        // Update checkboxes
        const checkboxes = [
            { id: 'show-evaluations', value: this.settings.showEvaluations },
            { id: 'show-pruned', value: this.settings.showPruned },
            { id: 'auto-expand', value: this.settings.autoExpand },
            { id: 'advanced-search', value: this.settings.engineConfig.useAdvancedSearch },
            { id: 'advanced-pruning', value: this.settings.engineConfig.useAdvancedPruning },
            { id: 'use-iid', value: this.settings.engineConfig.useIID }
        ];

        checkboxes.forEach(({ id, value }) => {
            const element = document.getElementById(id);
            if (element) {
                element.checked = value;
            }
        });

        // Update select elements
        const animationSpeedElement = document.getElementById('animation-speed');
        if (animationSpeedElement) {
            animationSpeedElement.value = this.settings.animationSpeed;
        }
    }

    /**
     * Update entire UI
     */
    updateUI() {
        this.updateSearchControls();
        this.updateStatisticsDisplay();
        this.applySettings();
    }

    /**
     * Clean up resources
     */
    destroy() {
        if (this.statsUpdateInterval) {
            clearInterval(this.statsUpdateInterval);
        }
    }
}

// Global app instance
let app = null;

// Initialize application when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    app = new SearchTreeApp();
    window.app = app;

    // Global functions for HTML event handlers
    window.startSearch = () => app.startSearch();
    window.stopSearch = () => app.stopSearch();
    window.clearTree = () => app.clearTree();
    window.updateEngineConfig = () => app.updateEngineConfig();
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    if (app) {
        app.destroy();
    }
});
