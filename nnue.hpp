// NNUE architecture optimized for chess
#pragma once
#include <cuda_runtime.h>
#include <vector>
#include <array>
#include <memory>
#include <fstream>
#include <sstream>
#include <chrono>
#include <mutex>
#include <unordered_map>
#include "position.hpp"

// Error handling
class NNUEException : public std::runtime_error {
public:
    explicit NNUEException(const std::string& message) : std::runtime_error(message) {}
};

// Logging system
class Logger {
private:
    static std::mutex log_mutex;
    static std::ofstream log_file;
    static bool initialized;
    
public:
    static void init(const std::string& filename) {
        std::lock_guard<std::mutex> lock(log_mutex);
        if (!initialized) {
            log_file.open(filename, std::ios::app);
            if (!log_file) {
                throw NNUEException("Failed to open log file: " + filename);
            }
            initialized = true;
        }
    }
    
    static void log(const std::string& message, bool error = false) {
        std::lock_guard<std::mutex> lock(log_mutex);
        if (!initialized) return;
        
        auto now = std::chrono::system_clock::now();
        auto time = std::chrono::system_clock::to_time_t(now);
        
        log_file << std::ctime(&time) << (error ? "ERROR: " : "INFO: ") << message << std::endl;
        log_file.flush();
    }
    
    static void close() {
        std::lock_guard<std::mutex> lock(log_mutex);
        if (initialized) {
            log_file.close();
            initialized = false;
        }
    }
};

std::mutex Logger::log_mutex;
std::ofstream Logger::log_file;
bool Logger::initialized = false;

class NNUE {
private:
    // Network architecture
    static constexpr int INPUT_SIZE = 768;  // 12 pieces * 64 squares
    static constexpr int HIDDEN_SIZE = 256;
    static constexpr int OUTPUT_SIZE = 1;
    static constexpr int NUM_NETWORKS = 3;  // Opening, Middlegame, Endgame
    
    // Feature transformer
    struct FeatureTransformer {
        static constexpr int NUM_FEATURES = 256;
        static constexpr int NUM_BUCKETS = 8;
        
        std::array<float, NUM_FEATURES * NUM_BUCKETS> weights;
        std::array<float, NUM_FEATURES> biases;
        
        void transform(const std::array<int, INPUT_SIZE>& features, float* output) {
            // Initialize output to biases
            std::copy(biases.begin(), biases.end(), output);
            
            // Add weighted features
            for (int i = 0; i < INPUT_SIZE; i++) {
                if (features[i]) {
                    int bucket = i % NUM_BUCKETS;
                    int feature = i / NUM_BUCKETS;
                    for (int j = 0; j < NUM_FEATURES; j++) {
                        output[j] += weights[bucket * NUM_FEATURES + j] * features[i];
                    }
                }
            }
        }
    };
    
    // Network layers
    struct Network {
        FeatureTransformer transformer;
        std::array<float, HIDDEN_SIZE * HIDDEN_SIZE> weights1;
        std::array<float, HIDDEN_SIZE> biases1;
        std::array<float, HIDDEN_SIZE * OUTPUT_SIZE> weights2;
        std::array<float, OUTPUT_SIZE> biases2;
        
        void forward(const float* input, float* output) {
            // First layer
            std::array<float, HIDDEN_SIZE> hidden;
            for (int i = 0; i < HIDDEN_SIZE; i++) {
                float sum = biases1[i];
                for (int j = 0; j < NUM_FEATURES; j++) {
                    sum += input[j] * weights1[i * NUM_FEATURES + j];
                }
                hidden[i] = relu(sum);
            }
            
            // Second layer
            float sum = biases2[0];
            for (int i = 0; i < HIDDEN_SIZE; i++) {
                sum += hidden[i] * weights2[i];
            }
            output[0] = tanh(sum);
        }
    };
    
    // Multiple networks for different game phases
    std::array<Network, NUM_NETWORKS> networks;
    
    // CUDA device pointers
    float* d_weights1;
    float* d_weights2;
    float* d_biases1;
    float* d_biases2;
    float* d_features;
    float* d_hidden;
    float* d_output;
    
