from typing import Literal

import requests, base64

from requests.exceptions import HTTPError

from dataclasses import dataclass

from transformers import AutoTokenizer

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

def FallbackCall(config: APIConfig, token_length: int = None) -> BroadcastConfigReply:

    if (config.metadata.provider_type == "CLOUD"):
        if config.metadata.status == "UP":
            return BroadcastConfigReply(why="STATUS", reply="GOOD")
        elif config.metadata.status == "DOWN":
            return BroadcastConfigReply(why="STATUS", reply="GOOD")

    elif (config.metadata.provider_type == "HF"):
        tokenizer = AutoTokenizer.from_pretrained(config.model)
        #WIP
            
    if (token_length is not None and token_length > config.metadata.context_window):
        return BroadcastConfigReply(why="WINDOW", reply="NOT GOOD")

    window_diff: int = token_length - config.metadata.context_window
    window_portion: float = token_length / window_portion

    if (window_portion < 0.50):
        return BroadcastConfigReply(why="WINDOW", reply="GOOD")
    elif (window_portion >= 0.50 and window_portion < 0.75):
        return BroadcastConfigReply(why="WINDOW", reply="RISKY")
    elif (window_portion > 0.75):
        return BroadcastConfigReply(why="WINDOW", reply="NOT GOOD")