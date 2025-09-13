//! # Bitboard Module
//!
//! High-performance bitboard implementation for chess board representation.
//! Uses 64-bit integers to represent sets of squares on the chess board,
//! with SIMD optimizations for maximum performance.

use std::fmt;
use std::ops::{BitAnd, BitAndAssign, BitOr, BitOrAssign, BitXor, BitXorAssign, Not};

use super::Square;

/// 64-bit bitboard representing a set of squares on the chess board
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default)]
pub struct Bitboard(pub u64);

impl Bitboard {
    /// Empty bitboard (no squares set)
    pub const EMPTY: Self = Self(0);

    /// Full bitboard (all squares set)
    pub const FULL: Self = Self(u64::MAX);

    /// Files (a-h)
    pub const FILE_A: Self = Self(0x0101010101010101);
    pub const FILE_B: Self = Self(0x0202020202020202);
    pub const FILE_C: Self = Self(0x0404040404040404);
    pub const FILE_D: Self = Self(0x0808080808080808);
    pub const FILE_E: Self = Self(0x1010101010101010);
    pub const FILE_F: Self = Self(0x2020202020202020);
    pub const FILE_G: Self = Self(0x4040404040404040);
    pub const FILE_H: Self = Self(0x8080808080808080);

    /// Ranks (1-8)
    pub const RANK_1: Self = Self(0x00000000000000FF);
    pub const RANK_2: Self = Self(0x000000000000FF00);
    pub const RANK_3: Self = Self(0x0000000000FF0000);
    pub const RANK_4: Self = Self(0x00000000FF000000);
    pub const RANK_5: Self = Self(0x000000FF00000000);
    pub const RANK_6: Self = Self(0x0000FF0000000000);
    pub const RANK_7: Self = Self(0x00FF000000000000);
    pub const RANK_8: Self = Self(0xFF00000000000000);

    /// Diagonals
    pub const DIAGONAL_A1H8: Self = Self(0x8040201008040201);
    pub const DIAGONAL_H1A8: Self = Self(0x0102040810204080);

    /// Board edges
    pub const EDGE: Self = Self(0xFF818181818181FF);
    pub const CENTER: Self = Self(0x0000001818000000);

    /// Light and dark squares
    pub const LIGHT_SQUARES: Self = Self(0x55AA55AA55AA55AA);
    pub const DARK_SQUARES: Self = Self(0xAA55AA55AA55AA55);

    /// Create empty bitboard
    #[inline]
    pub const fn empty() -> Self {
        Self::EMPTY
    }

    /// Create full bitboard
    #[inline]
    pub const fn full() -> Self {
        Self::FULL
    }

    /// Create bitboard from single square
    #[inline]
    pub fn from_square(square: Square) -> Self {
        Self(1u64 << square.index())
    }

    /// Create bitboard from multiple squares
    pub fn from_squares(squares: &[Square]) -> Self {
        let mut bb = Self::empty();
        for &square in squares {
            bb.set(square);
        }
        bb
    }

    /// Create bitboard from file (0-7)
    #[inline]
    pub fn from_file(file: u8) -> Self {
        debug_assert!(file < 8);
        Self(Self::FILE_A.0 << file)
    }

    /// Create bitboard from rank (0-7)
    #[inline]
    pub fn from_rank(rank: u8) -> Self {
        debug_assert!(rank < 8);
        Self(Self::RANK_1.0 << (rank * 8))
    }

    /// Get raw value
    #[inline]
    pub const fn raw(self) -> u64 {
        self.0
    }

    /// Check if bitboard is empty
    #[inline]
    pub const fn is_empty(self) -> bool {
        self.0 == 0
    }

    /// Check if square is set
    #[inline]
    pub fn is_set(self, square: Square) -> bool {
        (self.0 & (1u64 << square.index())) != 0
    }

    /// Set a square
    #[inline]
    pub fn set(&mut self, square: Square) {
        self.0 |= 1u64 << square.index();
    }

    /// Clear a square
    #[inline]
    pub fn clear(&mut self, square: Square) {
        self.0 &= !(1u64 << square.index());
    }

    /// Toggle a square
    #[inline]
    pub fn toggle(&mut self, square: Square) {
        self.0 ^= 1u64 << square.index();
    }

    /// Count set bits (population count)
    #[inline]
    pub fn count(self) -> u32 {
        self.0.count_ones()
    }

    /// Find first set bit (least significant bit)
    #[inline]
    pub fn first_set(self) -> Square {
        debug_assert!(!self.is_empty());
        Square::from_index(self.0.trailing_zeros() as u8)
    }