    // Position classifier
    struct PositionClassifier {
        static constexpr int NUM_FEATURES = 32;
        std::array<float, NUM_FEATURES> weights;
        float bias;
        
        int classify_position(const Position& pos) {
            float score = bias;
            std::array<float, NUM_FEATURES> features = extract_position_features(pos);
            
            for (int i = 0; i < NUM_FEATURES; i++) {
                score += features[i] * weights[i];
            }
            
            // Classify into opening (0), middlegame (1), or endgame (2)
            if (score < -0.5) return 0;
            if (score > 0.5) return 2;
            return 1;
        }
        
    private:
        std::array<float, NUM_FEATURES> extract_position_features(const Position& pos) {
            std::array<float, NUM_FEATURES> features;
            int idx = 0;
            
            // 1. Material count features (0-5)
            int total_pieces = 0;
            int pawn_count = 0;
            int minor_pieces = 0;
            int major_pieces = 0;
            
            for (int piece = 0; piece < 12; piece++) {
                int count = pos.get_piece_count(piece);
                total_pieces += count;
                
                if (piece == PAWN || piece == PAWN + 6) {
                    pawn_count += count;
                } else if (piece == KNIGHT || piece == BISHOP || 
                         piece == KNIGHT + 6 || piece == BISHOP + 6) {
                    minor_pieces += count;
                } else {
                    major_pieces += count;
                }
            }
            
            features[idx++] = total_pieces / 32.0f;  // Normalize to [0,1]
            features[idx++] = pawn_count / 16.0f;
            features[idx++] = minor_pieces / 8.0f;
            features[idx++] = major_pieces / 6.0f;
            features[idx++] = (major_pieces + minor_pieces) / 14.0f;
            features[idx++] = (pawn_count + minor_pieces) / 24.0f;
            
            // 2. Pawn structure features (6-11)
            int doubled_pawns = 0;
            int isolated_pawns = 0;
            int passed_pawns = 0;
            int pawn_phalanx = 0;
            
            for (int file = 0; file < 8; file++) {
                Bitboard pawns = pos.get_pawns() & FILE_MASKS[file];
                if (pawns.count() > 1) doubled_pawns++;
                
                // Check for isolated pawns
                if (file > 0 && file < 7) {
                    if (!(pos.get_pawns() & (FILE_MASKS[file-1] | FILE_MASKS[file+1]))) {
                        isolated_pawns += pawns.count();
                    }
                }
                
                // Check for pawn phalanx
                if (file < 7) {
                    if ((pawns & (pawns << 1)).any()) pawn_phalanx++;
                }
            }
            
            features[idx++] = doubled_pawns / 8.0f;
            features[idx++] = isolated_pawns / 8.0f;
            features[idx++] = passed_pawns / 8.0f;
            features[idx++] = pawn_phalanx / 7.0f;
            features[idx++] = pos.get_pawn_attacks(WHITE).count() / 8.0f;
            features[idx++] = pos.get_pawn_attacks(BLACK).count() / 8.0f;
            
            // 3. Piece activity features (12-17)
            features[idx++] = pos.get_piece_mobility(KNIGHT) / 8.0f;
            features[idx++] = pos.get_piece_mobility(BISHOP) / 13.0f;
            features[idx++] = pos.get_piece_mobility(ROOK) / 14.0f;
            features[idx++] = pos.get_piece_mobility(QUEEN) / 27.0f;
            features[idx++] = pos.get_king_safety(WHITE) / 100.0f;
            features[idx++] = pos.get_king_safety(BLACK) / 100.0f;
            
            // 4. Position features (18-23)
            features[idx++] = pos.get_center_control() / 16.0f;
            features[idx++] = pos.get_development_score() / 100.0f;
            features[idx++] = pos.get_space_control(WHITE) / 64.0f;
            features[idx++] = pos.get_space_control(BLACK) / 64.0f;
            features[idx++] = pos.get_king_distance() / 14.0f;
            features[idx++] = pos.get_piece_coordination() / 100.0f;
            
            // 5. Game phase specific features (24-31)
            features[idx++] = pos.get_castling_rights(WHITE) ? 1.0f : 0.0f;
            features[idx++] = pos.get_castling_rights(BLACK) ? 1.0f : 0.0f;
            features[idx++] = pos.get_en_passant_square() != NO_SQUARE ? 1.0f : 0.0f;
            features[idx++] = pos.get_halfmove_clock() / 50.0f;
            features[idx++] = pos.get_move_number() / 100.0f;
            features[idx++] = pos.get_side_to_move() == WHITE ? 1.0f : 0.0f;
            features[idx++] = pos.is_check() ? 1.0f : 0.0f;
            features[idx++] = pos.get_pinned_pieces().count() / 8.0f;
            
            return features;
        }
    };
    
