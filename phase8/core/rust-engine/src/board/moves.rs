//! # Moves Module
//!
//! Move representation and utilities for the Arceus chess engine.
//! This module provides efficient move encoding, decoding, and manipulation.

use crate::board::{PieceType, Square};
use std::fmt;

/// Move representation using 32-bit encoding
///
/// Bit layout:
/// - Bits 0-5: From square (0-63)
/// - Bits 6-11: To square (0-63)
/// - Bits 12-15: Move type (0-15)
/// - Bits 16-18: Promotion piece (0-7)
/// - Bits 19-31: Reserved for future use
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Move(pub u32);

impl Move {
    /// Null move constant
    pub const NULL: Move = Move(0);

    /// Bit masks for move encoding
    const FROM_MASK: u32 = 0x3F; // 6 bits
    const TO_MASK: u32 = 0x3F << 6; // 6 bits
    const TYPE_MASK: u32 = 0xF << 12; // 4 bits
    const PROMOTION_MASK: u32 = 0x7 << 16; // 3 bits

    /// Create a new move
    #[inline]
    pub fn new(from: Square, to: Square, move_type: MoveType) -> Self {
        let mut move_bits = 0u32;
        move_bits |= from.0 as u32;
        move_bits |= (to.0 as u32) << 6;
        move_bits |= (move_type as u32) << 12;

        Self(move_bits)
    }

    /// Create a promotion move
    #[inline]
    pub fn new_promotion(from: Square, to: Square, promotion: PieceType) -> Self {
        let mut move_bits = 0u32;
        move_bits |= from.0 as u32;
        move_bits |= (to.0 as u32) << 6;
        move_bits |= (MoveType::Promotion as u32) << 12;
        move_bits |= (promotion as u32) << 16;

        Self(move_bits)
    }

    /// Get the from square
    #[inline]
    pub fn from(self) -> Square {
        Square((self.0 & Self::FROM_MASK) as u8)
    }

    /// Get the to square
    #[inline]
    pub fn to(self) -> Square {
        Square(((self.0 & Self::TO_MASK) >> 6) as u8)
    }

    /// Get the move type
    #[inline]
    pub fn move_type(self) -> MoveType {
        MoveType::from_u32((self.0 & Self::TYPE_MASK) >> 12)
    }

    /// Get the promotion piece type (if any)
    #[inline]
    pub fn promotion(self) -> Option<PieceType> {
        if self.move_type() == MoveType::Promotion {
            Some(PieceType::from_u32((self.0 & Self::PROMOTION_MASK) >> 16))
        } else {
            None
        }
    }

    /// Check if this is a null move
    #[inline]
    pub fn is_null(self) -> bool {
        self.0 == 0
    }

    /// Check if this is a quiet move (no capture, no special move)
    #[inline]
    pub fn is_quiet(self) -> bool {
        matches!(self.move_type(), MoveType::Quiet)
    }

    /// Check if this is a capture move
    #[inline]
    pub fn is_capture(self) -> bool {
        matches!(self.move_type(), MoveType::Capture | MoveType::EnPassant)
    }

    /// Check if this is a castling move
    #[inline]
    pub fn is_castling(self) -> bool {
        matches!(self.move_type(), MoveType::Castle)
    }

    /// Check if this is a promotion move
    #[inline]
    pub fn is_promotion(self) -> bool {
        matches!(self.move_type(), MoveType::Promotion)
    }

    /// Check if this is an en passant move
    #[inline]
    pub fn is_en_passant(self) -> bool {
        matches!(self.move_type(), MoveType::EnPassant)
    }

    /// Get algebraic notation for the move
    pub fn algebraic(self) -> String {
        if self.is_null() {
            return "0000".to_string();
        }

        let mut result = format!("{}{}", self.from().algebraic(), self.to().algebraic());

        if let Some(promotion) = self.promotion() {
            result.push(promotion.char().to_ascii_lowercase());
        }

        result
    }

