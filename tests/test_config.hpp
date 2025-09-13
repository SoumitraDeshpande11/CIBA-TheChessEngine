#pragma once

#include <cstdint>

namespace TestConfig {
    // Test parameters
    constexpr int DEFAULT_BATCH_SIZE = 32;
    constexpr int DEFAULT_NUM_POSITIONS = 1000;
    constexpr int DEFAULT_NUM_REPEATS = 1000;
    constexpr int WARM_UP_POSITIONS = 100;
    
    // Performance thresholds
    constexpr double MIN_POSITIONS_PER_SECOND = 1000.0;
    constexpr double MIN_CACHE_SPEEDUP = 2.0;
    constexpr int64_t MAX_AVG_TIME_NS = 1000000;  // 1ms
    
    // Memory thresholds (in bytes)
    constexpr size_t MAX_GPU_MEMORY_USAGE = 1024 * 1024 * 1024;  // 1GB
    constexpr size_t MAX_CPU_MEMORY_USAGE = 512 * 1024 * 1024;   // 512MB
    
    // Test positions
    constexpr const char* STARTING_POSITION = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    constexpr const char* MIDDLEGAME_POSITION = "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 0 1";
    constexpr const char* ENDGAME_POSITION = "8/8/8/4k3/8/8/8/4K3 w - - 1 1";
    constexpr const char* COMPLEX_POSITION = "r1bq1rk1/pp2bppp/2n1pn2/2pp4/3P4/2P1PN2/PP2BPPP/RNBQR1K1 w - - 0 1";
    constexpr const char* TACTICAL_POSITION = "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 0 1";
    
    // Logging configuration
    constexpr const char* LOG_FILE = "nnue_test.log";
    constexpr bool ENABLE_DETAILED_LOGGING = true;
    constexpr bool ENABLE_MEMORY_LOGGING = true;
    constexpr bool ENABLE_PERFORMANCE_LOGGING = true;
} 