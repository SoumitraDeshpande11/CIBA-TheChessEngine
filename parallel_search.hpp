#include <omp.h>
#include "search.hpp"

class ParallelSearch {
private:
    static constexpr int MAX_THREADS = 64;
    std::vector<Search> search_threads;
    ThreadPool pool;
    
public:
    ParallelSearch(int num_threads = std::thread::hardware_concurrency()) 
        : pool(num_threads) {
        search_threads.resize(num_threads);
    }
    
    Move find_best_move(Position& pos, int depth) {
        SearchResult results[MAX_THREADS];
        
        #pragma omp parallel num_threads(search_threads.size())
        {
            int thread_id = omp_get_thread_num();
            results[thread_id] = search_threads[thread_id].search(pos, depth);
        }
        
        return merge_results(results, search_threads.size());
    }
}; 