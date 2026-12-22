from typing import Literal

import requests, base64

from requests.exceptions import HTTPError

from dataclasses import dataclass

from transformers import AutoTokenizer, GenerationConfig

from aether.catalog_hub.catalog_manager import (
    
    CatalogChecker,
    CatalogPull,
    APIConfig,
)

from aether.router import PromptPayload

@dataclass(slots=True)
class BroadcastModelReply:
    reply: str

@dataclass(slots=True)
class BroadcastConfigReply:
    why: Literal["WINDOW", "STATUS"]
    reply: Literal["GOOD", "RISKY", "NOT GOOD"]

# ------------------------------------------------------------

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

    if (config.metadata.provider_type == "CLOUD"):
        if config.metadata.status == "UP":
            return BroadcastConfigReply(why="STATUS", reply="GOOD")
        elif config.metadata.status == "DOWN":
            return BroadcastConfigReply(why="STATUS", reply="GOOD")

    elif (config.metadata.provider_type == "HF"):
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
        
