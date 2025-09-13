//! # Utilities Module
//!
//! Utility functions and helpers used throughout the Arceus chess engine.
//! This module provides common functionality, debug helpers, and convenience
//! functions that don't belong to specific engine components.

use std::fmt;
use std::time::{Duration, Instant};

/// Performance measurement utility
pub struct Timer {
    start: Instant,
    label: String,
}

impl Timer {
    /// Start a new timer with label
    pub fn new(label: &str) -> Self {
        Self {
            start: Instant::now(),
            label: label.to_string(),
        }
    }

    /// Get elapsed time
    pub fn elapsed(&self) -> Duration {
        self.start.elapsed()
    }

    /// Get elapsed time in milliseconds
    pub fn elapsed_ms(&self) -> u64 {
        self.elapsed().as_millis() as u64
    }

    /// Get elapsed time in microseconds
    pub fn elapsed_us(&self) -> u64 {
        self.elapsed().as_micros() as u64
    }

    /// Print elapsed time
    pub fn print_elapsed(&self) {
        println!("{}: {:.3}ms", self.label, self.elapsed_ms());
    }
}

impl Drop for Timer {
    fn drop(&mut self) {
        #[cfg(debug_assertions)]
        self.print_elapsed();
    }
}

/// Scoped timer for automatic timing
#[macro_export]
macro_rules! scoped_timer {
    ($label:expr) => {
        let _timer = $crate::utils::Timer::new($label);
    };
}

/// Memory usage utilities
pub mod memory {
    use std::alloc::{GlobalAlloc, Layout, System};
    use std::sync::atomic::{AtomicUsize, Ordering};

    /// Track memory allocations
    pub struct MemoryTracker {
        allocated: AtomicUsize,
        peak: AtomicUsize,
    }

    impl MemoryTracker {
        pub const fn new() -> Self {
            Self {
                allocated: AtomicUsize::new(0),
                peak: AtomicUsize::new(0),
            }
        }

        pub fn allocated(&self) -> usize {
            self.allocated.load(Ordering::Relaxed)
        }

        pub fn peak(&self) -> usize {
            self.peak.load(Ordering::Relaxed)
        }

        pub fn reset(&self) {
            self.allocated.store(0, Ordering::Relaxed);
            self.peak.store(0, Ordering::Relaxed);
        }

        fn record_allocation(&self, size: usize) {
            let new_total = self.allocated.fetch_add(size, Ordering::Relaxed) + size;
            self.peak.fetch_max(new_total, Ordering::Relaxed);
        }

        fn record_deallocation(&self, size: usize) {
            self.allocated.fetch_sub(size, Ordering::Relaxed);
        }
    }

    static MEMORY_TRACKER: MemoryTracker = MemoryTracker::new();

    /// Get global memory tracker
    pub fn tracker() -> &'static MemoryTracker {
        &MEMORY_TRACKER
    }

    /// Format bytes in human-readable format
    pub fn format_bytes(bytes: usize) -> String {
        const UNITS: &[&str] = &["B", "KB", "MB", "GB", "TB"];
        let mut size = bytes as f64;
        let mut unit_index = 0;

        while size >= 1024.0 && unit_index < UNITS.len() - 1 {
            size /= 1024.0;
            unit_index += 1;
        }

        if unit_index == 0 {
            format!("{} {}", bytes, UNITS[unit_index])
        } else {
            format!("{:.2} {}", size, UNITS[unit_index])
        }
    }
}

/// String utilities
pub mod string {
    /// Convert string to lowercase and trim whitespace
    pub fn normalize(s: &str) -> String {
        s.trim().to_lowercase()
    }

    /// Split string by whitespace and collect into vector
    pub fn split_words(s: &str) -> Vec<String> {
        s.split_whitespace().map(|w| w.to_string()).collect()
    }

    /// Join strings with separator
    pub fn join<T: AsRef<str>>(items: &[T], separator: &str) -> String {
        items
            .iter()
            .map(|s| s.as_ref())
            .collect::<Vec<_>>()
            .join(separator)
    }

    /// Truncate string to maximum length with ellipsis
    pub fn truncate(s: &str, max_len: usize) -> String {
        if s.len() <= max_len {
            s.to_string()
        } else if max_len <= 3 {
            "...".to_string()
        } else {
            format!("{}...", &s[..max_len - 3])
        }
    }
}

/// Math utilities
pub mod math {
    /// Clamp value between min and max
    pub fn clamp<T: PartialOrd>(value: T, min: T, max: T) -> T {
        if value < min {
            min
        } else if value > max {
            max
        } else {
            value
        }
    }

