#pragma once
#include <vector>
#include <memory>
#include <chrono>
#include "bitboard.hpp"
#include "transposition_table.hpp"

class Search {
private:
    static constexpr int MAX_PLY = 128;
    static constexpr int INFINITY_SCORE = 32000;
    static constexpr int ASPIRATION_WINDOW = 25;
    static constexpr int ASPIRATION_WINDOW_INCREASE = 50;
    
    struct SearchInfo {
        int depth;
        int selective_depth;
        uint64_t nodes;
        std::vector<Move> pv;
        int alpha;
        int beta;
        bool is_pv;
        std::chrono::steady_clock::time_point start_time;
        int time_limit;
        bool time_exceeded;
    };
    
    // Advanced pruning parameters
    struct PruningParams {
        int futility_margin;
        int lmr_threshold;
        int null_move_reduction;
        bool use_nullmove;
        int aspiration_window;
        int multi_cut_threshold;
        int lmr_min_depth;
        int lmr_min_move;
        int lmr_max_move;
    };
    
    // Search tables
    struct SearchTables {
        HistoryTable history;
        KillerMoves killers;
        CounterMoves counters;
        TranspositionTable tt;
    };
    
    SearchTables tables;
    PruningParams params;
    
public:
    Search() {
        // Initialize default parameters
        params.futility_margin = 100;
        params.lmr_threshold = 3;
        params.null_move_reduction = 3;
        params.use_nullmove = true;
        params.aspiration_window = ASPIRATION_WINDOW;
        params.multi_cut_threshold = 3;
        params.lmr_min_depth = 3;
        params.lmr_min_move = 4;
        params.lmr_max_move = 20;
    }
    
    Move get_best_move(Position& pos, int depth, int time_limit_ms) {
        SearchInfo info = {
            depth, 0, 0, {}, -INFINITY_SCORE, INFINITY_SCORE, true,
            std::chrono::steady_clock::now(), time_limit_ms, false
        };
        
        Move best_move = MOVE_NONE;
        int best_score = -INFINITY_SCORE;
        int alpha = -INFINITY_SCORE;
        int beta = INFINITY_SCORE;
        int window = ASPIRATION_WINDOW;
        
        // Iterative deepening with aspiration windows
        for (int d = 1; d <= depth; d++) {
            info.depth = d;
            
            // Aspiration window search
            int score = aspiration_search(pos, info, alpha, beta, window);
            
            // Adjust window based on result
            if (score <= alpha) {
                beta = (alpha + beta) / 2;
                alpha = score - window;
                window += ASPIRATION_WINDOW_INCREASE;
            } else if (score >= beta) {
                beta = score + window;
                window += ASPIRATION_WINDOW_INCREASE;
            } else {
                // Score is within window, narrow it
                alpha = score - window;
                beta = score + window;
                window = ASPIRATION_WINDOW;
            }
            
            if (!info.time_exceeded) {
                best_score = score;
                best_move = info.pv[0];
            }
            
            // Check time
            if (check_time(info)) {
                info.time_exceeded = true;
                break;
            }
        }
        
        return best_move;
    }
    
    int qsearch(Position& pos, int alpha, int beta) {
        SearchInfo info = {0, 0, 0, {}, alpha, beta, false};
        return qsearch_internal(pos, info);
    }
    
private:
    int aspiration_search(Position& pos, SearchInfo& info, int alpha, int beta, int window) {
        info.alpha = alpha;
        info.beta = beta;
        return pvs_internal(pos, info);
    }
    
