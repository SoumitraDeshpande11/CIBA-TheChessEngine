#include "enhanced_search.hpp"
#include <cmath>
#include <algorithm>

void EnhancedSearch::initialize_lmr_table() {
    // Initialize Late Move Reduction table
    for (int depth = 0; depth < 64; depth++) {
        for (int moves = 0; moves < 64; moves++) {
            double reduction = params.lmr_base + 
                             log(depth) * log(moves) / params.lmr_division;
            lmr_table[depth][moves] = std::max(0, static_cast<int>(reduction));
        }
    }
}

void EnhancedSearch::initialize_history_tables() {
    history.clear();
}

int EnhancedSearch::get_lmr_reduction(int depth, int moves_searched) {
    return lmr_table[std::min(depth, 63)][std::min(moves_searched, 63)];
}

bool EnhancedSearch::should_stop(const SearchInfo& info) {
    // Check if we've exceeded our time limit
    if (info.time_limit_ms > 0) {
        auto now = std::chrono::steady_clock::now();
        auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
            now - info.start_time).count();
        
        if (elapsed >= info.time_limit_ms)
            return true;
    }
    
    // Check if we've been asked to stop
    return info.stop;
}

bool EnhancedSearch::is_score_valid(int score, int ply) {
    // Check if the score is mate score
    if (abs(score) >= MAX_MATE_PLY) {
        if (score > 0)
            return score + ply <= MATE_SCORE;
        else
            return score - ply >= -MATE_SCORE;
    }
    return true;
}

void EnhancedSearch::update_history(const Position& pos, Move move, int depth) {
    const int bonus = depth * depth;
    history.update(pos.side_to_move(), move.from(), move.to(), bonus);
}

void EnhancedSearch::update_killers(SearchStack* ss, Move move) {
    if (ss->killers[0] != move) {
        ss->killers[1] = ss->killers[0];
        ss->killers[0] = move;
    }
}

void EnhancedSearch::print_search_info(const SearchInfo& info, int depth, Move best_move) {
    // Calculate nodes per second
    auto now = std::chrono::steady_clock::now();
    auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
        now - info.start_time).count();
    uint64_t nps = elapsed ? (info.nodes * 1000) / elapsed : 0;
    
    // Format PV string
    std::string pv_str;
    for (size_t i = 0; i < info.pv.size() && info.pv[i] != MOVE_NONE; ++i) {
        if (i > 0) pv_str += " ";
        pv_str += info.pv[i].to_string();
    }
    
    // Print UCI info string
    printf("info depth %d seldepth %d score cp %d nodes %" PRIu64 " nps %" PRIu64 " time %ld pv %s\n",
           depth,
           info.selective_depth,
           info.pv.empty() ? 0 : info.pv[0].score,
           info.nodes,
           nps,
           elapsed,
           pv_str.c_str());
}

bool EnhancedSearch::is_promising_capture(const Position& pos, Move move, int alpha) {
    // Simple SEE (Static Exchange Evaluation)
    int see_value = pos.see(move);
    
    // Don't prune captures that gain material
    if (see_value > 0)
        return true;
        
    // Don't prune if we're too far below alpha
    if (see_value + params.futility_margin_base >= alpha)
        return true;
        
    return false;
} 