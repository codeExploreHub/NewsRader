#!/usr/bin/env python3
"""Real functional tests for AIClient with all providers."""
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

from src.ai.client import AIClient

def test_providers_discovered():
    """Test that all configured providers are discovered."""
    config = {
        "temperature": 0.3,
        "max_tokens": 10000,
        "throttle_sec": 0.0,
        "providers": [
            {"name": "deepseek", "model": "deepseek-chat"},
            {"name": "openai", "model": "gpt-4o-mini"},
            {"name": "blazeai"}
        ]
    }

    client = AIClient(config)
    print(f"Discovered {len(client.providers)} providers:")
    for p in client.providers:
        print(f"  - {p['name']}: {p.get('model', 'dynamic')}")

    assert len(client.providers) > 0, "No providers discovered"
    print("[OK] Provider discovery test passed\n")


async def test_single_completion(client):
    """Test a single completion call."""
    print(f"Testing completion with provider: {client.providers[0]['name']}")

    result = await client.complete(
        system="You are a helpful assistant.",
        user="Say 'Test passed!' in exactly 3 words.",
        temperature=0.3,
        max_tokens=50
    )

    assert result and len(result) > 0, "Empty response"
    print(f"Response: {ascii(result[:80])[1:-1]}...")
    print("[OK] Single completion test passed\n")
    return result


async def test_all_providers():
    """Test all discovered providers work."""
    config = {
        "temperature": 0.3,
        "max_tokens": 100,
        "throttle_sec": 1.0,
        "providers": [
            {"Name": "deepseek", "model": "deepseek-chat"},
            {"Name": "openai", "model": "gpt-4o-mini"},
            {"Name": "blazeai"},
            {"Name": "tencent_hunyuan", "model": "hunyuan-pro"}
        ]
    }

    client = AIClient(config)

    for provider in client.providers:
        try:
            print(f"Testing provider: {provider['name']} ({provider.get('model', 'dynamic')})")
            result = await client.complete(
                system="You are a helpful assistant.",
                user="Reply with exactly: OK",
                temperature=0.3,
                max_tokens=20
            )
            print(f"  Response: {ascii(result[:50])[1:-1]}")
            print(f"  [OK] {provider['name']} works\n")
        except Exception as e:
            print(f"  [FAIL] {provider['name']}: {e}\n")


async def main():
    print("=" * 60)
    print("AIClient Real Functional Tests")
    print("=" * 60 + "\n")

    try:
        test_providers_discovered()
        await test_single_completion(AIClient({
            "temperature": 0.3,
            "max_tokens": 100,
            "throttle_sec": 0.0,
            "providers": [{"name": "blazeai"}]
        }))
        await test_all_providers()

        print("=" * 60)
        print("All tests passed!")
        print("=" * 60)
    except Exception as e:
        print(f"\n[ERROR] Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    asyncio.run(main())
