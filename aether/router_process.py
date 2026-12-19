from typing import Literal

import requests, base64

from aether import (
    CatalogChecker,
    APIConfig,
    PromptPayload,
    UpdateRouterStatus,
)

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

        await UpdateRouterStatus(layer='API')

        response = requests.get(
                url=config.base_url, 
                headers=config.auth_header,
                payload=payload,
                timeout=5,
            )

        data: dict[str, any] = response.json()

        if data.status_code == 200:

            await UpdateRouterStatus(layer='RESPONSE')

            encoded_content = data["content"]
            decoded_content = base64.b64decode(encoded_content).decode("utf-8")
            
            return decoded_content
            
    except Exception as e:
        print(e)

def FallbackCall(token_length: int):
    pass

def ConfigAsk(token_length: int):



    pass