    PositionClassifier classifier;
    
    // Performance optimization
    struct CacheEntry {
        float score;
        std::chrono::steady_clock::time_point timestamp;
    };
    
    static constexpr size_t CACHE_SIZE = 1000000;  // 1 million entries
    std::unordered_map<uint64_t, CacheEntry> evaluation_cache;
    std::mutex cache_mutex;
    
    // Batch processing
    static constexpr int BATCH_SIZE = 32;
    std::array<std::array<int, INPUT_SIZE>, BATCH_SIZE> batch_features;
    std::array<float, BATCH_SIZE> batch_results;
    int current_batch_size;
    
public:
    NNUE() : current_batch_size(0) {
        try {
            // Initialize CUDA
            cudaError_t error = cudaSetDevice(0);
            if (error != cudaSuccess) {
                throw NNUEException("Failed to initialize CUDA: " + std::string(cudaGetErrorString(error)));
            }
            
        // Allocate GPU memory
            allocate_gpu_memory();
            
            Logger::log("NNUE initialized successfully");
        } catch (const std::exception& e) {
            Logger::log("Failed to initialize NNUE: " + std::string(e.what()), true);
            throw;
        }
    }
    
    ~NNUE() {
        try {
            free_gpu_memory();
            Logger::log("NNUE destroyed successfully");
        } catch (const std::exception& e) {
            Logger::log("Error during NNUE destruction: " + std::string(e.what()), true);
        }
    }
    
    int evaluate(const Position& pos) {
        try {
            // Check cache
            uint64_t hash = pos.get_hash();
            {
                std::lock_guard<std::mutex> lock(cache_mutex);
                auto it = evaluation_cache.find(hash);
                if (it != evaluation_cache.end()) {
                    return it->second.score;
                }
            }
            
            // Add to batch
            extract_features(pos, batch_features[current_batch_size]);
            current_batch_size++;
            
            // Process batch if full
            if (current_batch_size == BATCH_SIZE) {
                process_batch();
            }
            
            // Get result from last batch
            int score = static_cast<int>(batch_results[current_batch_size - 1] * 100);
            
            // Update cache
            {
                std::lock_guard<std::mutex> lock(cache_mutex);
                if (evaluation_cache.size() >= CACHE_SIZE) {
                    cleanup_cache();
                }
                evaluation_cache[hash] = {static_cast<float>(score),
                                       std::chrono::steady_clock::now()};
            }
            
            return score;
        } catch (const std::exception& e) {
            Logger::log("Error during evaluation: " + std::string(e.what()), true);
            throw NNUEException("Evaluation failed: " + std::string(e.what()));
        }
    }
    
