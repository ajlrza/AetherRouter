from dataclasses import dataclass, asdict
from typing import Literal, Any
from pathlib import Path
import argparse
import datetime
import os
import orjson

from aether.catalog_hub import catalog
from transformers import DynamicCache


@dataclass(slots=True)
class ModelConfig:
    model: str
    last_update: datetime.datetime | int
    kv_cache_cpu: dict[str, Any]


CONFIG_ARGS: set[str] = {
    "model",
    "last_update",
}

CATALOG_JSON_PATH = Path(__file__).resolve().parent / "catalog.json"


def UpdateJSON(model_api_config: ModelConfig) -> None:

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

    ap.add_argument("--model", dest="model", type=str, required=True)
    ap.add_argument("--last_update", dest="last_update", nargs=nargs, type=int, default=int(datetime.datetime.now().timestamp()))
    ap.add_argument("--window", dest="context_window", nargs=nargs, type=int, default=0)

    return ap

def ModelAPIRegister(remaining_argv: list[str] | None = None) -> None | Literal[False]:
    ap = _build_parser(is_update=False)
    args = ap.parse_args(remaining_argv)

    if args.model in catalog.model_api_catalog_dict:
        print("Model API already exists.")
        return False

    window_val: int | Literal["N/A"] = "N/A" if (not args.context_window or args.context_window < 1) else args.context_window

    config_to_reg = ModelConfig(
        model=None,
        response_path=None,
        last_update=None,
        context_window=None,
    )

    for arg_name in CONFIG_ARGS:
        arg_val = getattr(config_to_reg, arg_name)
        if isinstance(arg_val, str) and arg_val == "":
            print(f"Warning: {arg_name} contains an empty string value.")
        elif isinstance(arg_val, dict) and len(arg_val) == 0:
            print(f"Warning: {arg_name} contains zero key-value items.")
        elif isinstance(arg_val, int) and arg_val < 1:
            print(f"Warning: {arg_name} cannot be a zero or negative value.")

    catalog_dict: list[ModelConfig] = getattr(catalog, "model_api_catalog_list")

    catalog_dict.append(config_to_reg)
    catalog.model_config_catalog_dict[config_to_reg.model] = config_to_reg
    setattr(catalog, config_to_reg.model, config_to_reg)
    UpdateJSON(config_to_reg)

    if getattr(catalog, config_to_reg.model, None):
        print("Model Configuration successfully registered!")
    else:
        print("Model Configuration did not register.")
        return False

    print("Model Configuration successfully registered.")
    return config_to_reg


def ModelAPIUpdate(remaining_argv: list[str] | None = None) -> None | Literal[False]:
    ap = _build_parser(is_update=True)
    args = ap.parse_args(remaining_argv)

    if args.model not in catalog.model_config_api_catalog_dict:
        print("Model does not exist.")
        return False

    config_to_upd: ModelConfig = catalog.model_config_api_catalog_dict[args.model]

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

        setattr(config_to_upd, arg_name, arg_val)

    if args.context_window is not None:
        config_to_upd.context_window = "N/A" if args.context_window < 1 else args.context_window

    catalog.model_api_catalog_dict[config_to_upd.model] = config_to_upd
    setattr(catalog, config_to_upd.model, config_to_upd)
    UpdateJSON(config_to_upd)

    print("Model Configuration successfully updated!")
    return None


def CatalogChecker(model_name: str) -> ModelConfig | Literal[False]:
    if model_name in catalog.model_config_api_catalog_dict:
        return catalog.model_config_api_catalog_dict[model_name]
    return False


def CatalogPull(mode: Literal["list", "dict"]) -> list[ModelConfig] | dict[str, ModelConfig]:
    if mode == "list":
        return catalog.model_config_api_catalog_list
    return catalog.model_config_api_catalog_dict


if __name__ == "__main__":
    main_ap = argparse.ArgumentParser()
    main_ap.add_argument("--manage", type=str, choices=["register", "update"], required=True)
    main_args, remaining = main_ap.parse_known_args()

    if main_args.manage == "register":
        ModelAPIRegister(remaining)
    elif main_args.manage == "update":
        ModelAPIUpdate(remaining)