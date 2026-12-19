from typing import Literal

import requests, base64, math

from dataclasses import dataclass

from aether import (
    
    CatalogChecker,
    CatalogPull,

    APIConfig,
    PromptPayload,
)


@dataclass(slots=True)
class BroadcastModelReply:
    reply: str

@dataclass(slots=True)
class BroadcastConfigReply:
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

async def CallAPI(config: APIConfig, payload: PromptPayload) -> dict[str, any]:

    try:

        response = requests.get(
                url=config.base_url, 
                headers=config.auth_header,
                payload=payload,
                timeout=5,
            )

        data: dict[str, any] = response.json()

        if data.status_code == 200:

            encoded_content = data["content"]
            decoded_content = base64.b64decode(encoded_content).decode("utf-8")
            
            return decoded_content
            
    except Exception as e:
        print(e)

def FallbackCall(config: APIConfig, token_length: int) -> BroadcastConfigReply:

    if (token_length > config.context_window):
        return BroadcastConfigReply(reply="NOT GOOD")

    window_diff: int = token_length - config.context_window
    window_portion: float = token_length / window_portion

    if (window_portion < 0.50):
        return BroadcastConfigReply(reply="GOOD")
    elif (window_portion >= 0.50 and window_portion < 0.75):
        return BroadcastConfigReply(reply="RISKY")
    elif (window_portion > 0.75):
        return BroadcastConfigReply(reply="NOT GOOD")

def ConfigAsk(token_length: int):
    pass