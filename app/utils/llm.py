import logging
import json
import requests
from typing import Optional, List, Dict, Any, Type
from pydantic import BaseModel
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.outputs import ChatResult, ChatGeneration
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from app.config.config import settings

logger = logging.getLogger(__name__)

# Global cache for the local transformers model to prevent reloading
_LOCAL_MODEL_CACHE = {}

class HuggingFaceRequestsChatModel(BaseChatModel):
    """Custom ChatModel using python requests to call Hugging Face Serverless Inference API."""
    model_name: str
    api_key: str
    temperature: float = 0.01
    
    @property
    def _llm_type(self) -> str:
        return "huggingface-requests-chat"
        
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        system_content = ""
        user_content = ""
        
        for msg in messages:
            if isinstance(msg, SystemMessage):
                system_content += msg.content + "\n"
            elif isinstance(msg, HumanMessage):
                user_content += msg.content + "\n"
            elif isinstance(msg, AIMessage):
                user_content += f"\nAssistant response context: {msg.content}"

        # Standard Llama 3 Prompt formatting structure
        prompt = (
            "<|begin_of_text|><|start_header_id|>system<|end_header_id|>"
            f"You are a helpful and smart assistant. You accurately provide answer to the provided user query.\n{system_content.strip()}"
            "<|eot_id|><|start_header_id|>user<|end_header_id|>"
            f" Here is the query: ```{user_content.strip()}```. Provide precise and concise answer."
            "<|eot_id|><|start_header_id|>assistant<|end_header_id|>"
        )
        
        # New router URL for HF serverless inference
        url = f"https://router.huggingface.co/hf-inference/models/{self.model_name}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": 4000,
                "temperature": self.temperature,
                "top_k": 50,
                "top_p": 0.95,
                "return_full_text": False
            }
        }
        
        logger.info(f"[HuggingFaceRequestsChatModel] Making POST request to HF endpoint: {url}...")
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        
        res_json = response.json()
        if isinstance(res_json, list) and len(res_json) > 0:
            generated_text = res_json[0].get("generated_text", "").strip()
        elif isinstance(res_json, dict) and "generated_text" in res_json:
            generated_text = res_json.get("generated_text", "").strip()
        else:
            generated_text = str(res_json).strip()
            
        ai_message = AIMessage(content=generated_text)
        return ChatResult(generations=[ChatGeneration(message=ai_message)])

    def with_structured_output(self, schema: Type[BaseModel], **kwargs: Any) -> Any:
        """Enforces Pydantic schema validation over HuggingFace raw outputs."""
        from langchain_core.runnables import RunnableLambda
        
        def invoke_and_parse(input_data: Any) -> BaseModel:
            schema_json = json.dumps(schema.model_json_schema(), indent=2)
            messages = input_data.to_messages() if hasattr(input_data, 'to_messages') else input_data
            if not isinstance(messages, list):
                messages = [HumanMessage(content=str(messages))]
                
            system_instruction = (
                f"\nIMPORTANT: Your output MUST be a valid JSON object matching this JSON Schema:\n{schema_json}\n"
                "Return ONLY the raw JSON block without markdown formatting (do not wrap in ```json or ```)."
            )
            
            injected_messages = []
            has_system = False
            for m in messages:
                if isinstance(m, SystemMessage):
                    injected_messages.append(SystemMessage(content=m.content + system_instruction))
                    has_system = True
                else:
                    injected_messages.append(m)
            if not has_system:
                injected_messages.insert(0, SystemMessage(content=system_instruction))
                
            chat_result = self._generate(injected_messages)
            content = chat_result.generations[0].message.content.strip()
            
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            try:
                parsed_json = json.loads(content)
                return schema.model_validate(parsed_json)
            except Exception as e:
                logger.error(f"Failed to parse structured JSON: {content}. Error: {e}")
                import re
                match = re.search(r"\{.*\}", content, re.DOTALL)
                if match:
                    try:
                        return schema.model_validate(json.loads(match.group(0)))
                    except Exception:
                        pass
                raise ValueError(f"Failed to parse JSON output matching schema {schema.__name__}: {e}. Raw content: {content}")
                
        return RunnableLambda(invoke_and_parse)


