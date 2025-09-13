//! # Types Module
//!
//! Basic type definitions and aliases used throughout the Arceus chess engine.
//! This module provides fundamental types, constants, and utility structures.

use std::fmt;

/// Score type for position evaluation (in centipawns)
pub type Score = i32;

/// Depth type for search depth
pub type Depth = u8;

/// Ply type for search ply count
pub type Ply = u16;

/// Node count type
pub type NodeCount = u64;

/// Time type (milliseconds)
pub type TimeMs = u64;

/// Hash type for position hashing
pub type Hash = u64;

/// Score constants
pub const SCORE_MATE: Score = 32000;
pub const SCORE_MATED: Score = -32000;
pub const SCORE_DRAW: Score = 0;
pub const SCORE_INFINITE: Score = 32001;
pub const SCORE_NONE: Score = 32002;

/// Maximum search depth
pub const MAX_DEPTH: Depth = 127;

/// Maximum ply for search
pub const MAX_PLY: Ply = 1024;

/// Files on the chess board (a-h)
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
#[repr(u8)]
pub enum File {
    A = 0,
    B = 1,
    C = 2,
    D = 3,
    E = 4,
    F = 5,
    G = 6,
    H = 7,
}

impl File {
    /// All files
    pub const ALL: [File; 8] = [
        File::A,
        File::B,
        File::C,
        File::D,
        File::E,
        File::F,
        File::G,
        File::H,
    ];

    /// Convert to index (0-7)
    #[inline]
    pub const fn to_index(self) -> usize {
        self as usize
    }

    /// Create from index
    #[inline]
    pub const fn from_index(index: u8) -> Option<Self> {
        match index {
            0 => Some(File::A),
            1 => Some(File::B),
            2 => Some(File::C),
            3 => Some(File::D),
            4 => Some(File::E),
            5 => Some(File::F),
            6 => Some(File::G),
            7 => Some(File::H),
            _ => None,
        }
    }

    /// Get file character (a-h)
    pub const fn char(self) -> char {
        match self {
            File::A => 'a',
            File::B => 'b',
            File::C => 'c',
            File::D => 'd',
            File::E => 'e',
            File::F => 'f',
            File::G => 'g',
            File::H => 'h',
        }
    }
}

impl fmt::Display for File {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.char())
    }
}

/// Ranks on the chess board (1-8)
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
#[repr(u8)]
pub enum Rank {
    First = 0,
    Second = 1,
    Third = 2,
    Fourth = 3,
    Fifth = 4,
    Sixth = 5,
    Seventh = 6,
    Eighth = 7,
}

impl Rank {
    /// All ranks
    pub const ALL: [Rank; 8] = [
        Rank::First,
        Rank::Second,
        Rank::Third,
        Rank::Fourth,
        Rank::Fifth,
        Rank::Sixth,
        Rank::Seventh,
        Rank::Eighth,
    ];

    /// Convert to index (0-7)
    #[inline]
    pub const fn to_index(self) -> usize {
        self as usize
    }

    /// Create from index
    #[inline]
    pub const fn from_index(index: u8) -> Option<Self> {
        match index {
            0 => Some(Rank::First),
            1 => Some(Rank::Second),
            2 => Some(Rank::Third),
            3 => Some(Rank::Fourth),
            4 => Some(Rank::Fifth),
            5 => Some(Rank::Sixth),
            6 => Some(Rank::Seventh),
            7 => Some(Rank::Eighth),
            _ => None,
        }
    }

    /// Get rank number (1-8)
    pub const fn number(self) -> u8 {
        self as u8 + 1
    }

    /// Get rank character (1-8)
    pub const fn char(self) -> char {
        match self {
            Rank::First => '1',
            Rank::Second => '2',
            Rank::Third => '3',
            Rank::Fourth => '4',
            Rank::Fifth => '5',
            Rank::Sixth => '6',
            Rank::Seventh => '7',
            Rank::Eighth => '8',
        }
    }
}

impl fmt::Display for Rank {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.char())
    }
}

/// Chess board squares (0-63)
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Square(pub u8);

impl Square {
    /// Number of squares on the board
    pub const COUNT: usize = 64;

    /// Create a new square from coordinates
    #[inline]
    pub fn new(file: u8, rank: u8) -> Self {
        debug_assert!(file < 8 && rank < 8);
        Self(rank * 8 + file)
    }

    /// Get the file of this square
    #[inline]
    pub fn file(self) -> File {
        File::from_index(self.0 % 8).unwrap()
    }

    /// Get the rank of this square
    #[inline]
    pub fn rank(self) -> Rank {
        Rank::from_index(self.0 / 8).unwrap()
    }

    /// Get the square index (0-63)
    #[inline]
    pub fn index(self) -> usize {
        self.0 as usize
    }

    /// Create square from index
    #[inline]
    pub fn from_index(index: u8) -> Option<Self> {
        if index < 64 {
            Some(Self(index))
        } else {
            None
        }
    }

    /// Get algebraic notation (e.g., "e4")
    pub fn algebraic(self) -> String {
        format!("{}{}", self.file().char(), self.rank().char())
    }
}

impl fmt::Display for Square {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.algebraic())
    }
}

/// Direction for sliding piece attacks
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(i8)]
pub enum Direction {
    North = 8,
    South = -8,
    East = 1,
    West = -1,
    NorthEast = 9,
    NorthWest = 7,
    SouthEast = -7,
    SouthWest = -9,
}

impl Direction {
    /// All directions
    pub const ALL: [Direction; 8] = [
        Direction::North,
        Direction::South,
        Direction::East,
        Direction::West,
        Direction::NorthEast,
        Direction::NorthWest,
        Direction::SouthEast,
        Direction::SouthWest,
    ];

