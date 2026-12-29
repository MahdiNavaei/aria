#!/usr/bin/env python3
"""
Automated script to download LLM models for ARIA.

This script helps users download required LLM models from HuggingFace
and set them up for use with Ollama or transformers.

Usage:
    python scripts/download_models.py --models core
    python scripts/download_models.py --models all
    python scripts/download_models.py --model qwen3-7b-instruct
"""

import argparse
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

try:
    from huggingface_hub import hf_hub_download, snapshot_download
    from huggingface_hub.utils import HfHubHTTPError
except ImportError:
    print("❌ Error: huggingface_hub not installed.")
    print("Install it with: pip install huggingface-hub")
    sys.exit(1)

# Model definitions
CORE_MODELS = {
    "qwen3-7b-instruct": {
        "repo_id": "Qwen/Qwen2.5-7B-Instruct",
        "filename": "qwen2.5-7b-instruct-q4_k_m.gguf",
        "type": "gguf",
        "size_gb": 4.5,
        "description": "Brain - Reasoning/Planning model",
    },
    "qwen3-vl-4b": {
        "repo_id": "Qwen/Qwen3-VL-4B-Thinking",
        "filename": "*.gguf",  # Multiple files
        "type": "gguf",
        "size_gb": 3.0,
        "description": "Eye - Vision model",
    },
    "tooka-sbert-v2": {
        "repo_id": "PartAI/Tooka-SBERT-V2-Large",
        "filename": "*.safetensors",
        "type": "safetensors",
        "size_gb": 0.4,
        "description": "Embedding model for semantic search",
    },
}

OPTIONAL_MODELS = {
    "aya-expanse-8b": {
        "repo_id": "CohereForAI/aya-expanse-8b",
        "filename": "*.safetensors",
        "type": "safetensors",
        "size_gb": 5.5,
        "description": "Persian chat model",
    },
    "qwen3-vl-2b-persian-ocr": {
        "repo_id": "mohajesmaeili/Qwen3-VL-2B-Persian-Arabic-Ocr-v1.0",
        "filename": "*.safetensors",
        "type": "safetensors",
        "size_gb": 2.0,
        "description": "Persian OCR model",
    },
    "qwen2.5-coder-7b": {
        "repo_id": "Qwen/Qwen2.5-Coder-7B-Instruct",
        "filename": "*.gguf",
        "type": "gguf",
        "size_gb": 4.5,
        "description": "Code generation model",
    },
    "whisper-persian-v4": {
        "repo_id": "nezamisafa/whisper-persian-v4",
        "filename": "*.safetensors",
        "type": "safetensors",
        "size_gb": 1.5,
        "description": "Persian speech-to-text model",
    },
}

ALL_MODELS = {**CORE_MODELS, **OPTIONAL_MODELS}


def get_models_path() -> Path:
    """Get the models directory path from environment or use default."""
    models_path = os.getenv("OLLAMA_MODELS_PATH")
    if models_path:
        return Path(models_path)
    
    # Default paths
    if sys.platform == "win32":
        default_path = Path("E:/Programs/.ollama/models")
    else:
        default_path = Path.home() / ".ollama" / "models"
    
    return default_path


def download_model(
    model_key: str,
    model_info: Dict,
    output_dir: Path,
    force: bool = False,
) -> bool:
    """Download a single model from HuggingFace."""
    print(f"\n📥 Downloading: {model_key}")
    print(f"   Description: {model_info['description']}")
    print(f"   Size: ~{model_info['size_gb']} GB")
    print(f"   Repository: {model_info['repo_id']}")
    
    repo_id = model_info["repo_id"]
    filename = model_info["filename"]
    model_type = model_info["type"]
    
    try:
        if filename == "*.gguf" or filename == "*.safetensors":
            # Download all matching files
            print(f"   Downloading all {model_type} files...")
            snapshot_download(
                repo_id=repo_id,
                local_dir=output_dir / model_key,
                local_dir_use_symlinks=False,
                allow_patterns=filename,
                resume_download=True,
            )
            print(f"   ✅ Successfully downloaded {model_key}")
        else:
            # Download specific file
            output_path = output_dir / filename
            if output_path.exists() and not force:
                print(f"   ⏭️  File already exists: {output_path}")
                return True
            
            print(f"   Downloading to: {output_path}")
            hf_hub_download(
                repo_id=repo_id,
                filename=filename,
                local_dir=str(output_dir),
                resume_download=True,
            )
            print(f"   ✅ Successfully downloaded {filename}")
        
        return True
    
    except HfHubHTTPError as e:
        print(f"   ❌ HTTP Error: {e}")
        print(f"   💡 Tip: You may need to login to HuggingFace:")
        print(f"      huggingface-cli login")
        return False
    
    except Exception as e:
        print(f"   ❌ Error downloading {model_key}: {e}")
        return False


