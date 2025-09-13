/**
 * Tree Visualizer for Chess Search Tree
 *
 * Uses D3.js to create an interactive, animated tree visualization
 * that updates in real-time as the search progresses.
 */

class SearchTreeVisualizer {
    constructor(containerId) {
        this.container = d3.select(`#${containerId}`);
        this.svg = this.container.select('svg');
        this.width = 0;
        this.height = 0;
        this.margin = { top: 20, right: 20, bottom: 20, left: 20 };

        // Tree data
        this.treeData = null;
        this.nodes = new Map();
        this.links = [];
        this.rootNode = null;

        // D3 components
        this.tree = null;
        this.zoom = null;
        this.g = null; // Main group for zoom/pan

        // Animation settings
        this.animationDuration = 500;
        this.nodeRadius = 8;
        this.levelHeight = 80;

        // Tooltip
        this.tooltip = d3.select('#tooltip');

        // State
        this.isAnimating = false;
        this.showPruned = true;
        this.showEvaluations = true;
        this.autoExpand = true;

        // Node states and colors
        this.nodeColors = {
            exploring: '#f39c12',
            evaluated: '#2ecc71',
            pruned: '#e74c3c',
            cutoff: '#9b59b6',
            transposition: '#1abc9c',
            quiescence: '#34495e',
            terminal: '#95a5a6',
            pv: '#e74c3c'
        };

        this.initialize();
    }

    /**
     * Initialize the visualizer
     */
    initialize() {
        this.updateDimensions();
        this.setupSVG();
        this.setupZoom();
        this.setupTree();
        this.setupEventListeners();

        // Listen for window resize
        window.addEventListener('resize', () => {
            this.updateDimensions();
            this.update();
        });
    }

    /**
     * Update container dimensions
     */
    updateDimensions() {
        const containerNode = this.container.node();
        if (containerNode) {
            const rect = containerNode.getBoundingClientRect();
            this.width = rect.width - this.margin.left - this.margin.right;
            this.height = rect.height - this.margin.top - this.margin.bottom;

            this.svg
                .attr('width', rect.width)
                .attr('height', rect.height);
        }
    }

    /**
     * Setup SVG elements
     */
    setupSVG() {
        this.svg.selectAll('*').remove();

        // Create main group for zoom/pan
        this.g = this.svg.append('g')
            .attr('class', 'tree-group');

        // Add defs for gradients and patterns
        const defs = this.svg.append('defs');

        // Gradient for PV line
        const gradient = defs.append('linearGradient')
            .attr('id', 'pv-gradient')
            .attr('gradientUnits', 'userSpaceOnUse');

        gradient.append('stop')
            .attr('offset', '0%')
            .attr('stop-color', '#e74c3c')
            .attr('stop-opacity', 1);

        gradient.append('stop')
            .attr('offset', '100%')
            .attr('stop-color', '#c0392b')
            .attr('stop-opacity', 0.7);
    }

    /**
     * Setup zoom and pan behavior
     */
    setupZoom() {
        this.zoom = d3.zoom()
            .scaleExtent([0.1, 3])
            .on('zoom', (event) => {
                this.g.attr('transform', event.transform);
            });

        this.svg.call(this.zoom);

        // Add zoom controls
        this.addZoomControls();
    }

