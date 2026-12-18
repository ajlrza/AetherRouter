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

@dataclass(slots=True)
class PromptPayload:
    Prompt:                 str
    Metadata:               str
    Key:                    str
    Model:                  str

# ------------------------------------------------------------

#WIP
def Broadcast(func: Callable, tokens_length: int):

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
        await UpdateRouterStatus(layer='BROADCAST')
        return Broadcast
    
            
async def Router(Payload: PromptPayload) -> dict[str, any]:

    RoutedRequest: dict[str, any] | Callable = None

    if (Payload.Prompt):
        RoutedRequest: dict[str, any] | Callable = await Route(Payload.Key or None, Payload.Model or None)

        if isinstance(RoutedRequest, Callable):
            BroadcastedRequest = RoutedRequest(Payload)

        if RoutedRequest == 'DOWN':
            return False