    void update_weights(const std::vector<float>& gradients) {
        // Learning rate and momentum parameters
        static constexpr float LEARNING_RATE = 0.001f;
        static constexpr float MOMENTUM = 0.9f;
        static constexpr float WEIGHT_DECAY = 0.0001f;
        
        // Update each network
        for (int i = 0; i < NUM_NETWORKS; i++) {
            // Update feature transformer
            update_layer_weights(networks[i].transformer.weights,
                               gradients.data() + i * get_network_size(),
                               LEARNING_RATE, MOMENTUM, WEIGHT_DECAY);
            
            update_layer_weights(networks[i].transformer.biases,
                               gradients.data() + i * get_network_size() + networks[i].transformer.weights.size(),
                               LEARNING_RATE, MOMENTUM, WEIGHT_DECAY);
            
            // Update network weights
            size_t offset = i * get_network_size() + networks[i].transformer.weights.size() + networks[i].transformer.biases.size();
            
            update_layer_weights(networks[i].weights1,
                               gradients.data() + offset,
                               LEARNING_RATE, MOMENTUM, WEIGHT_DECAY);
            
            update_layer_weights(networks[i].biases1,
                               gradients.data() + offset + networks[i].weights1.size(),
                               LEARNING_RATE, MOMENTUM, WEIGHT_DECAY);
            
            update_layer_weights(networks[i].weights2,
                               gradients.data() + offset + networks[i].weights1.size() + networks[i].biases1.size(),
                               LEARNING_RATE, MOMENTUM, WEIGHT_DECAY);
            
            update_layer_weights(networks[i].biases2,
                               gradients.data() + offset + networks[i].weights1.size() + networks[i].biases1.size() + networks[i].weights2.size(),
                               LEARNING_RATE, MOMENTUM, WEIGHT_DECAY);
        }
        
        // Update position classifier
        size_t classifier_offset = NUM_NETWORKS * get_network_size();
        update_layer_weights(classifier.weights,
                           gradients.data() + classifier_offset,
                           LEARNING_RATE, MOMENTUM, WEIGHT_DECAY);
        
        classifier.bias -= LEARNING_RATE * gradients[classifier_offset + classifier.weights.size()];
        
        // Update GPU memory
        update_gpu_memory();
    }
    
    void save_network(const std::string& filename) {
        try {
            std::ofstream file(filename, std::ios::binary);
            if (!file) {
                throw NNUEException("Failed to open file for saving network: " + filename);
            }
            
            // Save network architecture constants
            file.write(reinterpret_cast<const char*>(&INPUT_SIZE), sizeof(INPUT_SIZE));
            file.write(reinterpret_cast<const char*>(&HIDDEN_SIZE), sizeof(HIDDEN_SIZE));
            file.write(reinterpret_cast<const char*>(&OUTPUT_SIZE), sizeof(OUTPUT_SIZE));
            file.write(reinterpret_cast<const char*>(&NUM_NETWORKS), sizeof(NUM_NETWORKS));
            
            // Save each network
            for (int i = 0; i < NUM_NETWORKS; i++) {
                // Save feature transformer
                file.write(reinterpret_cast<const char*>(networks[i].transformer.weights.data()),
                          networks[i].transformer.weights.size() * sizeof(float));
                file.write(reinterpret_cast<const char*>(networks[i].transformer.biases.data()),
                          networks[i].transformer.biases.size() * sizeof(float));
                
                // Save network weights
                file.write(reinterpret_cast<const char*>(networks[i].weights1.data()),
                          networks[i].weights1.size() * sizeof(float));
                file.write(reinterpret_cast<const char*>(networks[i].biases1.data()),
                          networks[i].biases1.size() * sizeof(float));
                file.write(reinterpret_cast<const char*>(networks[i].weights2.data()),
                          networks[i].weights2.size() * sizeof(float));
                file.write(reinterpret_cast<const char*>(networks[i].biases2.data()),
                          networks[i].biases2.size() * sizeof(float));
            }
            
            // Save position classifier
            file.write(reinterpret_cast<const char*>(classifier.weights.data()),
                      classifier.weights.size() * sizeof(float));
            file.write(reinterpret_cast<const char*>(&classifier.bias), sizeof(classifier.bias));
            
            Logger::log("Network saved successfully to: " + filename);
        } catch (const std::exception& e) {
            Logger::log("Failed to save network: " + std::string(e.what()), true);
            throw;
        }
    }
    
