from typing import Literal
from types import Any, NoneType

from dataclasses import dataclass
from collections.abc import Callable

import asyncio

from aether import (

    APIConfig,

    CallAPI,

    CatalogChecker,
    CatalogPull,

    FallbackCall,
==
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
def Broadcast(fallback_func: Callable, tokens_length: int = None):

    """
        Function to pass in broadcast can be anything as long as 
        it works with the passed token length and evaluates against
        it. Broadcast is model-agnostic, so no model name is passed
        here. Callable could return Broadcast__Reply depending on
        the func's purpose.

    """

    in_mem_catalog: list[APIConfig] = CatalogPull(mode="list")

    if (len(in_mem_catalog) == 0):
        print("No model API configs are listed yet, please register a model API config first.")
        return

    if (tokens_length is None):

        broadcast_reply = {
            config.model: fallback_func(
                config,
                )
                for config in in_mem_catalog
            }
        
        return broadcast_reply

    elif (tokens_length is not None):

        broadcast_reply = {
            config.model: fallback_func(
                config,
                tokens_length
                )
                for config in in_mem_catalog
            }
        
        return broadcast_reply

    
async def Route(key: str = None, model: str = None, payload: PromptPayload = None) -> dict[str, any] | Callable:

    if isinstance(key, NoneType) and isinstance(model, NoneType):
        broadcast_reply = Broadcast(FallbackCall, payload.Prompt)

    elif isinstance(key, str) and isinstance(model, str) and isinstance(payload, PromptPayload):
        in_mem_catalog: dict[str, APIConfig] = CatalogPull(mode="dict")

        if (model in in_mem_catalog.keys()):
            response = await CallAPI(in_mem_catalog[model], payload)
            return response

async def Router(Payload: PromptPayload) -> dict[str, any]:

    RoutedRequest: dict[str, any] | Callable = None

    if (Payload.Prompt):
        RoutedRequest: dict[str, any] | Callable = await Route(Payload.Key or None, Payload.Model or None)

        if isinstance(RoutedRequest, Callable):
            BroadcastedRequest = RoutedRequest(Payload)

        if RoutedRequest == 'DOWN':
            return False