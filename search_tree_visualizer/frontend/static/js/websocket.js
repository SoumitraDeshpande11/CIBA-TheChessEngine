/**
 * WebSocket Handler for Chess Search Tree Visualizer
 *
 * Manages real-time communication between the frontend and backend
 * for streaming search tree events and engine data.
 */

class WebSocketManager {
    constructor() {
        this.ws = null;
        this.isConnected = false;
        this.reconnectInterval = 5000;
        this.reconnectTimer = null;
        this.messageHandlers = new Map();
        this.connectionCallbacks = [];
        this.disconnectionCallbacks = [];
        this.eventQueue = [];
        this.maxQueueSize = 10000;

        // Statistics
        this.stats = {
            messagesReceived: 0,
            messagesSent: 0,
            reconnectAttempts: 0,
            lastActivity: null
        };

        this.setupEventHandlers();
    }

    /**
     * Connect to the WebSocket server
     */
    connect(url = null) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            console.log('WebSocket already connected');
            return;
        }

        // Determine WebSocket URL
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const defaultUrl = `${protocol}//${window.location.host}/ws`;
        const wsUrl = url || defaultUrl;

        console.log(`Connecting to WebSocket: ${wsUrl}`);

        try {
            this.ws = new WebSocket(wsUrl);
            this.setupWebSocketHandlers();
        } catch (error) {
            console.error('Failed to create WebSocket connection:', error);
            this.scheduleReconnect();
        }
    }

    /**
     * Setup WebSocket event handlers
     */
    setupWebSocketHandlers() {
        this.ws.onopen = (event) => {
            console.log('WebSocket connected successfully');
            this.isConnected = true;
            this.stats.reconnectAttempts = 0;
            this.updateConnectionStatus(true);

            // Clear any pending reconnect
            if (this.reconnectTimer) {
                clearTimeout(this.reconnectTimer);
                this.reconnectTimer = null;
            }

            // Send ping to establish connection
            this.sendMessage({
                type: 'ping',
                timestamp: Date.now()
            });

            // Process queued events
            this.processEventQueue();

            // Notify connection callbacks
            this.connectionCallbacks.forEach(callback => {
                try {
                    callback();
                } catch (error) {
                    console.error('Connection callback error:', error);
                }
            });
        };

        this.ws.onmessage = (event) => {
            this.stats.messagesReceived++;
            this.stats.lastActivity = Date.now();

            try {
                const data = JSON.parse(event.data);
                this.handleMessage(data);
            } catch (error) {
                console.error('Failed to parse WebSocket message:', error, event.data);
            }
        };

        this.ws.onclose = (event) => {
            console.log('WebSocket connection closed:', event.code, event.reason);
            this.isConnected = false;
            this.updateConnectionStatus(false);

            // Notify disconnection callbacks
            this.disconnectionCallbacks.forEach(callback => {
                try {
                    callback(event);
                } catch (error) {
                    console.error('Disconnection callback error:', error);
                }
            });

            // Schedule reconnect if not a normal closure
            if (event.code !== 1000) {
                this.scheduleReconnect();
            }
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            this.updateConnectionStatus(false);
        };
    }

    /**
     * Schedule automatic reconnection
     */
    scheduleReconnect() {
        if (this.reconnectTimer) {
            return;
        }

        this.stats.reconnectAttempts++;
        console.log(`Scheduling reconnect attempt ${this.stats.reconnectAttempts} in ${this.reconnectInterval}ms`);

        this.reconnectTimer = setTimeout(() => {
            this.reconnectTimer = null;
            this.connect();
        }, this.reconnectInterval);
    }

    /**
     * Send message to server
     */
    sendMessage(message) {
        if (!this.isConnected || this.ws.readyState !== WebSocket.OPEN) {
            console.warn('WebSocket not connected, queueing message');
            this.queueEvent(message);
            return false;
        }

        try {
            const messageStr = typeof message === 'string' ? message : JSON.stringify(message);
            this.ws.send(messageStr);
            this.stats.messagesSent++;
            return true;
        } catch (error) {
            console.error('Failed to send WebSocket message:', error);
            return false;
        }
    }

    /**
     * Queue event for when connection is restored
     */
    queueEvent(event) {
        if (this.eventQueue.length >= this.maxQueueSize) {
            // Remove oldest events to make room
            this.eventQueue.splice(0, Math.floor(this.maxQueueSize * 0.1));
        }

        this.eventQueue.push({
            event: event,
            timestamp: Date.now()
        });
    }

    /**
     * Process queued events
     */
    processEventQueue() {
        console.log(`Processing ${this.eventQueue.length} queued events`);

        while (this.eventQueue.length > 0) {
            const queued = this.eventQueue.shift();

            // Skip old events (older than 30 seconds)
            if (Date.now() - queued.timestamp > 30000) {
                continue;
            }

            if (!this.sendMessage(queued.event)) {
                // If send fails, put it back and stop processing
                this.eventQueue.unshift(queued);
                break;
            }
        }
    }

    /**
     * Handle incoming messages
     */
    handleMessage(data) {
        const messageType = data.type;

        // Handle built-in message types
        switch (messageType) {
            case 'pong':
                // Ping response - connection is alive
                break;

            case 'error':
                console.error('Server error:', data.message);
                break;

            case 'search_events':
                this.handleSearchEvents(data.events);
                break;

            case 'engine_status':
                this.handleEngineStatus(data.stats);
                break;

            case 'subscription_confirmed':
                console.log('Subscription confirmed for search:', data.search_id);
                break;

            default:
                // Check for registered handlers
                if (this.messageHandlers.has(messageType)) {
                    const handlers = this.messageHandlers.get(messageType);
                    handlers.forEach(handler => {
                        try {
                            handler(data);
                        } catch (error) {
                            console.error(`Message handler error for type ${messageType}:`, error);
                        }
                    });
                } else {
                    console.warn('Unhandled message type:', messageType, data);
                }
        }
    }

    /**
     * Handle search events from the engine
     */
    handleSearchEvents(events) {
        if (!events || !Array.isArray(events)) {
            return;
        }

        // Dispatch events to registered handlers
        events.forEach(event => {
            const eventType = event.event_type;

            // Fire specific event handlers
            if (this.messageHandlers.has(eventType)) {
                const handlers = this.messageHandlers.get(eventType);
                handlers.forEach(handler => {
                    try {
                        handler(event);
                    } catch (error) {
                        console.error(`Event handler error for ${eventType}:`, error);
                    }
                });
            }

            // Fire generic search event handlers
            if (this.messageHandlers.has('search_event')) {
                const handlers = this.messageHandlers.get('search_event');
                handlers.forEach(handler => {
                    try {
                        handler(event);
                    } catch (error) {
                        console.error('Search event handler error:', error);
                    }
                });
            }
        });
    }

    /**
     * Handle engine status updates
     */
    handleEngineStatus(stats) {
        if (this.messageHandlers.has('engine_status')) {
            const handlers = this.messageHandlers.get('engine_status');
            handlers.forEach(handler => {
                try {
                    handler(stats);
                } catch (error) {
                    console.error('Engine status handler error:', error);
                }
            });
        }
    }

    /**
     * Register message handler
     */
    onMessage(messageType, handler) {
        if (!this.messageHandlers.has(messageType)) {
            this.messageHandlers.set(messageType, []);
        }
        this.messageHandlers.get(messageType).push(handler);

        return () => this.offMessage(messageType, handler);
    }

    /**
     * Remove message handler
     */
    offMessage(messageType, handler) {
        if (this.messageHandlers.has(messageType)) {
            const handlers = this.messageHandlers.get(messageType);
            const index = handlers.indexOf(handler);
            if (index > -1) {
                handlers.splice(index, 1);
            }
        }
    }

    /**
     * Register connection callback
     */
    onConnect(callback) {
        this.connectionCallbacks.push(callback);

        // If already connected, call immediately
        if (this.isConnected) {
            try {
                callback();
            } catch (error) {
                console.error('Connection callback error:', error);
            }
        }
    }

    /**
     * Register disconnection callback
     */
    onDisconnect(callback) {
        this.disconnectionCallbacks.push(callback);
    }

    /**
     * Subscribe to specific search events
     */
    subscribeToSearch(searchId) {
        this.sendMessage({
            type: 'subscribe',
            search_id: searchId
        });
    }

    /**
     * Request engine status
     */
    requestEngineStatus() {
        this.sendMessage({
            type: 'get_status'
        });
    }

    /**
     * Send periodic ping to keep connection alive
     */
    startHeartbeat(interval = 30000) {
        setInterval(() => {
            if (this.isConnected) {
                this.sendMessage({
                    type: 'ping',
                    timestamp: Date.now()
                });
            }
        }, interval);
    }

    /**
     * Update connection status in UI
     */
    updateConnectionStatus(connected) {
        const statusElement = document.getElementById('connection-status');
        const statusText = document.getElementById('status-text');
        const statusIndicator = document.getElementById('status-indicator');

        if (statusElement) {
            if (connected) {
                statusElement.className = 'connection-status connected';
                statusText.textContent = 'Connected';
                statusIndicator.textContent = '●';
            } else {
                statusElement.className = 'connection-status disconnected';
                statusText.textContent = 'Disconnected';
                statusIndicator.textContent = '●';
            }
        }
    }

    /**
     * Setup keyboard shortcuts and other event handlers
     */
    setupEventHandlers() {
        // Handle page unload
        window.addEventListener('beforeunload', () => {
            this.close();
        });

        // Handle visibility change (tab switching)
        document.addEventListener('visibilitychange', () => {
            if (document.visibilityState === 'visible' && !this.isConnected) {
                // Try to reconnect when tab becomes visible
                setTimeout(() => this.connect(), 1000);
            }
        });
    }

    /**
     * Close WebSocket connection
     */
    close() {
        if (this.reconnectTimer) {
            clearTimeout(this.reconnectTimer);
            this.reconnectTimer = null;
        }

        if (this.ws) {
            this.ws.close(1000, 'Client disconnect');
            this.ws = null;
        }

        this.isConnected = false;
        this.updateConnectionStatus(false);
    }

    /**
     * Get connection statistics
     */
    getStats() {
        return {
            ...this.stats,
            isConnected: this.isConnected,
            queueSize: this.eventQueue.length,
            handlerCount: this.messageHandlers.size
        };
    }
}

// Create global WebSocket manager instance
const wsManager = new WebSocketManager();

// Auto-connect when page loads
window.addEventListener('DOMContentLoaded', () => {
    wsManager.connect();
    wsManager.startHeartbeat();
});

// Export for use in other modules
window.wsManager = wsManager;
