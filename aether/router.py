from typing import Literal
from types import NoneType

from dataclasses import dataclass
from collections.abc import Callable

import datetime

from aether.router_process import (
    BroadcastConfigReply,
    CallAPI,
    FallbackCall,
)

from aether.catalog_hub.catalog_manager import (
    APIConfig,
    CatalogPull
)

STORE_PATH = "/storage/store.json"

@dataclass(slots=True)
class PromptPayload:
    Payload:                dict[str, any]
    Metadata:               dict[str, any]
    Key:                    str | NoneType
    Model:                  str 

# ------------------------------------------------------------

def ErrorPrinter(api_response: dict[str, any]) -> None:

    if ("error" in api_response.keys()):

        print("Check errors for possibly necessity of API config update.")
        print(api_response)

        if api_response["error"] == 401:
            print("Invalid API key.")
        elif api_response["error"] == 429:
            print("Rate limit hit. Slow down!")

#WIP
def Broadcast(fallback_func: Callable, tokens_length: int = None) -> dict[str, BroadcastConfigReply]:

    """
        Function to pass in broadcast can be anything as long as 
        it works with the passed token length and evaluates against
        it. Broadcast is model-agnostic, so no model name is passed
        here. Callable could return Broadcast___Reply depending on
        the func's purpose.

    """

    in_mem_catalog: list[APIConfig] = CatalogPull(mode="list")

    if (len(in_mem_catalog) == 0):
        print("No model API configs are listed yet, please register a model API config first.")
        return

    if (tokens_length is None):

        broadcast_response = {
            config.model: fallback_func(
                config,
                )
                for config in in_mem_catalog
            }
        
        return broadcast_response

    elif (tokens_length is not None):

        broadcast_response = {
            config.model: fallback_func(
                config,
                tokens_length
                )
                for config in in_mem_catalog
            }
        
        return broadcast_response

    
async def Route(key: str = None, model: str = None, payload: PromptPayload = None) -> dict[str | Literal["error"], any] | Callable:

    in_mem_catalog: dict[str, APIConfig] = CatalogPull(mode="dict")

    if isinstance(key, NoneType) and isinstance(model, NoneType):
        broadcast_response: dict[str, BroadcastConfigReply] = Broadcast(FallbackCall, payload.Prompt)

        for model, config in broadcast_response.items():

            if config.reply == "NOT GOOD" and config.why == "STATUS":
                # Try if the API status is working now.
                api_response = await CallAPI(in_mem_catalog[model], payload)

                ErrorPrinter(api_response)

                if api_response["error"] >= 500:
                    print(f"Server error ({api_response["error"]}). Try again later.")
                    in_mem_catalog[model].metadata.status = "DOWN"

            elif config.reply == "GOOD":
                return CallAPI

        return broadcast_response

    elif isinstance(key, str) and isinstance(model, str) and isinstance(payload, PromptPayload):

        if (model in in_mem_catalog.keys()):

            if (in_mem_catalog[model].metadata.status == "DOWN"):
                return {"error": f"{model} is down, either API or the Model."}

            api_response = await CallAPI(in_mem_catalog[model], payload)

            if ("error" in api_response.keys()):

                ErrorPrinter(api_response)

                if api_response["error"] >= 500:
                    print(f"Server error ({api_response["error"]}). Try again later.")
                    in_mem_catalog[model].metadata.status = "DOWN"
                
            return api_response

async def Router(Payload: dict[str, any], Model: str, Key: str = None) -> dict[str | Literal["error"], any]:

    payload = PromptPayload(
        Payload=Payload,
        Metadata={'Datetime': datetime.datetime},
        Key=Key,
        Model=Model
    )

    RoutedRequest: dict[str, any] | Callable = None

    if (len(payload.Payload.items()) == 0):
        print("Empty payload object.")
        return {"error": "Empty payload object."}

    RoutedRequest: dict[str, any] | Callable = await Route(
        payload.Key or None, 
        payload.Model or None, 
        payload
    )

    if isinstance(RoutedRequest, Callable):
        broadcasted_response = RoutedRequest(Payload)
        return broadcasted_response
    else:
        return RoutedRequest