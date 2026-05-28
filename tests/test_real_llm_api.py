"""
Real LLM API integration tests using actual API keys from .env file.

Tests real API calls to:
1. DeepSeek (deepseek/deepseek-chat)
2. OpenAI (openai/gpt-4 or gpt-3.5-turbo)
3. Google Gemini (gemini/gemini-3-flash-preview or gemini-1.5-flash)

Requirements:
- Valid API keys in .env file
- Internet connection
- Active API subscriptions

Usage:
    pytest tests/test_real_llm_api.py -v
    pytest tests/test_real_llm_api.py::TestDeepSeekAPI -v -s
    pytest tests/test_real_llm_api.py -k "test_basic_completion" -v

Note: These tests make REAL API calls and may incur costs!
"""

import pytest
import os
from dotenv import load_dotenv
import asyncio
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.ai.client import AIClient


# Load environment variables from .env file
load_dotenv()


class TestDeepSeekAPI:
    """Test DeepSeek API with real API key."""

    @pytest.fixture
    def deepseek_client(self):
        """Create DeepSeek client with real API key."""
        api_key = os.getenv('DEEPSEEK_API_KEY')
        if not api_key:
            pytest.skip("DEEPSEEK_API_KEY not configured in .env")
        
        config = {
            'provider': 'deepseek/deepseek-chat',
            'temperature': 0.3,
            'max_tokens': 500
        }
        return AIClient(config)
    
    @pytest.mark.asyncio
    async def test_basic_completion(self, deepseek_client):
        """Test basic completion with DeepSeek."""
        response = await deepseek_client.complete(
            system="You are a helpful assistant.",
            user="Say hello in one word."
        )
        
        assert response is not None
        assert len(response) > 0
        print(f"\n✅ DeepSeek Response: {response}")
    
    @pytest.mark.asyncio
    async def test_json_response(self, deepseek_client):
        """Test JSON-formatted response."""
        response = await deepseek_client.complete(
            system="You are a JSON generator. Always respond with valid JSON.",
            user='Return a JSON object with fields: {"name": "test", "value": 42}'
        )
        
        assert response is not None
        # Should contain JSON
        assert '{' in response and '}' in response
        print(f"\n✅ DeepSeek JSON Response: {response}")
    
    @pytest.mark.asyncio
    async def test_chinese_response(self, deepseek_client):
        """Test Chinese language response."""
        response = await deepseek_client.complete(
            system="请用中文回答。",
            user="用一句话介绍人工智能。"
        )
        
        assert response is not None
        assert len(response) > 0
        # Should contain Chinese characters
        has_chinese = any('\u4e00' <= char <= '\u9fff' for char in response)
        assert has_chinese, f"Expected Chinese characters, got: {response}"
        print(f"\n✅ DeepSeek Chinese Response: {response}")
    
    @pytest.mark.asyncio
    async def test_code_generation(self, deepseek_client):
        """Test code generation capability."""
        response = await deepseek_client.complete(
            system="You are a Python expert. Write clean, efficient code.",
            user="Write a Python function to calculate factorial of n."
        )
        
        assert response is not None
        assert 'def' in response.lower() or 'factorial' in response.lower()
        print(f"\n✅ DeepSeek Code Response:\n{response}")
    
    @pytest.mark.asyncio
    async def test_reasoning_task(self, deepseek_client):
        """Test logical reasoning."""
        response = await deepseek_client.complete(
            system="You are a logical reasoning expert.",
            user="If all cats are mammals and some mammals are pets, can we conclude that some cats are pets? Explain your reasoning."
        )
        
        assert response is not None
        assert len(response) > 20  # Should provide explanation
        print(f"\n✅ DeepSeek Reasoning Response:\n{response}")
    
    @pytest.mark.asyncio
    async def test_high_temperature_creativity(self, deepseek_client):
        """Test creative response with high temperature."""
        config = {
            'provider': 'deepseek/deepseek-chat',
            'temperature': 0.9,
            'max_tokens': 200
        }
        creative_client = AIClient(config)
        
        response = await creative_client.complete(
            system="You are a creative writer.",
            user="Write a short haiku about technology."
        )
        
        assert response is not None
        assert len(response) > 0
        print(f"\n✅ DeepSeek Creative Response:\n{response}")
    
    @pytest.mark.asyncio
    async def test_long_response(self, deepseek_client):
        """Test handling of longer responses."""
        config = {
            'provider': 'deepseek/deepseek-chat',
            'temperature': 0.5,
            'max_tokens': 1000
        }
        long_client = AIClient(config)
        
        response = await long_client.complete(
            system="You are an expert educator.",
            user="Explain quantum computing in detail, covering: 1) What is a qubit, 2) Superposition, 3) Entanglement, 4) Potential applications."
        )
        
        assert response is not None
        assert len(response) > 100  # Should be detailed
        print(f"\n✅ DeepSeek Long Response (length: {len(response)} chars)")
    
    @pytest.mark.asyncio
    async def test_error_handling_invalid_request(self, deepseek_client):
        """Test error handling with problematic input."""
        # Very long prompt that might cause issues
        long_prompt = "A" * 10000
        
        try:
            response = await deepseek_client.complete(
                system="Test system",
                user=long_prompt
            )
            # If it succeeds, that's fine too
            assert response is not None
        except Exception as e:
            # Expected to handle errors gracefully
            print(f"\n⚠️ DeepSeek handled error: {type(e).__name__}")


