//! # Zobrist Hashing Module
//!
//! Zobrist hashing implementation for chess positions.
//! This module provides hash calculation for positions to enable
//! transposition table lookups and position repetition detection.

use crate::board::{Color, Piece, PieceType, Square};
use crate::movegen::CastlingRights;
use crate::types::Hash;
use std::sync::OnceLock;

/// Zobrist hash for chess positions
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default)]
pub struct ZobristHash(pub Hash);

impl ZobristHash {
    /// Create new empty hash
    pub fn new() -> Self {
        Self(0)
    }

    /// Create hash from raw value
    pub fn from_raw(value: Hash) -> Self {
        Self(value)
    }

    /// Toggle piece on square
    pub fn toggle_piece(&mut self, square: Square, piece: Piece) {
        self.0 ^= zobrist_piece(square, piece);
    }

    /// Toggle side to move
    pub fn toggle_side(&mut self) {
        self.0 ^= zobrist_side();
    }

    /// Toggle castling rights
    pub fn toggle_castling(&mut self, rights: CastlingRights) {
        self.0 ^= zobrist_castling(rights);
    }

    /// Toggle en passant square
    pub fn toggle_en_passant(&mut self, square: Square) {
        self.0 ^= zobrist_en_passant(square);
    }

    /// Get raw hash value
    pub fn value(self) -> Hash {
        self.0
    }

    /// XOR with another hash
    pub fn xor(&mut self, other: Self) {
        self.0 ^= other.0;
    }
}

impl std::fmt::Display for ZobristHash {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{:016x}", self.0)
    }
}

impl From<Hash> for ZobristHash {
    fn from(value: Hash) -> Self {
        Self(value)
    }
}

impl From<ZobristHash> for Hash {
    fn from(hash: ZobristHash) -> Self {
        hash.0
    }
}

/// Zobrist hash tables
#[derive(Debug)]
struct ZobristTables {
    pieces: [[[Hash; 64]; 6]; 2], // [color][piece_type][square]
    side: Hash,
    castling: [Hash; 16],  // All possible castling combinations
    en_passant: [Hash; 8], // En passant file
}

static ZOBRIST_TABLES: OnceLock<ZobristTables> = OnceLock::new();

/// Initialize Zobrist hash tables
pub fn init_zobrist() {
    use rand::{Rng, SeedableRng};
    let mut rng = rand::rngs::SmallRng::seed_from_u64(0x123456789ABCDEF0);

    let mut pieces = [[[0u64; 64]; 6]; 2];
    for color in 0..2 {
        for piece_type in 0..6 {
            for square in 0..64 {
                pieces[color][piece_type][square] = rng.gen();
            }
        }
    }

    let side = rng.gen();

    let mut castling = [0u64; 16];
    for i in 0..16 {
        castling[i] = rng.gen();
    }

    let mut en_passant = [0u64; 8];
    for i in 0..8 {
        en_passant[i] = rng.gen();
    }

    let tables = ZobristTables {
        pieces,
        side,
        castling,
        en_passant,
    };

    ZOBRIST_TABLES
        .set(tables)
        .expect("Failed to initialize Zobrist tables");
}

/// Get Zobrist hash for piece on square
fn zobrist_piece(square: Square, piece: Piece) -> Hash {
    let tables = ZOBRIST_TABLES
        .get()
        .expect("Zobrist tables not initialized");
    tables.pieces[piece.color.to_index()][piece.piece_type.to_index()][square.index() as usize]
}

/// Get Zobrist hash for side to move
fn zobrist_side() -> Hash {
    let tables = ZOBRIST_TABLES
        .get()
        .expect("Zobrist tables not initialized");
    tables.side
}

/// Get Zobrist hash for castling rights
fn zobrist_castling(rights: CastlingRights) -> Hash {
    let tables = ZOBRIST_TABLES
        .get()
        .expect("Zobrist tables not initialized");
    // Convert castling rights to index (0-15)
    let mut index = 0;
    if rights.has_white_kingside() {
        index |= 1;
    }
    if rights.has_white_queenside() {
        index |= 2;
    }
    if rights.has_black_kingside() {
        index |= 4;
    }
    if rights.has_black_queenside() {
        index |= 8;
    }
    tables.castling[index]
}

