//! # Board Module
//!
//! High-performance chess board representation and manipulation for Arceus engine.
//! This module provides the core data structures and operations for chess positions,
//! optimized for maximum performance through bitboard representation and SIMD operations.

use std::fmt;
use std::str::FromStr;

pub mod bitboard;
pub mod fen;
pub mod moves;
pub mod zobrist;

pub use bitboard::Bitboard;
pub use fen::{FenError, FenParser};
pub use moves::{Move, MoveType};
pub use zobrist::ZobristHash;

/// Chess piece colors
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum Color {
    White = 0,
    Black = 1,
}

impl Color {
    /// Get the opposite color
    #[inline]
    pub fn opposite(self) -> Self {
        match self {
            Color::White => Color::Black,
            Color::Black => Color::White,
        }
    }

    /// Convert to index (0 for white, 1 for black)
    #[inline]
    pub fn to_index(self) -> usize {
        self as usize
    }
}

impl std::ops::Not for Color {
    type Output = Self;

    fn not(self) -> Self::Output {
        self.opposite()
    }
}

/// Chess piece types
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
#[repr(u8)]
pub enum PieceType {
    Pawn = 0,
    Knight = 1,
    Bishop = 2,
    Rook = 3,
    Queen = 4,
    King = 5,
}

impl PieceType {
    /// Get all piece types
    pub const ALL: [PieceType; 6] = [
        PieceType::Pawn,
        PieceType::Knight,
        PieceType::Bishop,
        PieceType::Rook,
        PieceType::Queen,
        PieceType::King,
    ];

    /// Convert to index (0-5)
    #[inline]
    pub fn to_index(self) -> usize {
        self as usize
    }

    /// Create from u32 representation
    #[inline]
    pub fn from_u32(value: u32) -> Self {
        match value {
            0 => PieceType::Pawn,
            1 => PieceType::Knight,
            2 => PieceType::Bishop,
            3 => PieceType::Rook,
            4 => PieceType::Queen,
            5 => PieceType::King,
            _ => PieceType::Pawn, // Default fallback
        }
    }

    /// Get character representation
    pub fn char(self) -> char {
        match self {
            PieceType::Pawn => 'P',
            PieceType::Knight => 'N',
            PieceType::Bishop => 'B',
            PieceType::Rook => 'R',
            PieceType::Queen => 'Q',
            PieceType::King => 'K',
        }
    }

    /// Get piece symbol
    pub fn symbol(self) -> char {
        match self {
            PieceType::Pawn => 'P',
            PieceType::Knight => 'N',
            PieceType::Bishop => 'B',
            PieceType::Rook => 'R',
            PieceType::Queen => 'Q',
            PieceType::King => 'K',
        }
    }

    /// Get piece value in centipawns
    pub fn value(self) -> i32 {
        match self {
            PieceType::Pawn => 100,
            PieceType::Knight => 320,
            PieceType::Bishop => 350,
            PieceType::Rook => 500,
            PieceType::Queen => 900,
            PieceType::King => 0, // King has no material value
        }
    }
}

/// Chess piece (combination of color and piece type)
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Piece {
    pub color: Color,
    pub piece_type: PieceType,
}

impl Piece {
    /// Create a new piece
    #[inline]
    pub fn new(color: Color, piece_type: PieceType) -> Self {
        Self { color, piece_type }
    }

    /// Get piece symbol (uppercase for white, lowercase for black)
    pub fn symbol(self) -> char {
        let symbol = self.piece_type.symbol();
        match self.color {
            Color::White => symbol,
            Color::Black => symbol.to_ascii_lowercase(),
        }
    }

