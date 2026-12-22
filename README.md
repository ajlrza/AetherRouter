<p align="center">
  <img width="200" height="200" alt="Repository Logo" src="https://github.com/user-attachments/assets/4b14ebf1-be54-49e6-98d6-e60c24964e99" />
</p>

# AetherRouter

A self-service, lightweight router and gateway for HuggingFace-based LLMs. Register each model's config, context window in a runtime catalog persisted to JSON. The gateway then evaluates inference inputs according to the context window (if provided, otherwise just generated from AutoConfig and GenerationConfig classes) and tokenizer of the model.

> Work in progress.

---

## How it works

1. **Register** a model by entering its config once: endpoint, API key, and context window.
2. **Store** the config in the local config store (`store.py` with a JSON mirror in `store.json`).
3. **Route a prompt**: the router looks up the stored config for the requested model, checks the GPU memory footprint against a baseline, and loads the model and tokenizer in-memory only if not already resident (weights stay in GPU VRAM across routes; idle KV-cache sits in CPU RAM and is swapped in via DynamicCache when needed).
Broadcast when no model is given or the provider is down: it broadcasts and counts the prompt's actual input tokens (via the tokenizer chat template, plus the model's GenerationConfig output budget where available) against every stored model's context window, and each model is flagged GOOD, RISKY, or NOT GOOD based on the window ratio (<50%, <75%, ≥75%).
4. **Post-route memory check**: after a route completes, the memory footprint is compared against the baseline; if a threshold is exceeded on a previously-cached route, the route is flagged risky and a warning is printed to the command line (targeting docker/Colab/Kaggle environments).

## Config store

Each model entry holds the values the router needs to serve it plus the endpoint and key. Changes made at runtime are written to the Python store for in-memory performance and stored to JSON permanently.

## Status

Under active development. 

# Sample Model API Configures

### Model Catalog - Python Runtime Memory
```python
Qwen: ModelConfig = ModelConfig(
    model="Qwen/Qwen3-0.6B",
    last_update=int(datetime.datetime.now().timestamp()),
    kv_cache_cpu={"enabled": True, "device": "cpu", "max_size_mb": 2048}
)
```

### Model Catalog - JSON Permanent Storage
```json
{
  "Qwen": {
    "model": "Qwen/Qwen3-0.6B",
    "last_update": 1795483200,
    "kv_cache_cpu": {"enabled": true, "device": "cpu", "max_size_mb": 2048}
  },
  "Llama": {
    "model": "meta-llama/Llama-3.2-1B",
    "last_update": 1795483200,
    "kv_cache_cpu": {"enabled": true, "device": "cpu", "max_size_mb": 4096}
  }
}
```

# Sample Model API Configuration

### Model Register 

```bash
catalog_manager.py
    --manage "register" \
    --model "Qwen/Qwen3-0.6B" \
    --window 32768
```

### Model Update

```bash
catalog_manager.py
    --manage "update" \
    --model "Qwen/Qwen3-0.6B" \
    --window 65536
```

# Sample Router Fallback Call

```python
{
    "llama-3.1-8b":   ModelConfig(context_window=131_072),
    "gemma-2-9b":     ModelConfig(context_window=8_192),
    "qwen3-14b":      ModelConfig(context_window=65_536),
    "phi-4":          ModelConfig(context_window=16_384),
    "smollm2-1.7b":   ModelConfig(context_window=8_192),
}

```