    /// Create move from algebraic notation (e.g., "e2e4", "e7e8q")
    pub fn from_algebraic(algebraic: &str) -> Option<Self> {
        if algebraic.len() < 4 {
            return None;
        }

        let chars: Vec<char> = algebraic.chars().collect();

        // Parse from square
        let from_file = (chars[0] as u8).wrapping_sub(b'a');
        let from_rank = (chars[1] as u8).wrapping_sub(b'1');
        if from_file >= 8 || from_rank >= 8 {
            return None;
        }
        let from = Square::new(from_file, from_rank);

        // Parse to square
        let to_file = (chars[2] as u8).wrapping_sub(b'a');
        let to_rank = (chars[3] as u8).wrapping_sub(b'1');
        if to_file >= 8 || to_rank >= 8 {
            return None;
        }
        let to = Square::new(to_file, to_rank);

        // Check for promotion
        if algebraic.len() == 5 {
            let promotion_char = chars[4].to_ascii_lowercase();
            let promotion = match promotion_char {
                'q' => PieceType::Queen,
                'r' => PieceType::Rook,
                'b' => PieceType::Bishop,
                'n' => PieceType::Knight,
                _ => return None,
            };
            Some(Self::new_promotion(from, to, promotion))
        } else {
            Some(Self::new(from, to, MoveType::Quiet))
        }
    }
}

impl fmt::Display for Move {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.algebraic())
    }
}

/// Move type enumeration
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum MoveType {
    Quiet = 0,
    DoublePush = 1,
    Castle = 2,
    Capture = 3,
    EnPassant = 4,
    Promotion = 5,
}

impl MoveType {
    /// Convert from u32 representation
    #[inline]
    pub fn from_u32(value: u32) -> Self {
        match value {
            0 => MoveType::Quiet,
            1 => MoveType::DoublePush,
            2 => MoveType::Castle,
            3 => MoveType::Capture,
            4 => MoveType::EnPassant,
            5 => MoveType::Promotion,
            _ => MoveType::Quiet, // Default fallback
        }
    }
}

/// Move list for storing generated moves
#[derive(Debug, Clone)]
pub struct MoveList {
    moves: Vec<Move>,
    size: usize,
}

impl MoveList {
    /// Create a new move list
    pub fn new() -> Self {
        Self {
            moves: Vec::with_capacity(256), // Pre-allocate for performance
            size: 0,
        }
    }

    /// Create a move list with specific capacity
    pub fn with_capacity(capacity: usize) -> Self {
        Self {
            moves: Vec::with_capacity(capacity),
            size: 0,
        }
    }

    /// Add a move to the list
    #[inline]
    pub fn push(&mut self, mv: Move) {
        if self.size < self.moves.capacity() {
            if self.size == self.moves.len() {
                self.moves.push(mv);
            } else {
                self.moves[self.size] = mv;
            }
            self.size += 1;
        }
    }

    /// Get the number of moves in the list
    #[inline]
    pub fn len(&self) -> usize {
        self.size
    }

    /// Check if the list is empty
    #[inline]
    pub fn is_empty(&self) -> bool {
        self.size == 0
    }

    /// Clear the move list
    #[inline]
    pub fn clear(&mut self) {
        self.size = 0;
    }

    /// Get a move by index
    #[inline]
    pub fn get(&self, index: usize) -> Option<Move> {
        if index < self.size {
            Some(self.moves[index])
        } else {
            None
        }
    }

    /// Get a slice of all moves
    #[inline]
    pub fn moves(&self) -> &[Move] {
        &self.moves[..self.size]
    }

    /// Iterator over moves
    pub fn iter(&self) -> std::slice::Iter<Move> {
        self.moves().iter()
    }

    /// Check if a move exists in the list
    pub fn contains(&self, mv: Move) -> bool {
        self.moves().contains(&mv)
    }

    /// Find a move by from and to squares
    pub fn find_move(&self, from: Square, to: Square) -> Option<Move> {
        self.moves()
            .iter()
            .find(|&&mv| mv.from() == from && mv.to() == to)
            .copied()
    }

    /// Sort moves by a scoring function
    pub fn sort_by<F>(&mut self, mut compare: F)
    where
        F: FnMut(&Move, &Move) -> std::cmp::Ordering,
    {
        self.moves[..self.size].sort_by(|a, b| compare(a, b));
    }

