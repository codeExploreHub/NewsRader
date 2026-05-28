#!/usr/bin/env python3
"""Test NVIDIA provider integration"""
import sys
from pathlib import Path
import asyncio
import logging

# Add project root
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.ai.client import AIClient
import os
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

load_dotenv()

print("=" * 70)
print("Testing NVIDIA AI Provider Integration")
print("=" * 70)

# Test config for NVIDIA
test_config = {
    "temperature": 0.3,
    "max_tokens": 1000,
    "throttle_sec": 0.0,
    "providers": [
        {
            "name": "nvidia",
            "model": "moonshotai/kimi-k2.6"
        }
    ]
}

print("\n[1] Creating AIClient...")
client = AIClient(test_config)
print(f"✓ AIClient created successfully")
print(f"  - Providers discovered: {len(client.providers)}")
for p in client.providers:
    print(f"    - {p['name']}: {p['model']}")

print("\n[2] Testing simple completion...")

async def test_completion():
    try:
        result = await client.complete(
            system="You are a helpful assistant.",
            user="Say 'Hello from NVIDIA!'.",
            temperature=0.3,
            max_tokens=50
        )
        print(f"\n✓ Completion result: {result}")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

asyncio.run(test_completion())

print("\n" + "=" * 70)
print("✓ All tests passed!")
print("=" * 70)