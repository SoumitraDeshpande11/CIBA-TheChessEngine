//! Minimal Rust Chess Engine Core
//!
//! This module provides a simplified but functional chess engine implementation
//! designed for Phase 8 of Project Arceus. It focuses on core functionality
//! with clean FFI integration for Python.

use std::collections::HashMap;
use std::ffi::{CStr, CString};
use std::os::raw::c_char;
use std::time::Instant;

/// Square representation (0-63)
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Square(pub u8);

impl Square {
    #[inline]
    pub fn new(file: u8, rank: u8) -> Self {
        debug_assert!(file < 8 && rank < 8);
        Self(rank * 8 + file)
    }

    #[inline]
    pub fn file(self) -> u8 {
        self.0 % 8
    }

    #[inline]
    pub fn rank(self) -> u8 {
        self.0 / 8
    }

    #[inline]
    pub fn index(self) -> usize {
        self.0 as usize
    }

    pub fn from_algebraic(s: &str) -> Option<Self> {
        if s.len() != 2 {
            return None;
        }
        let chars: Vec<char> = s.chars().collect();
        let file = (chars[0] as u8).wrapping_sub(b'a');
        let rank = (chars[1] as u8).wrapping_sub(b'1');
        if file >= 8 || rank >= 8 {
            return None;
        }
        Some(Self::new(file, rank))
    }

    pub fn to_algebraic(self) -> String {
        let file = (b'a' + self.file()) as char;
        let rank = (b'1' + self.rank()) as char;
        format!("{}{}", file, rank)
    }
}

/// Move representation
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Move {
    pub from: Square,
    pub to: Square,
    pub promotion: Option<u8>, // 0=Queen, 1=Rook, 2=Bishop, 3=Knight
}

impl Move {
    pub fn new(from: Square, to: Square) -> Self {
        Self {
            from,
            to,
            promotion: None,
        }
    }

    pub fn new_promotion(from: Square, to: Square, piece: u8) -> Self {
        Self {
            from,
            to,
            promotion: Some(piece),
        }
    }

    pub fn from_algebraic(s: &str) -> Option<Self> {
        if s.len() < 4 {
            return None;
        }

        let from = Square::from_algebraic(&s[0..2])?;
        let to = Square::from_algebraic(&s[2..4])?;

        if s.len() == 5 {
            let promotion = match s.chars().nth(4)? {
                'q' => Some(0),
                'r' => Some(1),
                'b' => Some(2),
                'n' => Some(3),
                _ => return None,
            };
            Some(Self::new_promotion(from, to, promotion.unwrap()))
        } else {
            Some(Self::new(from, to))
        }
    }

    pub fn to_algebraic(self) -> String {
        let mut result = format!("{}{}", self.from.to_algebraic(), self.to.to_algebraic());
        if let Some(promotion) = self.promotion {
            let piece_char = match promotion {
                0 => 'q',
                1 => 'r',
                2 => 'b',
                3 => 'n',
                _ => 'q',
            };
            result.push(piece_char);
        }
        result
    }
}

/// Piece representation
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Piece {
    pub color: bool,    // true = white, false = black
    pub piece_type: u8, // 0=Pawn, 1=Knight, 2=Bishop, 3=Rook, 4=Queen, 5=King
}

impl Piece {
    pub fn new(color: bool, piece_type: u8) -> Self {
        Self { color, piece_type }
    }

    pub fn value(self) -> i32 {
        match self.piece_type {
            0 => 100,   // Pawn
            1 => 300,   // Knight
            2 => 300,   // Bishop
            3 => 500,   // Rook
            4 => 900,   // Queen
            5 => 10000, // King
            _ => 0,
        }
    }

    pub fn char(self) -> char {
        let base = match self.piece_type {
            0 => 'P',
            1 => 'N',
            2 => 'B',
            3 => 'R',
            4 => 'Q',
            5 => 'K',
            _ => '?',
        };
        if self.color {
            base
        } else {
            base.to_ascii_lowercase()
        }
    }

