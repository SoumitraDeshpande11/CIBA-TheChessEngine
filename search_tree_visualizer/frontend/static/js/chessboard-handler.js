/**
 * Chessboard Handler for Search Tree Visualizer
 *
 * Manages the chess board display, position updates, and user interactions
 * using the chessboard.js library.
 */

class ChessboardHandler {
    constructor(containerId) {
        this.containerId = containerId;
        this.board = null;
        this.game = null;
        this.currentPosition = 'start';
        this.isFlipped = false;
        this.showCoordinates = true;
        this.allowUserMoves = true;

        // Piece theme configuration
        this.pieceTheme = 'https://chessboardjs.com/img/chesspieces/wikipedia/{piece}.png';

        // Board configuration
        this.boardConfig = {
            draggable: true,
            position: 'start',
            pieceTheme: this.pieceTheme,
            showNotation: true,
            showErrors: true,
            errorColor: '#f2dede',
            highlightColor: '#ffff99',
            onDragStart: (source, piece, position, orientation) => {
                return this.onDragStart(source, piece, position, orientation);
            },
            onDrop: (source, target) => {
                return this.onDrop(source, target);
            },
            onSnapEnd: () => {
                this.onSnapEnd();
            }
        };

        // Move history
        this.moveHistory = [];
        this.currentMoveIndex = -1;

        // Event callbacks
        this.onMoveCallback = null;
        this.onPositionChangeCallback = null;

        this.initialize();
    }

    /**
     * Initialize the chessboard
     */
    initialize() {
        try {
            // Initialize chess.js for move validation
            if (typeof Chess !== 'undefined') {
                this.game = new Chess();
            }

            // Initialize chessboard.js
            if (typeof ChessBoard !== 'undefined') {
                this.board = ChessBoard(this.containerId, this.boardConfig);
                this.updatePositionInfo();
            } else {
                console.error('ChessBoard library not loaded');
            }

            // Setup event listeners
            this.setupEventListeners();

        } catch (error) {
            console.error('Error initializing chessboard:', error);
        }
    }

