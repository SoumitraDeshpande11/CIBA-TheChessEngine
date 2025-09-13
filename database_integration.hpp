#include "syzygy/tbprobe.h"
#include "polyglot/polyglot.h"

class DatabaseManager {
private:
    PolyglotBook main_book;
    PolyglotBook tournament_book;
    std::unique_ptr<SyzygyTablebase> tablebase;
    
public:
    DatabaseManager() {
        // Initialize Syzygy tablebases
        tablebase = std::make_unique<SyzygyTablebase>();
        tablebase->init("path/to/tablebases");
        
        // Load opening books
        main_book.load("books/main.bin");
        tournament_book.load("books/tournament.bin");
    }
    
    Move probe_book(const Position& pos, bool tournament_mode = false) {
        if (tournament_mode) {
            return tournament_book.probe(pos);
        }
        return main_book.probe(pos);
    }
    
    int probe_tablebase(const Position& pos) {
        if (popcount(pos.pieces()) <= 7) {
            return tablebase->probe_wdl(pos);
        }
        return NO_SCORE;
    }
    
    Move get_tablebase_move(const Position& pos) {
        if (popcount(pos.pieces()) <= 7) {
            return tablebase->get_best_move(pos);
        }
        return MOVE_NONE;
    }
}; 