    pub fn from_char(c: char) -> Option<Self> {
        let color = c.is_uppercase();
        let piece_type = match c.to_ascii_uppercase() {
            'P' => 0,
            'N' => 1,
            'B' => 2,
            'R' => 3,
            'Q' => 4,
            'K' => 5,
            _ => return None,
        };
        Some(Self::new(color, piece_type))
    }
}

/// Simple chess position
#[derive(Debug, Clone)]
pub struct Position {
    pub board: [Option<Piece>; 64],
    pub to_move: bool,       // true = white, false = black
    pub castling_rights: u8, // bits: 0=wK, 1=wQ, 2=bK, 3=bQ
    pub en_passant: Option<Square>,
    pub halfmove_clock: u16,
    pub fullmove_number: u16,
}

impl Position {
    pub fn new() -> Self {
        Self {
            board: [None; 64],
            to_move: true,
            castling_rights: 0b1111,
            en_passant: None,
            halfmove_clock: 0,
            fullmove_number: 1,
        }
    }

    pub fn from_fen(fen: &str) -> Result<Self, String> {
        let parts: Vec<&str> = fen.split_whitespace().collect();
        if parts.len() != 6 {
            return Err("Invalid FEN: must have 6 parts".to_string());
        }

        let mut position = Self::new();

        // Parse board
        let ranks: Vec<&str> = parts[0].split('/').collect();
        if ranks.len() != 8 {
            return Err("Invalid FEN: must have 8 ranks".to_string());
        }

        for (rank_idx, rank) in ranks.iter().enumerate() {
            let mut file = 0;
            for ch in rank.chars() {
                if ch.is_ascii_digit() {
                    file += ch.to_digit(10).unwrap() as u8;
                } else {
                    if file >= 8 {
                        return Err("Invalid FEN: too many files".to_string());
                    }
                    let piece =
                        Piece::from_char(ch).ok_or_else(|| format!("Invalid piece: {}", ch))?;
                    let square = Square::new(file, 7 - rank_idx as u8);
                    position.board[square.index()] = Some(piece);
                    file += 1;
                }
            }
        }

        // Parse side to move
        position.to_move = parts[1] == "w";

        // Parse castling rights
        position.castling_rights = 0;
        if parts[2] != "-" {
            for ch in parts[2].chars() {
                match ch {
                    'K' => position.castling_rights |= 1,
                    'Q' => position.castling_rights |= 2,
                    'k' => position.castling_rights |= 4,
                    'q' => position.castling_rights |= 8,
                    _ => return Err(format!("Invalid castling right: {}", ch)),
                }
            }
        }

        // Parse en passant
        if parts[3] != "-" {
            position.en_passant = Square::from_algebraic(parts[3]);
        }

        // Parse halfmove clock
        position.halfmove_clock = parts[4].parse().map_err(|_| "Invalid halfmove clock")?;

        // Parse fullmove number
        position.fullmove_number = parts[5].parse().map_err(|_| "Invalid fullmove number")?;

        Ok(position)
    }

    pub fn to_fen(&self) -> String {
        let mut fen = String::new();

        // Board
        for rank in (0..8).rev() {
            let mut empty_count = 0;
            for file in 0..8 {
                let square = Square::new(file, rank);
                if let Some(piece) = self.board[square.index()] {
                    if empty_count > 0 {
                        fen.push_str(&empty_count.to_string());
                        empty_count = 0;
                    }
                    fen.push(piece.char());
                } else {
                    empty_count += 1;
                }
            }
            if empty_count > 0 {
                fen.push_str(&empty_count.to_string());
            }
            if rank > 0 {
                fen.push('/');
            }
        }

        // Side to move
        fen.push(' ');
        fen.push(if self.to_move { 'w' } else { 'b' });

        // Castling rights
        fen.push(' ');
        if self.castling_rights == 0 {
            fen.push('-');
        } else {
            if self.castling_rights & 1 != 0 {
                fen.push('K');
            }
            if self.castling_rights & 2 != 0 {
                fen.push('Q');
            }
            if self.castling_rights & 4 != 0 {
                fen.push('k');
            }
            if self.castling_rights & 8 != 0 {
                fen.push('q');
            }
        }

        // En passant
        fen.push(' ');
        if let Some(ep) = self.en_passant {
            fen.push_str(&ep.to_algebraic());
        } else {
            fen.push('-');
        }

        // Halfmove clock and fullmove number
        fen.push_str(&format!(
            " {} {}",
            self.halfmove_clock, self.fullmove_number
        ));

        fen
    }