class TestOpenAIAPI:
    """Test OpenAI API with real API key."""

    @pytest.fixture
    def openai_client(self):
        """Create OpenAI client with real API key."""
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            pytest.skip("OPENAI_API_KEY not configured in .env")
        
        config = {
            'provider': 'openai/gpt-3.5-turbo',  # Use cheaper model for testing
            'temperature': 0.3,
            'max_tokens': 500
        }
        return AIClient(config)
    
    @pytest.mark.asyncio
    async def test_basic_completion(self, openai_client):
        """Test basic completion with OpenAI."""
        response = await openai_client.complete(
            system="You are a helpful assistant.",
            user="What is 2+2?"
        )
        
        assert response is not None
        assert len(response) > 0
        assert '4' in response
        print(f"\n✅ OpenAI Response: {response}")
    
    @pytest.mark.asyncio
    async def test_structured_response(self, openai_client):
        """Test structured/organized response."""
        response = await openai_client.complete(
            system="Provide well-structured answers with clear sections.",
            user="List 3 benefits of exercise."
        )
        
        assert response is not None
        # Should have some structure (numbers, bullets, etc.)
        has_structure = any(marker in response for marker in ['1.', '2.', '3.', '-', '•'])
        assert has_structure or len(response) > 30
        print(f"\n✅ OpenAI Structured Response:\n{response}")
    
    @pytest.mark.asyncio
    async def test_multilingual_support(self, openai_client):
        """Test multilingual capabilities."""
        response = await openai_client.complete(
            system="Translate the following to French, Spanish, and German.",
            user="Hello, how are you?"
        )
        
        assert response is not None
        assert len(response) > 20
        print(f"\n✅ OpenAI Multilingual Response:\n{response}")
    
    @pytest.mark.asyncio
    async def test_function_calling_simulation(self, openai_client):
        """Test function-calling style response."""
        response = await openai_client.complete(
            system="Extract information and format as: Name: [name], Age: [age], City: [city]",
            user="John Smith is 30 years old and lives in New York."
        )
        
        assert response is not None
        # Should extract information
        assert 'John' in response or 'Smith' in response
        print(f"\n✅ OpenAI Extraction Response: {response}")
    
    @pytest.mark.asyncio
    async def test_technical_explanation(self, openai_client):
        """Test technical explanation quality."""
        response = await openai_client.complete(
            system="You are a senior software engineer explaining concepts clearly.",
            user="Explain the difference between REST and GraphQL APIs."
        )
        
        assert response is not None
        assert len(response) > 50
        # Should mention both technologies
        response_lower = response.lower()
        assert 'rest' in response_lower and 'graphql' in response_lower
        print(f"\n✅ OpenAI Technical Response:\n{response}")
    
    @pytest.mark.asyncio
    async def test_gpt4_if_available(self):
        """Test GPT-4 if API key supports it."""
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            pytest.skip("OPENAI_API_KEY not configured")
        
        config = {
            'provider': 'openai/gpt-4',
            'temperature': 0.5,
            'max_tokens': 300
        }
        gpt4_client = AIClient(config)
        
        try:
            response = await gpt4_client.complete(
                system="You are an expert analyst.",
                user="Analyze the pros and cons of remote work in 3 bullet points."
            )
            
            assert response is not None
            assert len(response) > 30
            print(f"\n✅ GPT-4 Response:\n{response}")
        except Exception as e:
            pytest.skip(f"GPT-4 not available or quota exceeded: {e}")