def download_models(
    model_keys: List[str],
    output_dir: Path,
    force: bool = False,
) -> None:
    """Download multiple models."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📁 Output directory: {output_dir}")
    print(f"📦 Models to download: {len(model_keys)}")
    
    success_count = 0
    failed_models = []
    
    for model_key in model_keys:
        if model_key not in ALL_MODELS:
            print(f"❌ Unknown model: {model_key}")
            print(f"   Available models: {', '.join(ALL_MODELS.keys())}")
            failed_models.append(model_key)
            continue
        
        model_info = ALL_MODELS[model_key]
        if download_model(model_key, model_info, output_dir, force):
            success_count += 1
        else:
            failed_models.append(model_key)
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Download Summary")
    print("=" * 60)
    print(f"✅ Successfully downloaded: {success_count}/{len(model_keys)}")
    if failed_models:
        print(f"❌ Failed models: {', '.join(failed_models)}")
        print("\n💡 Tips:")
        print("   - Check your internet connection")
        print("   - Login to HuggingFace: huggingface-cli login")
        print("   - Ensure sufficient disk space")
    print("\n📚 Next steps:")
    print("   1. Verify models in:", output_dir)
    print("   2. Configure model paths in .env file")
    print("   3. See MODELS.md for detailed setup instructions")


def main():
    parser = argparse.ArgumentParser(
        description="Download LLM models for ARIA",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download core models only
  python scripts/download_models.py --models core

  # Download all models
  python scripts/download_models.py --models all

  # Download specific models
  python scripts/download_models.py --model qwen3-7b-instruct --model aya-expanse-8b

  # Force re-download
  python scripts/download_models.py --models core --force

Available models:
  Core: qwen3-7b-instruct, qwen3-vl-4b, tooka-sbert-v2
  Optional: aya-expanse-8b, qwen3-vl-2b-persian-ocr, qwen2.5-coder-7b, whisper-persian-v4
        """,
    )
    
    parser.add_argument(
        "--models",
        choices=["core", "all"],
        help="Download core models or all models",
    )
    
    parser.add_argument(
        "--model",
        action="append",
        dest="model_list",
        help="Download specific model(s) (can be used multiple times)",
    )
    
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Output directory for models (default: from OLLAMA_MODELS_PATH or ~/.ollama/models)",
    )
    
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force re-download even if files exist",
    )
    
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available models and exit",
    )
    
    args = parser.parse_args()
    
    # List models
    if args.list:
        print("📋 Available Models\n")
        print("Core Models (Required):")
        for key, info in CORE_MODELS.items():
            print(f"  • {key:30} - {info['description']:40} (~{info['size_gb']} GB)")
        print("\nOptional Models:")
        for key, info in OPTIONAL_MODELS.items():
            print(f"  • {key:30} - {info['description']:40} (~{info['size_gb']} GB)")
        return
    
    # Determine which models to download
    if args.models == "core":
        model_keys = list(CORE_MODELS.keys())
    elif args.models == "all":
        model_keys = list(ALL_MODELS.keys())
    elif args.model_list:
        model_keys = args.model_list
    else:
        parser.print_help()
        print("\n❌ Error: Must specify --models (core/all) or --model <name>")
        sys.exit(1)
    
    # Get output directory
    output_dir = args.output_dir or get_models_path()
    
    # Download models
    download_models(model_keys, output_dir, force=args.force)


if __name__ == "__main__":
    main()