    /// Linear interpolation between two values
    pub fn lerp(a: f64, b: f64, t: f64) -> f64 {
        a + (b - a) * t
    }

    /// Map value from one range to another
    pub fn map_range(value: f64, from_min: f64, from_max: f64, to_min: f64, to_max: f64) -> f64 {
        let normalized = (value - from_min) / (from_max - from_min);
        lerp(to_min, to_max, normalized)
    }

    /// Calculate percentage
    pub fn percentage(part: f64, total: f64) -> f64 {
        if total == 0.0 {
            0.0
        } else {
            (part / total) * 100.0
        }
    }

    /// Round to nearest multiple
    pub fn round_to_multiple(value: f64, multiple: f64) -> f64 {
        (value / multiple).round() * multiple
    }
}

/// Debug utilities
pub mod debug {
    use std::fmt::Debug;

    /// Print debug information with file and line
    #[macro_export]
    macro_rules! debug_print {
        ($($arg:tt)*) => {
            #[cfg(debug_assertions)]
            println!("[{}:{}] {}", file!(), line!(), format!($($arg)*));
        };
    }

    /// Assert with custom message
    #[macro_export]
    macro_rules! assert_msg {
        ($condition:expr, $($arg:tt)*) => {
            if !$condition {
                panic!("Assertion failed: {}", format!($($arg)*));
            }
        };
    }

    /// Print variable name and value
    #[macro_export]
    macro_rules! debug_var {
        ($var:expr) => {
            #[cfg(debug_assertions)]
            println!("{} = {:?}", stringify!($var), $var);
        };
    }

    /// Hexdump utility for binary data
    pub fn hexdump(data: &[u8], bytes_per_line: usize) -> String {
        let mut result = String::new();

        for (i, chunk) in data.chunks(bytes_per_line).enumerate() {
            // Address
            result.push_str(&format!("{:08x}: ", i * bytes_per_line));

            // Hex bytes
            for byte in chunk {
                result.push_str(&format!("{:02x} ", byte));
            }

            // Padding for incomplete lines
            for _ in chunk.len()..bytes_per_line {
                result.push_str("   ");
            }

            // ASCII representation
            result.push_str(" |");
            for &byte in chunk {
                if byte.is_ascii_graphic() || byte == b' ' {
                    result.push(byte as char);
                } else {
                    result.push('.');
                }
            }
            result.push('|');
            result.push('\n');
        }

        result
    }
}

/// Bit manipulation utilities
pub mod bits {
    /// Count leading zeros
    #[inline]
    pub fn leading_zeros(value: u64) -> u32 {
        value.leading_zeros()
    }

    /// Count trailing zeros
    #[inline]
    pub fn trailing_zeros(value: u64) -> u32 {
        value.trailing_zeros()
    }

    /// Count set bits (population count)
    #[inline]
    pub fn popcount(value: u64) -> u32 {
        value.count_ones()
    }

    /// Get least significant bit
    #[inline]
    pub fn lsb(value: u64) -> u64 {
        value & value.wrapping_neg()
    }

    /// Clear least significant bit
    #[inline]
    pub fn clear_lsb(value: u64) -> u64 {
        value & (value - 1)
    }

    /// Check if value is power of 2
    #[inline]
    pub fn is_power_of_two(value: u64) -> bool {
        value != 0 && (value & (value - 1)) == 0
    }

    /// Round up to next power of 2
    pub fn next_power_of_two(mut value: u64) -> u64 {
        if value == 0 {
            return 1;
        }

        value -= 1;
        value |= value >> 1;
        value |= value >> 2;
        value |= value >> 4;
        value |= value >> 8;
        value |= value >> 16;
        value |= value >> 32;
        value + 1
    }

    /// Reverse bits
    #[inline]
    pub fn reverse_bits(value: u64) -> u64 {
        value.reverse_bits()
    }
}

/// Random number utilities
pub mod random {
    use std::sync::Mutex;

    static RNG: Mutex<Option<fastrand::Rng>> = Mutex::new(None);

    /// Initialize random number generator with seed
    pub fn init_with_seed(seed: u64) {
        let mut rng = RNG.lock().unwrap();
        *rng = Some(fastrand::Rng::with_seed(seed));
    }

    /// Initialize random number generator with random seed
    pub fn init() {
        init_with_seed(
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos() as u64,
        );
    }

    /// Get random u64
    pub fn u64() -> u64 {
        let mut rng = RNG.lock().unwrap();
        if rng.is_none() {
            init();
        }
        rng.as_mut().unwrap().u64(..)
    }