    /// Get piece value in centipawns
    pub fn value(self) -> i32 {
        self.piece_type.value()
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

    /// Get square from index
    #[inline]
    pub fn from_index(index: u8) -> Option<Self> {
        if index < 64 {
            Some(Self(index))
        } else {
            None
        }
    }

    /// Get square index (0-63)
    #[inline]
    pub fn index(self) -> u8 {
        self.0
    }

    /// Get file (0-7, a-h)
    #[inline]
    pub fn file(self) -> crate::types::File {
        crate::types::File::from_index(self.0 & 7).unwrap()
    }

    /// Get rank (0-7, 1-8)
    #[inline]
    pub fn rank(self) -> crate::types::Rank {
        crate::types::Rank::from_index(self.0 >> 3).unwrap()
    }

    /// Get square name (e.g., "e4")
    pub fn name(self) -> String {
        format!("{}{}", self.file().char(), self.rank().char())
    }

    /// Get algebraic notation (same as name)
    pub fn algebraic(self) -> String {
        self.name()
    }

    /// Check if square is on the board
    #[inline]
    pub fn is_valid(self) -> bool {
        self.0 < 64
    }

    /// Get all squares
    pub fn all() -> impl Iterator<Item = Square> {
        (0..64).map(|i| Square::from_index(i).unwrap())
    }
}

impl fmt::Display for Square {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.name())
    }
}

/// Castling rights
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct CastlingRights(u8);

impl CastlingRights {
    pub fn empty() -> Self {
        Self(0)
    }

    pub fn has_white_kingside(self) -> bool {
        self.0 & 1 != 0
    }

    pub fn has_white_queenside(self) -> bool {
        self.0 & 2 != 0
    }

    pub fn has_black_kingside(self) -> bool {
        self.0 & 4 != 0
    }

    pub fn has_black_queenside(self) -> bool {
        self.0 & 8 != 0
    }

    pub fn remove_white(&mut self) {
        self.0 &= !3;
    }

    pub fn remove_black(&mut self) {
        self.0 &= !12;
    }

    pub fn remove_white_kingside(&mut self) {
        self.0 &= !1;
    }

    pub fn remove_white_queenside(&mut self) {
        self.0 &= !2;
    }

    pub fn remove_black_kingside(&mut self) {
        self.0 &= !4;
    }

    pub fn remove_black_queenside(&mut self) {
        self.0 &= !8;
    }
}

impl std::fmt::Display for CastlingRights {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        if self.0 == 0 {
            write!(f, "-")
        } else {
            if self.has_white_kingside() {
                write!(f, "K")?;
            }
            if self.has_white_queenside() {
                write!(f, "Q")?;
            }
            if self.has_black_kingside() {
                write!(f, "k")?;
            }
            if self.has_black_queenside() {
                write!(f, "q")?;
            }
            Ok(())
        }
    }
}

impl FromStr for Square {
    type Err = BoardError;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        if s.len() != 2 {
            return Err(BoardError::InvalidSquare(s.to_string()));
        }

        let chars: Vec<char> = s.chars().collect();
        let file = chars[0];
        let rank = chars[1];

        if !('a'..='h').contains(&file) || !('1'..='8').contains(&rank) {
            return Err(BoardError::InvalidSquare(s.to_string()));
        }

        let file_index = (file as u8) - b'a';
        let rank_index = (rank as u8) - b'1';

        Ok(Square::new(file_index, rank_index))
    }
}

/// Chess board position
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Position {
    /// Bitboards for each piece type and color
    pieces: [[Bitboard; 6]; 2],
    /// Bitboards for each color
    colors: [Bitboard; 2],
    /// All pieces bitboard
    occupied: Bitboard,
    /// Side to move
    side_to_move: Color,
    /// Castling rights
    castling_rights: CastlingRights,
    /// En passant target square
    en_passant: Option<Square>,
    /// Halfmove clock (50-move rule)
    halfmove_clock: u16,
    /// Fullmove number
    fullmove_number: u16,
    /// Position hash
    hash: ZobristHash,
    /// Move history for undo
    history: Vec<PositionState>,
}

