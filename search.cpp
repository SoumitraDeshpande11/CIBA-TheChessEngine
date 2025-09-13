int Search::pvs(Position& pos, int depth, int alpha, int beta, bool is_pv) {
    // Principal Variation Search implementation
    if (depth <= 0) return qsearch(pos, alpha, beta);
    
    // Transposition table lookup
    TTEntry* tte = TT.probe(pos.key());
    if (tte && tte->depth >= depth) {
        if (tte->bound == EXACT) return tte->score;
        if (tte->bound == LOWER && tte->score >= beta) return tte->score;
        if (tte->bound == UPPER && tte->score <= alpha) return tte->score;
    }
    
    // Null move pruning
    if (!is_pv && depth >= 3 && !pos.in_check()) {
        pos.do_null_move();
        int score = -pvs(pos, depth - 3, -beta, -beta + 1, false);
        pos.undo_null_move();
        if (score >= beta) return beta;
    }
    
    // Move generation and sorting
    MoveList moves = generate_moves(pos);
    sort_moves(moves, pos);
    
    Move best_move = MOVE_NONE;
    int best_score = -INFINITY_SCORE;
    bool found_pv = false;
    
    // Principal Variation Search loop
    for (const auto& move : moves) {
        pos.do_move(move);
        
        int score;
        if (found_pv) {
            // Late Move Reduction
            int reduction = get_lmr_reduction(depth, moves.played());
            score = -pvs(pos, depth - 1 - reduction, -alpha - 1, -alpha, false);
            if (score > alpha)
                score = -pvs(pos, depth - 1, -beta, -alpha, true);
        } else {
            score = -pvs(pos, depth - 1, -beta, -alpha, true);
        }
        
        pos.undo_move(move);
        
        if (score > best_score) {
            best_score = score;
            best_move = move;
            
            if (score > alpha) {
                alpha = score;
                found_pv = true;
                if (score >= beta) break;
            }
        }
    }
    
    // Store in transposition table
    TT.store(pos.key(), best_score, depth, best_move, 
             best_score >= beta ? LOWER : 
             best_score > alpha ? EXACT : UPPER);
    
    return best_score;
} 