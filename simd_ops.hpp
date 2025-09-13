#include <immintrin.h>  // For AVX2 intrinsics

class SIMDOperations {
public:
    // SIMD-optimized bitboard operations
    static uint64_t popcnt_avx2(const uint64_t* bitboards, size_t count) {
        __m256i sum = _mm256_setzero_si256();
        __m256i* ptr = (__m256i*)bitboards;
        
        for (size_t i = 0; i < count/4; i++) {
            __m256i data = _mm256_load_si256(ptr + i);
            sum = _mm256_add_epi64(sum, _mm256_popcnt_epi64(data));
        }
        
        uint64_t result[4];
        _mm256_store_si256((__m256i*)result, sum);
        return result[0] + result[1] + result[2] + result[3];
    }
    
    // Assembly-optimized move generation
    static void generate_moves_asm(uint64_t pieces, uint64_t* moves) {
        asm volatile(
            "movq %0, %%rax\n\t"
            "bsfq %%rax, %%rcx\n\t"  // Find first set bit
            "movq $0x0101010101010101, %%rdx\n\t"
            "shlq %%cl, %%rdx\n\t"   // Create file mask
            "movq %%rdx, (%1)\n\t"    // Store result
            : : "r"(pieces), "r"(moves) : "rax", "rcx", "rdx", "memory"
        );
    }
}; 