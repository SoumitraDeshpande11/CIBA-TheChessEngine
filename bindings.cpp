#include <pybind11/pybind11.h>
#include "ciba_engine.hpp"

namespace py = pybind11;

PYBIND11_MODULE(ciba_core, m) {
    py::class_<CIBAEngine>(m, "CIBAEngine")
        .def(py::init<>())
        .def("search", &CIBAEngine::search)
        .def("evaluate", &CIBAEngine::evaluate)
        .def("make_move", &CIBAEngine::make_move)
        .def("get_board_fen", &CIBAEngine::get_board_fen);
        
    py::class_<NNUE>(m, "NNUE")
        .def(py::init<>())
        .def("forward", &NNUE::forward)
        .def("load_weights", &NNUE::load_weights);
} 