    /// Partition moves into captures and non-captures
    pub fn partition_captures(&mut self) -> usize {
        let mut i = 0;
        let mut j = self.size;

        while i < j {
            if self.moves[i].is_capture() {
                i += 1;
            } else {
                j -= 1;
                self.moves.swap(i, j);
            }
        }

        i // Return number of captures
    }
}

impl Default for MoveList {
    fn default() -> Self {
        Self::new()
    }
}

impl IntoIterator for MoveList {
    type Item = Move;
    type IntoIter = std::vec::IntoIter<Move>;

    fn into_iter(mut self) -> Self::IntoIter {
        self.moves.truncate(self.size);
        self.moves.into_iter()
    }
}

impl<'a> IntoIterator for &'a MoveList {
    type Item = &'a Move;
    type IntoIter = std::slice::Iter<'a, Move>;

    fn into_iter(self) -> Self::IntoIter {
        self.iter()
    }
}

/// Scored move for move ordering
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ScoredMove {
    pub mv: Move,
    pub score: i32,
}

impl ScoredMove {
    /// Create a new scored move
    #[inline]
    pub fn new(mv: Move, score: i32) -> Self {
        Self { mv, score }
    }
}

impl PartialOrd for ScoredMove {
    fn partial_cmp(&self, other: &Self) -> Option<std::cmp::Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for ScoredMove {
    fn cmp(&self, other: &Self) -> std::cmp::Ordering {
        // Higher scores first
        other.score.cmp(&self.score)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_move_creation() {
        let from = Square::new(4, 1); // e2
        let to = Square::new(4, 3); // e4
        let mv = Move::new(from, to, MoveType::DoublePush);

        assert_eq!(mv.from(), from);
        assert_eq!(mv.to(), to);
        assert_eq!(mv.move_type(), MoveType::DoublePush);
        assert!(!mv.is_null());
    }

    #[test]
    fn test_promotion_move() {
        let from = Square::new(4, 6); // e7
        let to = Square::new(4, 7); // e8
        let mv = Move::new_promotion(from, to, PieceType::Queen);

        assert_eq!(mv.from(), from);
        assert_eq!(mv.to(), to);
        assert_eq!(mv.move_type(), MoveType::Promotion);
        assert_eq!(mv.promotion(), Some(PieceType::Queen));
        assert!(mv.is_promotion());
    }

    #[test]
    fn test_algebraic_notation() {
        let mv = Move::from_algebraic("e2e4").unwrap();
        assert_eq!(mv.algebraic(), "e2e4");

        let promotion = Move::from_algebraic("e7e8q").unwrap();
        assert_eq!(promotion.algebraic(), "e7e8q");
        assert!(promotion.is_promotion());
    }

    #[test]
    fn test_move_list() {
        let mut list = MoveList::new();
        let mv1 = Move::new(Square::new(4, 1), Square::new(4, 3), MoveType::DoublePush);
        let mv2 = Move::new(Square::new(6, 0), Square::new(5, 2), MoveType::Quiet);

        list.push(mv1);
        list.push(mv2);

        assert_eq!(list.len(), 2);
        assert_eq!(list.get(0), Some(mv1));
        assert_eq!(list.get(1), Some(mv2));
        assert!(list.contains(mv1));
        assert!(list.contains(mv2));
    }

    #[test]
    fn test_null_move() {
        let null_move = Move::NULL;
        assert!(null_move.is_null());
        assert_eq!(null_move.algebraic(), "0000");
    }

    #[test]
    fn test_move_types() {
        let quiet = Move::new(Square::new(0, 0), Square::new(0, 1), MoveType::Quiet);
        let capture = Move::new(Square::new(0, 0), Square::new(0, 1), MoveType::Capture);
        let castle = Move::new(Square::new(0, 0), Square::new(0, 1), MoveType::Castle);

        assert!(quiet.is_quiet());
        assert!(capture.is_capture());
        assert!(castle.is_castling());
        assert!(!quiet.is_capture());
        assert!(!capture.is_quiet());
    }
}
