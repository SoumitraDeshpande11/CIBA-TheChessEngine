#pragma once
#include <array>
#include <vector>
#include "move.hpp"
#include "position.hpp"

class EnhancedMoveOrdering {
private:
    static constexpr int MAX_PLY = 128;
    static constexpr int HISTORY_MAX = 16384;
    static constexpr int COUNTER_MOVE_BONUS = 2000;
    static constexpr int KILLER_MOVE_BONUS = 3000;
    static constexpr int PV_MOVE_BONUS = 20000;
    static constexpr int WINNING_CAPTURE_BONUS = 10000;
    
    // History tables
    struct HistoryStats {
        std::array<std::array<int, 64>, 64> history;  // [piece_from][piece_to]
        std::array<std::array<int, 64>, 64> counter_moves;  // [prev_piece_from][prev_piece_to]
        std::array<std::array<Move, 2>, MAX_PLY> killer_moves;
        
        void clear() {
            history.fill({});
            counter_moves.fill({});
            for (auto& killers : killer_moves)
                killers.fill(Move());
        }
    };
    
    // Butterfly boards for piece movement history
    struct ButterflyHistory {
        std::array<std::array<int, 64>, 64> table;  // [from][to]
        
        void clear() {
            table.fill({});
        }
        
        void update(int from, int to, int bonus) {
            table[from][to] += bonus - table[from][to] * abs(bonus) / HISTORY_MAX;
        }
        
        int get(int from, int to) const {
            return table[from][to];
        }
    };
    
public:
    EnhancedMoveOrdering() {
        clear();
    }
    
    void clear() {
        stats.clear();
        butterfly_table.clear();
    }
    
    void score_moves(std::vector<Move>& moves, const Position& pos, 
                    Move tt_move, const Move* killers, Move counter_move,
                    int ply) {
        for (auto& move : moves) {
            int score = 0;
            
            // TT move gets highest priority
            if (move == tt_move) {
                score = PV_MOVE_BONUS;
            }
            // Then winning captures using MVV-LVA
            else if (pos.is_capture(move)) {
                int see_score = pos.see(move);
                if (see_score > 0)
                    score = WINNING_CAPTURE_BONUS + see_score;
                else
                    score = see_score;
            }
            // Then killer moves
            else if (killers && (move == killers[0] || move == killers[1])) {
                score = KILLER_MOVE_BONUS + (move == killers[0] ? 100 : 0);
            }
            // Then counter moves
            else if (move == counter_move) {
                score = COUNTER_MOVE_BONUS;
            }
            // Finally history heuristic
            else {
                score = get_history_score(pos, move);
            }
            
            move.set_score(score);
        }
        
        // Sort moves by score
        std::sort(moves.begin(), moves.end(),
                 [](const Move& a, const Move& b) {
                     return a.score() > b.score();
                 });
    }
    
    void update_history(const Position& pos, Move move, int depth) {
        if (!pos.is_capture(move)) {
            int bonus = depth * depth;
            
            // Update butterfly table
            butterfly_table.update(move.from(), move.to(), bonus);
            
            // Update regular history
            auto& history = stats.history[pos.piece_on(move.from())][move.to()];
            history += bonus - history * abs(bonus) / HISTORY_MAX;
        }
    }
    
    void update_killer_move(Move move, int ply) {
        if (stats.killer_moves[ply][0] != move) {
            stats.killer_moves[ply][1] = stats.killer_moves[ply][0];
            stats.killer_moves[ply][0] = move;
        }
    }
    
    void update_counter_move(Move prev_move, Move move) {
        if (prev_move)
            stats.counter_moves[prev_move.from()][prev_move.to()] = move;
    }
    
    Move get_counter_move(Move prev_move) const {
        return prev_move ? stats.counter_moves[prev_move.from()][prev_move.to()] : Move();
    }
    
    const Move* get_killer_moves(int ply) const {
        return stats.killer_moves[ply].data();
    }
    
private:
    int get_history_score(const Position& pos, Move move) const {
        int score = butterfly_table.get(move.from(), move.to());
        score += stats.history[pos.piece_on(move.from())][move.to()];
        return score;
    }
    
    HistoryStats stats;
    ButterflyHistory butterfly_table;
}; 