    /**
     * Add zoom control buttons
     */
    addZoomControls() {
        const controls = this.svg.append('g')
            .attr('class', 'zoom-controls')
            .attr('transform', `translate(${this.width - 100}, 20)`);

        // Zoom in button
        const zoomIn = controls.append('g')
            .attr('class', 'zoom-button')
            .style('cursor', 'pointer')
            .on('click', () => {
                this.svg.transition().duration(300)
                    .call(this.zoom.scaleBy, 1.5);
            });

        zoomIn.append('rect')
            .attr('width', 30)
            .attr('height', 30)
            .attr('rx', 5)
            .attr('fill', 'rgba(255,255,255,0.9)')
            .attr('stroke', '#3498db')
            .attr('stroke-width', 2);

        zoomIn.append('text')
            .attr('x', 15)
            .attr('y', 20)
            .attr('text-anchor', 'middle')
            .attr('font-size', '16px')
            .attr('fill', '#3498db')
            .text('+');

        // Zoom out button
        const zoomOut = controls.append('g')
            .attr('class', 'zoom-button')
            .attr('transform', 'translate(35, 0)')
            .style('cursor', 'pointer')
            .on('click', () => {
                this.svg.transition().duration(300)
                    .call(this.zoom.scaleBy, 0.75);
            });

        zoomOut.append('rect')
            .attr('width', 30)
            .attr('height', 30)
            .attr('rx', 5)
            .attr('fill', 'rgba(255,255,255,0.9)')
            .attr('stroke', '#3498db')
            .attr('stroke-width', 2);

        zoomOut.append('text')
            .attr('x', 15)
            .attr('y', 20)
            .attr('text-anchor', 'middle')
            .attr('font-size', '16px')
            .attr('fill', '#3498db')
            .text('−');
    }

    /**
     * Setup D3 tree layout
     */
    setupTree() {
        this.tree = d3.tree()
            .size([this.width, this.height])
            .separation((a, b) => a.parent === b.parent ? 1 : 1.2);
    }

    /**
     * Setup event listeners
     */
    setupEventListeners() {
        // Listen for search tree events
        if (window.wsManager) {
            window.wsManager.onMessage('search_start', (event) => {
                this.handleSearchStart(event);
            });

            window.wsManager.onMessage('node_enter', (event) => {
                this.handleNodeEnter(event);
            });

            window.wsManager.onMessage('node_exit', (event) => {
                this.handleNodeExit(event);
            });

            window.wsManager.onMessage('cutoff', (event) => {
                this.handleCutoff(event);
            });

            window.wsManager.onMessage('search_end', (event) => {
                this.handleSearchEnd(event);
            });
        }
    }

    /**
     * Handle search start event
     */
    handleSearchStart(event) {
        this.clear();
        console.log('Search started:', event);
    }

    /**
     * Handle node enter event
     */
    handleNodeEnter(event) {
        const nodeData = event.data;
        const nodeId = event.node_id;

        // Create node object
        const node = {
            id: nodeId,
            parentId: nodeData.parent_id,
            depth: nodeData.depth,
            ply: nodeData.ply,
            move: nodeData.move,
            alpha: nodeData.alpha,
            beta: nodeData.beta,
            score: nodeData.score,
            state: nodeData.state || 'exploring',
            evaluation: nodeData.evaluation,
            isPvNode: nodeData.is_pv_node,
            ttHit: nodeData.tt_hit,
            extensions: nodeData.extensions,
            reductions: nodeData.reductions,
            timestamp: nodeData.timestamp,
            children: [],
            _children: null, // For collapsing
            x: 0,
            y: 0,
            x0: 0,
            y0: 0
        };

        // Store node
        this.nodes.set(nodeId, node);

        // If this is the root node
        if (!nodeData.parent_id) {
            this.rootNode = node;
            this.treeData = node;
        } else {
            // Add to parent's children
            const parent = this.nodes.get(nodeData.parent_id);
            if (parent) {
                parent.children.push(node);
                node.parent = parent;
            }
        }

        // Update visualization if auto-expand is enabled
        if (this.autoExpand) {
            this.update();
        }
    }

    /**
     * Handle node exit event
     */
    handleNodeExit(event) {
        const nodeId = event.node_id;
        const node = this.nodes.get(nodeId);

        if (node) {
            node.state = 'evaluated';
            node.score = event.data.final_score;
            node.bestMove = event.data.best_move;

            this.updateNode(node);
        }
    }

    /**
     * Handle cutoff event
     */
    handleCutoff(event) {
        const nodeId = event.node_id;
        const node = this.nodes.get(nodeId);

        if (node) {
            node.state = 'cutoff';
            node.cutoffMove = event.data.cutoff_move;
            node.cutoffScore = event.data.cutoff_score;
            node.pruningType = event.data.pruning_type;

            this.updateNode(node);
        }
    }

