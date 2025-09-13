#include <chrono>
#include <unordered_map>

class EngineProfiler {
private:
    struct ProfileData {
        uint64_t calls;
        double total_time;
        double max_time;
        uint64_t nodes;
    };
    
    std::unordered_map<std::string, ProfileData> data;
    std::chrono::high_resolution_clock::time_point start_time;
    
public:
    void start_profiling() {
        start_time = std::chrono::high_resolution_clock::now();
    }
    
    void record_event(const std::string& name, uint64_t nodes = 0) {
        auto now = std::chrono::high_resolution_clock::now();
        double duration = std::chrono::duration<double>(now - start_time).count();
        
        auto& entry = data[name];
        entry.calls++;
        entry.total_time += duration;
        entry.max_time = std::max(entry.max_time, duration);
        entry.nodes += nodes;
    }
    
    void print_stats() {
        for (const auto& [name, stats] : data) {
            std::cout << name << ":\n"
                      << "  Calls: " << stats.calls << "\n"
                      << "  Total time: " << stats.total_time << "s\n"
                      << "  Avg time: " << stats.total_time/stats.calls << "s\n"
                      << "  Max time: " << stats.max_time << "s\n"
                      << "  Nodes: " << stats.nodes << "\n"
                      << "  NPS: " << stats.nodes/stats.total_time << "\n\n";
        }
    }
}; 