    pub fn piece_at(&self, square: Square) -> Option<Piece> {
        self.board[square.index()]
    }

    pub fn set_piece(&mut self, square: Square, piece: Option<Piece>) {
        self.board[square.index()] = piece;
    }

    /// Simple material evaluation
    pub fn evaluate(&self) -> i32 {
        let mut score = 0;
        for piece in self.board.iter().flatten() {
            let value = piece.value();
            if piece.color {
                score += value;
            } else {
                score -= value;
            }
        }

        // Perspective flip for black
        if !self.to_move {
            score = -score;
        }

        score
    }

    /// Generate pseudo-legal moves (simplified)
    pub fn generate_moves(&self) -> Vec<Move> {
        let mut moves = Vec::new();

        for square_idx in 0..64 {
            let square = Square(square_idx);
            if let Some(piece) = self.piece_at(square) {
                if piece.color == self.to_move {
                    self.generate_piece_moves(square, piece, &mut moves);
                }
            }
        }

        moves
    }

    fn generate_piece_moves(&self, from: Square, piece: Piece, moves: &mut Vec<Move>) {
        match piece.piece_type {
            0 => self.generate_pawn_moves(from, piece.color, moves),
            1 => self.generate_knight_moves(from, piece.color, moves),
            2 => self.generate_bishop_moves(from, piece.color, moves),
            3 => self.generate_rook_moves(from, piece.color, moves),
            4 => self.generate_queen_moves(from, piece.color, moves),
            5 => self.generate_king_moves(from, piece.color, moves),
            _ => {}
        }
    }

    fn generate_pawn_moves(&self, from: Square, color: bool, moves: &mut Vec<Move>) {
        let direction = if color { 1 } else { -1 };
        let start_rank = if color { 1 } else { 6 };

        // Forward move
        let to_rank = from.rank() as i8 + direction;
        if to_rank >= 0 && to_rank < 8 {
            let to = Square::new(from.file(), to_rank as u8);
            if self.piece_at(to).is_none() {
                if to_rank == 0 || to_rank == 7 {
                    // Promotions
                    for piece in 0..4 {
                        moves.push(Move::new_promotion(from, to, piece));
                    }
                } else {
                    moves.push(Move::new(from, to));
                }

                // Double move from starting position
                if from.rank() == start_rank {
                    let to2 = Square::new(from.file(), (to_rank + direction) as u8);
                    if self.piece_at(to2).is_none() {
                        moves.push(Move::new(from, to2));
                    }
                }
            }
        }

        // Captures
        for file_delta in [-1, 1] {
            let to_file = from.file() as i8 + file_delta;
            if to_file >= 0 && to_file < 8 && to_rank >= 0 && to_rank < 8 {
                let to = Square::new(to_file as u8, to_rank as u8);
                if let Some(target) = self.piece_at(to) {
                    if target.color != color {
                        if to_rank == 0 || to_rank == 7 {
                            // Promotion captures
                            for piece in 0..4 {
                                moves.push(Move::new_promotion(from, to, piece));
                            }
                        } else {
                            moves.push(Move::new(from, to));
                        }
                    }
                }
            }
        }
    }

