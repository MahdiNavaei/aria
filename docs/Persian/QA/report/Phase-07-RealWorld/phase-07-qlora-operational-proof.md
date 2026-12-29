# Phase 07 QLoRA Operational Proof

```json
{
  "timestamp": "2026-02-25T23:38:35.217780+00:00",
  "runs_path": "D:\\Projects\\WorkFinder\\data\\qlora\\runs.json",
  "run_count": 4,
  "status_counts": {
    "planned": 4
  },
  "scenario2_qlora_queue": {
    "queued": false,
    "reason": "existing_pending_run",
    "run_id": "qlora-20260212-001153-938256"
  },
  "list_cmd": {
    "args": [
      "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe",
      "scripts/llm/manage_qlora_pipeline.py",
      "list",
      "--json"
    ],
    "returncode": 0,
    "stdout": "[\n  {\n    \"run_id\": \"qlora-20260209-150110\",\n    \"role\": \"coder\",\n    \"base_model\": \"aria-coder\",\n    \"adapter_name\": \"aria-coder-qlora\",\n    \"dataset_paths\": [\n      \"data\\\\llm\\\\feedback\\\\coder.jsonl\"\n    ],\n    \"training_backend\": null,\n    \"created_at\": \"2026-02-09T15:01:10.266602Z\",\n    \"status\": \"planned\",\n    \"priority\": 100,\n    \"attempts\": 0,\n    \"next_retry_at\": null,\n    \"training_metrics\": {},\n    \"eval_result\": {},\n    \"promoted_model_id\": null,\n    \"last_error\": null\n  },\n  {\n    \"run_id\": \"qlora-20260212-001153-938256\",\n    \"role\": \"coder\",\n    \"base_model\": \"aria-coder\",\n    \"adapter_name\": \"aria-web-agentic-coder\",\n    \"dataset_paths\": [\n      \"D:\\\\Projects\\\\WorkFinder\\\\data\\\\llm\\\\feedback\\\\web_agentic_feedback.jsonl\"\n    ],\n    \"training_backend\": null,\n    \"created_at\": \"2026-02-12T00:11:53.938256Z\",\n    \"status\": \"planned\",\n    \"priority\": 60,\n    \"attempts\": 0,\n    \"next_retry_at\": null,\n    \"training_metrics\": {\n      \"target_steps\": 400,\n      \"completed_steps\": 0,\n      \"chunk_max_steps\": 16,\n      \"recommended_command\": \"D:\\\\Projects\\\\WorkFinder\\\\.venv\\\\Scripts\\\\python.exe -m trl.scripts.sft --model_name_or_path aria-coder --dataset_name D:\\\\Projects\\\\WorkFinder\\\\data\\\\llm\\\\feedback\\\\web_agentic_feedback.jsonl --load_in_4bit true --use_peft true --lora_r 32 --lora_alpha 64 --lora_dropout 0.05 --gradient_checkpointing true --optim paged_adamw_8bit --max_seq_length 1024 --per_device_train_batch_size 1 --gradient_accumulation_steps 16 --learning_rate 2e-4 --num_train_epochs 2 --max_steps 16 --save_strategy steps --save_steps 16 --output_dir data\\\\qlora\\\\artifacts\\\\aria-web-agentic-coder\\\\qlora-20260212-001153-938256 --resume_from_checkpoint true\",\n      \"python_executable\": \"D:\\\\Projects\\\\WorkFinder\\\\.venv\\\\Scripts\\\\python.exe\",\n      \"mode\": \"low_impact\",\n      \"resume\": true,\n      \"training_backend\": \"trl\",\n      \"dataset_count\": 1,\n      \"datasets\": [\n        \"D:\\\\Projects\\\\WorkFinder\\\\data\\\\llm\\\\feedback\\\\web_agentic_feedback.jsonl\"\n      ]\n    },\n    \"eval_result\": {},\n    \"promoted_model_id\": null,\n    \"last_error\": null\n  },\n  {\n    \"run_id\": \"qlora-20260214-174757-673175\",\n    \"role\": \"coder\",\n    \"base_model\": \"aria-coder\",\n    \"adapter_name\": \"smoke-unsloth\",\n    \"dataset_paths\": [\n      \"data\\\\llm\\\\feedback\\\\web_agent_runtime_lessons.jsonl\",\n      \"data\\\\qlora\\\\datasets\\\\coder\\\\qlora-20260214-174757-673175.jsonl\"\n    ],\n    \"training_backend\": \"unsloth\",\n    \"created_at\": \"2026-02-14T17:47:57.673233Z\",\n    \"status\": \"planned\",\n    \"priority\": 100,\n    \"attempts\": 0,\n    \"next_retry_at\": null,\n    \"training_metrics\": {\n      \"target_steps\": 400,\n      \"completed_steps\": 0,\n      \"chunk_max_steps\": 16,\n      \"training_backend\": \"unsloth\",\n      \"recommended_command\": \"D:\\\\Projects\\\\WorkFinder\\\\.venv\\\\Scripts\\\\python.exe scripts\\\\llm\\\\train_unsloth_sft.py --model-name aria-coder --dataset data\\\\llm\\\\feedback\\\\web_agent_runtime_lessons.jsonl,data\\\\qlora\\\\datasets\\\\coder\\\\qlora-20260214-174757-673175.jsonl --output-dir data\\\\qlora\\\\artifacts\\\\smoke-unsloth\\\\qlora-20260214-174757-673175 --max-steps 16 --batch-size 1 --gradient-accumulation-steps 16\",\n      \"python_executable\": \"D:\\\\Projects\\\\WorkFinder\\\\.venv\\\\Scripts\\\\python.exe\",\n      \"mode\": \"low_impact\",\n      \"resume\": false,\n      \"dataset_count\": 2,\n      \"datasets\": [\n        \"data\\\\llm\\\\feedback\\\\web_agent_runtime_lessons.jsonl\",\n        \"data\\\\qlora\\\\datasets\\\\coder\\\\qlora-20260214-174757-673175.jsonl\"\n      ]\n    },\n    \"eval_result\": {},\n    \"promoted_model_id\": null,\n    \"last_error\": null\n  },\n  {\n    \"run_id\": \"qlora-20260214-175037-627991\",\n    \"role\": \"brain\",\n    \"base_model\": \"aria-brain\",\n    \"adapter_name\": \"smoke-axolotl\",\n    \"dataset_paths\": [\n      \"data\\\\llm\\\\feedback\\\\web_agent_runtime_lessons.jsonl\"\n    ],\n    \"training_backend\": \"axolotl\",\n    \"created_at\": \"2026-02-14T17:50:37.628042Z\",\n    \"status\": \"planned\",\n    \"priority\": 100,\n    \"attempts\": 0,\n    \"next_retry_at\": null,\n    \"training_metrics\": {\n      \"target_steps\": 400,\n      \"completed_steps\": 0,\n      \"chunk_max_steps\": 16,\n      \"training_backend\": \"axolotl\",\n      \"recommended_command\": \"D:\\\\Projects\\\\WorkFinder\\\\.venv\\\\Scripts\\\\python.exe scripts\\\\llm\\\\train_axolotl_recipe.py --recipe data\\\\qlora\\\\recipes\\\\qlora-20260214-175037-627991.yml --run-id qlora-20260214-175037-627991\",\n      \"python_executable\": \"D:\\\\Projects\\\\WorkFinder\\\\.venv\\\\Scripts\\\\python.exe\",\n      \"mode\": \"low_impact\",\n      \"resume\": false,\n      \"dataset_count\": 1,\n      \"datasets\": [\n        \"data\\\\llm\\\\feedback\\\\web_agent_runtime_lessons.jsonl\"\n      ]\n    },\n    \"eval_result\": {},\n    \"promoted_model_id\": null,\n    \"last_error\": null\n  }\n]\n"
  },
  "build_train_cmd": {
    "args": [
      "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe",
      "scripts/llm/manage_qlora_pipeline.py",
      "build-train-cmd",
      "--run-id",
      "qlora-20260212-001153-938256"
    ],
    "returncode": 0,
    "stdout": "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe -m trl.scripts.sft --model_name_or_path aria-coder --dataset_name D:\\Projects\\WorkFinder\\data\\llm\\feedback\\web_agentic_feedback.jsonl --load_in_4bit true --use_peft true --lora_r 32 --lora_alpha 64 --lora_dropout 0.05 --gradient_checkpointing true --optim paged_adamw_8bit --max_seq_length 1024 --per_device_train_batch_size 1 --gradient_accumulation_steps 16 --learning_rate 2e-4 --num_train_epochs 2 --max_steps 16 --save_strategy steps --save_steps 16 --output_dir data\\qlora\\artifacts\\aria-web-agentic-coder\\qlora-20260212-001153-938256 --resume_from_checkpoint true\n"
  },
  "tier": "Tier C",
  "verdict": "Not Proven",
  "rationale": "No historical trained/evaluated/promoted runs found; planned-only queue/config evidence is present.",
  "constraints": [
    "Audit-only; no qlora create/worker commands executed to avoid mutating data/qlora/runs.json"
  ],
  "sample_recent_runs": [
    {
      "run_id": "qlora-20260209-150110",
      "role": "coder",
      "base_model": "aria-coder",
      "adapter_name": "aria-coder-qlora",
      "dataset_paths": [
        "data\\llm\\feedback\\coder.jsonl"
      ],
      "training_backend": null,
      "created_at": "2026-02-09T15:01:10.266602Z",
      "status": "planned",
      "priority": 100,
      "attempts": 0,
      "next_retry_at": null,
      "training_metrics": {},
      "eval_result": {},
      "promoted_model_id": null,
      "last_error": null
    },
    {
      "run_id": "qlora-20260212-001153-938256",
      "role": "coder",
      "base_model": "aria-coder",
      "adapter_name": "aria-web-agentic-coder",
      "dataset_paths": [
        "D:\\Projects\\WorkFinder\\data\\llm\\feedback\\web_agentic_feedback.jsonl"
      ],
      "training_backend": null,
      "created_at": "2026-02-12T00:11:53.938256Z",
      "status": "planned",
      "priority": 60,
      "attempts": 0,
      "next_retry_at": null,
      "training_metrics": {
        "target_steps": 400,
        "completed_steps": 0,
        "chunk_max_steps": 16,
        "recommended_command": "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe -m trl.scripts.sft --model_name_or_path aria-coder --dataset_name D:\\Projects\\WorkFinder\\data\\llm\\feedback\\web_agentic_feedback.jsonl --load_in_4bit true --use_peft true --lora_r 32 --lora_alpha 64 --lora_dropout 0.05 --gradient_checkpointing true --optim paged_adamw_8bit --max_seq_length 1024 --per_device_train_batch_size 1 --gradient_accumulation_steps 16 --learning_rate 2e-4 --num_train_epochs 2 --max_steps 16 --save_strategy steps --save_steps 16 --output_dir data\\qlora\\artifacts\\aria-web-agentic-coder\\qlora-20260212-001153-938256 --resume_from_checkpoint true",
        "python_executable": "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe",
        "mode": "low_impact",
        "resume": true,
        "training_backend": "trl",
        "dataset_count": 1,
        "datasets": [
          "D:\\Projects\\WorkFinder\\data\\llm\\feedback\\web_agentic_feedback.jsonl"
        ]
      },
      "eval_result": {},
      "promoted_model_id": null,
      "last_error": null
    },
    {
      "run_id": "qlora-20260214-174757-673175",
      "role": "coder",
      "base_model": "aria-coder",
      "adapter_name": "smoke-unsloth",
      "dataset_paths": [
        "data\\llm\\feedback\\web_agent_runtime_lessons.jsonl",
        "data\\qlora\\datasets\\coder\\qlora-20260214-174757-673175.jsonl"
      ],
      "training_backend": "unsloth",
      "created_at": "2026-02-14T17:47:57.673233Z",
      "status": "planned",
      "priority": 100,
      "attempts": 0,
      "next_retry_at": null,
      "training_metrics": {
        "target_steps": 400,
        "completed_steps": 0,
        "chunk_max_steps": 16,
        "training_backend": "unsloth",
        "recommended_command": "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe scripts\\llm\\train_unsloth_sft.py --model-name aria-coder --dataset data\\llm\\feedback\\web_agent_runtime_lessons.jsonl,data\\qlora\\datasets\\coder\\qlora-20260214-174757-673175.jsonl --output-dir data\\qlora\\artifacts\\smoke-unsloth\\qlora-20260214-174757-673175 --max-steps 16 --batch-size 1 --gradient-accumulation-steps 16",
        "python_executable": "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe",
        "mode": "low_impact",
        "resume": false,
        "dataset_count": 2,
        "datasets": [
          "data\\llm\\feedback\\web_agent_runtime_lessons.jsonl",
          "data\\qlora\\datasets\\coder\\qlora-20260214-174757-673175.jsonl"
        ]
      },
      "eval_result": {},
      "promoted_model_id": null,
      "last_error": null
    },
    {
      "run_id": "qlora-20260214-175037-627991",
      "role": "brain",
      "base_model": "aria-brain",
      "adapter_name": "smoke-axolotl",
      "dataset_paths": [
        "data\\llm\\feedback\\web_agent_runtime_lessons.jsonl"
      ],
      "training_backend": "axolotl",
      "created_at": "2026-02-14T17:50:37.628042Z",
      "status": "planned",
      "priority": 100,
      "attempts": 0,
      "next_retry_at": null,
      "training_metrics": {
        "target_steps": 400,
        "completed_steps": 0,
        "chunk_max_steps": 16,
        "training_backend": "axolotl",
        "recommended_command": "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe scripts\\llm\\train_axolotl_recipe.py --recipe data\\qlora\\recipes\\qlora-20260214-175037-627991.yml --run-id qlora-20260214-175037-627991",
        "python_executable": "D:\\Projects\\WorkFinder\\.venv\\Scripts\\python.exe",
        "mode": "low_impact",
        "resume": false,
        "dataset_count": 1,
        "datasets": [
          "data\\llm\\feedback\\web_agent_runtime_lessons.jsonl"
        ]
      },
      "eval_result": {},
      "promoted_model_id": null,
      "last_error": null
    }
  ]
}
```
