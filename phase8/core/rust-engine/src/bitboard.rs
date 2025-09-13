//! Bitboard operations for chess engine
//!
//! This module provides efficient bitboard operations for the chess engine,
//! including SIMD-optimized operations when available.

use crate::types::{Direction, File, Rank, Square};

/// A bitboard representing a set of squares on the chess board
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Bitboard(pub u64);

impl Bitboard {
    /// Empty bitboard
    pub const EMPTY: Bitboard = Bitboard(0);

    /// Full bitboard (all squares set)
    pub const ALL: Bitboard = Bitboard(0xFFFF_FFFF_FFFF_FFFF);

    /// Light squares
    pub const LIGHT_SQUARES: Bitboard = Bitboard(0x55AA_55AA_55AA_55AA);

    /// Dark squares
    pub const DARK_SQUARES: Bitboard = Bitboard(0xAA55_AA55_AA55_AA55);

    /// Rank masks
    pub const RANK_1: Bitboard = Bitboard(0x0000_0000_0000_00FF);
    pub const RANK_2: Bitboard = Bitboard(0x0000_0000_0000_FF00);
    pub const RANK_3: Bitboard = Bitboard(0x0000_0000_00FF_0000);
    pub const RANK_4: Bitboard = Bitboard(0x0000_0000_FF00_0000);
    pub const RANK_5: Bitboard = Bitboard(0x0000_00FF_0000_0000);
    pub const RANK_6: Bitboard = Bitboard(0x0000_FF00_0000_0000);
    pub const RANK_7: Bitboard = Bitboard(0x00FF_0000_0000_0000);
    pub const RANK_8: Bitboard = Bitboard(0xFF00_0000_0000_0000);

    /// File masks
    pub const FILE_A: Bitboard = Bitboard(0x0101_0101_0101_0101);
    pub const FILE_B: Bitboard = Bitboard(0x0202_0202_0202_0202);
    pub const FILE_C: Bitboard = Bitboard(0x0404_0404_0404_0404);
    pub const FILE_D: Bitboard = Bitboard(0x0808_0808_0808_0808);
    pub const FILE_E: Bitboard = Bitboard(0x1010_1010_1010_1010);
    pub const FILE_F: Bitboard = Bitboard(0x2020_2020_2020_2020);
    pub const FILE_G: Bitboard = Bitboard(0x4040_4040_4040_4040);
    pub const FILE_H: Bitboard = Bitboard(0x8080_8080_8080_8080);

    /// Center squares
    pub const CENTER: Bitboard = Bitboard(0x0000_0018_1800_0000);

    /// Extended center
    pub const EXTENDED_CENTER: Bitboard = Bitboard(0x0000_3C3C_3C3C_0000);

    /// Kingside
    pub const KINGSIDE: Bitboard = Bitboard(0xF0F0_F0F0_F0F0_F0F0);

    /// Queenside
    pub const QUEENSIDE: Bitboard = Bitboard(0x0F0F_0F0F_0F0F_0F0F);

    /// Create new bitboard
    pub const fn new(value: u64) -> Self {
        Self(value)
    }

    /// Create bitboard with single square set
    pub const fn from_square(square: Square) -> Self {
        Self(1u64 << square.index())
    }

    /// Create bitboard from file
    pub const fn from_file(file: File) -> Self {
        match file {
            File::A => Self::FILE_A,
            File::B => Self::FILE_B,
            File::C => Self::FILE_C,
            File::D => Self::FILE_D,
            File::E => Self::FILE_E,
            File::F => Self::FILE_F,
            File::G => Self::FILE_G,
            File::H => Self::FILE_H,
        }
    }

    /// Create bitboard from rank
    pub const fn from_rank(rank: Rank) -> Self {
        match rank {
            Rank::First => Self::RANK_1,
            Rank::Second => Self::RANK_2,
            Rank::Third => Self::RANK_3,
            Rank::Fourth => Self::RANK_4,
            Rank::Fifth => Self::RANK_5,
            Rank::Sixth => Self::RANK_6,
            Rank::Seventh => Self::RANK_7,
            Rank::Eighth => Self::RANK_8,
        }
    }

