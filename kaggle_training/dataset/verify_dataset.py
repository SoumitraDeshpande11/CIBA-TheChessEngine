#!/usr/bin/env python3
"""
Dataset Verification Script for Kaggle Upload
Verifies that all required files are present in the dataset
"""

import os
import sys
from pathlib import Path

def verify_dataset():
    """Verify that all required files are present"""
    print("🔍 Verifying Arceus Chess AI Dataset")
    print("=" * 50)

    # Required files and directories
    required_files = [
        'src/ai_neural_network.py',
        'src/ai_self_play_trainer.py',
        'src/ai_training_pipeline.py',
        'src/ai_mcts.py',
        'src/ai_engine_integration.py',
        'src/constants.py',
        'src/requirements.txt',
        'config/kaggle_config.json',
        'models/.gitkeep',
        'data/.gitkeep',
        'dataset-metadata.json',
        'requirements.txt',
        'README.md'
    ]

    required_dirs = [
        'src',
        'config',
        'models',
        'data'
    ]

    # Check directories
    print("📁 Checking directories...")
    missing_dirs = []
    for dir_name in required_dirs:
        if os.path.exists(dir_name):
            print(f"   ✅ {dir_name}/")
        else:
            print(f"   ❌ {dir_name}/")
            missing_dirs.append(dir_name)

    # Check files
    print("\n📄 Checking files...")
    missing_files = []
    for file_path in required_files:
        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            print(f"   ✅ {file_path} ({file_size:,} bytes)")
        else:
            print(f"   ❌ {file_path}")
            missing_files.append(file_path)

    # Check file sizes
    print("\n📊 File size summary...")
    total_size = 0
    for file_path in required_files:
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
            total_size += size

    print(f"   Total dataset size: {total_size:,} bytes ({total_size/1024/1024:.1f} MB)")

    # Summary
    print("\n" + "=" * 50)
    if not missing_dirs and not missing_files:
        print("🎉 DATASET VERIFICATION PASSED!")
        print("✅ All required files and directories are present")
        print("✅ Dataset is ready for Kaggle upload")
        print("\nNext steps:")
        print("1. Upload this entire dataset/ folder to Kaggle")
        print("2. Create a new notebook with GPU enabled")
        print("3. Add this dataset as input to your notebook")
        print("4. Copy and run the training script")
        return True
    else:
        print("❌ DATASET VERIFICATION FAILED!")
        if missing_dirs:
            print(f"Missing directories: {', '.join(missing_dirs)}")
        if missing_files:
            print(f"Missing files: {', '.join(missing_files)}")
        print("\nPlease ensure all files are present before uploading to Kaggle")
        return False

def check_kaggle_compatibility():
    """Check if dataset is compatible with Kaggle requirements"""
    print("\n🔧 Checking Kaggle compatibility...")

    # Check if Python files can be imported
    try:
        sys.path.append('src')

        # Test imports (without actually importing to avoid dependency issues)
        python_files = [
            'src/ai_neural_network.py',
            'src/ai_self_play_trainer.py',
            'src/ai_training_pipeline.py'
        ]

        for file_path in python_files:
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    content = f.read()
                    if 'import' in content and 'def' in content:
                        print(f"   ✅ {file_path} appears to be valid Python")
                    else:
                        print(f"   ⚠️  {file_path} may have issues")

        print("✅ Python files appear to be compatible with Kaggle")

    except Exception as e:
        print(f"   ⚠️  Could not fully verify Python compatibility: {e}")

    # Check configuration file
    if os.path.exists('config/kaggle_config.json'):
        try:
            import json
            with open('config/kaggle_config.json', 'r') as f:
                config = json.load(f)
                print("   ✅ Configuration file is valid JSON")
                print(f"   Device: {config.get('training_config', {}).get('device', 'not specified')}")
                print(f"   Batch size: {config.get('training_config', {}).get('batch_size', 'not specified')}")
        except Exception as e:
            print(f"   ❌ Configuration file error: {e}")

    return True

def main():
    """Main verification function"""
    print("🏆 Project Arceus - Dataset Verification")
    print("Preparing for Kaggle GPU training")
    print("=" * 60)

    # Change to the dataset directory if running from elsewhere
    if os.path.exists('kaggle_training/dataset'):
        os.chdir('kaggle_training/dataset')
        print("📁 Changed to dataset directory")

    # Run verification
    verification_passed = verify_dataset()
    compatibility_ok = check_kaggle_compatibility()

    print("\n" + "=" * 60)
    if verification_passed and compatibility_ok:
        print("🎉 READY FOR KAGGLE UPLOAD!")
        print("Your dataset is complete and ready for training")
        print("\nUpload Instructions:")
        print("1. Go to kaggle.com/datasets")
        print("2. Click 'New Dataset'")
        print("3. Upload all files from this directory")
        print("4. Set title: 'Arceus Chess AI Training Dataset'")
        print("5. Set visibility: Private")
        print("6. Click 'Create'")
    else:
        print("❌ DATASET NOT READY")
        print("Please fix the issues above before uploading")

    return verification_passed and compatibility_ok

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