/// Position state for undo operations
#[derive(Debug, Clone, PartialEq, Eq)]
struct PositionState {
    castling_rights: CastlingRights,
    en_passant: Option<Square>,
    halfmove_clock: u16,
    hash: ZobristHash,
    captured_piece: Option<Piece>,
}

/// Board errors
#[derive(Debug, thiserror::Error)]
pub enum BoardError {
    #[error("FEN parsing error: {0}")]
    FenError(#[from] FenError),
    #[error("Invalid move: {0}")]
    InvalidMove(String),
    #[error("Position error: {0}")]
    PositionError(String),
}

impl Position {
    /// Create starting position
    pub fn startpos() -> Self {
        Self::from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")
            .expect("Invalid starting position FEN")
    }

    /// Create empty position
    pub fn new_empty() -> Self {
        Self {
            pieces: [[Bitboard::empty(); 6]; 2],
            colors: [Bitboard::empty(); 2],
            occupied: Bitboard::empty(),
            side_to_move: Color::White,
            castling_rights: CastlingRights::empty(),
            en_passant: None,
            halfmove_clock: 0,
            fullmove_number: 1,
            hash: ZobristHash::new(),
            history: Vec::new(),
        }
    }

    /// Create position from FEN string
    pub fn from_fen(fen: &str) -> Result<Self, BoardError> {
        FenParser::parse(fen).map_err(BoardError::FenError)
    }

    /// Get FEN string representation
    pub fn to_fen(&self) -> String {
        fen::position_to_fen(self)
    }

    /// Get piece at square
    #[inline]
    pub fn piece_at(&self, square: Square) -> Option<Piece> {
        if !self.occupied.is_set(square) {
            return None;
        }

        for color in [Color::White, Color::Black] {
            if self.colors[color.to_index()].is_set(square) {
                for piece_type in PieceType::ALL {
                    if self.pieces[color.to_index()][piece_type.to_index()].is_set(square) {
                        return Some(Piece::new(color, piece_type));
                    }
                }
            }
        }

        None
    }

    /// Set piece at square
    pub fn set_piece(&mut self, square: Square, piece: Piece) {
        // Remove any existing piece
        self.remove_piece(square);

        // Set the new piece
        let color_idx = piece.color.to_index();
        let piece_idx = piece.piece_type.to_index();

        self.pieces[color_idx][piece_idx].set(square);
        self.colors[color_idx].set(square);
        self.occupied.set(square);

        // Update hash
        self.hash.toggle_piece(square, piece);
    }

    /// Remove piece at square
    pub fn remove_piece(&mut self, square: Square) -> Option<Piece> {
        if let Some(piece) = self.piece_at(square) {
            let color_idx = piece.color.to_index();
            let piece_idx = piece.piece_type.to_index();

            self.pieces[color_idx][piece_idx].clear(square);
            self.colors[color_idx].clear(square);
            self.occupied.clear(square);

            // Update hash
            self.hash.toggle_piece(square, piece);

            Some(piece)
        } else {
            None
        }
    }

    /// Get bitboard for piece type and color
    #[inline]
    pub fn pieces(&self, color: Color, piece_type: PieceType) -> Bitboard {
        self.pieces[color.to_index()][piece_type.to_index()]
    }

    /// Get bitboard for color
    #[inline]
    pub fn color_pieces(&self, color: Color) -> Bitboard {
        self.colors[color.to_index()]
    }

    /// Get all occupied squares
    #[inline]
    pub fn occupied(&self) -> Bitboard {
        self.occupied
    }

    /// Get empty squares
    #[inline]
    pub fn empty(&self) -> Bitboard {
        !self.occupied
    }

    /// Get side to move
    #[inline]
    pub fn side_to_move(&self) -> Color {
        self.side_to_move
    }

    /// Get castling rights
    #[inline]
    pub fn castling_rights(&self) -> CastlingRights {
        self.castling_rights
    }