    /// Rook directions (straight)
    pub const ROOK: [Direction; 4] = [
        Direction::North,
        Direction::South,
        Direction::East,
        Direction::West,
    ];

    /// Bishop directions (diagonal)
    pub const BISHOP: [Direction; 4] = [
        Direction::NorthEast,
        Direction::NorthWest,
        Direction::SouthEast,
        Direction::SouthWest,
    ];

    /// Get direction value
    #[inline]
    pub const fn value(self) -> i8 {
        self as i8
    }
}

/// Castle type
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CastleType {
    Kingside,
    Queenside,
}

/// Game phase
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum GamePhase {
    Opening,
    Middlegame,
    Endgame,
}

/// Bound type for transposition table
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Bound {
    Exact, // PV node (exact score)
    Lower, // Beta cutoff (lower bound)
    Upper, // Alpha cutoff (upper bound)
}

/// Time control type
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TimeControlType {
    /// Fixed time per move
    MoveTime,
    /// Remaining time with increment
    GameTime,
    /// Search to fixed depth
    Depth,
    /// Search to fixed node count
    Nodes,
    /// Infinite search
    Infinite,
}

/// Search node type
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NodeType {
    /// PV node (principal variation)
    Pv,
    /// Cut node (beta cutoff expected)
    Cut,
    /// All node (no cutoff expected)
    All,
}

/// Utility functions for score manipulation
pub mod score_utils {
    use super::*;

    /// Check if score is mate
    #[inline]
    pub const fn is_mate(score: Score) -> bool {
        score.abs() > SCORE_MATE - MAX_PLY as Score
    }

    /// Check if score is mated
    #[inline]
    pub const fn is_mated(score: Score) -> bool {
        score < SCORE_MATED + MAX_PLY as Score
    }

    /// Get mate distance from score
    #[inline]
    pub const fn mate_distance(score: Score) -> Option<u16> {
        if is_mate(score) {
            Some(((SCORE_MATE - score.abs()) / 2) as u16)
        } else {
            None
        }
    }

    /// Create mate score for given distance
    #[inline]
    pub const fn mate_in(ply: u16) -> Score {
        SCORE_MATE - ply as Score
    }

    /// Create mated score for given distance
    #[inline]
    pub const fn mated_in(ply: u16) -> Score {
        SCORE_MATED + ply as Score
    }

    /// Normalize score from search perspective to position perspective
    #[inline]
    pub const fn normalize_from_search(score: Score, ply: u16) -> Score {
        if is_mate(score) {
            if score > 0 {
                score - ply as Score
            } else {
                score + ply as Score
            }
        } else {
            score
        }
    }

    /// Normalize score from position perspective to search perspective
    #[inline]
    pub const fn normalize_to_search(score: Score, ply: u16) -> Score {
        if is_mate(score) {
            if score > 0 {
                score + ply as Score
            } else {
                score - ply as Score
            }
        } else {
            score
        }
    }
}

/// Utility functions for depth manipulation
pub mod depth_utils {
    use super::*;

    /// Convert depth to ply
    #[inline]
    pub const fn depth_to_ply(depth: Depth) -> Ply {
        depth as Ply * 2
    }

    /// Convert ply to depth
    #[inline]
    pub const fn ply_to_depth(ply: Ply) -> Depth {
        (ply / 2) as Depth
    }

    /// Check if depth is valid
    #[inline]
    pub const fn is_valid_depth(depth: Depth) -> bool {
        depth <= MAX_DEPTH
    }
}

/// Utility functions for time management
pub mod time_utils {
    use super::*;

    /// Convert seconds to milliseconds
    #[inline]
    pub const fn seconds_to_ms(seconds: f64) -> TimeMs {
        (seconds * 1000.0) as TimeMs
    }

    /// Convert milliseconds to seconds
    #[inline]
    pub const fn ms_to_seconds(ms: TimeMs) -> f64 {
        ms as f64 / 1000.0
    }

    /// Get current time in milliseconds since epoch
    #[inline]
    pub fn current_time_ms() -> TimeMs {
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap_or_default()
            .as_millis() as TimeMs
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_file_operations() {
        assert_eq!(File::A.to_index(), 0);
        assert_eq!(File::H.to_index(), 7);
        assert_eq!(File::from_index(4), Some(File::E));
        assert_eq!(File::E.char(), 'e');
    }

    #[test]
    fn test_rank_operations() {
        assert_eq!(Rank::First.to_index(), 0);
        assert_eq!(Rank::Eighth.to_index(), 7);
        assert_eq!(Rank::from_index(3), Some(Rank::Fourth));
        assert_eq!(Rank::Fourth.number(), 4);
    }

    #[test]
    fn test_score_utils() {
        assert!(score_utils::is_mate(SCORE_MATE));
        assert!(score_utils::is_mated(SCORE_MATED));
        assert_eq!(score_utils::mate_distance(SCORE_MATE - 10), Some(5));
        assert_eq!(score_utils::mate_in(3), SCORE_MATE - 3);
    }

    #[test]
    fn test_depth_utils() {
        assert_eq!(depth_utils::depth_to_ply(5), 10);
        assert_eq!(depth_utils::ply_to_depth(10), 5);
        assert!(depth_utils::is_valid_depth(10));
        assert!(!depth_utils::is_valid_depth(200));
    }

    #[test]
    fn test_direction_values() {
        assert_eq!(Direction::North.value(), 8);
        assert_eq!(Direction::South.value(), -8);
        assert_eq!(Direction::East.value(), 1);
        assert_eq!(Direction::West.value(), -1);
    }
}
