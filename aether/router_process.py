from typing import Literal

import requests, base64

from requests.exceptions import HTTPError

from dataclasses import dataclass

from transformers import AutoTokenizer, GenerationConfig

from aether.catalog_hub.catalog_manager import (
    
    CatalogChecker,
    APIConfig,
)

from aether.router import PromptPayload

@dataclass(slots=True)
class BroadcastModelReply:
    reply: str

@dataclass(slots=True)
class BroadcastConfigReply:
    reply: Literal["GOOD", "RISKY", "NOT GOOD"]

# ------------------------------------------------------------

def _memory_cleaner(to_clean: list) -> None:

    if len(to_clean) > 1:
        for object in to_clean:
            del object

    del to_clean[0]

    torch.cuda.empty_cache()

    for i in range(torch.cuda.device_count()):

        device_name: str = torch.cuda.get_device_name(i)
        free_mem, total_mem = torch.cuda.mem_get_info(i)

        used_mem: int = total_mem - free_mem
        allocated: int = torch.cuda.memory_allocated(i)

        reserved: int = torch.cuda.memory_reserved(i)
        to_gb: float = lambda b: b / (1024 ** 3)
        
        print(f"GPU {i}: {device_name}")
        print(f"Memory Used : {to_gb(used_mem):.2f} GB / {to_gb(total_mem):.2f} GB")
        print(f"Memory Allocated   : {to_gb(allocated):.2f} GB")
        print(f"Memory Reserved    : {to_gb(reserved):.2f} GB\n")

    return

async def CheckConfig(model: str = None) -> Literal['UP', 'DOWN']:

    # Checks the actual python code file
    config = CatalogChecker(model)

    if config.metadata.last_update  > 365:
        print("Potentially depracated AI API and Model, use at own risk.")

    if (config.metadata.status == 'DOWN'):
        return 'DOWN'
    
    return 'UP'

async def CallAPI(config: APIConfig, payload: PromptPayload) -> dict[str | Literal["error"], any]:

    try:

        response = requests.post(
                url=config.base_url, 
                headers=config.auth_header,
                json=payload.Prompt,
                timeout=5,
            )
        response.raise_for_status()

        data: dict[str, any] = response.json()

        if data.status_code == 200:

            encoded_content = data["content"]
            decoded_content = base64.b64decode(encoded_content).decode("utf-8")
            
            return decoded_content
            
    except HTTPError as err:

        try:
            code = err.response.status_code
            return {"error": code}
        except Exception as e:
            return {"error": f"{e}"}

def FallbackCall(config: APIConfig, prompt: PromptPayload) -> BroadcastConfigReply:

    max_new_tokens = None
    input_tokens = None

    try:
        gen_config = GenerationConfig.from_pretrained(config.model)
        max_new_tokens = gen_config.max_new_tokens or None

        if (max_new_tokens is None):
            tokenizer = AutoTokenizer.from_pretrained(config.model)
            input_tokens = tokenizer.apply_chat_template(
                messages=prompt.Payload,
                tokenize=True,
                add_generation_prompt=True,
                return_dict=False
            )

    except OSError:

        tokenizer = AutoTokenizer.from_pretrained(config.model)
        input_tokens = tokenizer.apply_chat_template(
            messages=prompt.Payload,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=False
        )

    window_ratio = ((input_tokens or 0) + (max_new_tokens or 0)) / config.metadata.context_window
    print(f"Context window: {config.metadata.context_window}, Output budget: {max_new_tokens if max_new_tokens else input_tokens}")
            
    if window_ratio < 0.50:
        return BroadcastConfigReply(why="WINDOW", reply="GOOD")
    elif window_ratio < 0.75:
        return BroadcastConfigReply(why="WINDOW", reply="RISKY")
    else:
        return BroadcastConfigReply(why="WINDOW", reply="NOT GOOD")