    /// Find last set bit (most significant bit)
    #[inline]
    pub fn last_set(self) -> Square {
        debug_assert!(!self.is_empty());
        Square::from_index(63 - self.0.leading_zeros() as u8)
    }

    /// Pop first set bit and return it
    #[inline]
    pub fn pop_first(&mut self) -> Option<Square> {
        if self.is_empty() {
            None
        } else {
            let square = self.first_set();
            self.clear(square);
            Some(square)
        }
    }

    /// Pop last set bit and return it
    #[inline]
    pub fn pop_last(&mut self) -> Option<Square> {
        if self.is_empty() {
            None
        } else {
            let square = self.last_set();
            self.clear(square);
            Some(square)
        }
    }

    /// Reset to LSB (isolate least significant bit)
    #[inline]
    pub fn isolate_lsb(self) -> Self {
        Self(self.0 & self.0.wrapping_neg())
    }

    /// Reset LSB (clear least significant bit)
    #[inline]
    pub fn reset_lsb(self) -> Self {
        Self(self.0 & (self.0 - 1))
    }

    /// Shift operations
    #[inline]
    pub fn shift_up(self) -> Self {
        Self(self.0 << 8)
    }

    #[inline]
    pub fn shift_down(self) -> Self {
        Self(self.0 >> 8)
    }

    #[inline]
    pub fn shift_left(self) -> Self {
        Self((self.0 & !Self::FILE_A.0) >> 1)
    }

    #[inline]
    pub fn shift_right(self) -> Self {
        Self((self.0 & !Self::FILE_H.0) << 1)
    }

    #[inline]
    pub fn shift_up_left(self) -> Self {
        Self((self.0 & !Self::FILE_A.0) << 7)
    }

    #[inline]
    pub fn shift_up_right(self) -> Self {
        Self((self.0 & !Self::FILE_H.0) << 9)
    }

    #[inline]
    pub fn shift_down_left(self) -> Self {
        Self((self.0 & !Self::FILE_A.0) >> 9)
    }

    #[inline]
    pub fn shift_down_right(self) -> Self {
        Self((self.0 & !Self::FILE_H.0) >> 7)
    }

    /// Rotate left
    #[inline]
    pub fn rotate_left(self, n: u32) -> Self {
        Self(self.0.rotate_left(n))
    }

    /// Rotate right
    #[inline]
    pub fn rotate_right(self, n: u32) -> Self {
        Self(self.0.rotate_right(n))
    }

    /// Reverse bits (vertical flip)
    #[inline]
    pub fn reverse(self) -> Self {
        Self(self.0.reverse_bits())
    }

    /// Swap bytes (horizontal flip)
    #[inline]
    pub fn swap_bytes(self) -> Self {
        Self(self.0.swap_bytes())
    }

    /// Get all set squares as iterator
    pub fn squares(self) -> SquareIterator {
        SquareIterator { bitboard: self }
    }

    /// Check if any squares are set in both bitboards (intersection)
    #[inline]
    pub fn intersects(self, other: Self) -> bool {
        (self.0 & other.0) != 0
    }

    /// Check if this bitboard contains all squares of other
    #[inline]
    pub fn contains(self, other: Self) -> bool {
        (self.0 & other.0) == other.0
    }

    /// Fill operations for attack generation

    /// Fill north (up)
    pub fn fill_north(self) -> Self {
        let mut bb = self;
        bb.0 |= bb.0 << 8;
        bb.0 |= bb.0 << 16;
        bb.0 |= bb.0 << 32;
        bb
    }

    /// Fill south (down)
    pub fn fill_south(self) -> Self {
        let mut bb = self;
        bb.0 |= bb.0 >> 8;
        bb.0 |= bb.0 >> 16;
        bb.0 |= bb.0 >> 32;
        bb
    }

    /// Fill east (right)
    pub fn fill_east(self) -> Self {
        let mut bb = self;
        bb.0 |= (bb.0 & !Self::FILE_H.0) << 1;
        bb.0 |= (bb.0 & !(Self::FILE_G.0 | Self::FILE_H.0)) << 2;
        bb.0 |= (bb.0 & !(Self::FILE_E.0 | Self::FILE_F.0 | Self::FILE_G.0 | Self::FILE_H.0)) << 4;
        bb
    }

    /// Fill west (left)
    pub fn fill_west(self) -> Self {
        let mut bb = self;
        bb.0 |= (bb.0 & !Self::FILE_A.0) >> 1;
        bb.0 |= (bb.0 & !(Self::FILE_A.0 | Self::FILE_B.0)) >> 2;
        bb.0 |= (bb.0 & !(Self::FILE_A.0 | Self::FILE_B.0 | Self::FILE_C.0 | Self::FILE_D.0)) >> 4;
        bb
    }