    void load_network(const std::string& filename) {
        try {
            std::ifstream file(filename, std::ios::binary);
            if (!file) {
                throw NNUEException("Failed to open file for loading network: " + filename);
            }
            
            // Verify network architecture
            int input_size, hidden_size, output_size, num_networks;
            file.read(reinterpret_cast<char*>(&input_size), sizeof(input_size));
            file.read(reinterpret_cast<char*>(&hidden_size), sizeof(hidden_size));
            file.read(reinterpret_cast<char*>(&output_size), sizeof(output_size));
            file.read(reinterpret_cast<char*>(&num_networks), sizeof(num_networks));
            
            if (input_size != INPUT_SIZE || hidden_size != HIDDEN_SIZE ||
                output_size != OUTPUT_SIZE || num_networks != NUM_NETWORKS) {
                throw NNUEException("Network architecture mismatch in file: " + filename);
            }
            
            // Load each network
            for (int i = 0; i < NUM_NETWORKS; i++) {
                // Load feature transformer
                file.read(reinterpret_cast<char*>(networks[i].transformer.weights.data()),
                         networks[i].transformer.weights.size() * sizeof(float));
                file.read(reinterpret_cast<char*>(networks[i].transformer.biases.data()),
                         networks[i].transformer.biases.size() * sizeof(float));
                
                // Load network weights
                file.read(reinterpret_cast<char*>(networks[i].weights1.data()),
                         networks[i].weights1.size() * sizeof(float));
                file.read(reinterpret_cast<char*>(networks[i].biases1.data()),
                         networks[i].biases1.size() * sizeof(float));
                file.read(reinterpret_cast<char*>(networks[i].weights2.data()),
                         networks[i].weights2.size() * sizeof(float));
                file.read(reinterpret_cast<char*>(networks[i].biases2.data()),
                         networks[i].biases2.size() * sizeof(float));
            }
            
            // Load position classifier
            file.read(reinterpret_cast<char*>(classifier.weights.data()),
                     classifier.weights.size() * sizeof(float));
            file.read(reinterpret_cast<char*>(&classifier.bias), sizeof(classifier.bias));
            
            // Update GPU memory
            update_gpu_memory();
            
            Logger::log("Network loaded successfully from: " + filename);
        } catch (const std::exception& e) {
            Logger::log("Failed to load network: " + std::string(e.what()), true);
            throw;
        }
    }
    
private:
    void allocate_gpu_memory() {
        cudaError_t error;
        
        error = cudaMalloc(&d_weights1, NUM_NETWORKS * HIDDEN_SIZE * HIDDEN_SIZE * sizeof(float));
        if (error != cudaSuccess) throw NNUEException("Failed to allocate d_weights1");
        
        error = cudaMalloc(&d_weights2, NUM_NETWORKS * HIDDEN_SIZE * OUTPUT_SIZE * sizeof(float));
        if (error != cudaSuccess) throw NNUEException("Failed to allocate d_weights2");
        
        error = cudaMalloc(&d_biases1, NUM_NETWORKS * HIDDEN_SIZE * sizeof(float));
        if (error != cudaSuccess) throw NNUEException("Failed to allocate d_biases1");
        
        error = cudaMalloc(&d_biases2, NUM_NETWORKS * OUTPUT_SIZE * sizeof(float));
        if (error != cudaSuccess) throw NNUEException("Failed to allocate d_biases2");
        
        error = cudaMalloc(&d_features, BATCH_SIZE * INPUT_SIZE * sizeof(float));
        if (error != cudaSuccess) throw NNUEException("Failed to allocate d_features");
        
        error = cudaMalloc(&d_hidden, BATCH_SIZE * HIDDEN_SIZE * sizeof(float));
        if (error != cudaSuccess) throw NNUEException("Failed to allocate d_hidden");
        
        error = cudaMalloc(&d_output, BATCH_SIZE * OUTPUT_SIZE * sizeof(float));
        if (error != cudaSuccess) throw NNUEException("Failed to allocate d_output");
    }
    
    void free_gpu_memory() {
        cudaFree(d_weights1);
        cudaFree(d_weights2);
        cudaFree(d_biases1);
        cudaFree(d_biases2);
        cudaFree(d_features);
        cudaFree(d_hidden);
        cudaFree(d_output);
    }
    
    void process_batch() {
        // Copy features to GPU
        cudaMemcpy(d_features, batch_features.data(),
                  BATCH_SIZE * INPUT_SIZE * sizeof(float),
                  cudaMemcpyHostToDevice);
        
        // Process each network in parallel
        for (int i = 0; i < NUM_NETWORKS; i++) {
            forward_kernel<<<BATCH_SIZE, HIDDEN_SIZE>>>(
                d_features + i * BATCH_SIZE * INPUT_SIZE,
                d_hidden + i * BATCH_SIZE * HIDDEN_SIZE,
                d_output + i * BATCH_SIZE * OUTPUT_SIZE
            );
        }
        
        // Get results
        cudaMemcpy(batch_results.data(), d_output,
                  BATCH_SIZE * sizeof(float),
                  cudaMemcpyDeviceToHost);
        
        current_batch_size = 0;
    }
    
    void cleanup_cache() {
        auto now = std::chrono::steady_clock::now();
        auto it = evaluation_cache.begin();
        while (it != evaluation_cache.end()) {
            if (std::chrono::duration_cast<std::chrono::minutes>(
                now - it->second.timestamp).count() > 30) {
                it = evaluation_cache.erase(it);
            } else {
                ++it;
            }
        }
    }
    
    void extract_features(const Position& pos, std::array<int, INPUT_SIZE>& features) {
        // Initialize features to zero
        std::fill(features.begin(), features.end(), 0);
        
        // Extract piece positions
        for (int piece = 0; piece < 12; piece++) {
            Bitboard bb = pos.get_piece_bb(piece);
            while (bb) {
                int square = bb.pop_lsb();
                features[piece * 64 + square] = 1;
            }
        }
    }
    
    // CUDA kernel for forward pass
    __global__ void forward_kernel(const float* input, float* hidden, float* output) {
        int idx = blockIdx.x * blockDim.x + threadIdx.x;
        if (idx < HIDDEN_SIZE) {
            // First layer
            float sum = 0.0f;
            for (int i = 0; i < INPUT_SIZE; i++) {
                sum += input[i] * d_weights1[idx * INPUT_SIZE + i];
            }
            hidden[idx] = relu(sum + d_biases1[idx]);
            
            // Second layer
            if (idx == 0) {
                sum = 0.0f;
                for (int i = 0; i < HIDDEN_SIZE; i++) {
                    sum += hidden[i] * d_weights2[i];
                }
                output[0] = tanh(sum + d_biases2[0]);
            }
        }
    }
    
    // Activation functions
    __device__ float relu(float x) {
        return x > 0 ? x : 0;
    }
    
    __device__ float tanh(float x) {
        return (exp(x) - exp(-x)) / (exp(x) + exp(-x));
    }
    
    void update_gpu_memory() {
        // Update GPU memory for each network
        for (int i = 0; i < NUM_NETWORKS; i++) {
            cudaMemcpy(d_weights1 + i * HIDDEN_SIZE * HIDDEN_SIZE,
                      networks[i].weights1.data(),
                      HIDDEN_SIZE * HIDDEN_SIZE * sizeof(float),
                      cudaMemcpyHostToDevice);
            
            cudaMemcpy(d_weights2 + i * HIDDEN_SIZE * OUTPUT_SIZE,
                      networks[i].weights2.data(),
                      HIDDEN_SIZE * OUTPUT_SIZE * sizeof(float),
                      cudaMemcpyHostToDevice);
            
            cudaMemcpy(d_biases1 + i * HIDDEN_SIZE,
                      networks[i].biases1.data(),
                      HIDDEN_SIZE * sizeof(float),
                      cudaMemcpyHostToDevice);
            
            cudaMemcpy(d_biases2 + i * OUTPUT_SIZE,
                      networks[i].biases2.data(),
                      OUTPUT_SIZE * sizeof(float),
                      cudaMemcpyHostToDevice);
        }
    }
    
    size_t get_network_size() const {
        return networks[0].transformer.weights.size() +
               networks[0].transformer.biases.size() +
               networks[0].weights1.size() +
               networks[0].biases1.size() +
               networks[0].weights2.size() +
               networks[0].biases2.size();
    }
    
    void update_layer_weights(std::array<float, N>& weights,
                            const float* gradients,
                            float learning_rate,
                            float momentum,
                            float weight_decay) {
        static std::array<float, N> velocity;
        
        for (size_t i = 0; i < N; i++) {
            // Update velocity with momentum
            velocity[i] = momentum * velocity[i] - learning_rate * (gradients[i] + weight_decay * weights[i]);
            
            // Update weights
            weights[i] += velocity[i];
        }
    }
}; 