//! # FEN (Forsyth-Edwards Notation) Module
//!
//! FEN parsing and generation for chess positions.
//! This module provides functionality to convert between FEN strings
//! and internal position representation.

use crate::board::{Color, Piece, PieceType, Position, Square};
use crate::movegen::CastlingRights;
use std::str::FromStr;

/// FEN parsing errors
#[derive(Debug, thiserror::Error)]
pub enum FenError {
    #[error("Invalid FEN format: {0}")]
    InvalidFormat(String),

    #[error("Invalid piece character: {0}")]
    InvalidPiece(char),

    #[error("Invalid square: {0}")]
    InvalidSquare(String),

    #[error("Invalid castling rights: {0}")]
    InvalidCastling(String),

    #[error("Invalid side to move: {0}")]
    InvalidSideToMove(String),

    #[error("Invalid en passant square: {0}")]
    InvalidEnPassant(String),

    #[error("Invalid halfmove clock: {0}")]
    InvalidHalfmove(String),

    #[error("Invalid fullmove number: {0}")]
    InvalidFullmove(String),

    #[error("Board parsing error: {0}")]
    BoardError(String),
}

/// FEN parser
pub struct FenParser;

impl FenParser {
    /// Parse FEN string into Position
    pub fn parse(fen: &str) -> Result<Position, FenError> {
        let parts: Vec<&str> = fen.trim().split_whitespace().collect();

        if parts.len() != 6 {
            return Err(FenError::InvalidFormat(format!(
                "Expected 6 parts, got {}",
                parts.len()
            )));
        }

        let mut position = Position::new_empty();

        // Parse board position
        Self::parse_board(&mut position, parts[0])?;

        // Parse side to move
        let side_to_move = Self::parse_side_to_move(parts[1])?;
        position.set_side_to_move(side_to_move);

        // Parse castling rights
        let castling_rights = Self::parse_castling_rights(parts[2])?;
        position.set_castling_rights(castling_rights);

        // Parse en passant square
        let en_passant = Self::parse_en_passant(parts[3])?;
        position.set_en_passant(en_passant);

        // Parse halfmove clock
        let halfmove_clock = Self::parse_halfmove_clock(parts[4])?;
        position.set_halfmove_clock(halfmove_clock);

        // Parse fullmove number
        let fullmove_number = Self::parse_fullmove_number(parts[5])?;
        position.set_fullmove_number(fullmove_number);

        Ok(position)
    }

    fn parse_board(position: &mut Position, board_str: &str) -> Result<(), FenError> {
        let ranks: Vec<&str> = board_str.split('/').collect();

        if ranks.len() != 8 {
            return Err(FenError::BoardError(format!(
                "Expected 8 ranks, got {}",
                ranks.len()
            )));
        }

        for (rank_idx, rank_str) in ranks.iter().enumerate() {
            let rank = 7 - rank_idx; // FEN starts from rank 8
            let mut file = 0;

            for ch in rank_str.chars() {
                if ch.is_ascii_digit() {
                    // Empty squares
                    let empty_count = ch.to_digit(10).unwrap() as usize;
                    file += empty_count;

                    if file > 8 {
                        return Err(FenError::BoardError(format!(
                            "Too many squares in rank {}",
                            rank + 1
                        )));
                    }
                } else {
                    // Piece
                    if file >= 8 {
                        return Err(FenError::BoardError(format!(
                            "Too many pieces in rank {}",
                            rank + 1
                        )));
                    }

                    let piece = Self::char_to_piece(ch)?;
                    let square = Square::new(file as u8, rank as u8);
                    position.set_piece(square, piece);
                    file += 1;
                }
            }

            if file != 8 {
                return Err(FenError::BoardError(format!(
                    "Incomplete rank {}: expected 8 squares, got {}",
                    rank + 1,
                    file
                )));
            }
        }

        Ok(())
    }

    fn parse_side_to_move(side_str: &str) -> Result<Color, FenError> {
        match side_str {
            "w" => Ok(Color::White),
            "b" => Ok(Color::Black),
            _ => Err(FenError::InvalidSideToMove(side_str.to_string())),
        }
    }

    fn parse_castling_rights(castling_str: &str) -> Result<CastlingRights, FenError> {
        if castling_str == "-" {
            return Ok(CastlingRights::empty());
        }

        let mut rights = CastlingRights::empty();

        for ch in castling_str.chars() {
            match ch {
                'K' => rights.set_white_kingside(),
                'Q' => rights.set_white_queenside(),
                'k' => rights.set_black_kingside(),
                'q' => rights.set_black_queenside(),
                _ => {
                    return Err(FenError::InvalidCastling(format!(
                        "Invalid castling character: {}",
                        ch
                    )))
                }
            }
        }

        Ok(rights)
    }