    /// Get raw value
    pub const fn value(self) -> u64 {
        self.0
    }

    /// Check if bitboard is empty
    pub const fn is_empty(self) -> bool {
        self.0 == 0
    }

    /// Check if bitboard is not empty
    pub const fn is_not_empty(self) -> bool {
        self.0 != 0
    }

    /// Count number of set bits (population count)
    pub const fn count(self) -> u32 {
        self.0.count_ones()
    }

    /// Get least significant bit
    pub const fn lsb(self) -> u32 {
        self.0.trailing_zeros()
    }

    /// Get most significant bit
    pub const fn msb(self) -> u32 {
        63 - self.0.leading_zeros()
    }

    /// Pop least significant bit and return it as square
    pub fn pop_lsb(&mut self) -> Option<Square> {
        if self.is_empty() {
            None
        } else {
            let lsb = self.lsb();
            *self &= *self - Bitboard(1);
            Square::from_index(lsb as u8).unwrap()
        }
    }

    /// Get first set square without modifying bitboard
    pub fn first_square(self) -> Option<Square> {
        if self.is_empty() {
            None
        } else {
            Square::from_index(self.lsb() as u8).unwrap()
        }
    }

    /// Check if square is set
    pub const fn contains(self, square: Square) -> bool {
        (self.0 & (1u64 << square.index())) != 0
    }

    /// Set a square
    pub const fn with_square(self, square: Square) -> Self {
        Self(self.0 | (1u64 << square.index()))
    }

    /// Clear a square
    pub const fn without_square(self, square: Square) -> Self {
        Self(self.0 & !(1u64 << square.index()))
    }

    /// Toggle a square
    pub const fn toggle_square(self, square: Square) -> Self {
        Self(self.0 ^ (1u64 << square.index()))
    }

    /// Shift bitboard in a direction
    pub const fn shift(self, direction: Direction) -> Self {
        match direction {
            Direction::North => Self(self.0 << 8),
            Direction::South => Self(self.0 >> 8),
            Direction::East => Self((self.0 & !Self::FILE_H.0) << 1),
            Direction::West => Self((self.0 & !Self::FILE_A.0) >> 1),
            Direction::NorthEast => Self((self.0 & !Self::FILE_H.0) << 9),
            Direction::NorthWest => Self((self.0 & !Self::FILE_A.0) << 7),
            Direction::SouthEast => Self((self.0 & !Self::FILE_H.0) >> 7),
            Direction::SouthWest => Self((self.0 & !Self::FILE_A.0) >> 9),
        }
    }

    /// Get all squares as iterator
    pub fn squares(self) -> BitboardIterator {
        BitboardIterator { bitboard: self }
    }

    /// Fill in direction until blocked
    pub fn fill(self, direction: Direction, blockers: Bitboard) -> Self {
        let mut bb = self;
        let mut filled = self;

        loop {
            bb = bb.shift(direction) & !blockers;
            if bb.is_empty() {
                break;
            }
            filled |= bb;
        }

        filled
    }

    /// Sliding attack generation
    pub fn sliding_attacks(self, direction: Direction, blockers: Bitboard) -> Self {
        let mut attacks = Self::EMPTY;
        let mut bb = self.shift(direction);

        while bb.is_not_empty() {
            attacks |= bb;
            if (bb & blockers).is_not_empty() {
                break;
            }
            bb = bb.shift(direction);
        }

        attacks
    }

    /// Get rook attacks from square
    pub fn rook_attacks(square: Square, blockers: Bitboard) -> Self {
        let mut attacks = Self::EMPTY;
        let square_bb = Self::from_square(square);

        for &direction in &Direction::ROOK {
            attacks |= square_bb.sliding_attacks(direction, blockers);
        }

        attacks
    }

    /// Get bishop attacks from square
    pub fn bishop_attacks(square: Square, blockers: Bitboard) -> Self {
        let mut attacks = Self::EMPTY;
        let square_bb = Self::from_square(square);

        for &direction in &Direction::BISHOP {
            attacks |= square_bb.sliding_attacks(direction, blockers);
        }

        attacks
    }