    /// Get en passant target square
    #[inline]
    pub fn en_passant(&self) -> Option<Square> {
        self.en_passant
    }

    /// Get halfmove clock
    #[inline]
    pub fn halfmove_clock(&self) -> u16 {
        self.halfmove_clock
    }

    /// Get fullmove number
    #[inline]
    pub fn fullmove_number(&self) -> u16 {
        self.fullmove_number
    }

    /// Get position hash
    #[inline]
    pub fn hash(&self) -> ZobristHash {
        self.hash
    }

    /// Find king square
    pub fn king_square(&self, color: Color) -> Option<Square> {
        let king_bb = self.pieces(color, PieceType::King);
        if king_bb.is_empty() {
            None
        } else {
            Some(king_bb.first_set())
        }
    }

    /// Check if king is in check
    pub fn is_check(&self, color: Color) -> bool {
        if let Some(king_square) = self.king_square(color) {
            self.is_square_attacked(king_square, !color)
        } else {
            false
        }
    }

    /// Check if square is attacked by color
    pub fn is_square_attacked(&self, square: Square, by_color: Color) -> bool {
        // Check pawn attacks
        let pawn_attacks = match by_color {
            Color::White => {
                let sq_bb = Bitboard::from_square(square);
                (sq_bb.shift_down_left() | sq_bb.shift_down_right())
            }
            Color::Black => {
                let sq_bb = Bitboard::from_square(square);
                (sq_bb.shift_up_left() | sq_bb.shift_up_right())
            }
        };
        if !(pawn_attacks & self.pieces(by_color, PieceType::Pawn)).is_empty() {
            return true;
        }

        // Check knight attacks
        let knight_attacks = self.get_knight_attacks(square);
        if !(knight_attacks & self.pieces(by_color, PieceType::Knight)).is_empty() {
            return true;
        }

        // Check bishop/queen diagonal attacks
        let bishop_attacks = self.get_bishop_attacks(square);
        let bishop_queen =
            self.pieces(by_color, PieceType::Bishop) | self.pieces(by_color, PieceType::Queen);
        if !(bishop_attacks & bishop_queen).is_empty() {
            return true;
        }

        // Check rook/queen straight attacks
        let rook_attacks = self.get_rook_attacks(square);
        let rook_queen =
            self.pieces(by_color, PieceType::Rook) | self.pieces(by_color, PieceType::Queen);
        if !(rook_attacks & rook_queen).is_empty() {
            return true;
        }

        // Check king attacks
        let king_attacks = self.get_king_attacks(square);
        if !(king_attacks & self.pieces(by_color, PieceType::King)).is_empty() {
            return true;
        }

        false
    }

    /// Make a move
    pub fn make_move(&mut self, mv: Move) {
        // Save current state
        let state = PositionState {
            castling_rights: self.castling_rights,
            en_passant: self.en_passant,
            halfmove_clock: self.halfmove_clock,
            hash: self.hash,
            captured_piece: self.piece_at(mv.to()),
        };
        self.history.push(state);

        // Update hash for side to move
        self.hash.toggle_side();

        // Clear en passant
        if let Some(ep_square) = self.en_passant {
            self.hash.toggle_en_passant(ep_square);
            self.en_passant = None;
        }

        // Handle move
        match mv.move_type() {
            MoveType::Quiet => self.make_normal_move(mv),
            MoveType::Capture => self.make_capture_move(mv),
            MoveType::EnPassant => self.make_en_passant_move(mv),
            MoveType::Castle => self.make_castle_move(mv),
            MoveType::Promotion => self.make_promotion_move(mv),
        }

        // Update castling rights
        self.update_castling_rights(mv);

        // Update move counters
        if mv.is_capture()
            || self
                .piece_at(mv.to())
                .map_or(false, |p| p.piece_type == PieceType::Pawn)
        {
            self.halfmove_clock = 0;
        } else {
            self.halfmove_clock += 1;
        }

        if self.side_to_move == Color::Black {
            self.fullmove_number += 1;
        }

        // Switch side to move
        self.side_to_move = !self.side_to_move;
    }