    /// Get attacks in a direction until blocked
    pub fn ray_attacks(self, direction: i8, blockers: Self) -> Self {
        let mut attacks = Self::empty();
        let mut current = self;

        loop {
            current = match direction {
                8 => current.shift_up(),
                -8 => current.shift_down(),
                1 => current.shift_right(),
                -1 => current.shift_left(),
                9 => current.shift_up_right(),
                7 => current.shift_up_left(),
                -7 => current.shift_down_right(),
                -9 => current.shift_down_left(),
                _ => break,
            };

            if current.is_empty() {
                break;
            }

            attacks |= current;

            if current.intersects(blockers) {
                break;
            }
        }

        attacks
    }

    /// Generate sliding attacks for rook-like pieces
    pub fn rook_attacks(self, blockers: Self) -> Self {
        self.ray_attacks(8, blockers)   // North
            | self.ray_attacks(-8, blockers) // South
            | self.ray_attacks(1, blockers)  // East
            | self.ray_attacks(-1, blockers) // West
    }

    /// Generate sliding attacks for bishop-like pieces
    pub fn bishop_attacks(self, blockers: Self) -> Self {
        self.ray_attacks(9, blockers)   // North-East
            | self.ray_attacks(7, blockers)  // North-West
            | self.ray_attacks(-7, blockers) // South-East
            | self.ray_attacks(-9, blockers) // South-West
    }

    /// Generate sliding attacks for queen-like pieces
    pub fn queen_attacks(self, blockers: Self) -> Self {
        self.rook_attacks(blockers) | self.bishop_attacks(blockers)
    }

    /// SIMD operations (when available)
    #[cfg(feature = "simd")]
    pub fn parallel_count(bbs: &[Self; 4]) -> [u32; 4] {
        use wide::u64x4;

        let values = u64x4::new([bbs[0].0, bbs[1].0, bbs[2].0, bbs[3].0]);
        let array = values.to_array();
        [
            array[0].count_ones(),
            array[1].count_ones(),
            array[2].count_ones(),
            array[3].count_ones(),
        ]
    }

    #[cfg(feature = "simd")]
    pub fn parallel_and(a: &[Self; 4], b: &[Self; 4]) -> [Self; 4] {
        use wide::u64x4;

        let a_vec = u64x4::new([a[0].0, a[1].0, a[2].0, a[3].0]);
        let b_vec = u64x4::new([b[0].0, b[1].0, b[2].0, b[3].0]);
        let result = a_vec & b_vec;
        let array = result.to_array();
        [
            Self(array[0]),
            Self(array[1]),
            Self(array[2]),
            Self(array[3]),
        ]
    }
}

/// Iterator over set squares in a bitboard
pub struct SquareIterator {
    bitboard: Bitboard,
}

impl Iterator for SquareIterator {
    type Item = Square;

    fn next(&mut self) -> Option<Self::Item> {
        self.bitboard.pop_first()
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        let count = self.bitboard.count() as usize;
        (count, Some(count))
    }
}

impl ExactSizeIterator for SquareIterator {
    fn len(&self) -> usize {
        self.bitboard.count() as usize
    }
}

// Bitwise operations
impl BitAnd for Bitboard {
    type Output = Self;

    #[inline]
    fn bitand(self, rhs: Self) -> Self::Output {
        Self(self.0 & rhs.0)
    }
}

impl BitAndAssign for Bitboard {
    #[inline]
    fn bitand_assign(&mut self, rhs: Self) {
        self.0 &= rhs.0;
    }
}

impl BitOr for Bitboard {
    type Output = Self;

    #[inline]
    fn bitor(self, rhs: Self) -> Self::Output {
        Self(self.0 | rhs.0)
    }
}

impl BitOrAssign for Bitboard {
    #[inline]
    fn bitor_assign(&mut self, rhs: Self) {
        self.0 |= rhs.0;
    }
}

impl BitXor for Bitboard {
    type Output = Self;

    #[inline]
    fn bitxor(self, rhs: Self) -> Self::Output {
        Self(self.0 ^ rhs.0)
    }
}

impl BitXorAssign for Bitboard {
    #[inline]
    fn bitxor_assign(&mut self, rhs: Self) {
        self.0 ^= rhs.0;
    }
}

impl Not for Bitboard {
    type Output = Self;

    #[inline]
    fn not(self) -> Self::Output {
        Self(!self.0)
    }
}