    /**
     * Handle search end event
     */
    handleSearchEnd(event) {
        console.log('Search completed:', event);
        this.highlightPrincipalVariation();
    }

    /**
     * Update a specific node in the visualization
     */
    updateNode(node) {
        const selection = this.g.selectAll('.node')
            .filter(d => d.id === node.id);

        if (!selection.empty()) {
            // Update node appearance
            selection.select('circle')
                .transition()
                .duration(this.animationDuration / 2)
                .attr('fill', this.getNodeColor(node.state))
                .attr('stroke', this.getNodeStrokeColor(node.state));

            // Update node text if score is available
            if (node.score !== null) {
                selection.select('.score-text')
                    .text(this.formatScore(node.score));
            }
        }
    }

    /**
     * Update the entire tree visualization
     */
    update(source = null) {
        if (!this.treeData) return;

        if (this.isAnimating) return;
        this.isAnimating = true;

        // Compute new tree layout
        const hierarchy = d3.hierarchy(this.treeData, d => d.children);
        const treeNodes = this.tree(hierarchy);

        // Update node positions
        const nodes = treeNodes.descendants();
        const links = treeNodes.links();

        // Normalize for fixed-depth
        nodes.forEach(d => {
            d.y = d.depth * this.levelHeight;
        });

        // Center the tree
        const minX = d3.min(nodes, d => d.x);
        const maxX = d3.max(nodes, d => d.x);
        const centerX = this.width / 2;
        const offsetX = centerX - (minX + maxX) / 2;

        nodes.forEach(d => {
            d.x += offsetX;
        });

        this.updateNodes(nodes, source);
        this.updateLinks(links, source);

        // Store the old positions for transition
        nodes.forEach(d => {
            d.x0 = d.x;
            d.y0 = d.y;
        });

        this.isAnimating = false;
    }

    /**
     * Update nodes in the visualization
     */
    updateNodes(nodes, source) {
        const nodeSelection = this.g.selectAll('.node')
            .data(nodes, d => d.data.id);

        // Enter new nodes
        const nodeEnter = nodeSelection.enter()
            .append('g')
            .attr('class', 'node')
            .attr('transform', d => {
                const x = source ? source.x0 : d.x;
                const y = source ? source.y0 : d.y;
                return `translate(${x},${y})`;
            })
            .style('opacity', 0)
            .on('click', (event, d) => this.toggleNode(d))
            .on('mouseover', (event, d) => this.showTooltip(event, d))
            .on('mouseout', () => this.hideTooltip());

        // Add circles for nodes
        nodeEnter.append('circle')
            .attr('r', 0)
            .attr('fill', d => this.getNodeColor(d.data.state))
            .attr('stroke', d => this.getNodeStrokeColor(d.data.state))
            .attr('stroke-width', 2);

        // Add move text
        nodeEnter.append('text')
            .attr('class', 'move-text')
            .attr('dy', '-1.2em')
            .attr('text-anchor', 'middle')
            .style('font-size', '10px')
            .style('font-weight', 'bold')
            .style('fill', '#2c3e50')
            .text(d => this.getMoveText(d.data.move));

        // Add score text
        nodeEnter.append('text')
            .attr('class', 'score-text')
            .attr('dy', '0.3em')
            .attr('text-anchor', 'middle')
            .style('font-size', '8px')
            .style('fill', '#2c3e50')
            .text(d => this.formatScore(d.data.score));

        // Transition entering nodes
        nodeEnter.transition()
            .duration(this.animationDuration)
            .attr('transform', d => `translate(${d.x},${d.y})`)
            .style('opacity', 1);

        nodeEnter.select('circle')
            .transition()
            .duration(this.animationDuration)
            .attr('r', this.nodeRadius);

        // Update existing nodes
        const nodeUpdate = nodeEnter.merge(nodeSelection);

        nodeUpdate.transition()
            .duration(this.animationDuration)
            .attr('transform', d => `translate(${d.x},${d.y})`);

        nodeUpdate.select('circle')
            .transition()
            .duration(this.animationDuration)
            .attr('fill', d => this.getNodeColor(d.data.state))
            .attr('stroke', d => this.getNodeStrokeColor(d.data.state))
            .attr('r', this.nodeRadius);

        // Remove exiting nodes
        const nodeExit = nodeSelection.exit();

        nodeExit.transition()
            .duration(this.animationDuration)
            .attr('transform', d => {
                const x = source ? source.x : d.x;
                const y = source ? source.y : d.y;
                return `translate(${x},${y})`;
            })
            .style('opacity', 0)
            .remove();

        nodeExit.select('circle')
            .transition()
            .duration(this.animationDuration)
            .attr('r', 0);
    }

