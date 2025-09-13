#pragma once
#include <vector>
#include <array>
#include "move.hpp"
#include "position.hpp"

class MoveOrdering {
private:
    // Butterfly board for move ordering
    struct ButterflyBoard {
        std::array<std::array<int16_t, 64>, 64> table;  // [from][to]
        
        void update(Move m, int depth) {
            table[m.from()][m.to()] += depth * depth;
        }
        
        int16_t get(Move m) const {
            return table[m.from()][m.to()];
        }
        
        void clear() {
            for (auto& row : table) {
                std::fill(row.begin(), row.end(), 0);
            }
        }
    };
    
    // Counter move history
    struct CounterMoveHistory {
        std::array<std::array<Move, 64>, 12> table;  // [piece][to_square]
        
        void update(Move prev_move, Move counter_move) {
            if (prev_move.is_valid()) {
                table[prev_move.piece()][prev_move.to()] = counter_move;
            }
        }
        
        Move get(Move prev_move) const {
            return table[prev_move.piece()][prev_move.to()];
        }
        
        void clear() {
            for (auto& row : table) {
                std::fill(row.begin(), row.end(), MOVE_NONE);
            }
        }
    };
    
    ButterflyBoard butterfly;
    CounterMoveHistory counter_moves;
    Move last_move;
    
public:
    MoveOrdering() : last_move(MOVE_NONE) {}
    
    void order_moves(MoveList& moves, const Position& pos, const std::vector<Move>& pv) {
        for (auto& move : moves) {
            move.score = 0;
            
            // PV move
            if (!pv.empty() && move == pv[0]) {
                move.score += 10000;
            }
            
            // Captures
            if (pos.is_capture(move)) {
                move.score += 1000 + mvv_lva(move);
            }
            
            // Counter moves
            if (last_move.is_valid() && move == counter_moves.get(last_move)) {
                move.score += 900;
            }
            
            // Butterfly board
            move.score += butterfly.get(move);
            
            // Killer moves (if implemented)
            if (pos.is_killer(move)) {
                move.score += 800;
            }
        }
        
        std::sort(moves.begin(), moves.end(), [](const Move& a, const Move& b) {
            return a.score > b.score;
        });
    }
    
    void update_history(Move move, int depth) {
        butterfly.update(move, depth);
        last_move = move;
    }
    
    void update_counter_move(Move prev_move, Move counter_move) {
        counter_moves.update(prev_move, counter_move);
    }
    
    void clear() {
        butterfly.clear();
        counter_moves.clear();
        last_move = MOVE_NONE;
    }
    
private:
    int mvv_lva(Move move) const {
        // Most Valuable Victim - Least Valuable Attacker
        static const int piece_values[] = {0, 100, 300, 300, 500, 900, 10000};
        return 10 * piece_values[move.captured_piece()] - piece_values[move.piece()];
    }
}; 