from typing import Literal

from dataclasses import dataclass

import torch

from multiprocessing import Pool

from transformers import AutoTokenizer, GenerationConfig

import catalog
from catalog_manager import ModelConfig

from router import PromptPayload

@dataclass(slots=True)
class BroadcastModelReply:
    reply: str

@dataclass(slots=True)
class BroadcastConfigReply:
    reply: Literal["GOOD", "RISKY", "NOT GOOD"]

@dataclass(slots=True)
class GPUStat:
    router_gpu_util: int

@dataclass(slots=True)
class GPUSumm:
    mean_router_gpu_util: int 
    max_router_gpu_util: int

gpu_devices: dict[str, GPUStat] = {}
gpu_util_sum: GPUSumm = GPUSumm(
    mean_router_gpu_util=0, 
    max_router_gpu_util=0
)

# ------------------------------------------------------------

def _memory_cleaner(to_clean: list) -> None:

    if len(to_clean) > 1:
        for object in to_clean:
            del object

    del to_clean[0]

    torch.cuda.empty_cache()

    return

def _gpu_manage(prev_gpu_summ: GPUSumm, gpu_summ: GPUSumm):

    if (prev_gpu_summ.mean_router_gpu_util < gpu_summ.mean_router_gpu_util):
        pass
        
    elif (prev_gpu_summ.max_router_gpu_util < gpu_summ.max_router_gpu_util):
        pass


def _gpu_check(config: ModelConfig):

    global GPUSumm
    prev_gpu_summ = GPUSumm

    gpu_mem_utils = []

    for i in range(torch.cuda.device_count()):

        device_name: str = torch.cuda.get_device_name(i)

        if (device_name not in gpu_devices):

            gpu_devices[device_name] = GPUStat(
                mean_router_gpu_util=0,
                max_router_gpu_util=0
            )

        free_mem, total_mem = torch.cuda.mem_get_info(i)
        used_mem: int = total_mem - free_mem

        allocated: int = torch.cuda.memory_allocated(i)
        reserved: int = torch.cuda.memory_reserved(i)

        gpu_devices[device_name].
        

        gpu_mem_utils.append(used_mem)

    util_stat.max_router_gpu_util = max(gpu_mem_utils)
    util_stat.mean_router_gpu_util = sum(gpu_mem_utils) / len(gpu_mem_utils)
    _gpu_manage(prev_util_stat, util_stat)

async def LoadModel(config: ModelConfig, payload: PromptPayload) -> tuple[PreTrainedModel, TokenizerBackend] | dict[str | Literal["error"], any] | None:

    gpu_util = _gpu_check(config, )

    if (config.model in catalog.model_config_catalog_dict):
        print("Model is already in memory")
        return

   # Check current CPU RAM first & GPU VRAM b4 allowing a load
    
    model = AutoModel.from_pretrained(config.model)
    tokenizer = AutoModel.from_pretrained(config.model)

    return (model, tokenizer)

def Fallback(config: ModelConfig, prompt: PromptPayload) -> BroadcastConfigReply:

    max_new_tokens = None
    input_tokens = None

    try:
        gen_config = GenerationConfig.from_pretrained(config.model)
        max_new_tokens = gen_config.max_new_tokens or None

        if (max_new_tokens is None):
            tokenizer = AutoTokenizer.from_pretrained(config.model)
            input_tokens = tokenizer.apply_chat_template(
                messages=prompt.Payload,
                tokenize=True,
                add_generation_prompt=True,
                return_dict=False
            )

    except OSError:

        tokenizer = AutoTokenizer.from_pretrained(config.model)
        input_tokens = tokenizer.apply_chat_template(
            messages=prompt.Payload,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=False
        )

    window_ratio = ((input_tokens or 0) + (max_new_tokens or 0)) / config.context_window
    print(f"Context window: {config.context_window}, Output budget: {max_new_tokens if max_new_tokens else input_tokens}")
            
    if window_ratio < 0.50:
        return BroadcastConfigReply(reply="GOOD")
    elif window_ratio < 0.75 and window_ratio > 0.50:
        return BroadcastConfigReply(reply="RISKY")
    elif window_ratio > 0.75:
        return BroadcastConfigReply(reply="NOT GOOD")


def Batch(config: ModelConfig, prompt: list[PromptPayload]):

    with Pool as p:
