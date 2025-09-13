#pragma once

#include <cuda_runtime.h>
#include <cstdint>
#include <string>
#include <sstream>
#include <mutex>
#include <unordered_map>
#include "test_config.hpp"

class MemoryTracker {
private:
    static std::mutex tracker_mutex;
    static std::unordered_map<void*, size_t> gpu_allocations;
    static size_t total_gpu_memory;
    static size_t peak_gpu_memory;
    
    static size_t get_gpu_memory_usage() {
        size_t free, total;
        cudaMemGetInfo(&free, &total);
        return total - free;
    }
    
public:
    static void* track_gpu_allocation(void* ptr, size_t size) {
        std::lock_guard<std::mutex> lock(tracker_mutex);
        gpu_allocations[ptr] = size;
        total_gpu_memory += size;
        peak_gpu_memory = std::max(peak_gpu_memory, total_gpu_memory);
        return ptr;
    }
    
    static void track_gpu_deallocation(void* ptr) {
        std::lock_guard<std::mutex> lock(tracker_mutex);
        auto it = gpu_allocations.find(ptr);
        if (it != gpu_allocations.end()) {
            total_gpu_memory -= it->second;
            gpu_allocations.erase(it);
        }
    }
    
    static size_t get_current_gpu_memory() {
        return total_gpu_memory;
    }
    
    static size_t get_peak_gpu_memory() {
        return peak_gpu_memory;
    }
    
    static std::string get_memory_stats() {
        std::stringstream ss;
        ss << "Memory Statistics:\n"
           << "Current GPU Memory: " << format_bytes(total_gpu_memory) << "\n"
           << "Peak GPU Memory: " << format_bytes(peak_gpu_memory) << "\n"
           << "Current GPU Memory (CUDA): " << format_bytes(get_gpu_memory_usage()) << "\n";
        return ss.str();
    }
    
    static std::string format_bytes(size_t bytes) {
        const char* units[] = {"B", "KB", "MB", "GB", "TB"};
        int unit = 0;
        double size = static_cast<double>(bytes);
        
        while (size >= 1024.0 && unit < 4) {
            size /= 1024.0;
            unit++;
        }
        
        std::stringstream ss;
        ss << std::fixed << std::setprecision(2) << size << " " << units[unit];
        return ss.str();
    }
    
    static void reset() {
        std::lock_guard<std::mutex> lock(tracker_mutex);
        gpu_allocations.clear();
        total_gpu_memory = 0;
        peak_gpu_memory = 0;
    }
};

std::mutex MemoryTracker::tracker_mutex;
std::unordered_map<void*, size_t> MemoryTracker::gpu_allocations;
size_t MemoryTracker::total_gpu_memory = 0;
size_t MemoryTracker::peak_gpu_memory = 0;

// Override CUDA memory allocation functions
void* operator new(size_t size) {
    void* ptr = nullptr;
    cudaMalloc(&ptr, size);
    return MemoryTracker::track_gpu_allocation(ptr, size);
}

void operator delete(void* ptr) noexcept {
    MemoryTracker::track_gpu_deallocation(ptr);
    cudaFree(ptr);
} 