    /**
     * Setup event listeners for board interactions
     */
    setupEventListeners() {
        // Resize handler
        window.addEventListener('resize', () => {
            if (this.board) {
                setTimeout(() => this.board.resize(), 250);
            }
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
                return; // Don't handle shortcuts when typing
            }

            switch (e.key) {
                case 'ArrowLeft':
                    e.preventDefault();
                    this.previousMove();
                    break;
                case 'ArrowRight':
                    e.preventDefault();
                    this.nextMove();
                    break;
                case 'f':
                    e.preventDefault();
                    this.flipBoard();
                    break;
                case 'r':
                    e.preventDefault();
                    this.resetBoard();
                    break;
            }
        });
    }

    /**
     * Handle drag start events
     */
    onDragStart(source, piece, position, orientation) {
        // Don't allow moves if user interaction is disabled
        if (!this.allowUserMoves) {
            return false;
        }

        // Don't pick up pieces if the game is over
        if (this.game && this.game.game_over()) {
            return false;
        }

        // Only pick up pieces for the side to move
        if (this.game) {
            if ((this.game.turn() === 'w' && piece.search(/^b/) !== -1) ||
                (this.game.turn() === 'b' && piece.search(/^w/) !== -1)) {
                return false;
            }
        }

        // Highlight legal move squares
        this.highlightLegalMoves(source);

        return true;
    }

    /**
     * Handle piece drop events
     */
    onDrop(source, target) {
        // See if the move is legal
        let move = null;

        if (this.game) {
            move = this.game.move({
                from: source,
                to: target,
                promotion: 'q' // Always promote to queen for simplicity
            });
        }

        // Clear highlights
        this.clearHighlights();

        // If illegal move, return 'snapback'
        if (move === null) {
            return 'snapback';
        }

        // Update move history
        this.moveHistory.push({
            move: move,
            fen: this.game.fen(),
            san: move.san,
            timestamp: Date.now()
        });
        this.currentMoveIndex++;

        // Update position info
        this.updatePositionInfo();

        // Trigger callback
        if (this.onMoveCallback) {
            this.onMoveCallback(move, this.game.fen());
        }

        return 'success';
    }

    /**
     * Handle snap end events
     */
    onSnapEnd() {
        if (this.board && this.game) {
            this.board.position(this.game.fen());
        }
    }

    /**
     * Set board position from FEN string
     */
    setPosition(fen) {
        try {
            if (this.game) {
                this.game.load(fen);
            }

            if (this.board) {
                this.board.position(fen);
            }

            this.currentPosition = fen;
            this.updatePositionInfo();

            if (this.onPositionChangeCallback) {
                this.onPositionChangeCallback(fen);
            }

            return true;
        } catch (error) {
            console.error('Error setting position:', error);
            return false;
        }
    }

    /**
     * Get current board position as FEN
     */
    getPosition() {
        if (this.game) {
            return this.game.fen();
        }
        return this.currentPosition;
    }

    /**
     * Make a move on the board
     */
    makeMove(move) {
        if (!this.game) return false;

        try {
            let moveObj;

            if (typeof move === 'string') {
                // Try UCI notation first, then SAN
                moveObj = this.game.move(move) || this.game.move(move, { sloppy: true });
            } else {
                moveObj = this.game.move(move);
            }

            if (moveObj) {
                if (this.board) {
                    this.board.position(this.game.fen());
                }

                this.moveHistory.push({
                    move: moveObj,
                    fen: this.game.fen(),
                    san: moveObj.san,
                    timestamp: Date.now()
                });
                this.currentMoveIndex++;

                this.updatePositionInfo();

                if (this.onMoveCallback) {
                    this.onMoveCallback(moveObj, this.game.fen());
                }

                return true;
            }
        } catch (error) {
            console.error('Error making move:', error);
        }

        return false;
    }

    /**
     * Highlight legal moves from a square
     */
    highlightLegalMoves(square) {
        if (!this.game) return;

        const moves = this.game.moves({
            square: square,
            verbose: true
        });

        // Highlight the target squares
        moves.forEach(move => {
            this.highlightSquare(move.to, '#ffff99');
        });
    }

    /**
     * Highlight a specific square
     */
    highlightSquare(square, color = '#ffff99') {
        const squareEl = document.querySelector(`#${this.containerId} .square-${square}`);
        if (squareEl) {
            squareEl.style.backgroundColor = color;
        }
    }

    /**
     * Clear all square highlights
     */
    clearHighlights() {
        const squares = document.querySelectorAll(`#${this.containerId} .square-55d63`);
        squares.forEach(square => {
            square.style.backgroundColor = '';
        });
    }

    /**
     * Flip the board orientation
     */
    flipBoard() {
        if (this.board) {
            this.board.flip();
            this.isFlipped = !this.isFlipped;
        }
    }

    /**
     * Reset board to starting position
     */
    resetBoard() {
        this.setPosition('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1');
        this.moveHistory = [];
        this.currentMoveIndex = -1;
    }

    /**
     * Go to previous move
     */
    previousMove() {
        if (this.currentMoveIndex > 0) {
            this.currentMoveIndex--;
            const previousState = this.moveHistory[this.currentMoveIndex - 1];

            if (previousState) {
                this.setPosition(previousState.fen);
            } else {
                this.resetBoard();
            }
        }
    }

    /**
     * Go to next move
     */
    nextMove() {
        if (this.currentMoveIndex < this.moveHistory.length - 1) {
            this.currentMoveIndex++;
            const nextState = this.moveHistory[this.currentMoveIndex];

            if (nextState) {
                this.setPosition(nextState.fen);
            }
        }
    }

    /**
     * Update position information display
     */
    updatePositionInfo() {
        const infoElement = document.getElementById('current-move');
        if (!infoElement || !this.game) return;

        let info = '';

        // Current turn
        const turn = this.game.turn() === 'w' ? 'White' : 'Black';
        info += `<strong>${turn} to move</strong><br/>`;

        // Check status
        if (this.game.in_check()) {
            info += '<span style="color: #e74c3c;">In Check</span><br/>';
        }

        if (this.game.in_checkmate()) {
            info += '<span style="color: #e74c3c;"><strong>Checkmate!</strong></span><br/>';
        }

        if (this.game.in_stalemate()) {
            info += '<span style="color: #f39c12;"><strong>Stalemate</strong></span><br/>';
        }

        if (this.game.in_draw()) {
            info += '<span style="color: #f39c12;"><strong>Draw</strong></span><br/>';
        }

        // Move number and last move
        if (this.moveHistory.length > 0) {
            const lastMove = this.moveHistory[this.moveHistory.length - 1];
            info += `Last move: <strong>${lastMove.san}</strong><br/>`;
            info += `Move ${Math.ceil((this.currentMoveIndex + 1) / 2)}`;
        }

        // FEN for debugging
        if (this.showCoordinates) {
            info += `<br/><small style="color: #7f8c8d;">FEN: ${this.game.fen()}</small>`;
        }

        infoElement.innerHTML = info;
    }

    /**
     * Get legal moves for current position
     */
    getLegalMoves() {
        if (this.game) {
            return this.game.moves({ verbose: true });
        }
        return [];
    }

    /**
     * Get move history
     */
    getMoveHistory() {
        return this.moveHistory.slice();
    }

    /**
     * Set callback for when moves are made
     */
    onMove(callback) {
        this.onMoveCallback = callback;
    }

    /**
     * Set callback for when position changes
     */
    onPositionChange(callback) {
        this.onPositionChangeCallback = callback;
    }

    /**
     * Enable or disable user interaction
     */
    setInteractive(interactive) {
        this.allowUserMoves = interactive;
        if (this.board) {
            this.boardConfig.draggable = interactive;
            this.board = ChessBoard(this.containerId, this.boardConfig);
        }
    }

    /**
     * Resize the board
     */
    resize() {
        if (this.board) {
            this.board.resize();
        }
    }

    /**
     * Destroy the board
     */
    destroy() {
        if (this.board) {
            this.board.destroy();
        }
    }

    /**
     * Export current position as image
     */
    exportAsImage() {
        // This would require converting the board to canvas/image
        // Implementation depends on specific requirements
        console.log('Export as image not implemented');
    }

    /**
     * Get board statistics
     */
    getStats() {
        if (!this.game) return {};

        return {
            position: this.game.fen(),
            turn: this.game.turn(),
            moveNumber: this.game.moveNumber(),
            halfmoves: this.game.history().length,
            inCheck: this.game.in_check(),
            isGameOver: this.game.game_over(),
            legalMoves: this.game.moves().length
        };
    }

    /**
     * Set piece theme
     */
    setPieceTheme(theme) {
        this.pieceTheme = theme;
        this.boardConfig.pieceTheme = theme;

        if (this.board) {
            // Recreate board with new theme
            const currentPosition = this.getPosition();
            this.board = ChessBoard(this.containerId, this.boardConfig);
            this.setPosition(currentPosition);
        }
    }

    /**
     * Toggle coordinates display
     */
    toggleCoordinates() {
        this.showCoordinates = !this.showCoordinates;
        this.updatePositionInfo();
    }
}

// Create global chessboard handler instance
let chessboardHandler = null;

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    chessboardHandler = new ChessboardHandler('chessboard');
    window.chessboardHandler = chessboardHandler;

    // Set up move callback to update FEN input
    chessboardHandler.onMove((move, fen) => {
        const fenInput = document.getElementById('fen-input');
        if (fenInput) {
            fenInput.value = fen;
        }

        // Log move for debugging
        console.log('Move made:', move.san, 'New FEN:', fen);
    });
});
