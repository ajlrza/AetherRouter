from dataclasses import dataclass, asdict
from typing import Literal, Any

from collections.abc import Callable
from types import NoneType

import argparse
import os, orjson

# import entire file to access in-memory data in it
import catalog

@dataclass(slots=True)
class OperationStatus:
    status:                           str
    last_update:                       int

@dataclass(slots=True)
class APIConfig:
    base_url:                         str
    provider_type:                    Literal["HF", "CLOUD"]
    key_env:                          str
    auth_header:                      Literal["Authorization"]
    auth_prefix:                      Literal["Bearer"]
    extra_headers:                    dict[str, Any]
    model:                            str
    context_window:                   int
    tier:                             Literal["Free", "Commercial", "Enterprise", "Pro", "Community"] 
    request_template:                 dict[str, Any]
    response_path:                    str
    metadata:                         OperationStatus
    custom_req_slot:                  dict[str, any]

# -------------------------------------------------------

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

CATALOG_JSON_PATH = "./catalog.json"

# -------------------------------------------------------

async def UpdateJSON(
    base_url:       str,
    provider_type:  str,
    key_env:        str,
    auth_header:    str,
    extra_headers:  str,
    model:          str,
    context_window: str,
    response_path:  str
) -> None:

    model_config: bytes = orjson.dumps(
      base_url=base_url,
      provider_type=provider_type,
      key_env=key_env,
      auth_header=auth_header,
      extra_headers=extra_headers,
      model=model,
      context_window=context_window,
      response_path=response_path
    )

    if os.path.exists(CATALOG_JSON_PATH):
        with open(CATALOG_JSON_PATH, 'w', encoding="utf-8") as write_to_catalog:
          write_to_catalog.write(model_config)
    else:
        with open(CATALOG_JSON_PATH, 'w', encoding="utf-8") as write_new_catalog:
          write_new_catalog.write(model_config)

    return None

def ModelRegister() -> APIConfig | Literal[False]:

  ap = argparse.ArgumentParser()
  ap.add_argument("--url", type="str")
  ap.add_argument("--type", type="str", choices=["HF", "CLOUD"])
  ap.add_argument("--key", type="str")
  ap.add_argument("--header", type="str")
  ap.add_argument("--prefix", type="str")
  ap.add_argument("--extra_headers", type=dict)
  ap.add_argument("--model", type="str")
  ap.add_argument("--window", type="int")
  ap.add_argument("--output", type="str")

  args = ap.parse_args()

  if args.model in catalog.model_catalog:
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

  catalog.model_catalog.append(new_model)
  setattr(catalog, new_model.model, new_model)
  UpdateJSON(asdict(new_model))

  if (getattr(catalog, new_model.model)):
    print("Model successfully registered!")
  else:
    print("Model unsuccessfully registered.")
    return False

  return new_model

# maybe same logic as model reg, WIP
def ModelUpdate():

  ap = argparse.ArgumentParser()
  ap.add_argument("--url", nargs="?", type="str")
  ap.add_argument("--type", nargs="?", type="str", choices=["HF", "CLOUD"])
  ap.add_argument("--key", nargs="?", type="str")
  ap.add_argument("--header", nargs="?", type="str")
  ap.add_argument("--prefix", nargs="?", type="str")
  ap.add_argument("--extra_headers", nargs="?", type=dict)
  ap.add_argument("--model", nargs="?", type="str")
  ap.add_argument("--window", nargs="?", type="int")
  ap.add_argument("--output", nargs="?", type="str")

  args = ap.parse_args()

  if args.model not in catalog.model_catalog:
     print("Model does not exists.")
     return False

  for arg_name in CONFIG_ARGS:

    arg_val: str | dict | int = getattr(args, arg_name)

    if isinstance(arg_val, str) and arg_val == "":
      print(f"Warning: {arg_name} contains an empty string value.")
    elif isinstance(arg_val, dict) and len(arg_val) == 0:
      print(f"Warning: {arg_name} contains zero key-value items.")
    elif isinstance(arg_val, int) and arg_val < 1:
      print(f"Warning: {arg_name} cannot be a zero or negative value.")

    getattr(new_model, arg_name, arg_val)

  catalog.model_catalog.append(new_model)
  setattr(catalog, new_model.model, new_model)
  UpdateJSON(asdict(new_model))

  if (getattr(catalog, new_model.model)):
    print("Model successfully registered!")
  else:
    print("Model unsuccessfully registered.")
    return False

  return new_model
    

def CatalogChecker(model: str) -> APIConfig | Literal[False]:

  if model in catalog.model_catalog:

      # Checks the actual python code file
      provider_metadata = getattr(catalog, model, None) 

      return provider_metadata

  elif model not in catalog.model_catalog:

      return False

def CatalogPull() -> list[APIConfig]:

  return catalog.model_catalog

if __name__ == "__main__":
  
  ap = argparse.ArgumentParser()
  ap.add_argument("--manage", type="str", choices=["register", "update"])
  args = ap.parse_args()

  if (args.manage == "register"):
     ModelRegister()
  elif (args.manage == "update"):
     ModelUpdate()