    /**
     * Update links in the visualization
     */
    updateLinks(links, source) {
        const linkSelection = this.g.selectAll('.link')
            .data(links, d => d.target.data.id);

        // Enter new links
        const linkEnter = linkSelection.enter()
            .insert('path', 'g')
            .attr('class', 'link')
            .attr('fill', 'none')
            .attr('stroke', '#bdc3c7')
            .attr('stroke-width', 2)
            .attr('d', d => {
                const x = source ? source.x0 : d.source.x;
                const y = source ? source.y0 : d.source.y;
                return this.diagonal({ source: { x, y }, target: { x, y } });
            })
            .style('opacity', 0);

        // Update existing links
        const linkUpdate = linkEnter.merge(linkSelection);

        linkUpdate.transition()
            .duration(this.animationDuration)
            .attr('d', d => this.diagonal(d))
            .style('opacity', 1);

        // Remove exiting links
        const linkExit = linkSelection.exit();

        linkExit.transition()
            .duration(this.animationDuration)
            .attr('d', d => {
                const x = source ? source.x : d.source.x;
                const y = source ? source.y : d.source.y;
                return this.diagonal({ source: { x, y }, target: { x, y } });
            })
            .style('opacity', 0)
            .remove();
    }

    /**
     * Create diagonal path for links
     */
    diagonal(d) {
        return d3.linkVertical()
            .x(d => d.x)
            .y(d => d.y)
            (d);
    }

    /**
     * Toggle node expansion/collapse
     */
    toggleNode(d) {
        if (d.data.children) {
            d.data._children = d.data.children;
            d.data.children = null;
        } else if (d.data._children) {
            d.data.children = d.data._children;
            d.data._children = null;
        }
        this.update(d);
    }

    /**
     * Show tooltip for node
     */
    showTooltip(event, d) {
        const nodeData = d.data;

        let content = `<strong>Node: ${nodeData.id}</strong><br/>`;
        content += `Depth: ${nodeData.depth}<br/>`;
        content += `Ply: ${nodeData.ply}<br/>`;

        if (nodeData.move) {
            content += `Move: ${nodeData.move.san || nodeData.move.uci}<br/>`;
        }

        content += `Alpha: ${nodeData.alpha}<br/>`;
        content += `Beta: ${nodeData.beta}<br/>`;

        if (nodeData.score !== null) {
            content += `Score: ${this.formatScore(nodeData.score)}<br/>`;
        }

        content += `State: ${nodeData.state}<br/>`;

        if (nodeData.isPvNode) {
            content += `<span style="color: #e74c3c;">PV Node</span><br/>`;
        }

        if (nodeData.ttHit) {
            content += `<span style="color: #1abc9c;">TT Hit</span><br/>`;
        }

        this.tooltip
            .style('display', 'block')
            .style('left', (event.pageX + 10) + 'px')
            .style('top', (event.pageY - 10) + 'px')
            .html(content);
    }

    /**
     * Hide tooltip
     */
    hideTooltip() {
        this.tooltip.style('display', 'none');
    }

    /**
     * Get node color based on state
     */
    getNodeColor(state) {
        return this.nodeColors[state] || '#95a5a6';
    }

    /**
     * Get node stroke color based on state
     */
    getNodeStrokeColor(state) {
        const color = d3.color(this.getNodeColor(state));
        return color.darker(0.5);
    }

