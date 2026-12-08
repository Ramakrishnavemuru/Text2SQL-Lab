import logging
import json
import threading
import time
from contextlib import nullcontext
from pathlib import Path
from app import config
from app.services.sql_service import clean_sql, validate_sql

log = logging.getLogger(__name__)

class ModelUnavailable(RuntimeError):
    pass

def load_adapter_tokenizer():
    from transformers import AutoTokenizer
    tokenizer_kwargs = {'cache_dir': config.HF_CACHE_DIR}
    tokenizer_config_path = config.ADAPTER / 'tokenizer_config.json'
    if tokenizer_config_path.is_file():
        tokenizer_config = json.loads(tokenizer_config_path.read_text())
        if isinstance(tokenizer_config.get('extra_special_tokens'), list):
            # Older exports used a list here; current Transformers expects a
            # name-to-token mapping. The tokens remain in tokenizer.json.
            tokenizer_kwargs['extra_special_tokens'] = {}
    return AutoTokenizer.from_pretrained(str(config.ADAPTER), **tokenizer_kwargs)

class ModelService:
    def __init__(self):
        self._lock = threading.RLock()
        self._model = None
        self._tokenizer = None
        self.status = 'unloaded'
        self.error = None
        self.device = 'unknown'
        self.quantization = 'none'
        self.dtype = 'unknown'

    @property
    def adapter_available(self):
        return (config.ADAPTER / 'adapter_config.json').is_file() and (config.ADAPTER / 'adapter_model.safetensors').is_file()

    def info(self):
        return {'base_model': config.BASE_MODEL, 'adapter_path': str(config.ADAPTER), 'adapter_available': self.adapter_available,
                'status': self.status, 'error': self.error, 'device': self.device, 'quantization': self.quantization,
                'dtype': self.dtype,
                'max_new_tokens': config.MAX_NEW_TOKENS}

    def _load(self):
        if self._model is not None:
            return
        if not self.adapter_available:
            self.status = 'error'
            self.error = f'LoRA adapter files are missing from {config.ADAPTER}'
            raise ModelUnavailable(self.error)
        self.status = 'loading'
        try:
            import torch
            from transformers import AutoModelForCausalLM, BitsAndBytesConfig
            from peft import PeftModel
            if config.DEVICE not in ('auto', 'cpu', 'cuda'):
                raise ModelUnavailable('TEXT2SQL_DEVICE must be auto, cpu, or cuda.')
            if config.QUANTIZATION not in ('auto', '4bit', 'none'):
                raise ModelUnavailable('TEXT2SQL_QUANTIZATION must be auto, 4bit, or none.')
            cuda = torch.cuda.is_available()
            if config.DEVICE == 'cuda' and not cuda:
                raise ModelUnavailable('CUDA was requested but is unavailable.')
            use_cuda = cuda and config.DEVICE != 'cpu'
            self.device = 'cuda' if use_cuda else 'cpu'
            use_4bit = use_cuda and config.QUANTIZATION in ('auto', '4bit')
            if use_4bit:
                try:
                    import bitsandbytes  # noqa: F401
                except ImportError:
                    if config.QUANTIZATION == '4bit':
                        raise ModelUnavailable('bitsandbytes is required for explicit 4-bit inference.')
                    use_4bit = False
                    log.warning('bitsandbytes unavailable; loading full-precision CUDA model')
            if config.QUANTIZATION == '4bit' and not use_cuda:
                raise ModelUnavailable('4-bit bitsandbytes inference requires CUDA; use TEXT2SQL_QUANTIZATION=none on CPU.')
            if config.CPU_DTYPE not in ('float16', 'float32'):
                raise ModelUnavailable('TEXT2SQL_CPU_DTYPE must be float16 or float32.')
            dtype = (torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16) if use_cuda else getattr(torch, config.CPU_DTYPE)
            self.dtype = str(dtype).removeprefix('torch.')
            kwargs = {'dtype': dtype, 'cache_dir': config.HF_CACHE_DIR, 'low_cpu_mem_usage': True}
            if use_4bit:
                kwargs['quantization_config'] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=dtype, bnb_4bit_use_double_quant=True)
                kwargs['device_map'] = 'auto'
                self.quantization = '4bit NF4'
            tokenizer = load_adapter_tokenizer()
            base = AutoModelForCausalLM.from_pretrained(config.BASE_MODEL, **kwargs)
            if not use_4bit:
                base.to(self.device)
            model = PeftModel.from_pretrained(base, str(config.ADAPTER), is_trainable=False)
            model.eval()
            self._tokenizer, self._model = tokenizer, model
            self.status, self.error = 'ready', None
        except Exception as exc:
            self.status, self.error = 'error', str(exc)
            log.exception('Model loading failed')
            if 'out of memory' in str(exc).lower():
                raise ModelUnavailable('Insufficient RAM or VRAM to load the model. Try CPU or close other applications.') from exc
            raise ModelUnavailable(f'Model unavailable: {exc}') from exc

    def load_guarded(self):
        with self._lock:
            self._load()

    def generate(self, question: str, schema: str, mode: str) -> dict:
        if mode not in ('base', 'finetuned'):
            raise ValueError('model_type must be base or finetuned')
        with self._lock:
            self._load()
            import torch
            messages = [{'role': 'system', 'content': config.SYSTEM_PROMPT},
                        {'role': 'user', 'content': f'Database schema:\n{schema}\n\nQuestion:\n{question}\n\nSQL query:'}]
            prompt = self._tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
            inputs = self._tokenizer(prompt, return_tensors='pt', truncation=True, max_length=4096)
            max_length = getattr(self._model.config, 'max_position_embeddings', 32768)
            if inputs['input_ids'].shape[-1] + config.MAX_NEW_TOKENS > max_length:
                raise ValueError('Schema and question exceed the model context limit.')
            device = next(self._model.parameters()).device
            inputs = {k: v.to(device) for k, v in inputs.items()}
            context = self._model.disable_adapter() if mode == 'base' else nullcontext()
            started = time.perf_counter()
            try:
                with context, torch.inference_mode():
                    output = self._model.generate(**inputs, max_new_tokens=config.MAX_NEW_TOKENS,
                                                  do_sample=False, pad_token_id=self._tokenizer.eos_token_id)
                if device.type == 'cuda':
                    torch.cuda.synchronize(device)
            except torch.OutOfMemoryError as exc:
                raise ModelUnavailable('Insufficient RAM or VRAM during inference.') from exc
            latency_ms = round((time.perf_counter() - started) * 1000, 2)
            new_tokens = output[0][inputs['input_ids'].shape[-1]:]
            truncated = len(new_tokens) >= config.MAX_NEW_TOKENS and int(new_tokens[-1]) != self._tokenizer.eos_token_id
            raw = self._tokenizer.decode(new_tokens, skip_special_tokens=True)
            sql = clean_sql(raw)
            validation = validate_sql(sql)
            validation_error = validation.pop('error')
            return {'sql': sql, 'raw_generation': raw, 'model_type': mode, 'latency_ms': latency_ms,
                    'truncated': truncated, 'error': None, 'validation_error': validation_error,
                    **validation}

service = ModelService()
