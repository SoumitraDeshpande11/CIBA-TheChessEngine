import os
import shutil
from pathlib import Path

def setup_project_structure():
    """Setup project directory structure"""
    # Create main directories
    directories = [
        'src/core',
        'src/engine',
        'src/neural',
        'src/utils',
        'src/integration',
        'tests/unit',
        'tests/integration',
        'tests/performance',
        'tests/regression',
        'tests/system',
        'tests/e2e'
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    # Map files to their target directories
    file_mapping = {
        # Core engine files
        'src/core/': [
            'bitboard.py',
            'magic_moves.py',
            'move_ordering.py',
            'evaluation.py',
            'search_engine.py',
            'transposition.py',
            'quiescence.py'
        ],
        
        # Neural network files
        'src/neural/': [
            'neural_eval.py',
            'neural_training.py',
            'feature_converter.py',
            'chess_nnue.py',
            'ciba_nnue.py'
        ],
        
        # Engine interface files
        'src/engine/': [
            'ciba_engine.py',
            'ciba_interface.py',
            'uci_protocol.py',
            'time_management.py'
        ],
        
        # Utility files
        'src/utils/': [
            'constants.py',
            'position_helper.py',
            'performance_profiler.py',
            'data_generator.py'
        ]
    }
    
    # Move files to their target directories
    for target_dir, files in file_mapping.items():
        for file_name in files:
            if os.path.exists(file_name):
                target_path = os.path.join(target_dir, file_name)
                print(f"Moving {file_name} to {target_path}")
                shutil.move(file_name, target_path)
    
    # Create __init__.py files
    for dir_path in directories:
        init_file = os.path.join(dir_path, '__init__.py')
        if not os.path.exists(init_file):
            Path(init_file).touch()

def main():
    print("Setting up project structure...")
    setup_project_structure()
    print("\nProject setup complete!")

if __name__ == '__main__':
    main() 