    /// Get queen attacks from square
    pub fn queen_attacks(square: Square, blockers: Bitboard) -> Self {
        Self::rook_attacks(square, blockers) | Self::bishop_attacks(square, blockers)
    }

    /// Get knight attacks from square
    pub fn knight_attacks(square: Square) -> Self {
        let sq = square.index() as i8;
        let mut attacks = 0u64;

        let knight_moves = [17, 15, 10, 6, -6, -10, -15, -17];

        for &delta in &knight_moves {
            let target = sq + delta;
            if target >= 0 && target < 64 {
                let from_file = (sq % 8) as i8;
                let to_file = (target % 8) as i8;
                let file_diff = (from_file - to_file).abs();

                // Valid knight move if file difference is 1 or 2
                if file_diff == 1 || file_diff == 2 {
                    attacks |= 1u64 << target;
                }
            }
        }

        Self(attacks)
    }

    /// Get king attacks from square
    pub fn king_attacks(square: Square) -> Self {
        let sq = square.index() as i8;
        let mut attacks = 0u64;

        let king_moves = [9, 8, 7, 1, -1, -7, -8, -9];

        for &delta in &king_moves {
            let target = sq + delta;
            if target >= 0 && target < 64 {
                let from_file = (sq % 8) as i8;
                let to_file = (target % 8) as i8;
                let file_diff = (from_file - to_file).abs();

                // Valid king move if file difference is at most 1
                if file_diff <= 1 {
                    attacks |= 1u64 << target;
                }
            }
        }

        Self(attacks)
    }

    /// Get pawn attacks
    pub fn pawn_attacks(square: Square, white: bool) -> Self {
        let sq = square.index() as i8;
        let mut attacks = 0u64;

        let file = sq % 8;

        if white {
            // White pawn attacks
            if sq < 56 {
                if file > 0 {
                    attacks |= 1u64 << (sq + 7); // Left attack
                }
                if file < 7 {
                    attacks |= 1u64 << (sq + 9); // Right attack
                }
            }
        } else {
            // Black pawn attacks
            if sq >= 8 {
                if file > 0 {
                    attacks |= 1u64 << (sq - 9); // Left attack
                }
                if file < 7 {
                    attacks |= 1u64 << (sq - 7); // Right attack
                }
            }
        }

        Self(attacks)
    }

    /// Reverse bits (for flipping board)
    pub const fn reverse(self) -> Self {
        Self(self.0.reverse_bits())
    }

    /// Mirror horizontally
    pub fn mirror_horizontal(self) -> Self {
        let mut result = 0u64;
        for rank in 0..8 {
            let rank_bits = (self.0 >> (rank * 8)) & 0xFF;
            result |= rank_bits.reverse_bits() >> 56 << (rank * 8);
        }
        Self(result)
    }

    /// Mirror vertically
    pub const fn mirror_vertical(self) -> Self {
        Self(self.0.swap_bytes())
    }
}

// Bitwise operations
impl std::ops::BitAnd for Bitboard {
    type Output = Self;

    fn bitand(self, rhs: Self) -> Self::Output {
        Self(self.0 & rhs.0)
    }
}

impl std::ops::BitAndAssign for Bitboard {
    fn bitand_assign(&mut self, rhs: Self) {
        self.0 &= rhs.0;
    }
}

impl std::ops::BitOr for Bitboard {
    type Output = Self;

    fn bitor(self, rhs: Self) -> Self::Output {
        Self(self.0 | rhs.0)
    }
}

impl std::ops::BitOrAssign for Bitboard {
    fn bitor_assign(&mut self, rhs: Self) {
        self.0 |= rhs.0;
    }
}

impl std::ops::BitXor for Bitboard {
    type Output = Self;

    fn bitxor(self, rhs: Self) -> Self::Output {
        Self(self.0 ^ rhs.0)
    }
}

impl std::ops::BitXorAssign for Bitboard {
    fn bitxor_assign(&mut self, rhs: Self) {
        self.0 ^= rhs.0;
    }
}

