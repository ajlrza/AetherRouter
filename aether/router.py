from typing import Literal
from types import Any, NoneType

from dataclasses import dataclass
from collections.abc import Callable

import asyncio

from aether import (

    ReadRouterStatus,
    UpdateRouterStatus,

    CatalogChecker
)

STORE_PATH = "/storage/store.json"
ROUTER_STATUSES: set[str] = {"NOT ROUTING", "ROUTING", "ROUTED"}
ROUTER_LAYERS: set[str] = {"NONE", "ENTRY", "CHECK", "BROADCAST", "LOAD", "UPDATE", "API", "RESPONSE"}

@dataclass(slots=True)
class PromptPayload:
    Prompt:                 str
    Metadata:               str
    Key:                    str
    Model:                  str

@dataclass(slots=True)
class RouterStatus:
    Status:                 Literal["NOT ROUTING", "ROUTING", "ROUTED"]
    Layer:                  Literal["ENTRY", "CHECK", "LOAD", "UPDATE", "API", "RESPONSE"]

# ------------------------------------------------------------

def BroadcastMessage(Model: str, tokens_length: int) -> Literal["GOOD", "RISKY"] | Literal[False]:
    
    checked_catalog = CatalogChecker(Model)

    if (checked_catalog is False):
        return False

    if (checked_catalog.context_window < tokens_length):
        return "RISKY"

    return "GOOD"

def BroadcastListener(func: Callable, tokens_length: int):

    return  {
        'OPENAI': func('OPENAI', tokens_length),
        'ANTHROPIC': func('ANTHROPIC', tokens_length), 
        'GOOGLE': func('GOOGLE', tokens_length),
        'MISTRAL': func('MISTRAL', tokens_length),
        'COHERE': func('COHERE', tokens_length),
        'PERPLEXITY': func('PERPLEXITY', tokens_length),
        'OPENROUTER': func('OPENROUTER', tokens_length),
        'GROQ': func('GROQ', tokens_length),
        'TOGETHER': func('TOGETHER', tokens_length),
        'HF': func('HF', tokens_length),
        'DEEPINFRA': func('DEEPINFRA', tokens_length),
        'AZUREOAI': func('AZUREOAI', tokens_length),
        'AWS': func('AWS', tokens_length),
        'VERTEX': func('VERTEX', tokens_length)
    }

def Broadcast(Payload: PromptPayload) -> dict[str, any]:

    sent_broadcast = BroadcastMessage(Payload.Model, len(Payload.Prompt))

    if (sent_broadcast == "RISKY"):
        print("RISKY MODEL")
        return False

    broadcast_response = BroadcastListener()
    
async def Route(key: str = None, model: str = None) -> dict[str, any] | Callable:

    if isinstance(key, NoneType) and isinstance(model, NoneType):
        
        # Let's see which model can handle instead
        await UpdateRouterStatus(layer='BROADCAST')
        return Broadcast

    if (ReadRouterStatus(status='ROUTING') and not ReadRouterStatus(layer='RESPONSE')):
        return False
    elif (ReadRouterStatus(status='ROUTING') and ReadRouterStatus(layer='RESPONSE')):
        await UpdateRouterStatus(status='ROUTED')
    elif (ReadRouterStatus(status='NOT ROUTING') and ReadRouterStatus(status=None, layer=None) not in {"UPDATE", "LOAD", "API"}):
        await UpdateRouterStatus(status='ROUTING')
    
    if isinstance(key, str) and isinstance(model, str):

        await UpdateRouterStatus(layer='CHECK')
        checked_both = CatalogChecker(model)

        try:
            await UpdateRouterStatus(layer='API')
            
            assert isinstance(checked_both, list) == True, "Model configuration does not exist"
            assert all(isinstance(catalog, object) for catalog in checked_both) == True, "Listed catalog is not an object"

            checked_for_api = asyncio.create_task(CallAPI(checked_both[0], checked_both[1]))
            checked: any | None = None 

            if (checked_for_api.done()):
                try:
                    checked = checked_for_api.result()
                except Exception as e:
                    return e

            checked = checked_for_api.result()

            if (checked == 'UP'):

                model_config: APIConfig = 
                called_api = asyncio.create_task(CallAPI(endpoint))

                if (called_api.done()):
                    try:
                        assert isinstance(called_api.result(), dict) == True
                        return called_api.result()
                    except Exception as e:
                        assert e

            elif (checked == 'DOWN'):
                return Broadcast

        except AssertionError as e:
            print(str(e) + ", searching on huggingface... ")

    elif isinstance(key, str) and isinstance(model, types.NoneType):
        
        await UpdateRouterStatus(layer='CHECK')
        checkKey = CatalogCheck(key)

        if checkKey:

            await UpdateRouterStatus(layer='API')
            checked_for_api = asyncio.create_task(CheckAPI(checkKey))
            checked: any | None = None 

            if (checked_for_api.done()):

                try:
                    checked = checked_for_api.result()
                except Exception as e:
                    return e

            checked = checked_for_api.result()

            if (checked == 'UP'):
                called_api = asyncio.create_task(CallAPI(endpoint="https://" + model.lower() + UNIVERSAL_ENDPOINT))
                
                if (called_api.done()):

                    try:
                        assert isinstance(called_api.result(), main_dc.EnginePayload) == True
                        return called_api.result()

                    except Exception as e:
                        return e

            elif (checked == 'DOWN'):
                return Broadcast
            
async def Router(Payload: PromptPayload) -> dict[str, any]:

    # Check for router status first
    status_check_routing = await ReadRouterStatus(layer='ROUTING')
    status_check_routed = await ReadRouterStatus(layer='ROUTED')

    if status_check_routing:
        return False 

    elif status_check_routed:
        await UpdateRouterStatus(status='NOT ROUTING')
    
    RoutedRequest: dict[str, any] | Callable = None

    if (Payload.Prompt):
        RoutedRequest: dict[str, any] | Callable = await Route(Payload.Key or None, Payload.Model or None)

        if isinstance(RoutedRequest, Callable):
            BroadcastedRequest = RoutedRequest(Payload)

        if RoutedRequest == 'DOWN':
            return False