impl fmt::Display for Bitboard {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        for rank in (0..8).rev() {
            for file in 0..8 {
                let square = Square::new(file, rank);
                if self.is_set(square) {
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

impl fmt::Binary for Bitboard {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{:064b}", self.0)
    }
}

impl fmt::LowerHex for Bitboard {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{:016x}", self.0)
    }
}

impl fmt::UpperHex for Bitboard {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{:016X}", self.0)
    }
}

impl From<u64> for Bitboard {
    #[inline]
    fn from(value: u64) -> Self {
        Self(value)
    }
}

impl From<Bitboard> for u64 {
    #[inline]
    fn from(bb: Bitboard) -> Self {
        bb.0
    }
}

impl From<Square> for Bitboard {
    #[inline]
    fn from(square: Square) -> Self {
        Self::from_square(square)
    }
}

/// Precomputed bitboard constants and tables
pub struct BitboardTables {
    /// Knight attack tables
    pub knight_attacks: [Bitboard; 64],
    /// King attack tables
    pub king_attacks: [Bitboard; 64],
    /// Pawn attack tables [color][square]
    pub pawn_attacks: [[Bitboard; 64]; 2],
    /// Between squares [from][to]
    pub between: [[Bitboard; 64]; 64],
    /// Line through squares [from][to]
    pub line: [[Bitboard; 64]; 64],
}

impl BitboardTables {
    /// Initialize all precomputed tables
    pub fn new() -> Self {
        let mut tables = Self {
            knight_attacks: [Bitboard::empty(); 64],
            king_attacks: [Bitboard::empty(); 64],
            pawn_attacks: [[Bitboard::empty(); 64]; 2],
            between: [[Bitboard::empty(); 64]; 64],
            line: [[Bitboard::empty(); 64]; 64],
        };

        tables.init_knight_attacks();
        tables.init_king_attacks();
        tables.init_pawn_attacks();
        tables.init_between_and_line();

        tables
    }

    fn init_knight_attacks(&mut self) {
        for square in 0..64 {
            let sq = Square::from_index(square as u8);
            let file = sq.file() as i8;
            let rank = sq.rank() as i8;

            let moves = [
                (2, 1),
                (2, -1),
                (-2, 1),
                (-2, -1),
                (1, 2),
                (1, -2),
                (-1, 2),
                (-1, -2),
            ];

            let mut attacks = Bitboard::empty();
            for (df, dr) in moves {
                let new_file = file + df;
                let new_rank = rank + dr;
                if new_file >= 0 && new_file < 8 && new_rank >= 0 && new_rank < 8 {
                    let target = Square::new(new_file as u8, new_rank as u8);
                    attacks.set(target);
                }
            }

            self.knight_attacks[square] = attacks;
        }
    }

    fn init_king_attacks(&mut self) {
        for square in 0..64 {
            let sq = Square::from_index(square as u8);
            let file = sq.file() as i8;
            let rank = sq.rank() as i8;

            let moves = [
                (1, 0),
                (-1, 0),
                (0, 1),
                (0, -1),
                (1, 1),
                (1, -1),
                (-1, 1),
                (-1, -1),
            ];

            let mut attacks = Bitboard::empty();
            for (df, dr) in moves {
                let new_file = file + df;
                let new_rank = rank + dr;
                if new_file >= 0 && new_file < 8 && new_rank >= 0 && new_rank < 8 {
                    let target = Square::new(new_file as u8, new_rank as u8);
                    attacks.set(target);
                }
            }

            self.king_attacks[square] = attacks;
        }
    }

    fn init_pawn_attacks(&mut self) {
        for square in 0..64 {
            let sq = Square::from_index(square as u8);
            let file = sq.file() as i8;
            let rank = sq.rank() as i8;

            // White pawn attacks
            let mut white_attacks = Bitboard::empty();
            if rank < 7 {
                if file > 0 {
                    white_attacks.set(Square::new((file - 1) as u8, (rank + 1) as u8));
                }
                if file < 7 {
                    white_attacks.set(Square::new((file + 1) as u8, (rank + 1) as u8));
                }
            }
            self.pawn_attacks[0][square] = white_attacks;

            // Black pawn attacks
            let mut black_attacks = Bitboard::empty();
            if rank > 0 {
                if file > 0 {
                    black_attacks.set(Square::new((file - 1) as u8, (rank - 1) as u8));
                }
                if file < 7 {
                    black_attacks.set(Square::new((file + 1) as u8, (rank - 1) as u8));
                }
            }
            self.pawn_attacks[1][square] = black_attacks;
        }
    }

