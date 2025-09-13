//! # Time Management Module
//!
//! Placeholder module for chess time management functionality.
//! This will be implemented with full time control logic including
//! move time allocation, time pressure handling, and search termination.

use crate::types::*;
use std::time::{Duration, Instant};

/// Time control settings
#[derive(Debug, Clone)]
pub enum TimeControl {
    /// Fixed time per move in milliseconds
    MoveTime(TimeMs),
    /// Game time with increment (remaining_ms, increment_ms)
    GameTime(TimeMs, TimeMs),
    /// Search to fixed depth
    Depth(Depth),
    /// Search to fixed node count
    Nodes(NodeCount),
    /// Infinite search
    Infinite,
}

/// Time manager for search control
pub struct TimeManager {
    time_control: Option<TimeControl>,
    start_time: Option<Instant>,
    allocated_time: Option<Duration>,
    max_time: Option<Duration>,
    nodes_limit: Option<NodeCount>,
    depth_limit: Option<Depth>,
}

impl TimeManager {
    /// Create new time manager
    pub fn new() -> Self {
        Self {
            time_control: None,
            start_time: None,
            allocated_time: None,
            max_time: None,
            nodes_limit: None,
            depth_limit: None,
        }
    }

    /// Set time control
    pub fn set_time_control(&mut self, time_control: TimeControl) {
        self.time_control = Some(time_control);
        self.start_time = Some(Instant::now());

        match &self.time_control {
            Some(TimeControl::MoveTime(ms)) => {
                self.allocated_time = Some(Duration::from_millis(*ms));
                self.max_time = Some(Duration::from_millis(*ms));
            }
            Some(TimeControl::GameTime(remaining_ms, increment_ms)) => {
                // Simple time allocation - use 1/30th of remaining time plus increment
                let allocated = (*remaining_ms / 30) + *increment_ms;
                self.allocated_time = Some(Duration::from_millis(allocated));
                self.max_time = Some(Duration::from_millis(*remaining_ms));
            }
            Some(TimeControl::Depth(depth)) => {
                self.depth_limit = Some(*depth);
            }
            Some(TimeControl::Nodes(nodes)) => {
                self.nodes_limit = Some(*nodes);
            }
            Some(TimeControl::Infinite) => {
                // No time limits
            }
            None => {}
        }
    }

    /// Check if search should stop due to time
    pub fn should_stop(&self) -> bool {
        if let Some(start) = self.start_time {
            let elapsed = start.elapsed();

            // Check allocated time
            if let Some(allocated) = self.allocated_time {
                if elapsed >= allocated {
                    return true;
                }
            }

            // Check maximum time (hard limit)
            if let Some(max_time) = self.max_time {
                if elapsed >= max_time {
                    return true;
                }
            }
        }

        false
    }

    /// Check if search should stop due to depth
    pub fn should_stop_depth(&self, current_depth: Depth) -> bool {
        if let Some(limit) = self.depth_limit {
            current_depth >= limit
        } else {
            false
        }
    }

    /// Check if search should stop due to node count
    pub fn should_stop_nodes(&self, current_nodes: NodeCount) -> bool {
        if let Some(limit) = self.nodes_limit {
            current_nodes >= limit
        } else {
            false
        }
    }

    /// Get elapsed time since search start
    pub fn elapsed_time(&self) -> Duration {
        if let Some(start) = self.start_time {
            start.elapsed()
        } else {
            Duration::from_secs(0)
        }
    }

    /// Get elapsed time in milliseconds
    pub fn elapsed_ms(&self) -> TimeMs {
        self.elapsed_time().as_millis() as TimeMs
    }

    /// Get remaining time
    pub fn remaining_time(&self) -> Option<Duration> {
        if let (Some(allocated), Some(start)) = (self.allocated_time, self.start_time) {
            let elapsed = start.elapsed();
            if elapsed < allocated {
                Some(allocated - elapsed)
            } else {
                Some(Duration::from_secs(0))
            }
        } else {
            None
        }
    }

    /// Get remaining time in milliseconds
    pub fn remaining_ms(&self) -> Option<TimeMs> {
        self.remaining_time().map(|d| d.as_millis() as TimeMs)
    }