    fn generate_knight_moves(&self, from: Square, color: bool, moves: &mut Vec<Move>) {
        let knight_moves = [
            (-2, -1),
            (-2, 1),
            (-1, -2),
            (-1, 2),
            (1, -2),
            (1, 2),
            (2, -1),
            (2, 1),
        ];

        for (df, dr) in knight_moves {
            let to_file = from.file() as i8 + df;
            let to_rank = from.rank() as i8 + dr;
            if to_file >= 0 && to_file < 8 && to_rank >= 0 && to_rank < 8 {
                let to = Square::new(to_file as u8, to_rank as u8);
                if let Some(target) = self.piece_at(to) {
                    if target.color != color {
                        moves.push(Move::new(from, to));
                    }
                } else {
                    moves.push(Move::new(from, to));
                }
            }
        }
    }

    fn generate_sliding_moves(
        &self,
        from: Square,
        color: bool,
        directions: &[(i8, i8)],
        moves: &mut Vec<Move>,
    ) {
        for (df, dr) in directions {
            let mut to_file = from.file() as i8 + df;
            let mut to_rank = from.rank() as i8 + dr;

            while to_file >= 0 && to_file < 8 && to_rank >= 0 && to_rank < 8 {
                let to = Square::new(to_file as u8, to_rank as u8);
                if let Some(target) = self.piece_at(to) {
                    if target.color != color {
                        moves.push(Move::new(from, to));
                    }
                    break;
                } else {
                    moves.push(Move::new(from, to));
                }

                to_file += df;
                to_rank += dr;
            }
        }
    }

    fn generate_bishop_moves(&self, from: Square, color: bool, moves: &mut Vec<Move>) {
        self.generate_sliding_moves(from, color, &[(-1, -1), (-1, 1), (1, -1), (1, 1)], moves);
    }

    fn generate_rook_moves(&self, from: Square, color: bool, moves: &mut Vec<Move>) {
        self.generate_sliding_moves(from, color, &[(-1, 0), (1, 0), (0, -1), (0, 1)], moves);
    }

    fn generate_queen_moves(&self, from: Square, color: bool, moves: &mut Vec<Move>) {
        self.generate_sliding_moves(
            from,
            color,
            &[
                (-1, -1),
                (-1, 0),
                (-1, 1),
                (0, -1),
                (0, 1),
                (1, -1),
                (1, 0),
                (1, 1),
            ],
            moves,
        );
    }

    fn generate_king_moves(&self, from: Square, color: bool, moves: &mut Vec<Move>) {
        for df in -1..=1 {
            for dr in -1..=1 {
                if df == 0 && dr == 0 {
                    continue;
                }
                let to_file = from.file() as i8 + df;
                let to_rank = from.rank() as i8 + dr;
                if to_file >= 0 && to_file < 8 && to_rank >= 0 && to_rank < 8 {
                    let to = Square::new(to_file as u8, to_rank as u8);
                    if let Some(target) = self.piece_at(to) {
                        if target.color != color {
                            moves.push(Move::new(from, to));
                        }
                    } else {
                        moves.push(Move::new(from, to));
                    }
                }
            }
        }
    }

    pub fn make_move(&mut self, mv: Move) -> bool {
        let piece = self.piece_at(mv.from);
        if piece.is_none() {
            return false;
        }

        let piece = piece.unwrap();
        if piece.color != self.to_move {
            return false;
        }

        // Basic move
        self.set_piece(mv.from, None);

        if let Some(promotion) = mv.promotion {
            self.set_piece(mv.to, Some(Piece::new(piece.color, promotion + 1)));
        } else {
            self.set_piece(mv.to, Some(piece));
        }

        // Update game state
        self.to_move = !self.to_move;
        self.halfmove_clock += 1;
        if !self.to_move {
            self.fullmove_number += 1;
        }

        true
    }
}

impl Default for Position {
    fn default() -> Self {
        Self::from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1").unwrap()
    }
}

/// Search result
#[derive(Debug, Clone)]
pub struct SearchResult {
    pub best_move: Option<Move>,
    pub evaluation: i32,
    pub depth: u8,
    pub nodes: u64,
    pub time_ms: u64,
    pub pv: Vec<Move>,
}

/// Simple chess engine
pub struct Engine {
    position: Position,
    search_stats: SearchStats,
}

