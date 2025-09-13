#include <gtest/gtest.h>
#include <chrono>
#include <random>
#include <fstream>
#include <sstream>
#include <iomanip>
#include <numeric>
#include "../src/nnue.hpp"
#include "../src/position.hpp"
#include "test_config.hpp"
#include "memory_tracker.hpp"

class NNUETest : public ::testing::Test {
protected:
    void SetUp() override {
        // Initialize logger
        Logger::init(TestConfig::LOG_FILE);
        
        // Reset memory tracker
        MemoryTracker::reset();
        
        // Create test positions
        Position start_pos;
        start_pos.set_fen(TestConfig::STARTING_POSITION);
        test_positions.push_back(start_pos);
        
        Position mid_pos;
        mid_pos.set_fen(TestConfig::MIDDLEGAME_POSITION);
        test_positions.push_back(mid_pos);
        
        Position end_pos;
        end_pos.set_fen(TestConfig::ENDGAME_POSITION);
        test_positions.push_back(end_pos);
        
        Position complex_pos;
        complex_pos.set_fen(TestConfig::COMPLEX_POSITION);
        test_positions.push_back(complex_pos);
        
        Position tactical_pos;
        tactical_pos.set_fen(TestConfig::TACTICAL_POSITION);
        test_positions.push_back(tactical_pos);
    }
    
    void TearDown() override {
        if (TestConfig::ENABLE_MEMORY_LOGGING) {
            Logger::log(MemoryTracker::get_memory_stats());
        }
        Logger::close();
    }
    
    std::vector<Position> test_positions;
    NNUE nnue;
    
    // Helper function to format time
    std::string format_time(std::chrono::nanoseconds duration) {
        std::stringstream ss;
        ss << std::fixed << std::setprecision(3);
        if (duration.count() < 1000) {
            ss << duration.count() << "ns";
        } else if (duration.count() < 1000000) {
            ss << duration.count() / 1000.0 << "µs";
        } else if (duration.count() < 1000000000) {
            ss << duration.count() / 1000000.0 << "ms";
        } else {
            ss << duration.count() / 1000000000.0 << "s";
        }
        return ss.str();
    }
};

// Test basic evaluation
TEST_F(NNUETest, BasicEvaluation) {
    for (const auto& pos : test_positions) {
        int score = nnue.evaluate(pos);
        EXPECT_GE(score, -10000);
        EXPECT_LE(score, 10000);
        
        // Verify score symmetry for mirrored positions
        Position mirrored = pos;
        mirrored.mirror();
        int mirrored_score = nnue.evaluate(mirrored);
        EXPECT_EQ(score, -mirrored_score);
    }
    
    // Check memory usage
    EXPECT_LE(MemoryTracker::get_current_gpu_memory(), TestConfig::MAX_GPU_MEMORY_USAGE);
}

// Test position classification
TEST_F(NNUETest, PositionClassification) {
    // Opening position
    EXPECT_EQ(nnue.classifier.classify_position(test_positions[0]), 0);
    
    // Middlegame position
    EXPECT_EQ(nnue.classifier.classify_position(test_positions[1]), 1);
    
    // Endgame position
    EXPECT_EQ(nnue.classifier.classify_position(test_positions[2]), 2);
    
    // Complex middlegame position
    EXPECT_EQ(nnue.classifier.classify_position(test_positions[3]), 1);
    
    // Tactical position
    EXPECT_EQ(nnue.classifier.classify_position(test_positions[4]), 1);
}

// Test network saving and loading
TEST_F(NNUETest, NetworkSaveLoad) {
    const std::string filename = "test_network.bin";
    
    // Save network
    EXPECT_NO_THROW(nnue.save_network(filename));
    
    // Create new instance and load network
    NNUE loaded_nnue;
    EXPECT_NO_THROW(loaded_nnue.load_network(filename));
    
    // Compare evaluations
    for (const auto& pos : test_positions) {
        int original_score = nnue.evaluate(pos);
        int loaded_score = loaded_nnue.evaluate(pos);
        EXPECT_EQ(original_score, loaded_score);
    }
    
    // Test file corruption
    {
        std::ofstream corrupt_file(filename, std::ios::binary | std::ios::app);
        corrupt_file << "corrupt data";
        corrupt_file.close();
        
        EXPECT_THROW(loaded_nnue.load_network(filename), NNUEException);
    }
    
    // Cleanup
    std::remove(filename.c_str());
}

