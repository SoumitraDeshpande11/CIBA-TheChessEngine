#include "simd_advanced.hpp"
#include "opening_book.hpp"
#include "opening_learning.hpp"
#include "magic_moves.hpp"
#include "database_integration.hpp"
#include "profiler.hpp"

class CIBAEngine {
private:
    // Core components
    SIMDAdvanced simd;
    AdvancedPruning pruning;
    MagicMoveGenerator magic;
    
    // Opening and learning systems
    OpeningBook opening_book;
    OpeningLearning learning;
    DatabaseManager database;
    
    // Performance monitoring
    EngineProfiler profiler;
    
    // Engine state
    Position current_position;
    SearchParams search_params;
    std::vector<Move> game_moves;
    
public:
    CIBAEngine() {
        // Initialize databases and books
        database.init_tablebases("path/to/syzygy");
        opening_book.load_databases();
        
        // Configure search parameters
        search_params.threads = 4;
        search_params.hash_size = 128;  // MB
        search_params.use_nnue = true;
    }
    
    Move get_best_move(const Position& pos, const SearchParams& params) {
        profiler.start_profiling();
        
        // 1. Try opening book with learning
        if (params.use_book) {
            Move book_move = opening_book.get_book_move(pos, params);
            if (book_move != MOVE_NONE) {
                profiler.record_event("book_move");
                return book_move;
            }
        }
        
        // 2. Try tablebases
        if (database.can_probe_tablebase(pos)) {
            Move tb_move = database.get_tablebase_move(pos);
            if (tb_move != MOVE_NONE) {
                profiler.record_event("tablebase_move");
                return tb_move;
            }
        }
        
        // 3. Main search with all optimizations
        SearchResult result = search_with_all_features(pos, params);
        profiler.record_event("main_search", result.nodes);
        
        // 4. Update learning
        learning.update_position_evaluation(pos, result.score);
        
        return result.best_move;
    }
    
private:
    SearchResult search_with_all_features(const Position& pos, const SearchParams& params) {
        SearchResult result;
        
        // Use SIMD for move generation
        auto legal_moves = magic.generate_moves_simd(pos);
        
        // Parallel search with pruning
        #pragma omp parallel num_threads(params.threads)
        {
            // Each thread searches with different parameters
            int thread_id = omp_get_thread_num();
            SearchWorker worker(thread_id);
            
            worker.search(pos, params.depth, legal_moves);
            
            #pragma omp critical
            {
                result.merge(worker.get_result());
            }
        }
        
        return result;
    }
    
    void end_game(const std::string& result) {
        // Update opening book learning
        learning.update_from_game(game_moves, result);
        
        // Save statistics
        profiler.save_stats();
        
        // Clear game state
        game_moves.clear();
    }
}; 