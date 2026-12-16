import typing
from dataclasses import dataclass
from typing import Literal
import argparse

@dataclass(slots=True)
class ContextWindow:
    Tier:   typing.Literal["Free", "Commercial", "Enterprise", "Pro", "Community"] 
    Amount: int

@dataclass(slots=True)
class OperationStatus:
    Status:     str
    LastUpdate: int

@dataclass(slots=True)
class APIConfig:
    base_url: str
    provider_type: Literal["HF", "CLOUD"]
    key_env: str
    auth_header: typing.Literal["Authorization"]
    auth_prefix: typing.Literal["Bearer"]
    extra_headers: dict[str, any]
    model: str
    context_window: int
    request_template: dict[str, any]
    response_path: str

GENERAL_SCHEMA = {
  "payload": {
    "messages": [{"role": "", "content": ""}],
    "temperature": 0.0,
    "max_tokens": 0
  }
}

SCHEMA_KEYWORDS = ["max", "chat"]

CUSTOM: dict[str, any] = {}


# File permanently re-written during run-time
model_catalog: list[APIConfig]

Groq = {
  "base_url": "https://api.groq.com/openai/v1/chat/completions",
  "provider_type": "CLOUD",
  "key_env": "GROQ_API_KEY",
  "auth_header": "Authorization",
  "auth_prefix": "Bearer ",
  "extra_headers": {},
  "model": "llama-3.3-70b-versatile",
  "context_window": 131072,
  "request_template": {"model": "{{model}}", "messages": [{"role": "user", "content": "{{prompt}}"}]},
  "response_path": "choices.0.message.content"
}

Anthropic = {
    "base_url": "https://api.anthropic.com/v1/messages",
    "provider_type": "CLOUD",
    "key_env": "ANTHROPIC_API_KEY",
    "auth_header": "x-api-key",
    "auth_prefix": "",
    "extra_headers": {"anthropic-version": "2023-06-01"},
    "model": "claude-sonnet-4-6",
    "context_window": 200000,
    "request_template": {"model": "{{model}}", "max_tokens": 1024, "messages": [{"role": "user", "content": "{{prompt}}"}]},
    "response_path": "content.0.text"
}

CONFIG_ARGS: set[str] = (
  "base_url",
  "provider_type",
  "key_env",
  "auth_header",
  "auth_prefix",
  "extra_headers",
  "model",
  "context_window",
  "response_path"
)

ap = argparse.ArgumentParser()
ap.add_argument("base_url", type="str")
ap.add_argument("provider_type", type="str", choices=["HF", "CLOUD"])
ap.add_argument("key_env", type="str")
ap.add_argument("auth_header", type="str")
ap.add_argument("auth_prefix", type="str")
ap.add_argument("extra_headers", type=dict)
ap.add_argument("model", type="str")
ap.add_argument("context_window", type="int")
ap.add_argument("response_path", type="str")

def ModelRegister() -> APIConfig | Literal[False]:

  args = ap.parse_args()

  if args.model in model_catalog:
     print("Model already exists.")
     return False

  new_model = APIConfig(
    base_url=None,
    provider_type=None,
    key_env=None,
    auth_header=None,
    extra_headers=None,
    model=None,
    context_window=None,
    response_path=None
  )

  for arg_name in CONFIG_ARGS:

    arg_val: str | dict | int = getattr(args, arg_name)

    if isinstance(arg_val, str) and arg_val == "":
      print(f"Warning: {arg_name} contains an empty string value.")
    elif isinstance(arg_val, dict) and len(arg_val) == 0:
      print(f"Warning: {arg_name} contains zero key-value items.")
    elif isinstance(arg_val, int) and arg_val < 1:
      print(f"Warning: {arg_name} cannot be a zero or negative value.")

    setattr(new_model, arg_name, arg_val)

  model_catalog.append(new_model)
  return new_model

def ModelValidator():
  pass