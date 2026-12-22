from dataclasses import dataclass, asdict
from typing import Literal, Any
from pathlib import Path
import argparse
import datetime
import os
import orjson

from aether.catalog_hub import catalog


@dataclass(slots=True)
class APIMetadata:
    context_window: int | Literal["N/A"]
    status: Literal["UP", "DOWN"] = "UP"


@dataclass(slots=True)
class APIConfig:
    base_url: str
    model: str
    response_path: str
    last_update: datetime.datetime | int
    metadata: APIMetadata
    provider_type: Literal["HF", "CLOUD"]
    extra_headers: dict[str, Any]
    request_template: dict[str, Any]
    custom_req_slot: dict[str, Any]
    key_env: str | None = None
    stream_response_path: str | None = None
    auth_prefix: str | None = "Bearer"
    auth_key_name: str = "Authorization"


CONFIG_ARGS: set[str] = {
    "model",
    "base_url",
    "response_path",
    "auth_key_name",
    "last_update",
    "provider_type",
    "extra_headers",
    "request_template",
    "custom_req_slot",
    "key_env",
    "stream_response_path",
    "auth_prefix",
}

CATALOG_JSON_PATH = Path(__file__).resolve().parent / "catalog.json"


def UpdateJSON(model_api_config: APIConfig) -> None:

    dictionified_config = asdict(model_api_config)

    if os.path.exists(CATALOG_JSON_PATH):

        data = None

        with open(CATALOG_JSON_PATH, "r", encoding="utf-8") as file:
            print(f"Catalog JSON opened at {CATALOG_JSON_PATH}")
            data = orjson.load(file)
            
        data.append(dictionified_config)
        print(f"Model API configuration appended at ioaded {CATALOG_JSON_PATH}")

        with open(CATALOG_JSON_PATH, "w", encoding="utf-8") as catalog_json:
            orjson.dump(catalog_json, data, option=orjson.OPT_INDENT_2)
            print(f"Model API configuration successfully updated.")
    else:
        with open(CATALOG_JSON_PATH, 'w', encoding="utf-8") as catalog_json:
            orjson.dump(catalog_json, data, option=orjson.OPT_INDENT_2 )
            print(f"Model API configuration successfully updated.")

def _build_parser(is_update: bool = False) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser()
    nargs = "?" if is_update else None

    ap.add_argument("--url", dest="base_url", nargs=nargs, type=str, required=not is_update)
    ap.add_argument("--model", dest="model", type=str, required=True)
    ap.add_argument("--response_path", dest="response_path", nargs=nargs, type=str, required=not is_update)
    ap.add_argument("--stream_response_path", dest="stream_response_path", nargs=nargs, type=str, default=None)
    ap.add_argument("--auth_key_name", dest="auth_key_name", nargs=nargs, type=str, default="Authorization")
    ap.add_argument("--auth_prefix", dest="auth_prefix", nargs=nargs, type=str, default="Bearer")
    ap.add_argument("--last_update", dest="last_update", nargs=nargs, type=int, default=int(datetime.datetime.now().timestamp()))
    ap.add_argument("--window", dest="context_window", nargs="?", type=int, default=0)
    ap.add_argument("--type", dest="provider_type", nargs=nargs, type=str, choices=["HF", "CLOUD"], required=not is_update)
    ap.add_argument("--metadata", dest="metadata", nargs=nargs, type=orjson.loads, default={})
    ap.add_argument("--extra_headers", dest="extra_headers", nargs=nargs, type=orjson.loads, default={})
    ap.add_argument("--request_template", dest="request_template", nargs=nargs, type=orjson.loads, default={})
    ap.add_argument("--custom_req_slot", dest="custom_req_slot", nargs=nargs, type=orjson.loads, default={})
    ap.add_argument("--key", dest="key_env", nargs=nargs, type=str, default=None)
    ap.add_argument("--output", dest="output", nargs=nargs, type=str, default=str(CATALOG_JSON_PATH))

    return ap

