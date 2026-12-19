<p align="center">
  <img width="200" height="200" alt="Repository Logo" src="https://github.com/user-attachments/assets/4b14ebf1-be54-49e6-98d6-e60c24964e99" />
</p>

# AetherRouter

A self-service, personal LLM API router in Python. Bring your own providers: register each model's endpoint, auth, context window and request/response format in a runtime catalog persisted to JSON.
> For Cloud providers, the router evaluates based on cloud provider status since their internal computation to base against is unknown, so route at your own risk.
> For HuggingFace provider, the router evaluates it according to the context window (if provided, otherwise just basic ratio using token length) and tokenizer of the model.

> Work in progress.

---

## How it works

1. **Register** a model by entering its config once: endpoint, API key, and context window.
2. **Store** the config in the local config store (`store.py` with a JSON mirror in `store.json`).
3. **Route** a prompt: the router looks up the stored config for the requested model, checks that the provider is up, and calls the stored endpoint.
4. **Broadcast** when no model is given or the provider is down: it broadcasts and evaluates the prompt's token length against every stored model's context window, and each model is flagged `POTENTIAL` or `RISKY`.

<p align="center">
    <img width="700" src="https://github.com/user-attachments/assets/131d28db-4f35-4a7d-8850-9c492061d6e2" />
</p>

## Request layers

A request moves through these layers: `ENTRY`, `CHECK`, `BROADCAST`, `LOAD`, `UPDATE`, `API`, `RESPONSE`.

Router state (`NOT ROUTING`, `ROUTING`, `ROUTED`) and the current layer are tracked for observability

## Config store

Each model entry holds the values the router needs to serve it plus the endpoint and key. Changes made at runtime are written to the Python store for in-memory performance and stored to JSON permanently.

## Status

Under active development. Not all layers are finished.

# Sample Model API Configures

### Model Catalog - Python Runtime Memory
```python
Anthropic: APIConfig = APIConfig(
    base_url="https://api.anthropic.com/v1/messages",
    provider_type="CLOUD",
    key_env="ANTHROPIC_API_KEY",
    auth_header="x-api-key",
    auth_prefix="",
    extra_headers={"anthropic-version": "2023-06-01"},
    model="claude-sonnet-4-6",
    context_window=200000,
    request_template={"model": "{{model}}", "max_tokens": 1024, "messages": [{"role": "user", "content": "{{prompt}}"}]},
    response_path="content.0.text"
)
```

### Model Catalog - JSON Permanent Storage
```json
{
  "Groq": {
    "base_url": "https://api.groq.com/openai/v1/chat/completions",
    "key_env": "GROQ_API_KEY",
    "auth_header": "Authorization",
    "auth_prefix": "Bearer ",
    "extra_headers": {},
    "model": "llama-3.3-70b-versatile",
    "context_window": 131072,
    "request_template": {"model": "{{model}}", "messages": [{"role": "user", "content": "{{prompt}}"}]},
    "response_path": "choices.0.message.content"
  },
  "Anthropic": {
    "base_url": "https://api.anthropic.com/v1/messages",
    "key_env": "ANTHROPIC_API_KEY",
    "auth_header": "x-api-key",
    "auth_prefix": "",
    "extra_headers": {"anthropic-version": "2023-06-01"},
    "model": "claude-sonnet-4-6",
    "context_window": 200000,
    "request_template": {"model": "{{model}}", "max_tokens": 1024, "messages": [{"role": "user", "content": "{{prompt}}"}]},
    "response_path": "content.0.text"
  }
}
```

# Sample Model API Configuration

### Model Register 

```bash
catalog_manager.py 
    --manage "register" \
    --url "http://" \
    --type "CLOUD" \
    --key "abcd" \
    --header "Authorization" \
    --prefix "" \
    --extra_headers {} \
    --model "Qwen3.5-1B" \
    --window 500000 \
    --output choices.0.message.content
```

### Model Update

```bash
catalog_manager.py 
    --manage "update" \
    --url "http://" \
```

# Sample Router Fallback Call

```python
{
    "llama-3.1-8b":     APIConfig(context_window=131_072),  
    "gemma-2-9b":       APIConfig(context_window=8_192),  
    "gpt-4o":           APIConfig(context_window=128_000),
    "claude-haiku-4.5": APIConfig(context_window=200_000),
    "gemini-3.1-pro":   APIConfig(context_window=1_000_000),
}

```