    fn init_between_and_line(&mut self) {
        for from in 0..64 {
            for to in 0..64 {
                if from == to {
                    continue;
                }

                let from_sq = Square::from_index(from as u8);
                let to_sq = Square::from_index(to as u8);

                let from_file = from_sq.file() as i8;
                let from_rank = from_sq.rank() as i8;
                let to_file = to_sq.file() as i8;
                let to_rank = to_sq.rank() as i8;

                let df = (to_file - from_file).signum();
                let dr = (to_rank - from_rank).signum();

                // Check if squares are on the same line
                if df == 0 || dr == 0 || df.abs() == dr.abs() {
                    let mut line = Bitboard::empty();
                    let mut between = Bitboard::empty();

                    // Generate line
                    let mut f = from_file;
                    let mut r = from_rank;
                    loop {
                        if f >= 0 && f < 8 && r >= 0 && r < 8 {
                            line.set(Square::new(f as u8, r as u8));
                        }
                        if f == to_file && r == to_rank {
                            break;
                        }
                        f += df;
                        r += dr;
                    }

                    // Continue in opposite direction
                    let mut f = from_file - df;
                    let mut r = from_rank - dr;
                    while f >= 0 && f < 8 && r >= 0 && r < 8 {
                        line.set(Square::new(f as u8, r as u8));
                        f -= df;
                        r -= dr;
                    }

                    // Generate between
                    let mut f = from_file + df;
                    let mut r = from_rank + dr;
                    while f != to_file || r != to_rank {
                        if f >= 0 && f < 8 && r >= 0 && r < 8 {
                            between.set(Square::new(f as u8, r as u8));
                        }
                        f += df;
                        r += dr;
                    }

                    self.line[from][to] = line;
                    self.between[from][to] = between;
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_bitboard_basic_operations() {
        let mut bb = Bitboard::empty();
        assert!(bb.is_empty());
        assert_eq!(bb.count(), 0);

        let e4 = Square::new(4, 3);
        bb.set(e4);
        assert!(!bb.is_empty());
        assert_eq!(bb.count(), 1);
        assert!(bb.is_set(e4));

        bb.clear(e4);
        assert!(bb.is_empty());
        assert_eq!(bb.count(), 0);
    }

    #[test]
    fn test_bitboard_from_square() {
        let e4 = Square::new(4, 3);
        let bb = Bitboard::from_square(e4);
        assert_eq!(bb.count(), 1);
        assert!(bb.is_set(e4));
    }

    #[test]
    fn test_bitboard_shifts() {
        let bb = Bitboard::from_square(Square::new(4, 3)); // e4

        let up = bb.shift_up();
        assert!(up.is_set(Square::new(4, 4))); // e5

        let right = bb.shift_right();
        assert!(right.is_set(Square::new(5, 3))); // f4
    }

    #[test]
    fn test_bitboard_fill() {
        let bb = Bitboard::from_square(Square::new(4, 3)); // e4
        let filled_north = bb.fill_north();

        // Should include e4, e5, e6, e7, e8
        assert_eq!(filled_north.count(), 5);
        assert!(filled_north.is_set(Square::new(4, 7))); // e8
    }

    #[test]
    fn test_square_iterator() {
        let mut bb = Bitboard::empty();
        bb.set(Square::new(0, 0)); // a1
        bb.set(Square::new(7, 7)); // h8

        let squares: Vec<Square> = bb.squares().collect();
        assert_eq!(squares.len(), 2);
        assert!(squares.contains(&Square::new(0, 0)));
        assert!(squares.contains(&Square::new(7, 7)));
    }

    #[test]
    fn test_bitboard_constants() {
        assert_eq!(Bitboard::FILE_A.count(), 8);
        assert_eq!(Bitboard::RANK_1.count(), 8);
        assert_eq!(Bitboard::LIGHT_SQUARES.count(), 32);
        assert_eq!(Bitboard::DARK_SQUARES.count(), 32);
    }

    #[test]
    fn test_ray_attacks() {
        let from = Bitboard::from_square(Square::new(3, 3)); // d4
        let blockers = Bitboard::from_square(Square::new(3, 6)); // d7

        let north_attacks = from.ray_attacks(8, blockers);

        // Should include d5, d6, d7 (stops at blocker)
        assert_eq!(north_attacks.count(), 3);
        assert!(north_attacks.is_set(Square::new(3, 4))); // d5
        assert!(north_attacks.is_set(Square::new(3, 5))); // d6
        assert!(north_attacks.is_set(Square::new(3, 6))); // d7
        assert!(!north_attacks.is_set(Square::new(3, 7))); // d8 (blocked)
    }
}