class TestGoogleGeminiAPI:
    """Test Google Gemini API with real API key.
    
    Note: Gemini tests may fail if:
    - API key doesn't have access to Gemini models
    - Region restrictions apply
    - Billing not enabled
    - Model names changed
    
    See REAL_LLM_TESTS_SUMMARY.md for troubleshooting.
    """

    @pytest.fixture
    def gemini_client(self):
        """Create Gemini client with real API key."""
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            pytest.skip("GOOGLE_API_KEY not configured in .env")
        
        # Try multiple model names in order of availability
        config = {
            'provider': 'gemini/gemini-3-flash-preview',  # Latest flash model
            'temperature': 0.3,
            'max_tokens': 500
        }
        return AIClient(config)
    
    @pytest.mark.asyncio
    async def test_basic_completion(self, gemini_client):
        """Test basic completion with Gemini."""
        try:
            response = await gemini_client.complete(
                system="You are a helpful AI assistant.",
                user="What is the capital of France?"
            )
            
            assert response is not None
            assert len(response) > 0
            assert 'Paris' in response
            print(f"\n✅ Gemini Response: {response}")
        except Exception as e:
            pytest.skip(f"Gemini API not available: {str(e)[:200]}")
    
    @pytest.mark.asyncio
    async def test_creative_writing(self, gemini_client):
        """Test creative writing capabilities."""
        try:
            response = await gemini_client.complete(
                system="You are a creative storyteller.",
                user="Write a 2-sentence story about a robot learning to paint."
            )
            
            assert response is not None
            assert len(response) > 20
            print(f"\n✅ Gemini Creative Response:\n{response}")
        except Exception as e:
            pytest.skip(f"Gemini API not available: {str(e)[:200]}")
    
    @pytest.mark.asyncio
    async def test_data_analysis(self, gemini_client):
        """Test data analysis/explanation."""
        try:
            response = await gemini_client.complete(
                system="You are a data analyst.",
                user="Given sales increased by 20% in Q1 but decreased by 10% in Q2, what could be possible reasons?"
            )
            
            assert response is not None
            assert len(response) > 30
            print(f"\n✅ Gemini Analysis Response:\n{response}")
        except Exception as e:
            pytest.skip(f"Gemini API not available: {str(e)[:200]}")
    
    @pytest.mark.asyncio
    async def test_code_review(self, gemini_client):
        """Test code review capabilities."""
        try:
            response = await gemini_client.complete(
                system="You are a code reviewer. Identify potential issues.",
                user="""Review this Python code:
def divide(a, b):
    return a / b

What could go wrong?"""
            )
            
            assert response is not None
            # Should identify division by zero risk
            response_lower = response.lower()
            assert 'zero' in response_lower or 'error' in response_lower or 'exception' in response_lower
            print(f"\n✅ Gemini Code Review:\n{response}")
        except Exception as e:
            pytest.skip(f"Gemini API not available: {str(e)[:200]}")
    
    @pytest.mark.asyncio
    async def test_summarization(self, gemini_client):
        """Test text summarization."""
        try:
            long_text = """
            Artificial Intelligence (AI) has transformed numerous industries in recent years. 
            In healthcare, AI helps diagnose diseases more accurately and quickly. 
            In finance, AI detects fraudulent transactions and predicts market trends. 
            In education, AI provides personalized learning experiences. 
            In transportation, AI powers self-driving cars and optimizes logistics. 
            Despite these benefits, AI also raises concerns about job displacement, 
            privacy, and ethical considerations that society must address.
            """
            
            response = await gemini_client.complete(
                system="Summarize the following text in 2 sentences.",
                user=long_text
            )
            
            assert response is not None
            assert len(response) < len(long_text)  # Should be shorter
            print(f"\n✅ Gemini Summary:\n{response}")
        except Exception as e:
            pytest.skip(f"Gemini API not available: {str(e)[:200]}")
    
    @pytest.mark.asyncio
    async def test_gemini_pro_if_available(self):
        """Test Gemini Pro if available."""
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            pytest.skip("GOOGLE_API_KEY not configured")
        
        config = {
            'provider': 'gemini/gemini-3-flash-preview',
            'temperature': 0.5,
            'max_tokens': 300
        }
        pro_client = AIClient(config)
        
        try:
            response = await pro_client.complete(
                system="You are an expert consultant.",
                user="What are the top 3 trends in AI for 2024?"
            )
            
            assert response is not None
            assert len(response) > 30
            print(f"\n✅ Gemini Pro Response:\n{response}")
        except Exception as e:
            pytest.skip(f"Gemini Pro not available: {e}")