/// Get Zobrist hash for en passant file
fn zobrist_en_passant(square: Square) -> Hash {
    let tables = ZOBRIST_TABLES
        .get()
        .expect("Zobrist tables not initialized");
    tables.en_passant[square.file() as usize]
}

/// Calculate complete hash for a position
pub fn calculate_position_hash(
    pieces: &[[[crate::board::Bitboard; 6]; 2]],
    side_to_move: Color,
    castling_rights: CastlingRights,
    en_passant: Option<Square>,
) -> ZobristHash {
    let mut hash = ZobristHash::new();

    // Hash all pieces
    for color in [Color::White, Color::Black] {
        for piece_type in PieceType::ALL {
            let mut bitboard = pieces[color.to_index()][piece_type.to_index()];
            while let Some(square) = bitboard.pop_lsb() {
                let piece = Piece::new(color, piece_type);
                hash.toggle_piece(square, piece);
            }
        }
    }

    // Hash side to move (if black to move)
    if side_to_move == Color::Black {
        hash.toggle_side();
    }

    // Hash castling rights
    hash.toggle_castling(castling_rights);

    // Hash en passant
    if let Some(ep_square) = en_passant {
        hash.toggle_en_passant(ep_square);
    }

    hash
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::board::Position;

    #[test]
    fn test_zobrist_initialization() {
        init_zobrist();
        assert!(ZOBRIST_TABLES.get().is_some());
    }

    #[test]
    fn test_zobrist_hash_operations() {
        init_zobrist();

        let mut hash = ZobristHash::new();
        let square = Square::new(4, 3); // e4
        let piece = Piece::new(Color::White, PieceType::Pawn);

        // Toggle piece twice should return to original
        let original = hash.value();
        hash.toggle_piece(square, piece);
        assert_ne!(hash.value(), original);
        hash.toggle_piece(square, piece);
        assert_eq!(hash.value(), original);
    }

    #[test]
    fn test_side_toggle() {
        init_zobrist();

        let mut hash = ZobristHash::new();
        let original = hash.value();

        // Toggle side twice should return to original
        hash.toggle_side();
        assert_ne!(hash.value(), original);
        hash.toggle_side();
        assert_eq!(hash.value(), original);
    }

    #[test]
    fn test_different_pieces_different_hashes() {
        init_zobrist();

        let square = Square::new(4, 3);
        let white_pawn = Piece::new(Color::White, PieceType::Pawn);
        let black_pawn = Piece::new(Color::Black, PieceType::Pawn);
        let white_knight = Piece::new(Color::White, PieceType::Knight);

        let hash1 = zobrist_piece(square, white_pawn);
        let hash2 = zobrist_piece(square, black_pawn);
        let hash3 = zobrist_piece(square, white_knight);

        assert_ne!(hash1, hash2);
        assert_ne!(hash1, hash3);
        assert_ne!(hash2, hash3);
    }

    #[test]
    fn test_castling_rights_hash() {
        init_zobrist();

        let mut rights1 = CastlingRights::empty();
        let mut rights2 = CastlingRights::empty();

        let hash1 = zobrist_castling(rights1);
        let hash2 = zobrist_castling(rights2);
        assert_eq!(hash1, hash2); // Both empty

        // Add white kingside castling to rights2
        // This would require modifying CastlingRights to have a setter
        // For now, just test that the function doesn't panic
        let _ = zobrist_castling(rights1);
    }

    #[test]
    fn test_position_hash_consistency() {
        init_zobrist();

        let pos1 = Position::startpos();
        let pos2 = Position::startpos();

        assert_eq!(pos1.hash().value(), pos2.hash().value());
    }

    #[test]
    fn test_hash_display() {
        let hash = ZobristHash::from_raw(0x123456789ABCDEF0);
        assert_eq!(format!("{}", hash), "123456789abcdef0");
    }
}
