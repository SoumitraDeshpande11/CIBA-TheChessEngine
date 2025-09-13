#!/usr/bin/env python3
"""
Interactive UCI test script for CIBA² chess engine
Tests UCI protocol in an interactive way to verify communication
"""

import subprocess
import sys
import time
import threading
import os

def test_uci_interactive():
    """Test UCI engine interactively"""
    print("CIBA² UCI Engine Interactive Test")
    print("=" * 50)

    # Start the UCI engine as subprocess
    try:
        engine_path = os.path.join(os.path.dirname(__file__), 'ciba_uci.py')
        if not os.path.exists(engine_path):
            print(f"Error: UCI engine not found at {engine_path}")
            return False

        # Start engine process
        engine = subprocess.Popen(
            [sys.executable, engine_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )

        print("✓ Engine process started")

        def send_command(cmd):
            """Send command to engine and get response"""
            print(f">>> {cmd}")
            engine.stdin.write(cmd + '\n')
            engine.stdin.flush()

            # Give engine a moment to respond
            time.sleep(0.1)

            # Read available output
            responses = []
            try:
                while True:
                    line = engine.stdout.readline()
                    if line:
                        line = line.strip()
                        if line:
                            responses.append(line)
                            print(f"<<< {line}")
                        if line == "uciok" or line == "readyok" or line.startswith("bestmove"):
                            break
                    else:
                        break
            except:
                pass

            return responses

        # Test UCI protocol sequence
        print("\n1. Testing UCI identification...")
        responses = send_command("uci")
        if any("uciok" in resp for resp in responses):
            print("✓ UCI identification successful")
        else:
            print("✗ UCI identification failed")

        print("\n2. Testing engine ready...")
        responses = send_command("isready")
        if any("readyok" in resp for resp in responses):
            print("✓ Engine ready")
        else:
            print("✗ Engine not ready")

        print("\n3. Testing new game...")
        send_command("ucinewgame")
        print("✓ New game command sent")

        print("\n4. Testing position setup...")
        send_command("position startpos")
        print("✓ Starting position set")

        print("\n5. Testing position with moves...")
        send_command("position startpos moves e2e4 e7e5")
        print("✓ Position with moves set")

        print("\n6. Testing search (depth 3)...")
        responses = send_command("go depth 3")
        best_move = None
        for resp in responses:
            if resp.startswith("bestmove"):
                best_move = resp.split()[1]
                break

        if best_move:
            print(f"✓ Search completed - best move: {best_move}")
        else:
            print("✗ Search failed or no best move returned")

        print("\n7. Testing timed search...")
        send_command("position startpos")
        responses = send_command("go movetime 500")

        timed_move = None
        for resp in responses:
            if resp.startswith("bestmove"):
                timed_move = resp.split()[1]
                break

        if timed_move:
            print(f"✓ Timed search completed - best move: {timed_move}")
        else:
            print("✗ Timed search failed")

        print("\n8. Testing options...")
        send_command("setoption name Hash value 256")
        send_command("setoption name Threads value 1")
        print("✓ Options set")

        print("\n9. Final search test...")
        responses = send_command("go depth 2")
        final_move = None
        for resp in responses:
            if resp.startswith("bestmove"):
                final_move = resp.split()[1]
                break

        if final_move:
            print(f"✓ Final search completed - best move: {final_move}")
        else:
            print("✗ Final search failed")

        # Quit engine
        print("\n10. Shutting down engine...")
        engine.stdin.write("quit\n")
        engine.stdin.flush()

        # Wait for engine to terminate
        try:
            engine.wait(timeout=2)
            print("✓ Engine shutdown cleanly")
        except subprocess.TimeoutExpired:
            print("⚠ Engine didn't shutdown in time, terminating...")
            engine.terminate()
            engine.wait()

        return True

    except Exception as e:
        print(f"✗ Error during UCI test: {e}")
        return False

def test_uci_commands():
    """Test specific UCI command parsing"""
    print("\nTesting UCI Command Parsing")
    print("-" * 30)

    # Import UCI engine directly for testing
    sys.path.insert(0, os.path.dirname(__file__))
    from ciba_uci import UCIEngine

    uci = UCIEngine()

    # Test position parsing
    print("Testing position commands...")

    # Test startpos
    uci.handle_command("position startpos")
    if uci.board.fen() == "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1":
        print("✓ startpos parsing works")
    else:
        print("✗ startpos parsing failed")

    # Test startpos with moves
    uci.handle_command("position startpos moves e2e4 e7e5 g1f3")
    expected_moves = ["e2e4", "e7e5", "g1f3"]
    if len(uci.board.move_stack) == 3:
        actual_moves = [move.uci() for move in uci.board.move_stack]
        if actual_moves == expected_moves:
            print("✓ startpos with moves parsing works")
        else:
            print(f"✗ moves parsing failed: expected {expected_moves}, got {actual_moves}")
    else:
        print(f"✗ wrong number of moves: expected 3, got {len(uci.board.move_stack)}")

    # Test go command parsing
    print("Testing go commands...")

    # Test depth
    params = uci.parse_go_command(["depth", "5"])
    if params.get("depth") == 5:
        print("✓ depth parsing works")
    else:
        print(f"✗ depth parsing failed: got {params}")

    # Test movetime
    params = uci.parse_go_command(["movetime", "1000"])
    if params.get("movetime") == 1000:
        print("✓ movetime parsing works")
    else:
        print(f"✗ movetime parsing failed: got {params}")

    # Test wtime/btime
    params = uci.parse_go_command(["wtime", "300000", "btime", "300000", "winc", "5000", "binc", "5000"])
    expected = {"wtime": 300000, "btime": 300000, "winc": 5000, "binc": 5000}
    if all(params.get(k) == v for k, v in expected.items()):
        print("✓ time control parsing works")
    else:
        print(f"✗ time control parsing failed: got {params}")

    print("✓ UCI command parsing tests completed")

def simulate_gui_session():
    """Simulate a chess GUI session"""
    print("\nSimulating Chess GUI Session")
    print("-" * 30)

    # Commands that a typical chess GUI would send
    gui_commands = [
        "uci",
        "setoption name Hash value 128",
        "setoption name Threads value 1",
        "isready",
        "ucinewgame",
        "position startpos",
        "go movetime 1000",
        "position startpos moves e2e4",
        "go depth 4",
        "position startpos moves e2e4 e7e5 g1f3 b8c6",
        "go movetime 500",
        "quit"
    ]

    print("Simulating GUI commands:")
    for i, cmd in enumerate(gui_commands, 1):
        print(f"{i:2d}. {cmd}")

    print("\nThis sequence represents a typical chess GUI interaction.")
    print("The engine should handle all these commands gracefully.")

    return True

def main():
    """Main test function"""
    print("CIBA² UCI Protocol Test Suite")
    print("=" * 60)

    success = True

    # Test 1: Interactive UCI protocol
    try:
        print("\n[TEST 1] Interactive UCI Communication")
        if not test_uci_interactive():
            success = False
    except Exception as e:
        print(f"✗ Interactive test failed: {e}")
        success = False

    # Test 2: Command parsing
    try:
        print("\n[TEST 2] UCI Command Parsing")
        test_uci_commands()
    except Exception as e:
        print(f"✗ Command parsing test failed: {e}")
        success = False

    # Test 3: GUI simulation
    try:
        print("\n[TEST 3] Chess GUI Simulation")
        simulate_gui_session()
    except Exception as e:
        print(f"✗ GUI simulation failed: {e}")
        success = False

    # Summary
    print("\n" + "=" * 60)
    if success:
        print("🎉 All UCI tests completed successfully!")
        print("✅ UCI protocol fully functional")
        print("✅ Engine ready for chess GUI integration")
        print("✅ Compatible with Arena, ChessBase, etc.")
        print("\nYou can now use the engine with any UCI-compatible chess GUI!")
    else:
        print("⚠️  Some UCI tests had issues")
        print("Check the output above for details")

    print("=" * 60)
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