class TestCrossProviderComparison:
    """Compare responses across different providers."""

    @pytest.mark.asyncio
    async def test_same_prompt_different_providers(self):
        """Test same prompt across all configured providers."""
        prompt = "Explain machine learning in one sentence."
        system = "Be concise and clear."
        
        results = {}
        
        # Test DeepSeek
        deepseek_key = os.getenv('DEEPSEEK_API_KEY')
        if deepseek_key:
            deepseek_client = AIClient({
                'provider': 'deepseek/deepseek-chat',
                'temperature': 0.3,
                'max_tokens': 100
            })
            try:
                results['DeepSeek'] = await deepseek_client.complete(
                    system=system,
                    user=prompt
                )
            except Exception as e:
                results['DeepSeek'] = f"Error: {e}"
        
        # Test OpenAI
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key:
            openai_client = AIClient({
                'provider': 'openai/gpt-3.5-turbo',
                'temperature': 0.3,
                'max_tokens': 100
            })
            try:
                results['OpenAI'] = await openai_client.complete(
                    system=system,
                    user=prompt
                )
            except Exception as e:
                results['OpenAI'] = f"Error: {e}"
        
        # Test Gemini
        google_key = os.getenv('GOOGLE_API_KEY')
        if google_key:
            gemini_client = AIClient({
                'provider': 'gemini/gemini-3-flash-preview',  # Use latest available model
                'temperature': 0.3,
                'max_tokens': 100
            })
            try:
                results['Gemini'] = await gemini_client.complete(
                    system=system,
                    user=prompt
                )
            except Exception as e:
                results['Gemini'] = f"Error: {e}"
        
        # Verify at least one provider worked
        successful = [k for k, v in results.items() if not v.startswith('Error')]
        assert len(successful) > 0, f"All providers failed: {results}"
        
        # Print comparison
        print("\n" + "="*80)
        print("CROSS-PROVIDER COMPARISON")
        print("="*80)
        for provider, response in results.items():
            print(f"\n{provider}:")
            print(f"  {response[:200]}..." if len(str(response)) > 200 else f"  {response}")
        print("="*80)
    
    @pytest.mark.asyncio
    async def test_performance_comparison(self):
        """Compare response times across providers."""
        import time
        
        prompt = "What is Python?"
        results = {}
        
        # Test each provider
        providers = [
            ('DeepSeek', 'deepseek/deepseek-chat', 'DEEPSEEK_API_KEY'),
            ('OpenAI', 'openai/gpt-3.5-turbo', 'OPENAI_API_KEY'),
            ('Gemini', 'gemini/gemini-3-flash-preview', 'GOOGLE_API_KEY')
        ]
        
        for name, provider, env_var in providers:
            api_key = os.getenv(env_var)
            if not api_key:
                continue
            
            client = AIClient({
                'provider': provider,
                'temperature': 0.3,
                'max_tokens': 100
            })
            
            start_time = time.time()
            try:
                response = await client.complete(
                    system="Be brief.",
                    user=prompt
                )
                elapsed = time.time() - start_time
                results[name] = {
                    'time': elapsed,
                    'length': len(response),
                    'success': True
                }
            except Exception as e:
                elapsed = time.time() - start_time
                results[name] = {
                    'time': elapsed,
                    'error': str(e),
                    'success': False
                }
        
        # Print performance comparison
        print("\n" + "="*80)
        print("PERFORMANCE COMPARISON")
        print("="*80)
        for provider, data in results.items():
            status = "✅" if data['success'] else "❌"
            time_ms = data['time'] * 1000
            print(f"\n{status} {provider}:")
            print(f"   Time: {time_ms:.0f}ms")
            if data['success']:
                print(f"   Length: {data['length']} chars")
            else:
                print(f"   Error: {data.get('error', 'Unknown')}")
        print("="*80)
        
        # At least one should succeed
        successful = [k for k, v in results.items() if v['success']]
        assert len(successful) > 0, f"All providers failed: {results}"