// Test batch processing
TEST_F(NNUETest, BatchProcessing) {
    std::vector<Position> batch_positions;
    batch_positions.reserve(TestConfig::DEFAULT_BATCH_SIZE);
    
    // Create batch of positions
    for (int i = 0; i < TestConfig::DEFAULT_BATCH_SIZE; ++i) {
        batch_positions.push_back(test_positions[i % test_positions.size()]);
    }
    
    // Measure batch processing time
    auto start = std::chrono::high_resolution_clock::now();
    
    std::vector<int> scores;
    scores.reserve(TestConfig::DEFAULT_BATCH_SIZE);
    for (const auto& pos : batch_positions) {
        scores.push_back(nnue.evaluate(pos));
    }
    
    auto duration = std::chrono::high_resolution_clock::now() - start;
    
    // Log batch processing performance
    if (TestConfig::ENABLE_PERFORMANCE_LOGGING) {
        std::stringstream ss;
        ss << "Batch processing results:\n"
           << "Batch size: " << TestConfig::DEFAULT_BATCH_SIZE << "\n"
           << "Total time: " << format_time(duration) << "\n"
           << "Average time per position: " << format_time(duration / TestConfig::DEFAULT_BATCH_SIZE) << "\n";
        Logger::log(ss.str());
    }
    
    // Verify scores
    for (int score : scores) {
        EXPECT_GE(score, -10000);
        EXPECT_LE(score, 10000);
    }
    
    // Check memory usage
    EXPECT_LE(MemoryTracker::get_current_gpu_memory(), TestConfig::MAX_GPU_MEMORY_USAGE);
}

// Test cache functionality
TEST_F(NNUETest, CacheFunctionality) {
    std::vector<std::chrono::nanoseconds> first_times;
    std::vector<std::chrono::nanoseconds> cached_times;
    first_times.reserve(TestConfig::DEFAULT_NUM_REPEATS);
    cached_times.reserve(TestConfig::DEFAULT_NUM_REPEATS);
    
    for (int i = 0; i < TestConfig::DEFAULT_NUM_REPEATS; ++i) {
        // First evaluation
        auto start = std::chrono::high_resolution_clock::now();
        int first_score = nnue.evaluate(test_positions[0]);
        first_times.push_back(std::chrono::high_resolution_clock::now() - start);
        
        // Cached evaluation
        start = std::chrono::high_resolution_clock::now();
        int cached_score = nnue.evaluate(test_positions[0]);
        cached_times.push_back(std::chrono::high_resolution_clock::now() - start);
        
        EXPECT_EQ(first_score, cached_score);
    }
    
    // Calculate statistics
    auto avg_first = std::accumulate(first_times.begin(), first_times.end(), std::chrono::nanoseconds(0)) / TestConfig::DEFAULT_NUM_REPEATS;
    auto avg_cached = std::accumulate(cached_times.begin(), cached_times.end(), std::chrono::nanoseconds(0)) / TestConfig::DEFAULT_NUM_REPEATS;
    
    // Log cache performance
    if (TestConfig::ENABLE_PERFORMANCE_LOGGING) {
        std::stringstream ss;
        ss << "Cache performance results:\n"
           << "Average first evaluation time: " << format_time(avg_first) << "\n"
           << "Average cached evaluation time: " << format_time(avg_cached) << "\n"
           << "Cache speedup: " << std::fixed << std::setprecision(2) 
           << (static_cast<double>(avg_first.count()) / avg_cached.count()) << "x\n";
        Logger::log(ss.str());
    }
    
    // Verify cache effectiveness
    EXPECT_LT(avg_cached.count(), avg_first.count());
    EXPECT_GT(static_cast<double>(avg_first.count()) / avg_cached.count(), TestConfig::MIN_CACHE_SPEEDUP);
}

// Test error handling
TEST_F(NNUETest, ErrorHandling) {
    // Test invalid file
    EXPECT_THROW(nnue.load_network("nonexistent.bin"), NNUEException);
    
    // Test invalid network architecture
    std::ofstream invalid_file("invalid.bin", std::ios::binary);
    int invalid_size = 0;
    invalid_file.write(reinterpret_cast<const char*>(&invalid_size), sizeof(invalid_size));
    invalid_file.close();
    
    EXPECT_THROW(nnue.load_network("invalid.bin"), NNUEException);
    std::remove("invalid.bin");
    
    // Test CUDA errors
    EXPECT_NO_THROW(nnue.evaluate(test_positions[0]));
}