    fn parse_en_passant(ep_str: &str) -> Result<Option<Square>, FenError> {
        if ep_str == "-" {
            Ok(None)
        } else {
            Square::from_str(ep_str)
                .map(Some)
                .map_err(|_| FenError::InvalidEnPassant(ep_str.to_string()))
        }
    }

    fn parse_halfmove_clock(halfmove_str: &str) -> Result<u16, FenError> {
        halfmove_str
            .parse()
            .map_err(|_| FenError::InvalidHalfmove(halfmove_str.to_string()))
    }

    fn parse_fullmove_number(fullmove_str: &str) -> Result<u16, FenError> {
        let fullmove: u16 = fullmove_str
            .parse()
            .map_err(|_| FenError::InvalidFullmove(fullmove_str.to_string()))?;

        if fullmove == 0 {
            Err(FenError::InvalidFullmove(
                "Fullmove number cannot be 0".to_string(),
            ))
        } else {
            Ok(fullmove)
        }
    }

    fn char_to_piece(ch: char) -> Result<Piece, FenError> {
        let (color, piece_type) = match ch {
            'P' => (Color::White, PieceType::Pawn),
            'N' => (Color::White, PieceType::Knight),
            'B' => (Color::White, PieceType::Bishop),
            'R' => (Color::White, PieceType::Rook),
            'Q' => (Color::White, PieceType::Queen),
            'K' => (Color::White, PieceType::King),
            'p' => (Color::Black, PieceType::Pawn),
            'n' => (Color::Black, PieceType::Knight),
            'b' => (Color::Black, PieceType::Bishop),
            'r' => (Color::Black, PieceType::Rook),
            'q' => (Color::Black, PieceType::Queen),
            'k' => (Color::Black, PieceType::King),
            _ => return Err(FenError::InvalidPiece(ch)),
        };

        Ok(Piece::new(color, piece_type))
    }
}

/// Convert position to FEN string
pub fn position_to_fen(position: &Position) -> String {
    let mut fen = String::new();

    // Board position
    for rank in (0..8).rev() {
        let mut empty_count = 0;

        for file in 0..8 {
            let square = Square::new(file, rank);

            if let Some(piece) = position.piece_at(square) {
                // Output any accumulated empty squares
                if empty_count > 0 {
                    fen.push(char::from_digit(empty_count, 10).unwrap());
                    empty_count = 0;
                }

                // Output piece
                fen.push(piece.symbol());
            } else {
                empty_count += 1;
            }
        }

        // Output any remaining empty squares
        if empty_count > 0 {
            fen.push(char::from_digit(empty_count, 10).unwrap());
        }

        // Add rank separator (except for last rank)
        if rank > 0 {
            fen.push('/');
        }
    }

    // Side to move
    fen.push(' ');
    fen.push(match position.side_to_move() {
        Color::White => 'w',
        Color::Black => 'b',
    });

    // Castling rights
    fen.push(' ');
    let castling = position.castling_rights();
    if castling.is_empty() {
        fen.push('-');
    } else {
        if castling.has_white_kingside() {
            fen.push('K');
        }
        if castling.has_white_queenside() {
            fen.push('Q');
        }
        if castling.has_black_kingside() {
            fen.push('k');
        }
        if castling.has_black_queenside() {
            fen.push('q');
        }
    }

    // En passant square
    fen.push(' ');
    if let Some(ep_square) = position.en_passant() {
        fen.push_str(&ep_square.name());
    } else {
        fen.push('-');
    }

    // Halfmove clock
    fen.push(' ');
    fen.push_str(&position.halfmove_clock().to_string());

    // Fullmove number
    fen.push(' ');
    fen.push_str(&position.fullmove_number().to_string());

    fen
}

// Helper trait for Position to add missing methods
pub trait PositionFenExt {
    fn set_side_to_move(&mut self, color: Color);
    fn set_castling_rights(&mut self, rights: CastlingRights);
    fn set_en_passant(&mut self, square: Option<Square>);
    fn set_halfmove_clock(&mut self, clock: u16);
    fn set_fullmove_number(&mut self, number: u16);
}

impl PositionFenExt for Position {
    fn set_side_to_move(&mut self, color: Color) {
        // This would need to be implemented in the Position struct
        // For now, this is a placeholder
    }

    fn set_castling_rights(&mut self, rights: CastlingRights) {
        // This would need to be implemented in the Position struct
        // For now, this is a placeholder
    }

    fn set_en_passant(&mut self, square: Option<Square>) {
        // This would need to be implemented in the Position struct
        // For now, this is a placeholder
    }

    fn set_halfmove_clock(&mut self, clock: u16) {
        // This would need to be implemented in the Position struct
        // For now, this is a placeholder
    }

    fn set_fullmove_number(&mut self, number: u16) {
        // This would need to be implemented in the Position struct
        // For now, this is a placeholder
    }
}