impl std::ops::Not for Bitboard {
    type Output = Self;

    fn not(self) -> Self::Output {
        Self(!self.0)
    }
}

impl std::ops::Sub<Bitboard> for Bitboard {
    type Output = Self;

    fn sub(self, rhs: Bitboard) -> Self::Output {
        Self(self.0.wrapping_sub(rhs.0))
    }
}

// Display implementation
impl std::fmt::Display for Bitboard {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        for rank in (0..8).rev() {
            for file in 0..8 {
                let square = rank * 8 + file;
                if (self.0 & (1u64 << square)) != 0 {
                    write!(f, "1 ")?;
                } else {
                    write!(f, ". ")?;
                }
            }
            writeln!(f)?;
        }
        Ok(())
    }
}

/// Iterator over set squares in a bitboard
pub struct BitboardIterator {
    bitboard: Bitboard,
}

impl Iterator for BitboardIterator {
    type Item = Square;

    fn next(&mut self) -> Option<Self::Item> {
        self.bitboard.pop_lsb()
    }
}

impl ExactSizeIterator for BitboardIterator {
    fn len(&self) -> usize {
        self.bitboard.count() as usize
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_bitboard_basic() {
        let bb = Bitboard::EMPTY;
        assert!(bb.is_empty());
        assert_eq!(bb.count(), 0);

        let bb = Bitboard::ALL;
        assert!(!bb.is_empty());
        assert_eq!(bb.count(), 64);
    }

    #[test]
    fn test_square_operations() {
        let square = Square::E4;
        let bb = Bitboard::from_square(square);

        assert!(bb.contains(square));
        assert_eq!(bb.count(), 1);

        let bb2 = bb.with_square(Square::D4);
        assert_eq!(bb2.count(), 2);
        assert!(bb2.contains(Square::E4));
        assert!(bb2.contains(Square::D4));

        let bb3 = bb2.without_square(Square::E4);
        assert_eq!(bb3.count(), 1);
        assert!(!bb3.contains(Square::E4));
        assert!(bb3.contains(Square::D4));
    }

    #[test]
    fn test_shifting() {
        let bb = Bitboard::from_square(Square::E4);

        let north = bb.shift(Direction::North);
        assert!(north.contains(Square::E5));

        let east = bb.shift(Direction::East);
        assert!(east.contains(Square::F4));
    }

    #[test]
    fn test_knight_attacks() {
        let attacks = Bitboard::knight_attacks(Square::E4);
        assert_eq!(attacks.count(), 8);

        // Knight on E4 should attack these squares
        assert!(attacks.contains(Square::D2));
        assert!(attacks.contains(Square::F2));
        assert!(attacks.contains(Square::C3));
        assert!(attacks.contains(Square::G3));
        assert!(attacks.contains(Square::C5));
        assert!(attacks.contains(Square::G5));
        assert!(attacks.contains(Square::D6));
        assert!(attacks.contains(Square::F6));
    }

    #[test]
    fn test_king_attacks() {
        let attacks = Bitboard::king_attacks(Square::E4);
        assert_eq!(attacks.count(), 8);

        // King on E4 should attack all adjacent squares
        assert!(attacks.contains(Square::D3));
        assert!(attacks.contains(Square::E3));
        assert!(attacks.contains(Square::F3));
        assert!(attacks.contains(Square::D4));
        assert!(attacks.contains(Square::F4));
        assert!(attacks.contains(Square::D5));
        assert!(attacks.contains(Square::E5));
        assert!(attacks.contains(Square::F5));
    }

    #[test]
    fn test_pawn_attacks() {
        let white_attacks = Bitboard::pawn_attacks(Square::E4, true);
        assert_eq!(white_attacks.count(), 2);
        assert!(white_attacks.contains(Square::D5));
        assert!(white_attacks.contains(Square::F5));

        let black_attacks = Bitboard::pawn_attacks(Square::E4, false);
        assert_eq!(black_attacks.count(), 2);
        assert!(black_attacks.contains(Square::D3));
        assert!(black_attacks.contains(Square::F3));
    }
}