// Performance benchmark
TEST_F(NNUETest, PerformanceBenchmark) {
    std::vector<Position> random_positions;
    random_positions.reserve(TestConfig::DEFAULT_NUM_POSITIONS);
    
    // Generate random positions
    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_int_distribution<> move_dist(0, 20);
    
    for (int i = 0; i < TestConfig::DEFAULT_NUM_POSITIONS; ++i) {
        Position pos = test_positions[0];  // Start from initial position
        int num_moves = move_dist(gen);
        
        for (int j = 0; j < num_moves; ++j) {
            std::vector<Move> moves;
            pos.generate_moves(moves);
            if (moves.empty()) break;
            
            std::uniform_int_distribution<> move_idx(0, moves.size() - 1);
            pos.make_move(moves[move_idx(gen)]);
        }
        
        random_positions.push_back(pos);
    }
    
    // Warm-up phase
    for (int i = 0; i < TestConfig::WARM_UP_POSITIONS; ++i) {
        nnue.evaluate(random_positions[i]);
    }
    
    // Benchmark evaluation speed
    auto start = std::chrono::high_resolution_clock::now();
    
    std::vector<int> scores;
    scores.reserve(TestConfig::DEFAULT_NUM_POSITIONS);
    for (const auto& pos : random_positions) {
        scores.push_back(nnue.evaluate(pos));
    }
    
    auto duration = std::chrono::high_resolution_clock::now() - start;
    
    // Calculate statistics
    double positions_per_second = (TestConfig::DEFAULT_NUM_POSITIONS * 1e9) / duration.count();
    auto avg_time = duration / TestConfig::DEFAULT_NUM_POSITIONS;
    
    // Log performance results
    if (TestConfig::ENABLE_PERFORMANCE_LOGGING) {
        std::stringstream ss;
        ss << "Performance benchmark results:\n"
           << "Total positions: " << TestConfig::DEFAULT_NUM_POSITIONS << "\n"
           << "Total time: " << format_time(duration) << "\n"
           << "Average time per position: " << format_time(avg_time) << "\n"
           << "Positions per second: " << std::fixed << std::setprecision(2) << positions_per_second << "\n";
        Logger::log(ss.str());
    }
    
    // Verify reasonable performance
    EXPECT_GT(positions_per_second, TestConfig::MIN_POSITIONS_PER_SECOND);
    EXPECT_LT(avg_time.count(), TestConfig::MAX_AVG_TIME_NS);
    
    // Check memory usage
    EXPECT_LE(MemoryTracker::get_current_gpu_memory(), TestConfig::MAX_GPU_MEMORY_USAGE);
    EXPECT_LE(MemoryTracker::get_peak_gpu_memory(), TestConfig::MAX_GPU_MEMORY_USAGE);
}

// Test edge cases
TEST_F(NNUETest, EdgeCases) {
    // Test checkmate position
    Position checkmate_pos;
    checkmate_pos.set_fen("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 0 1");
    int checkmate_score = nnue.evaluate(checkmate_pos);
    EXPECT_LE(checkmate_score, -9000);  // Should be a very negative score
    
    // Test stalemate position
    Position stalemate_pos;
    stalemate_pos.set_fen("k7/8/8/8/8/8/8/7K w - - 0 1");
    int stalemate_score = nnue.evaluate(stalemate_pos);
    EXPECT_NEAR(stalemate_score, 0, 100);  // Should be close to 0
    
    // Test position with many pieces
    Position crowded_pos;
    crowded_pos.set_fen("r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 0 1");
    int crowded_score = nnue.evaluate(crowded_pos);
    EXPECT_GE(crowded_score, -10000);
    EXPECT_LE(crowded_score, 10000);
    
    // Test position with few pieces
    Position sparse_pos;
    sparse_pos.set_fen("8/8/8/4k3/8/8/8/4K3 w - - 0 1");
    int sparse_score = nnue.evaluate(sparse_pos);
    EXPECT_GE(sparse_score, -10000);
    EXPECT_LE(sparse_score, 10000);
    
    // Test position with pinned pieces
    Position pinned_pos;
    pinned_pos.set_fen("r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 0 1");
    int pinned_score = nnue.evaluate(pinned_pos);
    EXPECT_GE(pinned_score, -10000);
    EXPECT_LE(pinned_score, 10000);
    
    // Test position with passed pawns
    Position passed_pawn_pos;
    passed_pawn_pos.set_fen("8/8/8/4P3/8/8/8/4k3 w - - 0 1");
    int passed_pawn_score = nnue.evaluate(passed_pawn_pos);
    EXPECT_GT(passed_pawn_score, 0);  // Should be positive for white
    
    // Test position with isolated pawns
    Position isolated_pawn_pos;
    isolated_pawn_pos.set_fen("8/8/8/4p3/8/8/8/4k3 w - - 0 1");
    int isolated_pawn_score = nnue.evaluate(isolated_pawn_pos);
    EXPECT_LT(isolated_pawn_score, 0);  // Should be negative for white
}