def ModelAPIRegister(remaining_argv: list[str] | None = None) -> None | Literal[False]:
    ap = _build_parser(is_update=False)
    args = ap.parse_args(remaining_argv)

    if args.model in catalog.model_api_catalog_dict:
        print("Model API already exists.")
        return False

    window_val: int | Literal["N/A"] = "N/A" if (not args.context_window or args.context_window < 1) else args.context_window
    status_val: Literal["UP", "DOWN"] = args.metadata.get("status", "UP") if isinstance(args.metadata, dict) else "UP"

    api_to_reg = APIConfig(
        base_url=args.base_url,
        model=args.model,
        response_path=args.response_path,
        last_update=args.last_update,
        metadata=APIMetadata(context_window=window_val, status=status_val),
        provider_type=args.provider_type,
        extra_headers=args.extra_headers,
        request_template=args.request_template,
        custom_req_slot=args.custom_req_slot,
        key_env=args.key_env,
        stream_response_path=args.stream_response_path,
        auth_prefix=args.auth_prefix,
        auth_key_name=args.auth_key_name,
    )

    for arg_name in CONFIG_ARGS:
        arg_val = getattr(api_to_reg, arg_name)
        if isinstance(arg_val, str) and arg_val == "":
            print(f"Warning: {arg_name} contains an empty string value.")
        elif isinstance(arg_val, dict) and len(arg_val) == 0:
            print(f"Warning: {arg_name} contains zero key-value items.")
        elif isinstance(arg_val, int) and arg_val < 1:
            print(f"Warning: {arg_name} cannot be a zero or negative value.")

    catalog_dict: list[APIConfig] = getattr(catalog, "model_api_catalog_list")

    catalog_dict.append(api_to_reg)
    catalog.model_api_catalog_dict[api_to_reg.model] = api_to_reg
    setattr(catalog, api_to_reg.model, api_to_reg)
    UpdateJSON(api_to_reg)

    if getattr(catalog, api_to_reg.model, None):
        print("Model API successfully registered!")
    else:
        print("Model API did not register.")
        return False

    print("Model API successfully registered.")
    return api_to_reg


def ModelAPIUpdate(remaining_argv: list[str] | None = None) -> None | Literal[False]:
    ap = _build_parser(is_update=True)
    args = ap.parse_args(remaining_argv)

    if args.model not in catalog.model_api_catalog_dict:
        print("Model does not exist.")
        return False

    api_to_upd: APIConfig = catalog.model_api_catalog_dict[args.model]

    for arg_name in CONFIG_ARGS:

        arg_val: str | orjson.loads | int | None = getattr(args, arg_name, None)

        if arg_val is None:
            continue
        elif isinstance(arg_val, str) and arg_val == "":
            print(f"Warning: {arg_name} contains an empty string value.")
            return False
        elif isinstance(arg_val, dict) and len(arg_val) == 0:
            print(f"Warning: {arg_name} contains zero key-value items.")
            return False
        elif isinstance(arg_val, int) and arg_val < 1:
            print(f"Warning: {arg_name} cannot be a zero or negative value.")
            return False

        setattr(api_to_upd, arg_name, arg_val)

    if args.context_window is not None:
        api_to_upd.metadata.context_window = "N/A" if args.context_window < 1 else args.context_window

    catalog.model_api_catalog_dict[api_to_upd.model] = api_to_upd
    setattr(catalog, api_to_upd.model, api_to_upd)
    UpdateJSON(api_to_upd)

    print("Model API successfully updated!")
    return None


def CatalogChecker(model_name: str) -> APIConfig | Literal[False]:
    if model_name in catalog.model_api_catalog_dict:
        return catalog.model_api_catalog_dict[model_name]
    return False


def CatalogPull(mode: Literal["list", "dict"]) -> list[APIConfig] | dict[str, APIConfig]:
    if mode == "list":
        return catalog.model_api_catalog_list
    return catalog.model_api_catalog_dict


if __name__ == "__main__":
    main_ap = argparse.ArgumentParser()
    main_ap.add_argument("--manage", type=str, choices=["register", "update"], required=True)
    main_args, remaining = main_ap.parse_known_args()

    if main_args.manage == "register":
        ModelAPIRegister(remaining)
    elif main_args.manage == "update":
        ModelAPIUpdate(remaining)