    /// Calculate time allocation for iterative deepening
    pub fn time_for_depth(&self, depth: Depth) -> Option<Duration> {
        if let Some(allocated) = self.allocated_time {
            // Simple time allocation - more time for deeper searches
            let factor = match depth {
                1..=3 => 0.1,
                4..=6 => 0.2,
                7..=9 => 0.3,
                _ => 0.4,
            };
            Some(Duration::from_millis((allocated.as_millis() as f64 * factor) as u64))
        } else {
            None
        }
    }

    /// Reset time manager
    pub fn reset(&mut self) {
        self.time_control = None;
        self.start_time = None;
        self.allocated_time = None;
        self.max_time = None;
        self.nodes_limit = None;
        self.depth_limit = None;
    }

    /// Check if we have enough time for another iteration
    pub fn enough_time_for_iteration(&self, average_time_per_depth: Duration) -> bool {
        if let Some(remaining) = self.remaining_time() {
            // Need at least 2x average time for next iteration
            remaining > average_time_per_depth * 2
        } else {
            true // Infinite time
        }
    }

    /// Get time control information
    pub fn time_control(&self) -> &Option<TimeControl> {
        &self.time_control
    }

    /// Check if using infinite time
    pub fn is_infinite(&self) -> bool {
        matches!(self.time_control, Some(TimeControl::Infinite))
    }

    /// Get search limits summary
    pub fn limits_summary(&self) -> String {
        match &self.time_control {
            Some(TimeControl::MoveTime(ms)) => format!("Move time: {}ms", ms),
            Some(TimeControl::GameTime(remaining, increment)) => {
                format!("Game time: {}ms + {}ms increment", remaining, increment)
            }
            Some(TimeControl::Depth(depth)) => format!("Depth: {}", depth),
            Some(TimeControl::Nodes(nodes)) => format!("Nodes: {}", nodes),
            Some(TimeControl::Infinite) => "Infinite".to_string(),
            None => "No time control set".to_string(),
        }
    }
}

impl Default for TimeManager {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::thread;

    #[test]
    fn test_time_manager_creation() {
        let tm = TimeManager::new();
        assert!(tm.time_control.is_none());
        assert!(tm.start_time.is_none());
    }

    #[test]
    fn test_move_time_control() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::MoveTime(1000));

        assert!(tm.allocated_time.is_some());
        assert_eq!(tm.allocated_time.unwrap().as_millis(), 1000);
    }

    #[test]
    fn test_game_time_control() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::GameTime(60000, 1000));

        assert!(tm.allocated_time.is_some());
        // Should allocate 60000/30 + 1000 = 3000ms
        assert_eq!(tm.allocated_time.unwrap().as_millis(), 3000);
    }

    #[test]
    fn test_depth_control() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::Depth(10));

        assert_eq!(tm.depth_limit, Some(10));
        assert!(tm.should_stop_depth(10));
        assert!(!tm.should_stop_depth(9));
    }

    #[test]
    fn test_nodes_control() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::Nodes(1000000));

        assert_eq!(tm.nodes_limit, Some(1000000));
        assert!(tm.should_stop_nodes(1000000));
        assert!(!tm.should_stop_nodes(999999));
    }

    #[test]
    fn test_infinite_control() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::Infinite);

        assert!(tm.is_infinite());
        assert!(!tm.should_stop());
    }

    #[test]
    fn test_elapsed_time() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::MoveTime(1000));

        thread::sleep(Duration::from_millis(10));
        let elapsed = tm.elapsed_ms();
        assert!(elapsed >= 10);
        assert!(elapsed < 100); // Should be much less than 100ms
    }

    #[test]
    fn test_remaining_time() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::MoveTime(1000));

        let remaining = tm.remaining_ms().unwrap();
        assert!(remaining <= 1000);
        assert!(remaining > 900); // Should have most time remaining
    }

    #[test]
    fn test_time_allocation() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::MoveTime(1000));

        let time_for_depth_1 = tm.time_for_depth(1).unwrap();
        let time_for_depth_10 = tm.time_for_depth(10).unwrap();

        // Deeper searches should get more time
        assert!(time_for_depth_10 > time_for_depth_1);
    }

    #[test]
    fn test_reset() {
        let mut tm = TimeManager::new();
        tm.set_time_control(TimeControl::MoveTime(1000));

        tm.reset();
        assert!(tm.time_control.is_none());
        assert!(tm.start_time.is_none());
        assert!(tm.allocated_time.is_none());
    }
}
