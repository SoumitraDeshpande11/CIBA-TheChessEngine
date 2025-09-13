#pragma once
#include "position.hpp"
#include "move.hpp"
#include "search.hpp"

class AdvancedPruning {
public:
    // History-based pruning
    struct HistoryTable {
        int16_t table[2][64][64];  // [color][from][to]
        
        void update(Color c, Move m, int depth) {
            table[c][m.from()][m.to()] += depth * depth;
        }
        
        int16_t get(Color c, Move m) const {
            return table[c][m.from()][m.to()];
        }
        
        void clear() {
            memset(table, 0, sizeof(table));
        }
    };
    
    // Killer moves
    struct KillerMoves {
        Move moves[2][MAX_PLY];  // [killer_index][ply]
        
        void update(Move m, int ply) {
            if (m != moves[0][ply]) {
                moves[1][ply] = moves[0][ply];
                moves[0][ply] = m;
            }
        }
        
        Move get(int index, int ply) const {
            return moves[index][ply];
        }
        
        void clear() {
            memset(moves, 0, sizeof(moves));
        }
    };
    
    // Counter moves
    struct CounterMoves {
        Move table[12][64];  // [piece][to_square]
        
        void update(Move prev_move, Move counter_move) {
            if (prev_move.is_valid()) {
                table[prev_move.piece()][prev_move.to()] = counter_move;
            }
        }
        
        Move get(Move prev_move) const {
            return table[prev_move.piece()][prev_move.to()];
        }
        
        void clear() {
            memset(table, 0, sizeof(table));
        }
    };
    
    // Multi-cut pruning
    bool try_multi_cut(Position& pos, int depth, int beta, int num_cuts = 3) {
        int cuts = 0;
        MoveList moves = generate_moves(pos);
        
        for (const auto& move : moves) {
            if (!pos.is_capture(move)) continue;
            
            pos.do_move(move);
            int score = -search(pos, depth - 4, -beta, -beta + 1);
            pos.undo_move(move);
            
            if (score >= beta) cuts++;
            if (cuts >= num_cuts) return true;
        }
        return false;
    }
    
    // Razoring
    bool try_razoring(Position& pos, int& alpha, int depth) {
        if (depth <= 3) {
            int score = evaluate(pos) + razor_margin[depth];
            if (score < alpha) {
                int qscore = quiescence(pos, alpha - razor_margin[depth], alpha);
                if (qscore < alpha) return true;
            }
        }
        return false;
    }
    
    // Futility pruning
    bool try_futility_pruning(Position& pos, int depth, int alpha) {
        if (depth <= 3) {
            int score = evaluate(pos) + futility_margin[depth];
            if (score <= alpha) return true;
        }
        return false;
    }
    
    // Null move pruning
    bool try_null_move_pruning(Position& pos, int depth, int beta) {
        if (depth >= 3 && pos.has_non_pawn_material()) {
            pos.do_null_move();
            int score = -search(pos, depth - 3, -beta, -beta + 1);
            pos.undo_null_move();
            
            if (score >= beta) return true;
        }
        return false;
    }
    
    // ProbCut
    bool try_probcut(Position& pos, int depth, int beta) {
        if (depth >= 5) {
            int r = 3;
            int score = beta + 200;
            
            MoveList captures = generate_captures(pos);
            for (const auto& move : captures) {
                pos.do_move(move);
                int s = -search(pos, depth - r, -score, -score + 1);
                pos.undo_move(move);
                
                if (s >= score) return true;
            }
        }
        return false;
    }
    
private:
    static constexpr int razor_margin[] = {0, 100, 200, 300};
    static constexpr int futility_margin[] = {0, 100, 200, 300};
    
    HistoryTable history;
    KillerMoves killers;
    CounterMoves counters;
}; 