    /// Get random u32
    pub fn u32() -> u32 {
        let mut rng = RNG.lock().unwrap();
        if rng.is_none() {
            init();
        }
        rng.as_mut().unwrap().u32(..)
    }

    /// Get random boolean
    pub fn bool() -> bool {
        u32() & 1 == 1
    }

    /// Get random f64 between 0.0 and 1.0
    pub fn f64() -> f64 {
        let mut rng = RNG.lock().unwrap();
        if rng.is_none() {
            init();
        }
        rng.as_mut().unwrap().f64()
    }
}

/// Configuration utilities
pub mod config {
    use std::collections::HashMap;
    use std::str::FromStr;

    /// Simple configuration parser
    pub struct Config {
        values: HashMap<String, String>,
    }

    impl Config {
        pub fn new() -> Self {
            Self {
                values: HashMap::new(),
            }
        }

        /// Parse from string (key=value pairs, one per line)
        pub fn from_string(content: &str) -> Result<Self, String> {
            let mut config = Self::new();

            for (line_num, line) in content.lines().enumerate() {
                let line = line.trim();

                // Skip empty lines and comments
                if line.is_empty() || line.starts_with('#') || line.starts_with("//") {
                    continue;
                }

                // Parse key=value
                if let Some(eq_pos) = line.find('=') {
                    let key = line[..eq_pos].trim().to_string();
                    let value = line[eq_pos + 1..].trim().to_string();
                    config.values.insert(key, value);
                } else {
                    return Err(format!("Invalid config line {}: {}", line_num + 1, line));
                }
            }

            Ok(config)
        }

        /// Get string value
        pub fn get_string(&self, key: &str) -> Option<&String> {
            self.values.get(key)
        }

        /// Get parsed value
        pub fn get<T: FromStr>(&self, key: &str) -> Option<T> {
            self.values.get(key)?.parse().ok()
        }

        /// Get value with default
        pub fn get_or<T: FromStr>(&self, key: &str, default: T) -> T {
            self.get(key).unwrap_or(default)
        }

        /// Set value
        pub fn set<T: ToString>(&mut self, key: &str, value: T) {
            self.values.insert(key.to_string(), value.to_string());
        }

        /// Check if key exists
        pub fn contains(&self, key: &str) -> bool {
            self.values.contains_key(key)
        }

        /// Get all keys
        pub fn keys(&self) -> Vec<&String> {
            self.values.keys().collect()
        }
    }

    impl Default for Config {
        fn default() -> Self {
            Self::new()
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_timer() {
        let timer = Timer::new("test");
        std::thread::sleep(std::time::Duration::from_millis(1));
        assert!(timer.elapsed_ms() >= 1);
    }

    #[test]
    fn test_memory_format() {
        assert_eq!(memory::format_bytes(512), "512 B");
        assert_eq!(memory::format_bytes(1024), "1.00 KB");
        assert_eq!(memory::format_bytes(1536), "1.50 KB");
    }

    #[test]
    fn test_string_utils() {
        assert_eq!(string::normalize("  Hello World  "), "hello world");
        assert_eq!(string::split_words("a b c"), vec!["a", "b", "c"]);
        assert_eq!(string::join(&["a", "b", "c"], "-"), "a-b-c");
        assert_eq!(string::truncate("hello world", 8), "hello...");
    }

    #[test]
    fn test_math_utils() {
        assert_eq!(math::clamp(5, 1, 10), 5);
        assert_eq!(math::clamp(-1, 1, 10), 1);
        assert_eq!(math::clamp(15, 1, 10), 10);
        assert_eq!(math::lerp(0.0, 10.0, 0.5), 5.0);
        assert_eq!(math::percentage(25.0, 100.0), 25.0);
    }

    #[test]
    fn test_bit_utils() {
        assert_eq!(bits::popcount(0b1011), 3);
        assert_eq!(bits::lsb(0b1100), 0b0100);
        assert_eq!(bits::clear_lsb(0b1100), 0b1000);
        assert!(bits::is_power_of_two(8));
        assert!(!bits::is_power_of_two(6));
        assert_eq!(bits::next_power_of_two(5), 8);
    }

    #[test]
    fn test_config() {
        let config_str = r#"
            # This is a comment
            name=Arceus
            threads=4
            hash=256
            // Another comment style
            debug=true
        "#;

        let config = config::Config::from_string(config_str).unwrap();
        assert_eq!(config.get_string("name"), Some(&"Arceus".to_string()));
        assert_eq!(config.get::<u32>("threads"), Some(4));
        assert_eq!(config.get::<bool>("debug"), Some(true));
        assert_eq!(config.get_or::<u32>("unknown", 42), 42);
    }
}