    int pvs_internal(Position& pos, SearchInfo& info) {
        // Check time
        if (check_time(info)) {
            info.time_exceeded = true;
            return 0;
        }
        
        // Check for repetition
        if (pos.is_repetition()) return 0;
        
        // Check transposition table
        TTEntry* entry = tables.tt.probe(pos.get_hash());
        if (entry && entry->depth >= info.depth) {
            if (entry->bound == BOUND_EXACT) return entry->score;
            if (entry->bound == BOUND_LOWER && entry->score >= info.beta) return info.beta;
            if (entry->bound == BOUND_UPPER && entry->score <= info.alpha) return info.alpha;
        }
        
        // Generate moves
        MoveList moves = generate_moves(pos);
        order_moves(moves, pos, info);
        
        // Main search loop
        int best_score = -INFINITY_SCORE;
        Move best_move = MOVE_NONE;
        int moves_searched = 0;
        
        for (const auto& move : moves) {
            pos.do_move(move);
            int score;
            
            // Late move reduction
            if (info.depth >= params.lmr_min_depth && 
                moves_searched >= params.lmr_min_move && 
                moves_searched < params.lmr_max_move &&
                !info.is_pv && !pos.is_capture(move)) {
                
                int reduction = get_lmr_reduction(info.depth, moves_searched);
                score = -pvs_internal(pos, info.depth - reduction - 1, -info.alpha - 1, -info.alpha);
                
                if (score > info.alpha) {
                    score = -pvs_internal(pos, info);
                }
            } else {
                if (info.is_pv && move == moves[0]) {
                    score = -pvs_internal(pos, info);
                } else {
                    score = -pvs_internal(pos, info);
                    if (score > info.alpha && score < info.beta) {
                        score = -pvs_internal(pos, info);
                    }
                }
            }
            
            pos.undo_move(move);
            moves_searched++;
            
            if (score > best_score) {
                best_score = score;
                best_move = move;
                
                if (score > info.alpha) {
                    info.alpha = score;
                    info.pv.clear();
                    info.pv.push_back(move);
                }
            }
            
            if (score >= info.beta) {
                // Update history and killers
                tables.history.update(pos.get_side_to_move(), move, info.depth);
                tables.killers.update(move, info.depth);
                break;
            }
        }
        
        // Store in transposition table
        tables.tt.store(pos.get_hash(), best_move, best_score, info.depth, 
                       best_score >= info.beta ? BOUND_LOWER : 
                       best_score <= info.alpha ? BOUND_UPPER : BOUND_EXACT);
        
        return best_score;
    }
    
    int qsearch_internal(Position& pos, SearchInfo& info) {
        int stand_pat = evaluate(pos);
        
        if (stand_pat >= info.beta) return info.beta;
        if (stand_pat > info.alpha) info.alpha = stand_pat;
        
        MoveList captures = generate_captures(pos);
        order_moves(captures, pos, info);
        
        for (const auto& move : captures) {
            pos.do_move(move);
            int score = -qsearch_internal(pos, info);
            pos.undo_move(move);
            
            if (score >= info.beta) return info.beta;
            if (score > info.alpha) info.alpha = score;
        }
        
        return info.alpha;
    }
    
    void order_moves(MoveList& moves, const Position& pos, const SearchInfo& info) {
        for (auto& move : moves) {
            move.score = 0;
            
            // Hash move
            if (move == info.pv[0]) {
                move.score += 10000;
            }
            
            // Captures
            if (pos.is_capture(move)) {
                move.score += 1000 + mvv_lva(move);
            }
            
            // History
            move.score += tables.history.get(pos.get_side_to_move(), move);
            
            // Killer moves
            if (move == tables.killers.get(info.depth, 0)) {
                move.score += 900;
            }
            if (move == tables.killers.get(info.depth, 1)) {
                move.score += 800;
            }
        }
        
        std::sort(moves.begin(), moves.end(), [](const Move& a, const Move& b) {
            return a.score > b.score;
        });
    }
    
    bool is_futile(Position& pos, int depth, int score) {
        return score + params.futility_margin * depth < pos.get_alpha();
    }
    
    int get_lmr_reduction(int depth, int move_number) {
        if (depth >= 3 && move_number >= params.lmr_threshold) {
            return 1 + depth / 3;
        }
        return 0;
    }
    
    bool check_time(const SearchInfo& info) {
        auto now = std::chrono::steady_clock::now();
        auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(now - info.start_time);
        return elapsed.count() >= info.time_limit;
    }
}; 