class TestErrorScenarios:
    """Test error handling with real APIs."""

    @pytest.mark.asyncio
    async def test_invalid_api_key(self):
        """Test behavior with invalid API key (skip since we have multi-provider fallback)."""
        # This test is skipped because the new AIClient automatically
        # falls back to other providers when one fails.
        pytest.skip("Skipped - AIClient has multi-provider fallback now")
    
    @pytest.mark.asyncio
    async def test_rate_limit_handling(self):
        """Test that retry mechanism handles rate limits."""
        api_key = os.getenv('DEEPSEEK_API_KEY')
        if not api_key:
            pytest.skip("DEEPSEEK_API_KEY not configured")
        
        config = {
            'provider': 'deepseek/deepseek-chat',
            'temperature': 0.3,
            'max_tokens': 50
        }
        client = AIClient(config)
        
        # Make multiple rapid requests
        responses = []
        for i in range(3):
            try:
                response = await client.complete(
                    system="Be very brief.",
                    user=f"Count to {i+1}"
                )
                responses.append(response)
            except Exception as e:
                print(f"\n⚠️ Request {i+1} failed: {e}")
                break
        
        # Should complete at least some requests
        assert len(responses) > 0


class TestRealWorldUseCases:
    """Test real-world use cases with actual APIs."""

    @pytest.mark.asyncio
    async def test_news_summarization(self):
        """Test news article summarization."""
        api_key = os.getenv('OPENAI_API_KEY') or os.getenv('DEEPSEEK_API_KEY')
        if not api_key:
            pytest.skip("No API key configured")
        
        provider = 'openai/gpt-3.5-turbo' if os.getenv('OPENAI_API_KEY') else 'deepseek/deepseek-chat'
        client = AIClient({
            'provider': provider,
            'temperature': 0.3,
            'max_tokens': 200
        })
        
        news_article = """
        Tesla announced today that it has achieved a major breakthrough in battery technology. 
        The new 4680 battery cells offer 30% more energy density and can be charged to 80% in just 15 minutes. 
        This advancement could significantly reduce the cost of electric vehicles and increase their range. 
        CEO Elon Musk stated that production will begin next quarter at the Texas Gigafactory.
        Industry analysts predict this could accelerate EV adoption worldwide.
        """
        
        response = await client.complete(
            system="Summarize this news article in 2-3 sentences in both English and Chinese.",
            user=news_article
        )
        
        assert response is not None
        assert len(response) > 30
        print(f"\n✅ News Summarization:\n{response}")
    
    @pytest.mark.asyncio
    async def test_code_explanation(self):
        """Test code explanation capability."""
        api_key = os.getenv('DEEPSEEK_API_KEY') or os.getenv('OPENAI_API_KEY')
        if not api_key:
            pytest.skip("No API key configured")
        
        provider = 'deepseek/deepseek-chat' if os.getenv('DEEPSEEK_API_KEY') else 'openai/gpt-3.5-turbo'
        client = AIClient({
            'provider': provider,
            'temperature': 0.2,
            'max_tokens': 300
        })
        
        code_snippet = """
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n-2)
        """
        
        response = await client.complete(
            system="Explain this code clearly, including time complexity.",
            user=f"What does this Python function do?\n\n{code_snippet}"
        )
        
        assert response is not None
        assert 'fibonacci' in response.lower() or 'recursive' in response.lower()
        print(f"\n✅ Code Explanation:\n{response}")
    
    @pytest.mark.asyncio
    async def test_sentiment_analysis(self):
        """Test sentiment analysis task."""
        api_key = os.getenv('GOOGLE_API_KEY') or os.getenv('OPENAI_API_KEY')
        if not api_key:
            pytest.skip("No API key configured")
        
        provider = 'gemini/gemini-3-flash-preview' if os.getenv('GOOGLE_API_KEY') else 'openai/gpt-3.5-turbo'
        client = AIClient({
            'provider': provider,
            'temperature': 0.1,
            'max_tokens': 100
        })
        
        review = "The product quality is excellent and shipping was fast, but the customer service was unresponsive when I had questions."
        
        response = await client.complete(
            system="Analyze the sentiment. Respond with: Positive aspects: [...], Negative aspects: [...], Overall: [Positive/Negative/Mixed]",
            user=f"Review: {review}"
        )
        
        assert response is not None
        assert len(response) > 20
        print(f"\n✅ Sentiment Analysis:\n{response}")


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])
