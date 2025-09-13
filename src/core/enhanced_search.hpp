#pragma once
#include <vector>
#include <memory>
#include <chrono>
#include <array>
#include "bitboard.hpp"
#include "transposition_table.hpp"
#include "move_ordering.hpp"

class EnhancedSearch {
private:
    static constexpr int MAX_PLY = 128;
    static constexpr int INFINITY_SCORE = 32000;
    static constexpr int MATE_SCORE = 31000;
    static constexpr int MAX_MATE_PLY = MATE_SCORE - MAX_PLY;
    
    // Advanced search parameters
    struct SearchParams {
        // Aspiration window parameters
        int initial_window = 25;
        int window_increase = 20;
        
        // Late Move Reduction (LMR) parameters
        int lmr_min_depth = 3;
        int lmr_min_moves = 4;
        double lmr_base = 0.75;
        double lmr_division = 2.25;
        
        // Pruning parameters
        int futility_margin_base = 100;
        int futility_margin_multiplier = 150;
        int razor_margin = 300;
        int static_null_move_margin = 100;
        int null_move_reduction_base = 3;
        int null_move_reduction_depth = 3;
        
        // Multi-cut parameters
        int multi_cut_moves = 3;
        int multi_cut_depth = 3;
        double multi_cut_reduction = 3;
        
        // Time management
        int moves_to_go = 30;
        double time_buffer = 0.1;  // 10% buffer
    };
    
    struct SearchInfo {
        int depth;
        int selective_depth;
        uint64_t nodes;
        std::vector<Move> pv;
        int alpha;
        int beta;
        bool is_pv;
        std::chrono::steady_clock::time_point start_time;
        int time_limit_ms;
        bool stop;
        int ply;
        
        // Statistics
        uint64_t tb_hits;
        uint64_t tt_hits;
        uint64_t futility_prunes;
        uint64_t null_move_prunes;
        uint64_t lmr_reductions;
    };
    
    // Search stack for maintaining search information
    struct SearchStack {
        Move killers[2];
        Move counter_move;
        int static_eval;
        bool skip_null_move;
        int moves_searched;
        Move current_move;
        int extension;
    };
    
public:
    EnhancedSearch() {
        initialize_lmr_table();
        initialize_history_tables();
    }
    
