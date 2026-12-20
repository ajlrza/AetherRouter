from dataclasses import dataclass, asdict
from typing import Literal, Any

from collections.abc import Callable
from types import NoneType

import argparse, datetime
import os, orjson

# import entire file to access in-memory data in it
import catalog

@dataclass(slots=True)
class APIMetadata:
    context_window:                   int | Literal["N/A"]
    status:                           Literal["UP", "DOWN"]

@dataclass(slots=True)
class APIConfig:
    base_url:                         str
    model:                            str
    key_env:                          str | None = None
    stream_response_path:             str | None = None
    auth_prefix:                      str | None = "Bearer"
    auth_key_name:                    str = "Authorization"
    response_path:                    str
    last_update:                      datetime.datetime
    metadata:                         APIMetadata
    provider_type:                    Literal["HF", "CLOUD"]
    extra_headers:                    dict[str, Any]
    request_template:                 dict[str, Any]
    custom_req_slot:                  dict[str, Any]
# -------------------------------------------------------
CONFIG_ARGS: set[str] = {
    "model",
    "base_url",
    "response_path",
    "auth_key_name",
    "last_update",
    "context_window",  
    "provider_type",
    "metadata",
    "extra_headers",
    "request_template",
    "custom_req_slot",
    "key_env",
    "stream_response_path",
    "auth_prefix",
}


CATALOG_JSON_PATH = "./catalog.json"

# -------------------------------------------------------

async def UpdateJSON(
    base_url: str,
    model: str,
    response_path: str,
    last_update: int,
    context_window: int,
    provider_type: Literal["HF", "CLOUD", "LOCAL"],
    metadata: APIMetadata,
    extra_headers: dict[str, Any],
    request_template: dict[str, Any],
    custom_req_slot: dict[str, Any],
    auth_key_name: str = "Authorization",
    key_env: str | None = None,
    stream_response_path: str | None = None,
    auth_prefix: str | None = "Bearer",
) -> None:

    model_api_config: bytes = orjson.dumps(
      {
        "base_url": base_url,
        "model": model,
        "response_path": response_path,
        "auth_key_name": auth_key_name,
        "last_update": last_update,
        "context_window": context_window,
        "provider_type": provider_type,
        "metadata": asdict(metadata),
        "extra_headers": extra_headers,
        "request_template": request_template,
        "custom_req_slot": custom_req_slot,
        "key_env": key_env,
        "stream_response_path": stream_response_path,
        "auth_prefix": auth_prefix,
      }
    )

    if os.path.exists(CATALOG_JSON_PATH):
        with open(CATALOG_JSON_PATH, 'w', encoding="utf-8") as write_to_catalog:
          write_to_catalog.write(model_api_config)
    else:
        with open(CATALOG_JSON_PATH, 'w', encoding="utf-8") as write_new_catalog:
          write_new_catalog.write(model_api_config)

    return None

def ModelAPIRegister() -> APIConfig | Literal[False]:

  ap = argparse.ArgumentParser()

  ap.add_argument("--url", type=str)
  ap.add_argument("--model", type=str)
  ap.add_argument("--response_path", type=str)
  ap.add_argument("--stream_response_path", type=str, default=None)
  ap.add_argument("--auth_key_name", type=str, default="Authorization")
  ap.add_argument("--auth_prefix", type=str, default="Bearer")
  ap.add_argument("--last_update", type=int)
  ap.add_argument("--window", nargs="?", type=int, default=0)
  ap.add_argument("--type", type=str, choices=["HF", "CLOUD"])
  ap.add_argument("--metadata", type=orjson.loads, default={})
  ap.add_argument("--extra_headers", type=orjson.loads, default={})
  ap.add_argument("--request_template", type=orjson.loads, default={})
  ap.add_argument("--custom_req_slot", type=orjson.loads, default={})
  ap.add_argument("--key", type=str, default=None)
  ap.add_argument("--output", type=str)

  args = ap.parse_args()

  if args.model in catalog.model_api_catalog_dict.keys():
     print("Model already exists.")
     return False

  api_to_reg = APIConfig(
    url=None,
    type=None,
    key=None,
    header=None,
    extra_headers=None,
    model=None,
    window=None,
    output=None
  )

  for arg_name in CONFIG_ARGS:

    arg_val: str | dict | int = getattr(args, arg_name)

    if isinstance(arg_val, str) and arg_val == "":
      print(f"Warning: {arg_name} contains an empty string value.")
    elif isinstance(arg_val, dict) and len(arg_val) == 0:
      print(f"Warning: {arg_name} contains zero key-value items.")
    elif isinstance(arg_val, int) and arg_val < 1:
      print(f"Warning: {arg_name} cannot be a zero or negative value.")
    elif (arg_val == "context_window") and arg_val == 0:
      setattr(api_to_reg, arg_name, "N/A")

    setattr(api_to_reg, arg_name, arg_val)

  catalog.model_api_catalog_list.append(api_to_reg)
  setattr(catalog, api_to_reg.model, api_to_reg)
  UpdateJSON(asdict(api_to_reg))

  if (getattr(catalog, api_to_reg.model)):
    print("Model API successfully registered!")
  else:
    print("Model API did not register.")
    return False

  return api_to_reg

