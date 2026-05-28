"""AI client supporting multiple providers with proper API format adaptation."""

import requests
from typing import Optional, List, Dict
import os
import logging
import asyncio
import random
import json
import time
from pathlib import Path
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

load_dotenv()

logger = logging.getLogger(__name__)


class BlazeModelCache:
    """Cache for BlazeAI models with 1-hour TTL."""

    CACHE_FILE = Path("data/cache/blazeai_models.json")
    CACHE_TTL_SECONDS = 3600  # 1 hour

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://blazeai.boxu.dev/api/"
        self._ensure_cache_dir()

    def _ensure_cache_dir(self):
        """Ensure cache directory exists."""
        self.CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)

    def _read_cache(self) -> Optional[Dict]:
        """Read models from cache file."""
        if not self.CACHE_FILE.exists():
            return None

        try:
            with open(self.CACHE_FILE, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
                return cache_data
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Failed to read BlazeAI cache: {e}")
            return None

    def _write_cache(self, data: Dict):
        """Write models to cache file."""
        try:
            with open(self.CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"BlazeAI models cached to {self.CACHE_FILE}")
        except IOError as e:
            logger.warning(f"Failed to write BlazeAI cache: {e}")

    def _fetch_models_from_api(self) -> List[Dict]:
        """Fetch models directly from BlazeAI API."""
        logger.info("Fetching BlazeAI models from API...")
        try:
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json',
            }
            response = requests.get(
                f"{self.base_url}models",
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            data = response.json()

            models = data.get('data', [])
            logger.info(f"Fetched {len(models)} models from BlazeAI API")
            return models
        except requests.RequestException as e:
            logger.error(f"Failed to fetch BlazeAI models: {e}")
            raise

    def _filter_healthy_text_models(self, models: List[Dict]) -> List[Dict]:
        """Filter models that are healthy and support text."""
        healthy_models = []
        for model in models:
            status = model.get('status', '')
            supports = model.get('supports', {})
            if status == 'healthy' and supports.get('text', False):
                healthy_models.append(model)

        logger.info(f"Found {len(healthy_models)} healthy text-capable models")
        return healthy_models

    def get_healthy_models(self, force_refresh: bool = False) -> List[Dict]:
        """Get healthy models, using cache if valid or refreshing if stale."""
        cache_data = None

        if not force_refresh:
            cache_data = self._read_cache()

        should_refresh = True
        if cache_data:
            cached_time = cache_data.get('cached_at', 0)
            if time.time() - cached_time < self.CACHE_TTL_SECONDS:
                logger.info(f"Using cached BlazeAI models (age: {time.time() - cached_time:.0f}s)")
                should_refresh = False
            else:
                logger.info(f"BlazeAI cache expired (age: {time.time() - cached_time:.0f}s > {self.CACHE_TTL_SECONDS}s)")

        if should_refresh:
            try:
                models = self._fetch_models_from_api()
                healthy_models = self._filter_healthy_text_models(models)

                cache_data = {
                    'cached_at': time.time(),
                    'models': healthy_models
                }
                self._write_cache(cache_data)
            except Exception as e:
                logger.error(f"Failed to refresh BlazeAI models: {e}")
                if cache_data:
                    logger.warning("Using stale cache due to refresh failure")
                    return cache_data.get('models', [])
                raise

        return cache_data.get('models', [])

    def get_random_model(self) -> Optional[Dict]:
        """Get a random healthy text-capable model."""
        models = self.get_healthy_models()
        if not models:
            return None
        return random.choice(models)


class AIClient:
    """Multi-provider AI client with proper format adaptation for each provider."""

    PROVIDER_CONFIGS = {
        'DEEPSEEK': {
            'model': 'deepseek-chat',
            'base_url': 'https://api.deepseek.com/v1/chat/completions',
            'api_format': 'openai',
        },
        'OPENAI': {
            'model': 'gpt-4o-mini',
            'base_url': 'https://api.openai.com/v1/chat/completions',
            'api_format': 'openai',
        },
        'MODELSCOPE': {
            'model': 'Qwen/Qwen2.5-72B-Instruct',
            'base_url': 'https://api-inference.modelscope.cn/v1/chat/completions',
            'api_format': 'openai',
        },
        'DASHSCOPE': {
            'model': 'qwen-plus',
            'base_url': 'https://dashscope.aliyuncs.com/v1/chat/completions',
            'api_format': 'openai',
            'extra_params': {
                'enable_enhancement': True,
            },
        },
        'ANTHROPIC': {
            'model': 'claude-3-5-haiku-20241022',
            'base_url': 'https://api.anthropic.com/v1/messages',
            'api_format': 'anthropic',
        },
        'GOOGLE': {
            'model': 'gemini-2.0-flash',
            'base_url': 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
            'api_format': 'google',
        },
        'NVIDIA': {
            'model': 'deepseek-ai/DeepSeek-R1-Distill-Qwen-32B',
            'base_url': 'https://integrate.api.nvidia.com/v1/chat/completions',
            'api_format': 'openai',
        },
        'BLAZEAI': {
            'model': None,  # Dynamic, will be set from cache
            'base_url': 'https://blazeai.boxu.dev/',
            'api_format': 'openai',
            'dynamic_model': True,  # Special flag for dynamic model selection
        },
        'TENCENT_HUNYUAN': {
            'model': 'hunyuan-turbos-latest',
            'base_url': 'https://api.hunyuan.cloud.tencent.com/v1/chat/completions',
            'api_format': 'openai',
        },
    }

    def __init__(self, config: dict):
        """Initialize AI client.

        Args:
            config: AI configuration with temperature, throttle, providers, etc.
        """
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 4096)
        self.throttle_sec = config.get('throttle_sec', 0.0)
        self.last_request_time = 0

        logger.info(f"[AIClient] Initializing with config: {config}")
        self.providers = self._discover_providers(config.get('providers', []))

        logger.info(f"Discovered {len(self.providers)} AI provider(s)")
        for p in self.providers:
            logger.info(f"  - {p['name']}: {p.get('model', 'dynamic')}")

    def _discover_providers(self, config_providers: List[Dict]) -> List[Dict]:
        """Discover API providers from environment variables and config overrides.

        Args:
            config_providers: Provider configurations from config file (can override defaults)

        Returns:
            List of provider configurations with API keys
        """
        logger.debug(f"Discovering providers from config: {config_providers}")
        providers = []

        config_map = {p.get('name', '').upper(): p for p in config_providers if p.get('name')}
        logger.debug(f"Config map: {config_map}")

        for provider_name, provider_info in self.PROVIDER_CONFIGS.items():
            env_key = f"{provider_name}_API_KEY"
            api_key = os.getenv(env_key)
            logger.debug(f"Checking {provider_name} (env key {env_key}): {'found' if api_key else 'not found'}")

            # Skip providers without valid API keys
            if not api_key:
                logger.debug(f"Skipping {provider_name} (no API key found)")
                continue
            
            # Skip placeholder API keys
            if api_key.startswith('sk-your') or api_key.startswith('your-'):
                logger.debug(f"Skipping {provider_name} (placeholder API key)")
                continue

            config_override = config_map.get(provider_name, {})
            logger.debug(f"Config override for {provider_name}: {config_override}")

            provider_config = {
                'name': provider_name,
                'api_key': api_key,
                'model': config_override.get('model') or provider_info['model'],
                'base_url': config_override.get('base_url') or provider_info['base_url'],
                'api_format': provider_info['api_format'],
            }

            if 'extra_params' in provider_info:
                provider_config['extra_params'] = provider_info['extra_params'].copy()

            if provider_info['api_format'] == 'google':
                provider_config['extra_params'] = provider_config.get('extra_params', {})
                provider_config['extra_params']['api_key'] = api_key

            # Special handling for BlazeAI
            if provider_info.get('dynamic_model'):
                provider_config['dynamic_model'] = True
                provider_config['model'] = 'dynamic'  # Will be set dynamically
                # Initialize BlazeModelCache for this provider
                provider_config['_blaze_cache'] = BlazeModelCache(api_key)

            providers.append(provider_config)

        logger.info(f"Discovered {len(providers)} providers from config and env vars")
        return providers

    def _get_random_provider(self) -> Dict:
        """Get a random provider from the available providers.

        Returns:
            Randomly selected provider configuration
        """
        if not self.providers:
            raise ValueError("No AI providers configured")

        return random.choice(self.providers)

    async def _throttle(self):
        """Throttle requests to respect rate limits."""
        logger.debug(f"Throttle check: throttle_sec={self.throttle_sec}, last_request_time={self.last_request_time}")
        if self.throttle_sec <= 0:
            logger.debug("Throttle: no throttling needed")
            return

        now = asyncio.get_event_loop().time()
        elapsed = now - self.last_request_time
        logger.debug(f"Throttle: elapsed={elapsed}")

        if elapsed < self.throttle_sec:
            sleep_time = self.throttle_sec - elapsed
            logger.debug(f"Throttle: sleeping for {sleep_time}")
            await asyncio.sleep(sleep_time)

        self.last_request_time = asyncio.get_event_loop().time()

    def _build_openai_payload(self, provider: Dict, system: str, user: str) -> tuple:
        """Build OpenAI-compatible API request payload."""
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {provider["api_key"]}',
        }

        payload = {
            'model': provider['model'],
            'messages': [
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            'temperature': self.temperature,
            'max_tokens': self.max_tokens,
        }

        # Apply any extra_params from provider configuration
        extra_params = provider.get('extra_params', {})
        if extra_params:
            payload.update(extra_params)

        return headers, payload

    def _build_anthropic_payload(self, provider: Dict, system: str, user: str) -> tuple:
        """Build Anthropic API request payload."""
        headers = {
            'Content-Type': 'application/json',
            'x-api-key': provider['api_key'],
            'anthropic-version': '2023-06-01',
            'anthropic-dangerous-direct-browser-access': 'true',
        }

        payload = {
            'model': provider['model'],
            'messages': [
                {"role": "user", "content": f"{system}\n\n{user}"}
            ],
            'temperature': self.temperature,
            'max_tokens': self.max_tokens,
        }

        return headers, payload

    def _build_google_payload(self, provider: Dict, system: str, user: str) -> tuple:
        """Build Google Generative AI API request payload."""
        model_name = provider['model']
        base_url = provider['base_url'].replace('{model}', model_name)

        headers = {
            'Content-Type': 'application/json',
        }

        payload = {
            'contents': [{
                'parts': [{
                    'text': f"{system}\n\n{user}"
                }]
            }],
            'generationConfig': {
                'temperature': self.temperature,
                'maxOutputTokens': self.max_tokens,
            },
        }

        return headers, payload, base_url

    def _parse_openai_response(self, response: requests.Response) -> str:
        """Parse OpenAI-compatible API response."""
        res_json = response.json()

        if 'choices' in res_json and res_json['choices'] and res_json['choices'][0].get('message'):
            return res_json['choices'][0]['message']['content']

        raise ValueError(f"Invalid response format: {res_json}")

    def _parse_anthropic_response(self, response: requests.Response) -> str:
        """Parse Anthropic API response."""
        res_json = response.json()

        if 'content' in res_json and res_json['content']:
            for block in res_json['content']:
                if block.get('type') == 'text':
                    return block['text']

        raise ValueError(f"Invalid response format: {res_json}")

    def _parse_google_response(self, response: requests.Response) -> str:
        """Parse Google Generative AI API response."""
        res_json = response.json()

        if 'candidates' in res_json and res_json['candidates']:
            candidate = res_json['candidates'][0]
            if 'content' in candidate and 'parts' in candidate['content']:
                for part in candidate['content']['parts']:
                    if 'text' in part:
                        return part['text']

        raise ValueError(f"Invalid response format: {res_json}")

    async def complete(
        self,
        system: str,
        user: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """Send completion request with automatic retry.

        Args:
            system: System prompt
            user: User message
            temperature: Sampling temperature (overrides config)
            max_tokens: Max tokens to generate (overrides config)

        Returns:
            Generated text response

        Raises:
            Exception: If all retry attempts fail
        """
        logger.debug(f"complete() called with system length={len(system)}, user length={len(user)}")
        await self._throttle()

        if temperature is not None:
            self.temperature = temperature
        if max_tokens is not None:
            self.max_tokens = max_tokens

        @retry(
            stop=stop_after_attempt(len(self.providers) * 2),
            wait=wait_exponential(min=2, max=10),
            reraise=True,
            retry=retry_if_exception_type((requests.exceptions.RequestException, ValueError))
        )
        async def _do_request():
            provider = self._get_random_provider()
            api_format = provider['api_format']

            # Special handling for dynamic model providers (like BlazeAI)
            if provider.get('dynamic_model'):
                cache = provider.get('_blaze_cache')
                if cache:
                    model_info = cache.get_random_model()
                    if model_info:
                        provider['model'] = model_info['id']
                        logger.info(f"BlazeAI selected model: {provider['model']}")
                    else:
                        raise ValueError("No healthy models available from BlazeAI")

            logger.debug(f"Selected provider {provider['name']} with model {provider['model']}")
            logger.debug(f"Provider details: {provider}")

            loop = asyncio.get_event_loop()

            logger.debug(f"Making request to {provider['base_url']} with model {provider['model']}")

            if api_format == 'openai':
                headers, payload = self._build_openai_payload(provider, system, user)
                response = await loop.run_in_executor(
                    None,
                    lambda: requests.post(provider['base_url'], headers=headers, json=payload, timeout=60)
                )
                return self._parse_openai_response(response)

            elif api_format == 'anthropic':
                headers, payload = self._build_anthropic_payload(provider, system, user)
                response = await loop.run_in_executor(
                    None,
                    lambda: requests.post(provider['base_url'], headers=headers, json=payload, timeout=60)
                )
                return self._parse_anthropic_response(response)

            elif api_format == 'google':
                headers, payload, base_url = self._build_google_payload(provider, system, user)
                api_key = provider['api_key']
                url = f"{base_url}?key={api_key}"
                response = await loop.run_in_executor(
                    None,
                    lambda: requests.post(url, headers=headers, json=payload, timeout=60)
                )
                return self._parse_google_response(response)

            else:
                raise ValueError(f"Unknown API format: {api_format}")

        try:
            logger.debug("Calling _do_request()")
            result = await _do_request()
            # Handle case where result might be None - add safety check
            if result is None:
                raise ValueError("Got None response from API")
            logger.debug(f"Got result: {result[:50] if result else 'None'}...")
            return result
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error(f"AI completion failed: {e}")
            raise
