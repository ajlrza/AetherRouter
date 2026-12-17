import typing, types

from dataclasses import dataclass
from collections.abc import Callable

import orjson, asyncio
import requests, base64, os

import aether.storage.catalog_manager as catalog_manager

STORE_PATH = "/storage/store.json"
ROUTER_STATUSES: set[str] = {"NOT ROUTING", "ROUTING", "ROUTED"}
ROUTER_LAYERS: set[str] = {"NONE", "ENTRY", "CHECK", "BROADCAST", "LOAD", "UPDATE", "API", "RESPONSE"}

lock = asyncio.Lock()
queue: asyncio.Queue = asyncio.Queue()

@dataclass(slots=True)
class PromptPayload:
    Prompt:                 str
    Metadata:               str
    Key:                    str
    Model:                  str

@dataclass(slots=True)
class RouterStatus:
    Status:                 typing.Literal["NOT ROUTING", "ROUTING", "ROUTED"]
    Layer:                  typing.Literal["ENTRY", "CHECK", "LOAD", "UPDATE", "API", "RESPONSE"]

@dataclass(slots=True)
class BroadcastReply:
    Status:                 typing.Literal["GOOD", "RISKY"]
    Model:                  str


# ------------------------------------------------------------

def BroadcastMessage(Model: str, tokens_length: int) -> BroadcastReply:
    
    checked_catalog = CatalogCheck.__contains__(Model)
    reply: BroadcastReply = BroadcastReply()

    if (not checked_catalog):
        return False

    if (checked_catalog.context_window < tokens_length):
        return "RISKY"

    return "POTENTIAL"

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

def Broadcast(Payload: PromptPayload) -> dict[str, any] | bool:

    sent_broadcast: typing.Literal['RISKY', 'POTENTIAL', False] = BroadcastMessage(Payload.Model, token_length)

    if (sent_broadcast == "RISKY" or not sent_broadcast):
        return False
    
async def Route(key: str = None, model: str = None) -> dict[str, any] | types.Callable:

    if isinstance(key, types.NoneType) and isinstance(model, types.NoneType):
        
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
        checkBoth = CatalogCheck(model)

        try:
            await UpdateRouterStatus(layer='API')
            
            assert isinstance(checkBoth, list) == True, "Model configuration does not exist"
            assert all(isinstance(catalog, object) for catalog in checkBoth) == True, "Listed catalog is not an object"

            checked_for_api = asyncio.create_task(CheckAPI(checkBoth[0], checkBoth[1]))
            checked: any | None = None 

            if (checked_for_api.done()):
                try:
                    checked = checked_for_api.result()
                except Exception as e:
                    return e

            checked = checked_for_api.result()

            if (checked == 'UP'):

                model_config: APIConfig = 
                called_api = asyncio.create_task(CallAPI(endpoint=))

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
            
async def Router(Payload: dict[str, any]) -> dict[str, any]:

    # Check for router status first
    status_check_routing = await ReadRouterStatus(layer='ROUTING')
    status_check_routed = await ReadRouterStatus(layer='ROUTED')

    if status_check_routing:
        return False 

    elif status_check_routed:
        await UpdateRouterStatus(status='NOT ROUTING')
    
    RoutedRequest: dict[str, any] | types.Callable = None

    if (Payload.Prompt):
        RoutedRequest: dict[str, any] | types.Callable = await Route(Payload.Key or None, Payload.Model or None)

        if isinstance(RoutedRequest, types.Callable):
            BroadcastedRequest = RoutedRequest(Payload)

        if RoutedRequest == 'DOWN':
            return False