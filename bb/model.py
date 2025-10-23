import random
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    BitsAndBytesConfig,
    set_seed,
    StopStringCriteria,
    StoppingCriteriaList,
)


class Model:
    def __init__(self):
        name = "float-trip/qwen-3-14b-drama"

        quantization_config = BitsAndBytesConfig(load_in_8bit=True)

        self.tokenizer = AutoTokenizer.from_pretrained(name)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        self.model = AutoModelForCausalLM.from_pretrained(
            name,
            quantization_config=quantization_config,
            torch_dtype=torch.bfloat16,
            attn_implementation="sdpa",
            device_map="auto",
        )

        self.stops = StoppingCriteriaList([StopStringCriteria(self.tokenizer, ["\n\n"])])

    def generate(self, prompt: str, stop_at_newline_pair: bool = True):
        seed = random.randint(0, 100000)
        set_seed(seed)

        print("________")
        print(prompt)
        print("________")
        encoded = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)

        gen_tokens = self.model.generate(
            **encoded,
            pad_token_id=self.tokenizer.pad_token_id,
            do_sample=True,
            temperature=0.90,
            use_cache=True,
            max_new_tokens=512,
            top_p=0.9,
            stopping_criteria=self.stops if stop_at_newline_pair else None,
        )

        # this is a more robust way to get only the generated text.
        # slicing the string by prompt length is brittle and can fail with
        # tokenizers that add special tokens at the start.
        prompt_token_len = encoded.input_ids.shape[1]
        new_tokens = gen_tokens[0, prompt_token_len:]
        gen_text = self.tokenizer.decode(new_tokens, skip_special_tokens=True)

        # no cap this filename is based
        with open("/data/logs/bussyboy.txt", "a") as f:
            f.write(f"Prompt:\n{prompt}\n")
            f.write(f"Seed:\n{seed}\n")
            f.write(f"Generation:\n{gen_text}\n---\n")

        return gen_text
