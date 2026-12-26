from typing import Literal
from types import NoneType

from dataclasses import dataclass
from collections.abc import Callable

import datetime

from gateway_process import (
    BroadcastConfigReply,
    GPUStat,
    LoadModel,
    Fallback,
)

from catalog_manager import (
    ModelConfig,
    CatalogPull
)

STORE_PATH = "/storage/store.json"

@dataclass(slots=True)
class PromptPayload:
    Payload:                dict[str, any]
    Metadata:               dict[str, any]
    Model:                  str 

# ------------------------------------------------------------

#WIP
def Broadcast(fallback: Callable, tokens_length: int = None) -> dict[str, BroadcastConfigReply]:

    """
        Function to pass in broadcast can be anything as long as 
        it works with the passed token length and evaluates against
        it. Broadcast is model-agnostic, so no model name is passed
        here. Callable could return Broadcast___Reply depending on
        the func's purpose.

    """

    in_mem_catalog: list[ModelConfig] = CatalogPull(mode="list")

    if (len(in_mem_catalog) == 0):
        print("No model configs are listed yet, please register a model API config first.")
        return

    if (tokens_length is None):

        broadcast_response = {
            config.model: fallback(
                config,
                )
                for config in in_mem_catalog
            }
        
        return broadcast_response

    elif (tokens_length is not None):

        broadcast_response = {
            config.model: fallback(
                config,
                tokens_length
                )
                for config in in_mem_catalog
            }
        
        return broadcast_response

    
async def Route(model: str = None, payload: PromptPayload = None) -> dict[str | Literal["error"], any] | Callable:

    in_mem_catalog: dict[str, ModelConfig] = CatalogPull(mode="dict")

    if isinstance(model, NoneType):
        broadcast_response: dict[str, BroadcastConfigReply] = Broadcast(Fallback, payload.Payload)

        for model, config in broadcast_response.items():

            if config.reply == "NOT GOOD" and config.why == "WINDOW":
              fallback_route = Fallback(payload)

            elif config.reply == "GOOD":
                return LoadModel

        return broadcast_response

async def Router(model: str, payload: dict[str, any]) -> dict[str | Literal["error"], any]:

    if (len(payload.items()) == 0):
        print("Empty payload object.")
        return {"error": "Empty payload object."}

    wrapped_payload = PromptPayload(
        Payload=payload,
        Metadata={'Datetime': datetime.datetime},
        Model=model
    )

    RoutedRequest: dict[str, any] | Callable = None

    RoutedRequest: dict[str, any] | Callable = await Route(
        payload.Model or None, 
        payload
    )

    if isinstance(RoutedRequest, Callable):
        broadcasted_response = RoutedRequest(wrapped_payload)
        return broadcasted_response
    else:
        return RoutedRequest