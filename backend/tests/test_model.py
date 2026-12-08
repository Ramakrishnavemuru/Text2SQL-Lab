import threading
import time
from app.services.model_service import ModelService

def test_adapter_configuration():
    service=ModelService()
    assert service.adapter_available
    assert service.info()['base_model']=='Qwen/Qwen2.5-1.5B-Instruct'

def test_lock_serializes_inference_lane():
    service=ModelService()
    active=0
    peak=0
    def simulated():
        nonlocal active,peak
        with service._lock:
            active+=1;peak=max(peak,active)
            time.sleep(.01)
            active-=1
    threads=[threading.Thread(target=simulated) for _ in range(6)]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    assert peak==1

def test_base_and_adapter_use_same_prompt_and_decode_only_new_tokens(monkeypatch):
    import torch
    from contextlib import contextmanager
    from app.services import model_service
    prompts=[]
    modes=[]
    class Tokenizer:
        eos_token_id=0
        def apply_chat_template(self,messages,tokenize,add_generation_prompt):
            prompts.append(messages)
            return 'prompt'
        def __call__(self,*args,**kwargs):
            return {'input_ids':torch.tensor([[7,8]])}
        def decode(self,tokens,skip_special_tokens):
            assert tokens.tolist() == [42]
            return 'SELECT 1'
    class Model:
        config=type('Config',(),{'max_position_embeddings':1000})()
        active=True
        def parameters(self):
            yield torch.nn.Parameter(torch.zeros(1))
        @contextmanager
        def disable_adapter(self):
            self.active=False
            try: yield
            finally: self.active=True
        def generate(self,**kwargs):
            assert kwargs['do_sample'] is False
            modes.append(self.active)
            return torch.tensor([[7,8,42]])
    service=ModelService()
    service._tokenizer=Tokenizer()
    service._model=Model()
    monkeypatch.setattr(model_service,'validate_sql',lambda sql:{'is_valid_sql':True,'is_safe':True,'error':None})
    assert service.generate('q','s','base')['sql']=='SELECT 1'
    assert service.generate('q','s','finetuned')['sql']=='SELECT 1'
    assert modes == [False,True]
    assert prompts[0] == prompts[1]

def test_exported_tokenizer_loads_with_current_transformers():
    from app.services.model_service import load_adapter_tokenizer
    tokenizer = load_adapter_tokenizer()
    prompt = tokenizer.apply_chat_template([
        {'role': 'system', 'content': 'Return SQL only.'},
        {'role': 'user', 'content': 'SELECT 1?'}
    ], tokenize=False, add_generation_prompt=True)
    assert '<|im_start|>assistant' in prompt
    assert tokenizer.eos_token_id is not None