# maybe same logic as model reg, WIP
def ModelAPIUpdate():

  ap = argparse.ArgumentParser()

  ap.add_argument("--url", nargs="?", type=str)
  ap.add_argument("--model", type=str)
  ap.add_argument("--response_path", nargs="?", type=str)
  ap.add_argument("--stream_response_path", nargs="?", type=str)
  ap.add_argument("--auth_key_name", nargs="?", type=str)
  ap.add_argument("--auth_prefix", nargs="?", type=str)
  ap.add_argument("--window", nargs="?", type=int)
  ap.add_argument("--type", nargs="?", type=str, choices=["HF", "CLOUD"])
  ap.add_argument("--metadata", nargs="?", type=orjson.loads)
  ap.add_argument("--extra_headers", nargs="?", type=orjson.loads)
  ap.add_argument("--request_template", nargs="?", type=orjson.loads)
  ap.add_argument("--custom_req_slot", nargs="?", type=orjson.loads)
  ap.add_argument("--key", nargs="?", type=str)
  ap.add_argument("--output", nargs="?", type=str)

  args = ap.parse_args()

  if args.model not in catalog.model_api_catalog_dict.keys():
     print("Model does not exists.")
     return False
  
  api_to_upd: APIConfig = None

  for arg_name in CONFIG_ARGS:

    arg_val: str | dict | int = getattr(args, arg_name)

    if isinstance(arg_val, str) and arg_val == "":
      print(f"Warning: {arg_name} contains an empty string value.")
    elif isinstance(arg_val, dict) and len(arg_val) == 0:
      print(f"Warning: {arg_name} contains zero key-value items.")
    elif isinstance(arg_val, int) and arg_val < 1:
      print(f"Warning: {arg_name} cannot be a zero or negative value.")

    if arg_name == 'model':
       api_to_upd: APIConfig = getattr(catalog, api_to_upd)

    setattr(api_to_upd, arg_name, arg_val)

  catalog.model_api_catalog_list.append(api_to_upd)
  setattr(catalog, api_to_upd.model, api_to_upd)
  UpdateJSON(asdict(api_to_upd))

  if (getattr(catalog, api_to_upd)):
    print("Model API successfully updated!")
  else:
    print("Model API did not update.")
    return False
    
def CatalogChecker(model_name: str) -> APIConfig | Literal[False]:

  if model_name in catalog.model_api_catalog_list:

      # Checks the actual python code file
      provider_metadata = getattr(catalog, model_name, None) 

      return provider_metadata

  elif model_name not in catalog.model_api_catalog_list:

      return False

def CatalogPull(mode: Literal["list", "dict"]) -> list[APIConfig] | dict[str, APIConfig]:
  
  if (mode == "list"):
    return catalog.model_api_catalog_list
  else:
    return catalog.model_api_catalog_dict

if __name__ == "__main__":
  
  ap = argparse.ArgumentParser()
  ap.add_argument("--manage", type=str, choices=["register", "update"])
  args = ap.parse_args()

  if (args.manage == "register"):
     ModelAPIRegister()
  elif (args.manage == "update"):
     ModelAPIUpdate()