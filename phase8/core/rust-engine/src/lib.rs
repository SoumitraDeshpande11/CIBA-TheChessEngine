//! Arceus Minimal Chess Engine - Phase 8
//!
//! This is a minimal but functional chess engine implementation for
//! Project Arceus Phase 8. It provides a clean, working foundation
//! for the polyglot architecture with Python FFI integration.

pub mod minimal_engine;

// Re-export the main types and functions
pub use minimal_engine::*;

// Export C FFI functions for Python integration
pub use minimal_engine::{
    engine_create, engine_create_from_fen, engine_destroy, engine_evaluate, engine_get_fen,
    engine_make_move, engine_search, free_string, CSearchResult,
};

/// Library version information
pub const VERSION: &str = env!("CARGO_PKG_VERSION");
pub const NAME: &str = env!("CARGO_PKG_NAME");

/// Initialize the engine library
pub fn init() {
    // Future: Initialize global state, logging, etc.
}

/// Get engine information
pub fn engine_info() -> String {
    format!("Arceus Minimal Engine v{} - Phase 8", VERSION)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_library_info() {
        assert_eq!(VERSION, "8.0.0");
        assert!(engine_info().contains("Arceus"));
    }

    #[test]
    fn test_engine_creation() {
        let engine = Engine::new();
        assert_eq!(engine.position().to_move, true);
    }

    #[test]
    fn test_ffi_integration() {
        let engine = engine_create();
        assert!(!engine.is_null());

        let result = engine_search(engine, 2);
        assert!(result.nodes > 0);

        engine_destroy(engine);
    }
}