    Move find_best_move(Position& pos, const SearchParams& params) {
        SearchInfo info = {};
        info.start_time = std::chrono::steady_clock::now();
        
        // Initialize search stacks
        std::array<SearchStack, MAX_PLY + 1> ss = {};
        
        // Iterative deepening
        int depth = 1;
        Move best_move = MOVE_NONE;
        
        while (depth <= params.max_depth && !info.stop) {
            int alpha = -INFINITY_SCORE;
            int beta = INFINITY_SCORE;
            int window = params.initial_window;
            
            // Aspiration window search
            while (true) {
                int score = pvs(pos, depth, alpha, beta, ss.data(), info);
                
                if (score <= alpha) {
                    beta = (alpha + beta) / 2;
                    alpha = score - window;
                } else if (score >= beta) {
                    beta = score + window;
                } else {
                    // Score is within window
                    best_move = info.pv[0];
                    break;
                }
                
                window += params.window_increase;
            }
            
            // Print info
            print_search_info(info, depth, best_move);
            
            depth++;
        }
        
        return best_move;
    }
    
private:
    int pvs(Position& pos, int depth, int alpha, int beta, SearchStack* ss, SearchInfo& info) {
        // Update selective depth
        if (info.ply > info.selective_depth)
            info.selective_depth = info.ply;
            
        // Check time and node limits
        if (should_stop(info))
            return 0;
            
        // Check for repetition and fifty-move rule
        if (pos.is_draw())
            return 0;
            
        // Mate distance pruning
        alpha = std::max(alpha, -MATE_SCORE + info.ply);
        beta = std::min(beta, MATE_SCORE - info.ply - 1);
        if (alpha >= beta)
            return alpha;
            
        // Transposition table probe
        TTEntry* tte = tt.probe(pos.hash());
        Move tt_move = tte ? tte->move : MOVE_NONE;
        
        if (tte && tte->depth >= depth) {
            info.tt_hits++;
            if (is_score_valid(tte->score, info.ply)) {
                if (tte->bound == BOUND_EXACT)
                    return tte->score;
                if (tte->bound == BOUND_LOWER && tte->score >= beta)
                    return tte->score;
                if (tte->bound == BOUND_UPPER && tte->score <= alpha)
                    return tte->score;
            }
        }
        
        // Static evaluation
        int eval = ss->static_eval = evaluate(pos);
        
        // Razoring
        if (!tt_move && depth <= 3 && eval + params.razor_margin * depth < alpha) {
            int score = quiescence(pos, alpha - params.razor_margin, alpha, info);
            if (score < alpha)
                return score;
        }
        
        // Null move pruning
        if (!ss->skip_null_move && depth >= params.null_move_reduction_depth && 
            eval >= beta && pos.has_non_pawn_material()) {
            
            int R = params.null_move_reduction_base + depth / 6;
            
            ss->skip_null_move = true;
            pos.do_null_move();
            int null_score = -pvs(pos, depth - R - 1, -beta, -beta + 1, ss + 1, info);
            pos.undo_null_move();
            ss->skip_null_move = false;
            
            if (null_score >= beta) {
                info.null_move_prunes++;
                return beta;
            }
        }
        
        // Multi-cut pruning
        if (depth >= params.multi_cut_depth && !info.is_pv) {
            int cuts = 0;
            int moves_tried = 0;
            
            MoveList moves = generate_moves(pos);
            for (const auto& move : moves) {
                if (moves_tried >= params.multi_cut_moves)
                    break;
                    
                if (!pos.is_capture(move))
                    continue;
                    
                pos.do_move(move);
                int score = -pvs(pos, depth - params.multi_cut_reduction, -beta, -beta + 1, ss + 1, info);
                pos.undo_move(move);
                
                moves_tried++;
                if (score >= beta)
                    cuts++;
                    
                if (cuts >= 2)
                    return beta;
            }
        }
        
        // Generate and score moves
        MoveList moves = generate_moves(pos);
        score_moves(moves, pos, tt_move, ss, info.ply);
        
        Move best_move = MOVE_NONE;
        int best_score = -INFINITY_SCORE;
        int moves_searched = 0;
        
        // Main search loop
        for (const auto& move : moves) {
            ss->current_move = move;
            
            // Late Move Reduction
            int new_depth = depth - 1;
            
            if (moves_searched >= params.lmr_min_moves && 
                depth >= params.lmr_min_depth &&
                !pos.is_capture(move) &&
                move != tt_move &&
                !info.is_pv) {
                
                int R = get_lmr_reduction(depth, moves_searched);
                new_depth -= R;
                info.lmr_reductions++;
            }
            
            pos.do_move(move);
            int score;
            
            if (moves_searched == 0)
                score = -pvs(pos, new_depth, -beta, -alpha, ss + 1, info);
            else {
                // Try reduced depth search
                score = -pvs(pos, new_depth, -(alpha + 1), -alpha, ss + 1, info);
                
                // If score beats alpha, do full-depth re-search
                if (score > alpha && score < beta)
                    score = -pvs(pos, depth - 1, -beta, -alpha, ss + 1, info);
            }
            
            pos.undo_move(move);
            moves_searched++;
            
            if (score > best_score) {
                best_score = score;
                best_move = move;
                
                if (score > alpha) {
                    alpha = score;
                    
                    // Update PV
                    info.pv[info.ply] = move;
                    for (int i = info.ply + 1; i < info.pv.size(); i++)
                        info.pv[i] = info.pv[i];
                        
                    if (score >= beta) {
                        // Update history and killer moves
                        if (!pos.is_capture(move)) {
                            update_history(pos, move, depth);
                            update_killers(ss, move);
                        }
                        break;
                    }
                }
            }
        }
        
        // Store position in transposition table
        tt.store(pos.hash(), best_move, best_score, depth,
                best_score >= beta ? BOUND_LOWER :
                best_score > alpha ? BOUND_EXACT : BOUND_UPPER);
                
        return best_score;
    }
    
    int quiescence(Position& pos, int alpha, int beta, SearchInfo& info) {
        info.nodes++;
        
        // Stand pat
        int stand_pat = evaluate(pos);
        if (stand_pat >= beta)
            return beta;
            
        alpha = std::max(alpha, stand_pat);
        
        // Generate captures
        MoveList captures = generate_captures(pos);
        score_captures(captures, pos);
        
        for (const auto& move : captures) {
            if (!is_promising_capture(pos, move, alpha))
                continue;
                
            pos.do_move(move);
            int score = -quiescence(pos, -beta, -alpha, info);
            pos.undo_move(move);
            
            if (score >= beta)
                return beta;
            alpha = std::max(alpha, score);
        }
        
        return alpha;
    }
    
    // Helper functions
    void initialize_lmr_table();
    void initialize_history_tables();
    int get_lmr_reduction(int depth, int moves_searched);
    bool should_stop(const SearchInfo& info);
    bool is_score_valid(int score, int ply);
    void update_history(const Position& pos, Move move, int depth);
    void update_killers(SearchStack* ss, Move move);
    void print_search_info(const SearchInfo& info, int depth, Move best_move);
    bool is_promising_capture(const Position& pos, Move move, int alpha);
    
    // Member variables
    TranspositionTable tt;
    HistoryTable history;
    SearchParams params;
    std::array<std::array<int, 64>, 64> lmr_table;
}; 