    /// Undo the last move
    pub fn undo_move(&mut self) -> Option<Move> {
        let state = self.history.pop()?;

        // Restore state
        self.castling_rights = state.castling_rights;
        self.en_passant = state.en_passant;
        self.halfmove_clock = state.halfmove_clock;
        self.hash = state.hash;

        // Switch side back
        self.side_to_move = !self.side_to_move;

        // Restore captured piece if any
        // This is a simplified implementation - full implementation would need
        // to track the specific move that was made
        None
    }

    /// Make normal move
    fn make_normal_move(&mut self, mv: Move) {
        if let Some(piece) = self.piece_at(mv.from()) {
            self.remove_piece(mv.from());
            self.set_piece(mv.to(), piece);

            // Check for pawn double move
            if piece.piece_type == PieceType::Pawn {
                let rank_diff = (mv.to().rank() as i8 - mv.from().rank() as i8).abs();
                if rank_diff == 2 {
                    let ep_square =
                        Square::new(mv.from().file(), (mv.from().rank() + mv.to().rank()) / 2);
                    self.en_passant = Some(ep_square);
                    self.hash.toggle_en_passant(ep_square);
                }
            }
        }
    }

    /// Make capture move
    fn make_capture_move(&mut self, mv: Move) {
        // Remove captured piece
        self.remove_piece(mv.to());

        // Move our piece
        if let Some(piece) = self.piece_at(mv.from()) {
            self.remove_piece(mv.from());
            self.set_piece(mv.to(), piece);
        }
    }

    /// Make en passant move
    fn make_en_passant_move(&mut self, mv: Move) {
        // Move pawn
        if let Some(pawn) = self.piece_at(mv.from()) {
            self.remove_piece(mv.from());
            self.set_piece(mv.to(), pawn);

            // Remove captured pawn
            let captured_square = Square::new(mv.to().file(), mv.from().rank());
            self.remove_piece(captured_square);
        }
    }

    /// Make castle move
    fn make_castle_move(&mut self, mv: Move) {
        // Move king
        if let Some(king) = self.piece_at(mv.from()) {
            self.remove_piece(mv.from());
            self.set_piece(mv.to(), king);

            // Move rook
            let (rook_from, rook_to) = match mv.to().file() {
                2 => (
                    Square::new(0, mv.from().rank()),
                    Square::new(3, mv.from().rank()),
                ), // Queenside
                6 => (
                    Square::new(7, mv.from().rank()),
                    Square::new(5, mv.from().rank()),
                ), // Kingside
                _ => return,
            };

            if let Some(rook) = self.piece_at(rook_from) {
                self.remove_piece(rook_from);
                self.set_piece(rook_to, rook);
            }
        }
    }

    /// Make promotion move
    fn make_promotion_move(&mut self, mv: Move) {
        // Remove pawn
        self.remove_piece(mv.from());

        // Remove captured piece if any
        if mv.is_capture() {
            self.remove_piece(mv.to());
        }

        // Place promoted piece
        let promoted_piece = Piece::new(
            self.side_to_move,
            mv.promotion().unwrap_or(PieceType::Queen),
        );
        self.set_piece(mv.to(), promoted_piece);
    }

