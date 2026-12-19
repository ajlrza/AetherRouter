from typing import Literal
from types import Any, NoneType

from dataclasses import dataclass
from collections.abc import Callable

import asyncio

from aether import (

    APIConfig,

    ReadRouterStatus,
    UpdateRouterStatus,

    CatalogChecker,
    CatalogPull,

    FallbackCall,
    ConfigAsk,
)

STORE_PATH = "/storage/store.json"

@dataclass(slots=True)
class PromptPayload:
    Prompt:                 str
    Metadata:               str
    Key:                    str
    Model:                  str

@dataclass(slots=True)
class BroadcastModelReply:
    prompt_reply: str

@dataclass(slots=True)
class BroadcastConfigReply:
    config_reply: Literal["GOOD", "RISKY", "NOT GOOD"]

# ------------------------------------------------------------

#WIP
def Broadcast(func: Callable, tokens_length: int):

    in_mem_catalog: list[APIConfig] = CatalogPull()
    broadcast_reply: BroadcastModelReply | BroadcastConfigReply = None

    if (len(in_mem_catalog) == 0):
        print("No model API configs are listed yet, please register a model API config first.")
        return

    if (func == FallbackCall):

        BroadcastPrepare: dict[str, str] = {
            config.model: func(
                config.custom_req_slot if config.custom_req_slot else config.base_url,
                tokens_length
                )
                for config in in_mem_catalog
            }

    elif (func == ConfigAsk):

        BroadcastPrepare: dict[str, BroadcastConfigReply] = {
            config.model: func(
                config.model,
                tokens_length
                )
                for config in in_mem_catalog
            }        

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
    
async def Route(key: str = None, model: str = None) -> dict[str, any] | Callable:

    if isinstance(key, NoneType) and isinstance(model, NoneType):
        
        # Let's see which model can handle instead
        return Broadcast
    
async def Router(Payload: PromptPayload) -> dict[str, any]:

    RoutedRequest: dict[str, any] | Callable = None

    if (Payload.Prompt):
        RoutedRequest: dict[str, any] | Callable = await Route(Payload.Key or None, Payload.Model or None)

        if isinstance(RoutedRequest, Callable):
            BroadcastedRequest = RoutedRequest(Payload)

        if RoutedRequest == 'DOWN':
            return False