    /**
     * Get move text for display
     */
    getMoveText(move) {
        if (!move) return '';
        return move.san || move.uci || '';
    }

    /**
     * Format score for display
     */
    formatScore(score) {
        if (score === null || score === undefined) return '';

        // Handle mate scores
        if (Math.abs(score) > 9000) {
            const mateIn = Math.ceil((10000 - Math.abs(score)) / 2);
            return score > 0 ? `M${mateIn}` : `-M${mateIn}`;
        }

        // Regular scores (in centipawns)
        const pawns = score / 100;
        return pawns.toFixed(1);
    }

    /**
     * Highlight the principal variation
     */
    highlightPrincipalVariation() {
        // Find the PV path from root to best leaf
        this.g.selectAll('.link')
            .classed('pv-line', false)
            .attr('stroke', '#bdc3c7')
            .attr('stroke-width', 2);

        this.g.selectAll('.node circle')
            .classed('pv-node', false);

        // TODO: Implement PV highlighting logic
        // This would require tracking the best moves at each node
    }

    /**
     * Clear the tree visualization
     */
    clear() {
        this.nodes.clear();
        this.treeData = null;
        this.rootNode = null;

        this.g.selectAll('.node').remove();
        this.g.selectAll('.link').remove();
    }

    /**
     * Center the tree view
     */
    centerTree() {
        if (!this.rootNode) return;

        const bounds = this.g.node().getBBox();
        const fullWidth = this.width;
        const fullHeight = this.height;
        const width = bounds.width;
        const height = bounds.height;
        const midX = bounds.x + width / 2;
        const midY = bounds.y + height / 2;

        if (width === 0 || height === 0) return;

        const scale = Math.min(fullWidth / width, fullHeight / height) * 0.9;
        const translate = [fullWidth / 2 - scale * midX, fullHeight / 2 - scale * midY];

        this.svg.transition()
            .duration(750)
            .call(this.zoom.transform, d3.zoomIdentity.translate(translate[0], translate[1]).scale(scale));
    }

    /**
     * Fit tree to view
     */
    fitToView() {
        this.centerTree();
    }

    /**
     * Update visualization settings
     */
    updateSettings(settings) {
        this.showPruned = settings.showPruned !== undefined ? settings.showPruned : this.showPruned;
        this.showEvaluations = settings.showEvaluations !== undefined ? settings.showEvaluations : this.showEvaluations;
        this.autoExpand = settings.autoExpand !== undefined ? settings.autoExpand : this.autoExpand;

        if (settings.animationSpeed) {
            switch (settings.animationSpeed) {
                case 'slow': this.animationDuration = 1000; break;
                case 'medium': this.animationDuration = 500; break;
                case 'fast': this.animationDuration = 200; break;
                case 'instant': this.animationDuration = 0; break;
            }
        }

        // Update display
        this.update();
    }

    /**
     * Export tree as SVG
     */
    exportSVG() {
        const svgNode = this.svg.node();
        const serializer = new XMLSerializer();
        return serializer.serializeToString(svgNode);
    }

    /**
     * Get tree statistics
     */
    getStats() {
        return {
            totalNodes: this.nodes.size,
            treeDepth: this.getMaxDepth(),
            expandedNodes: this.getExpandedNodeCount()
        };
    }

    /**
     * Get maximum depth of the tree
     */
    getMaxDepth() {
        let maxDepth = 0;
        this.nodes.forEach(node => {
            if (node.depth > maxDepth) {
                maxDepth = node.depth;
            }
        });
        return maxDepth;
    }

    /**
     * Get count of expanded nodes
     */
    getExpandedNodeCount() {
        let count = 0;
        this.nodes.forEach(node => {
            if (node.children && node.children.length > 0) {
                count++;
            }
        });
        return count;
    }
}

// Create global tree visualizer instance
let treeVisualizer = null;

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    treeVisualizer = new SearchTreeVisualizer('tree-svg');
    window.treeVisualizer = treeVisualizer;
});
