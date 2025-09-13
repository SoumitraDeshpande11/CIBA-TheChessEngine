use arceus_minimal::{Engine, Position};
use criterion::{black_box, criterion_group, criterion_main, Criterion};

fn bench_engine_creation(c: &mut Criterion) {
    c.bench_function("engine_creation", |b| {
        b.iter(|| {
            let engine = Engine::new();
            black_box(engine);
        })
    });
}

fn bench_position_evaluation(c: &mut Criterion) {
    let engine = Engine::new();
    let position = Position::default();

    c.bench_function("position_evaluation", |b| {
        b.iter(|| {
            let score = engine.position().evaluate();
            black_box(score);
        })
    });
}

fn bench_move_generation(c: &mut Criterion) {
    let position = Position::default();

    c.bench_function("move_generation", |b| {
        b.iter(|| {
            let moves = position.generate_moves();
            black_box(moves);
        })
    });
}

fn bench_search_depth_2(c: &mut Criterion) {
    let mut engine = Engine::new();

    c.bench_function("search_depth_2", |b| {
        b.iter(|| {
            let result = engine.search(2);
            black_box(result);
        })
    });
}

fn bench_search_depth_3(c: &mut Criterion) {
    let mut engine = Engine::new();

    c.bench_function("search_depth_3", |b| {
        b.iter(|| {
            let result = engine.search(3);
            black_box(result);
        })
    });
}

fn bench_search_depth_4(c: &mut Criterion) {
    let mut engine = Engine::new();

    c.bench_function("search_depth_4", |b| {
        b.iter(|| {
            let result = engine.search(4);
            black_box(result);
        })
    });
}

fn bench_fen_parsing(c: &mut Criterion) {
    let fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";

    c.bench_function("fen_parsing", |b| {
        b.iter(|| {
            let position = Position::from_fen(black_box(fen)).unwrap();
            black_box(position);
        })
    });
}

fn bench_fen_generation(c: &mut Criterion) {
    let position = Position::default();

    c.bench_function("fen_generation", |b| {
        b.iter(|| {
            let fen = position.to_fen();
            black_box(fen);
        })
    });
}

fn bench_tactical_position(c: &mut Criterion) {
    // Famous tactical position - Kasparov vs Topalov, 1999
    let fen = "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 4";
    let mut engine = Engine::from_fen(fen).unwrap();

    c.bench_function("tactical_position_search", |b| {
        b.iter(|| {
            let result = engine.search(4);
            black_box(result);
        })
    });
}

fn bench_endgame_position(c: &mut Criterion) {
    // King and Queen vs King endgame
    let fen = "8/8/8/8/8/8/4K3/4Q2k w - - 0 1";
    let mut engine = Engine::from_fen(fen).unwrap();

    c.bench_function("endgame_position_search", |b| {
        b.iter(|| {
            let result = engine.search(6);
            black_box(result);
        })
    });
}

fn bench_complex_position(c: &mut Criterion) {
    // Complex middlegame position
    let fen = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1";
    let mut engine = Engine::from_fen(fen).unwrap();

    c.bench_function("complex_position_search", |b| {
        b.iter(|| {
            let result = engine.search(3);
            black_box(result);
        })
    });
}

fn bench_nodes_per_second(c: &mut Criterion) {
    let mut engine = Engine::new();

    c.bench_function("nodes_per_second", |b| {
        b.iter(|| {
            let result = engine.search(5);
            // Calculate nodes per second
            let nps = if result.time_ms > 0 {
                (result.nodes as f64 / result.time_ms as f64) * 1000.0
            } else {
                0.0
            };
            black_box(nps);
        })
    });
}

criterion_group!(
    benches,
    bench_engine_creation,
    bench_position_evaluation,
    bench_move_generation,
    bench_search_depth_2,
    bench_search_depth_3,
    bench_search_depth_4,
    bench_fen_parsing,
    bench_fen_generation,
    bench_tactical_position,
    bench_endgame_position,
    bench_complex_position,
    bench_nodes_per_second
);
criterion_main!(benches);