#[derive(Debug, Clone, Default)]
pub struct SearchStats {
    pub nodes: u64,
    pub time_ms: u64,
    pub depth: u8,
    pub best_move: Option<Move>,
}

impl Engine {
    pub fn new() -> Self {
        Self {
            position: Position::default(),
            search_stats: SearchStats::default(),
        }
    }

    pub fn from_fen(fen: &str) -> Result<Self, String> {
        Ok(Self {
            position: Position::from_fen(fen)?,
            search_stats: SearchStats::default(),
        })
    }

    pub fn position(&self) -> &Position {
        &self.position
    }

    pub fn set_position(&mut self, position: Position) {
        self.position = position;
    }

    pub fn make_move(&mut self, mv: Move) -> bool {
        self.position.make_move(mv)
    }

    pub fn search(&mut self, depth: u8) -> SearchResult {
        let start_time = Instant::now();
        let mut nodes = 0;

        let (best_move, evaluation) = self.minimax(
            &mut self.position.clone(),
            depth,
            i32::MIN,
            i32::MAX,
            true,
            &mut nodes,
        );

        let time_ms = start_time.elapsed().as_millis() as u64;

        self.search_stats = SearchStats {
            nodes,
            time_ms,
            depth,
            best_move,
        };

        SearchResult {
            best_move,
            evaluation,
            depth,
            nodes,
            time_ms,
            pv: vec![],
        }
    }

    fn minimax(
        &self,
        position: &mut Position,
        depth: u8,
        alpha: i32,
        beta: i32,
        maximizing: bool,
        nodes: &mut u64,
    ) -> (Option<Move>, i32) {
        *nodes += 1;

        if depth == 0 {
            return (None, position.evaluate());
        }

        let moves = position.generate_moves();
        if moves.is_empty() {
            return (None, if maximizing { i32::MIN } else { i32::MAX });
        }

        let mut best_move = None;
        let mut best_eval = if maximizing { i32::MIN } else { i32::MAX };
        let mut alpha = alpha;
        let mut beta = beta;

        for mv in moves {
            let mut new_position = position.clone();
            if !new_position.make_move(mv) {
                continue;
            }

            let (_, eval) = self.minimax(
                &mut new_position,
                depth - 1,
                alpha,
                beta,
                !maximizing,
                nodes,
            );

            if maximizing {
                if eval > best_eval {
                    best_eval = eval;
                    best_move = Some(mv);
                }
                alpha = alpha.max(eval);
                if beta <= alpha {
                    break; // Beta cutoff
                }
            } else {
                if eval < best_eval {
                    best_eval = eval;
                    best_move = Some(mv);
                }
                beta = beta.min(eval);
                if beta <= alpha {
                    break; // Alpha cutoff
                }
            }
        }

        (best_move, best_eval)
    }

    pub fn stats(&self) -> &SearchStats {
        &self.search_stats
    }
}

// C FFI Interface
#[repr(C)]
pub struct CSearchResult {
    pub best_move: [c_char; 8],
    pub evaluation: i32,
    pub depth: u8,
    pub nodes: u64,
    pub time_ms: u64,
}

#[no_mangle]
pub extern "C" fn engine_create() -> *mut Engine {
    Box::into_raw(Box::new(Engine::new()))
}

#[no_mangle]
pub extern "C" fn engine_create_from_fen(fen: *const c_char) -> *mut Engine {
    let fen_str = unsafe {
        if fen.is_null() {
            return std::ptr::null_mut();
        }
        match CStr::from_ptr(fen).to_str() {
            Ok(s) => s,
            Err(_) => return std::ptr::null_mut(),
        }
    };

    match Engine::from_fen(fen_str) {
        Ok(engine) => Box::into_raw(Box::new(engine)),
        Err(_) => std::ptr::null_mut(),
    }
}

#[no_mangle]
pub extern "C" fn engine_destroy(engine: *mut Engine) {
    if !engine.is_null() {
        unsafe {
            let _ = Box::from_raw(engine);
        }
    }
}