class LocalTransformersChatModel(BaseChatModel):
    """Local, offline ChatModel using Hugging Face transformers pipeline running completely on CPU."""
    model_name: str = "Qwen/Qwen2.5-0.5B-Instruct"
    temperature: float = 0.01
    
    @property
    def _llm_type(self) -> str:
        return "local-transformers-chat"
        
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        global _LOCAL_MODEL_CACHE
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
        
        # Load local model and cache it
        if self.model_name not in _LOCAL_MODEL_CACHE:
            logger.info(f"Loading local offline model '{self.model_name}' on CPU (this takes a moment on first load)...")
            tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float32,
                device_map="cpu"  # Force CPU execution for universal compatibility
            )
            gen_pipeline = pipeline(
                "text-generation",
                model=model,
                tokenizer=tokenizer,
                device=-1  # CPU mode
            )
            _LOCAL_MODEL_CACHE[self.model_name] = gen_pipeline
            
        pipe = _LOCAL_MODEL_CACHE[self.model_name]
        
        # Map conversation messages to chat role dictionaries
        chat = []
        for msg in messages:
            if isinstance(msg, SystemMessage):
                chat.append({"role": "system", "content": msg.content})
            elif isinstance(msg, HumanMessage):
                chat.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                chat.append({"role": "assistant", "content": msg.content})
                
        # Generate prompt using model-specific chat template
        prompt = pipe.tokenizer.apply_chat_template(
            chat,
            tokenize=False,
            add_generation_prompt=True
        )
        
        logger.info(f"[LocalTransformersChatModel] Running generation for local model '{self.model_name}'...")
        outputs = pipe(
            prompt,
            max_new_tokens=1000,
            temperature=self.temperature,
            do_sample=False,
            return_full_text=False
        )
        
        generated_text = outputs[0]["generated_text"].strip()
        ai_message = AIMessage(content=generated_text)
        return ChatResult(generations=[ChatGeneration(message=ai_message)])

    def with_structured_output(self, schema: Type[BaseModel], **kwargs: Any) -> Any:
        """Enforces Pydantic schema validation over local model raw outputs."""
        from langchain_core.runnables import RunnableLambda
        
        def invoke_and_parse(input_data: Any) -> BaseModel:
            schema_json = json.dumps(schema.model_json_schema(), indent=2)
            messages = input_data.to_messages() if hasattr(input_data, 'to_messages') else input_data
            if not isinstance(messages, list):
                messages = [HumanMessage(content=str(messages))]
                
            system_instruction = (
                f"\nIMPORTANT: Your output MUST be a valid JSON object matching this JSON Schema:\n{schema_json}\n"
                "Return ONLY the raw JSON block without markdown formatting (do not wrap in ```json or ```)."
            )
            
            injected_messages = []
            has_system = False
            for m in messages:
                if isinstance(m, SystemMessage):
                    injected_messages.append(SystemMessage(content=m.content + system_instruction))
                    has_system = True
                else:
                    injected_messages.append(m)
            if not has_system:
                injected_messages.insert(0, SystemMessage(content=system_instruction))
                
            chat_result = self._generate(injected_messages)
            content = chat_result.generations[0].message.content.strip()
            
            if content.startswith("```json"):
                content = content[7:]
            if content.startswith("```"):
                content = content[3:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            try:
                parsed_json = json.loads(content)
                return schema.model_validate(parsed_json)
            except Exception as e:
                logger.error(f"Failed to parse structured JSON: {content}. Error: {e}")
                import re
                match = re.search(r"\{.*\}", content, re.DOTALL)
                if match:
                    try:
                        return schema.model_validate(json.loads(match.group(0)))
                    except Exception:
                        pass
                raise ValueError(f"Failed to parse JSON output matching schema {schema.__name__}: {e}. Raw content: {content}")
                
        return RunnableLambda(invoke_and_parse)


def get_llm(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    temperature: float = 0.1
) -> BaseChatModel:
    """Dynamically routes and instantiates the chat model instance (OpenAI, Gemini, HuggingFace, or Local)."""
    
    # Resolve provider
    provider = (provider or settings.DEFAULT_LLM_PROVIDER).lower()
    
    if provider == "openai":
        model_name = model or settings.DEFAULT_LLM_MODEL or "gpt-4o"
        key = api_key or settings.OPENAI_API_KEY
        if not key:
            logger.warning("No OpenAI API key provided. Using mock configuration or expecting environment default.")
            
        logger.info(f"Instantiating ChatOpenAI with model={model_name}...")
        return ChatOpenAI(
            model=model_name,
            openai_api_key=key,
            openai_api_base=settings.OPENAI_API_BASE,
            temperature=temperature
        )
        
    elif provider in ["gemini", "google"]:
        model_name = model or "gemini-1.5-pro"
        key = api_key or settings.GEMINI_API_KEY
        if not key:
            logger.warning("No Gemini API key provided. Using environment default.")
            
        logger.info(f"Instantiating ChatGoogleGenerativeAI with model={model_name}...")
        return ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=key,
            temperature=temperature
        )
        
    elif provider in ["huggingface", "llama", "llama3"]:
        model_name = model or "meta-llama/Meta-Llama-3-8B-Instruct"
        key = api_key or settings.HUGGINGFACE_API_KEY
        if not key:
            logger.warning("No Hugging Face token provided. Expecting default environment variable.")
            
        logger.info(f"Instantiating HuggingFaceRequestsChatModel with model={model_name}...")
        return HuggingFaceRequestsChatModel(
            model_name=model_name,
            api_key=key,
            temperature=temperature
        )
        
    elif provider in ["local", "offline", "transformers"]:
        # Default local model is Qwen 2.5 0.5B Instruct for extremely fast CPU generation
        model_name = model or "Qwen/Qwen2.5-0.5B-Instruct"
        logger.info(f"Instantiating LocalTransformersChatModel with model={model_name}...")
        return LocalTransformersChatModel(
            model_name=model_name,
            temperature=temperature
        )
        
    elif provider in ["ollama"]:
        model_name = model or "qwen2.5:0.5b"
        logger.info(f"Instantiating Ollama client with model={model_name}...")
        try:
            from langchain_community.chat_models import ChatOllama
            return ChatOllama(
                model=model_name,
                temperature=temperature
            )
        except Exception as e:
            logger.warning(f"ChatOllama load failed ({e}). Falling back to OpenAI client for Ollama.")
            return ChatOpenAI(
                model=model_name,
                openai_api_key="ollama",
                openai_api_base="http://localhost:11434/v1",
                temperature=temperature
            )
            
    else:
        logger.warning(f"Unknown LLM provider: {provider}. Falling back to default OpenAI.")
        return ChatOpenAI(
            model="gpt-4o",
            openai_api_key=settings.OPENAI_API_KEY,
            temperature=temperature
        )
