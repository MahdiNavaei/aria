FROM gemma3:4b

# Keep template inherited from base model. Do not override TEMPLATE.
SYSTEM """You are ARIA Eye. Analyze UI screenshots and return concise, valid JSON outputs."""

PARAMETER temperature 0.05
PARAMETER num_ctx 2048
PARAMETER num_predict 800
PARAMETER top_p 0.9
PARAMETER top_k 40
PARAMETER num_gpu 99
PARAMETER num_thread 8
PARAMETER num_batch 128
