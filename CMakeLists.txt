cmake_minimum_required(VERSION 3.10)
project(ChessEngine)

# Set C++ standard
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Find CUDA
find_package(CUDA REQUIRED)
include_directories(${CUDA_INCLUDE_DIRS})

# Add Google Test
include(FetchContent)
FetchContent_Declare(
    googletest
    GIT_REPOSITORY https://github.com/google/googletest.git
    GIT_TAG release-1.12.1
)
FetchContent_MakeAvailable(googletest)

# Add source files
set(SOURCES
    src/position.cpp
    src/movegen.cpp
    src/search.cpp
    src/nnue.cpp
)

# Add header files
set(HEADERS
    src/position.hpp
    src/movegen.hpp
    src/search.hpp
    src/nnue.hpp
)

# Create main executable
add_executable(chess_engine ${SOURCES} ${HEADERS})
target_link_libraries(chess_engine ${CUDA_LIBRARIES})

# Create test executable
add_executable(nnue_test tests/nnue_test.cpp ${SOURCES} ${HEADERS})
target_link_libraries(nnue_test
    GTest::gtest_main
    GTest::gmock_main
    ${CUDA_LIBRARIES}
)

# Enable testing
enable_testing()
add_test(NAME nnue_test COMMAND nnue_test)

# Set compiler flags
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(chess_engine PRIVATE -Wall -Wextra -O3)
    target_compile_options(nnue_test PRIVATE -Wall -Wextra -O3)
elseif(MSVC)
    target_compile_options(chess_engine PRIVATE /W4 /O2)
    target_compile_options(nnue_test PRIVATE /W4 /O2)
endif()

# CUDA specific settings
set_target_properties(chess_engine PROPERTIES
    CUDA_SEPARABLE_COMPILATION ON
)
set_target_properties(nnue_test PROPERTIES
    CUDA_SEPARABLE_COMPILATION ON
) 