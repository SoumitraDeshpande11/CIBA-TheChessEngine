#include <unordered_map>
#include <vector>
#include <string>

class OpeningLearning {
private:
    struct OpeningStats {
        int wins;
        int draws;
        int losses;
        float avg_evaluation;
        std::vector<float> position_scores;
    };
    
    std::unordered_map<std::string, OpeningStats> opening_performance;
    
public:
    void update_from_game(const Game& game, const std::string& result) {
        std::string eco = game.get_eco_code();
        auto& stats = opening_performance[eco];
        
        // Update statistics
        if (result == "1-0") stats.wins++;
        else if (result == "0-1") stats.losses++;
        else stats.draws++;
        
        // Update position evaluations
        for (int i = 0; i < std::min(20, game.moves.size()); i++) {
            Position pos = game.get_position_after_move(i);
            float eval = evaluate_position(pos);
            stats.position_scores.push_back(eval);
        }
        
        // Adjust opening weights based on performance
        adjust_weights(eco, stats);
    }
    
    void adjust_weights(const std::string& eco, const OpeningStats& stats) {
        float win_rate = (stats.wins + 0.5f * stats.draws) / 
                        (stats.wins + stats.draws + stats.losses);
        
        float performance_score = win_rate * 2 - 1;  // Range: [-1, 1]
        
        // Update opening weights
        opening_weights[eco] *= (1.0f + 0.1f * performance_score);
    }
}; 