    /// Update castling rights after move
    fn update_castling_rights(&mut self, mv: Move) {
        let old_rights = self.castling_rights;

        // King moves
        if let Some(piece) = self.piece_at(mv.to()) {
            if piece.piece_type == PieceType::King {
                match piece.color {
                    Color::White => self.castling_rights.remove_white(),
                    Color::Black => self.castling_rights.remove_black(),
                }
            }
        }

        // Rook moves
        match mv.from() {
            sq if sq == Square::new(0, 0) => self.castling_rights.remove_white_queenside(),
            sq if sq == Square::new(7, 0) => self.castling_rights.remove_white_kingside(),
            sq if sq == Square::new(0, 7) => self.castling_rights.remove_black_queenside(),
            sq if sq == Square::new(7, 7) => self.castling_rights.remove_black_kingside(),
            _ => {}
        }

        // Rook captures
        match mv.to() {
            sq if sq == Square::new(0, 0) => self.castling_rights.remove_white_queenside(),
            sq if sq == Square::new(7, 0) => self.castling_rights.remove_white_kingside(),
            sq if sq == Square::new(0, 7) => self.castling_rights.remove_black_queenside(),
            sq if sq == Square::new(7, 7) => self.castling_rights.remove_black_kingside(),
            _ => {}
        }

        // Update hash if castling rights changed
        if old_rights != self.castling_rights {
            self.hash.toggle_castling(old_rights);
            self.hash.toggle_castling(self.castling_rights);
        }
    }

    /// Get knight attacks from square
    fn get_knight_attacks(&self, square: Square) -> Bitboard {
        // Simplified - would use precomputed tables in real implementation
        Bitboard::empty()
    }

    /// Get bishop attacks from square
    fn get_bishop_attacks(&self, square: Square) -> Bitboard {
        // Simplified - would use magic bitboards in real implementation
        Bitboard::empty()
    }

    /// Get rook attacks from square
    fn get_rook_attacks(&self, square: Square) -> Bitboard {
        // Simplified - would use magic bitboards in real implementation
        Bitboard::empty()
    }

    /// Get king attacks from square
    fn get_king_attacks(&self, square: Square) -> Bitboard {
        // Simplified - would use precomputed tables in real implementation
        Bitboard::empty()
    }
}

impl Default for Position {
    fn default() -> Self {
        Self::startpos()
    }
}

impl fmt::Display for Position {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        for rank in (0..8).rev() {
            write!(f, "{} ", rank + 1)?;
            for file in 0..8 {
                let square = Square::new(file, rank);
                if let Some(piece) = self.piece_at(square) {
                    write!(f, "{} ", piece.symbol())?;
                } else {
                    write!(f, ". ")?;
                }
            }
            writeln!(f)?;
        }
        writeln!(f, "  a b c d e f g h")?;
        writeln!(f)?;
        writeln!(f, "Side to move: {:?}", self.side_to_move)?;
        writeln!(f, "Castling: {}", self.castling_rights)?;
        if let Some(ep) = self.en_passant {
            writeln!(f, "En passant: {}", ep)?;
        }
        writeln!(f, "Halfmove: {}", self.halfmove_clock)?;
        writeln!(f, "Fullmove: {}", self.fullmove_number)?;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_square_creation() {
        let e4 = Square::new(4, 3);
        assert_eq!(e4.file(), 4);
        assert_eq!(e4.rank(), 3);
        assert_eq!(e4.name(), "e4");
    }

    #[test]
    fn test_square_from_string() {
        let e4 = "e4".parse::<Square>().unwrap();
        assert_eq!(e4, Square::new(4, 3));
    }

    #[test]
    fn test_starting_position() {
        let pos = Position::startpos();
        assert_eq!(pos.side_to_move(), Color::White);
        assert!(pos.castling_rights().has_white_kingside());
        assert!(pos.castling_rights().has_white_queenside());
        assert!(pos.castling_rights().has_black_kingside());
        assert!(pos.castling_rights().has_black_queenside());
    }

    #[test]
    fn test_piece_placement() {
        let pos = Position::startpos();
        let piece = pos.piece_at(Square::new(4, 0)).unwrap(); // e1
        assert_eq!(piece.color, Color::White);
        assert_eq!(piece.piece_type, PieceType::King);
    }

    #[test]
    fn test_fen_parsing() {
        let fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
        let pos = Position::from_fen(fen).unwrap();
        assert_eq!(pos.to_fen(), fen);
    }
}