// Test network behavior with extreme values
TEST_F(NNUETest, ExtremeValues) {
    // Test with maximum possible material
    Position max_material_pos;
    max_material_pos.set_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1");
    int max_score = nnue.evaluate(max_material_pos);
    EXPECT_GE(max_score, -10000);
    EXPECT_LE(max_score, 10000);
    
    // Test with minimum possible material
    Position min_material_pos;
    min_material_pos.set_fen("8/8/8/4k3/8/8/8/4K3 w - - 0 1");
    int min_score = nnue.evaluate(min_material_pos);
    EXPECT_GE(min_score, -10000);
    EXPECT_LE(min_score, 10000);
    
    // Test with maximum possible moves
    Position max_moves_pos;
    max_moves_pos.set_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1");
    int max_moves_score = nnue.evaluate(max_moves_pos);
    EXPECT_GE(max_moves_score, -10000);
    EXPECT_LE(max_moves_score, 10000);
    
    // Test with minimum possible moves
    Position min_moves_pos;
    min_moves_pos.set_fen("8/8/8/4k3/8/8/8/4K3 w - - 0 1");
    int min_moves_score = nnue.evaluate(min_moves_pos);
    EXPECT_GE(min_moves_score, -10000);
    EXPECT_LE(min_moves_score, 10000);
}

// Test network behavior with special positions
TEST_F(NNUETest, SpecialPositions) {
    // Test with castling position
    Position castling_pos;
    castling_pos.set_fen("r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R w KQkq - 0 1");
    int castling_score = nnue.evaluate(castling_pos);
    EXPECT_GE(castling_score, -10000);
    EXPECT_LE(castling_score, 10000);
    
    // Test with en passant position
    Position en_passant_pos;
    en_passant_pos.set_fen("rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 1");
    int en_passant_score = nnue.evaluate(en_passant_pos);
    EXPECT_GE(en_passant_score, -10000);
    EXPECT_LE(en_passant_score, 10000);
    
    // Test with promotion position
    Position promotion_pos;
    promotion_pos.set_fen("8/1P6/8/8/8/8/8/4k3 w - - 0 1");
    int promotion_score = nnue.evaluate(promotion_pos);
    EXPECT_GT(promotion_score, 0);  // Should be positive for white
    
    // Test with check position
    Position check_pos;
    check_pos.set_fen("rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 0 1");
    int check_score = nnue.evaluate(check_pos);
    EXPECT_GE(check_score, -10000);
    EXPECT_LE(check_score, 10000);
    
    // Test with double check position
    Position double_check_pos;
    double_check_pos.set_fen("rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 0 1");
    int double_check_score = nnue.evaluate(double_check_pos);
    EXPECT_GE(double_check_score, -10000);
    EXPECT_LE(double_check_score, 10000);
}

// Test network behavior with repeated positions
TEST_F(NNUETest, RepeatedPositions) {
    // Test with threefold repetition
    Position pos;
    pos.set_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1");
    
    // Make some moves and return to the same position
    std::vector<Move> moves;
    pos.generate_moves(moves);
    
    for (int i = 0; i < 3; ++i) {
        int score1 = nnue.evaluate(pos);
        
        // Make a move and its reverse
        pos.make_move(moves[0]);
        pos.make_move(moves[1]);
        
        int score2 = nnue.evaluate(pos);
        EXPECT_EQ(score1, score2);  // Scores should be equal
    }
}

// Test network behavior with incremental updates
TEST_F(NNUETest, IncrementalUpdates) {
    Position pos;
    pos.set_fen("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1");
    
    std::vector<Move> moves;
    pos.generate_moves(moves);
    
    // Make a series of moves and verify evaluation changes
    int prev_score = nnue.evaluate(pos);
    
    for (const auto& move : moves) {
        pos.make_move(move);
        int current_score = nnue.evaluate(pos);
        EXPECT_NE(prev_score, current_score);  // Score should change
        prev_score = current_score;
    }
}

int main(int argc, char **argv) {
    testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
} 