#[no_mangle]
pub extern "C" fn engine_search(engine: *mut Engine, depth: u8) -> CSearchResult {
    let engine = unsafe {
        if engine.is_null() {
            return CSearchResult {
                best_move: [0; 8],
                evaluation: 0,
                depth: 0,
                nodes: 0,
                time_ms: 0,
            };
        }
        &mut *engine
    };

    let result = engine.search(depth);

    let mut best_move = [0 as c_char; 8];
    if let Some(mv) = result.best_move {
        let move_str = mv.to_algebraic();
        let move_bytes = move_str.as_bytes();
        for (i, &byte) in move_bytes.iter().enumerate() {
            if i < 7 {
                best_move[i] = byte as c_char;
            }
        }
    }

    CSearchResult {
        best_move,
        evaluation: result.evaluation,
        depth: result.depth,
        nodes: result.nodes,
        time_ms: result.time_ms,
    }
}

#[no_mangle]
pub extern "C" fn engine_make_move(engine: *mut Engine, move_str: *const c_char) -> bool {
    let engine = unsafe {
        if engine.is_null() {
            return false;
        }
        &mut *engine
    };

    let move_str = unsafe {
        if move_str.is_null() {
            return false;
        }
        match CStr::from_ptr(move_str).to_str() {
            Ok(s) => s,
            Err(_) => return false,
        }
    };

    if let Some(mv) = Move::from_algebraic(move_str) {
        engine.make_move(mv)
    } else {
        false
    }
}

#[no_mangle]
pub extern "C" fn engine_get_fen(engine: *const Engine) -> *mut c_char {
    let engine = unsafe {
        if engine.is_null() {
            return std::ptr::null_mut();
        }
        &*engine
    };

    let fen = engine.position().to_fen();
    match CString::new(fen) {
        Ok(c_string) => c_string.into_raw(),
        Err(_) => std::ptr::null_mut(),
    }
}

#[no_mangle]
pub extern "C" fn engine_evaluate(engine: *const Engine) -> i32 {
    let engine = unsafe {
        if engine.is_null() {
            return 0;
        }
        &*engine
    };

    engine.position().evaluate()
}

#[no_mangle]
pub extern "C" fn free_string(s: *mut c_char) {
    if !s.is_null() {
        unsafe {
            let _ = CString::from_raw(s);
        }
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
        assert_eq!(e4.to_algebraic(), "e4");
    }

    #[test]
    fn test_square_from_algebraic() {
        let e4 = Square::from_algebraic("e4").unwrap();
        assert_eq!(e4.file(), 4);
        assert_eq!(e4.rank(), 3);
    }

    #[test]
    fn test_piece_creation() {
        let white_queen = Piece::new(true, 4);
        assert_eq!(white_queen.char(), 'Q');
        assert_eq!(white_queen.value(), 900);
    }

    #[test]
    fn test_move_creation() {
        let mv = Move::new(Square::new(4, 1), Square::new(4, 3));
        assert_eq!(mv.to_algebraic(), "e2e4");
    }

    #[test]
    fn test_position_from_fen() {
        let pos =
            Position::from_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1").unwrap();
        assert_eq!(pos.to_move, true);
        assert_eq!(pos.castling_rights, 0b1111);
    }

    #[test]
    fn test_position_evaluation() {
        let pos = Position::default();
        assert_eq!(pos.evaluate(), 0); // Starting position should be balanced
    }

    #[test]
    fn test_move_generation() {
        let pos = Position::default();
        let moves = pos.generate_moves();
        assert_eq!(moves.len(), 20); // Starting position has 20 legal moves
    }

    #[test]
    fn test_engine_search() {
        let mut engine = Engine::new();
        let result = engine.search(3);
        assert!(result.best_move.is_some());
        assert!(result.nodes > 0);
    }

    #[test]
    fn test_ffi_functions() {
        let engine = engine_create();
        assert!(!engine.is_null());

        let result = engine_search(engine, 2);
        assert!(result.nodes > 0);

        engine_destroy(engine);
    }
}