// Helper trait for CastlingRights to add missing methods
pub trait CastlingRightsExt {
    fn is_empty(&self) -> bool;
    fn set_white_kingside(&mut self);
    fn set_white_queenside(&mut self);
    fn set_black_kingside(&mut self);
    fn set_black_queenside(&mut self);
}

impl CastlingRightsExt for CastlingRights {
    fn is_empty(&self) -> bool {
        !self.has_white_kingside()
            && !self.has_white_queenside()
            && !self.has_black_kingside()
            && !self.has_black_queenside()
    }

    fn set_white_kingside(&mut self) {
        // This would need to be implemented in the CastlingRights struct
        // For now, this is a placeholder
    }

    fn set_white_queenside(&mut self) {
        // This would need to be implemented in the CastlingRights struct
        // For now, this is a placeholder
    }

    fn set_black_kingside(&mut self) {
        // This would need to be implemented in the CastlingRights struct
        // For now, this is a placeholder
    }

    fn set_black_queenside(&mut self) {
        // This would need to be implemented in the CastlingRights struct
        // For now, this is a placeholder
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const STARTING_FEN: &str = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";

    #[test]
    fn test_parse_starting_position() {
        let position = FenParser::parse(STARTING_FEN);
        assert!(position.is_ok());

        let pos = position.unwrap();
        assert_eq!(pos.side_to_move(), Color::White);
        assert!(pos.castling_rights().has_white_kingside());
        assert!(pos.castling_rights().has_white_queenside());
        assert!(pos.castling_rights().has_black_kingside());
        assert!(pos.castling_rights().has_black_queenside());
        assert_eq!(pos.en_passant(), None);
        assert_eq!(pos.halfmove_clock(), 0);
        assert_eq!(pos.fullmove_number(), 1);
    }

    #[test]
    fn test_parse_invalid_fen() {
        // Too few parts
        assert!(FenParser::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq").is_err());

        // Invalid side to move
        assert!(
            FenParser::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR x KQkq - 0 1").is_err()
        );

        // Invalid piece
        assert!(
            FenParser::parse("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNx w KQkq - 0 1").is_err()
        );
    }

    #[test]
    fn test_piece_parsing() {
        assert_eq!(
            FenParser::char_to_piece('K').unwrap(),
            Piece::new(Color::White, PieceType::King)
        );
        assert_eq!(
            FenParser::char_to_piece('q').unwrap(),
            Piece::new(Color::Black, PieceType::Queen)
        );
        assert_eq!(
            FenParser::char_to_piece('N').unwrap(),
            Piece::new(Color::White, PieceType::Knight)
        );
        assert_eq!(
            FenParser::char_to_piece('p').unwrap(),
            Piece::new(Color::Black, PieceType::Pawn)
        );

        assert!(FenParser::char_to_piece('X').is_err());
    }

    #[test]
    fn test_castling_rights_parsing() {
        let rights = FenParser::parse_castling_rights("KQkq").unwrap();
        assert!(rights.has_white_kingside());
        assert!(rights.has_white_queenside());
        assert!(rights.has_black_kingside());
        assert!(rights.has_black_queenside());

        let rights = FenParser::parse_castling_rights("Kq").unwrap();
        assert!(rights.has_white_kingside());
        assert!(!rights.has_white_queenside());
        assert!(!rights.has_black_kingside());
        assert!(rights.has_black_queenside());

        let rights = FenParser::parse_castling_rights("-").unwrap();
        assert!(rights.is_empty());

        assert!(FenParser::parse_castling_rights("KQkqX").is_err());
    }

    #[test]
    fn test_en_passant_parsing() {
        assert_eq!(FenParser::parse_en_passant("-").unwrap(), None);
        assert_eq!(
            FenParser::parse_en_passant("e3").unwrap(),
            Some(Square::new(4, 2))
        );
        assert_eq!(
            FenParser::parse_en_passant("a6").unwrap(),
            Some(Square::new(0, 5))
        );

        assert!(FenParser::parse_en_passant("i9").is_err());
        assert!(FenParser::parse_en_passant("e9").is_err());
    }

    #[test]
    fn test_number_parsing() {
        assert_eq!(FenParser::parse_halfmove_clock("50").unwrap(), 50);
        assert_eq!(FenParser::parse_fullmove_number("25").unwrap(), 25);

        assert!(FenParser::parse_halfmove_clock("abc").is_err());
        assert!(FenParser::parse_fullmove_number("0").is_err());
        assert!(FenParser::parse_fullmove_number("-1").is_err());
    }

    #[test]
    fn test_fen_round_trip() {
        let test_fens = [
            STARTING_FEN,
            "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
            "rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2",
            "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
        ];

        for &fen in &test_fens {
            let position = FenParser::parse(fen).unwrap();
            let generated_fen = position_to_fen(&position);
            assert_eq!(fen, generated_fen, "FEN round-trip failed for: {}", fen);
        }
    }
}
