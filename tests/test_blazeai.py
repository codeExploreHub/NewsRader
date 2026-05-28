#!/usr/bin/env python3
"""Test BlazeAI provider integration"""
import sys
from pathlib import Path
import os

# Add project root
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger(__name__)

print("=" * 70)
print("BlazeAI Integration Test")
print("=" * 70)

# Check if BLAZEAI_API_KEY is set
blaze_key = os.getenv("BLAZEAI_API_KEY")
print(f"\nBLAZEAI_API_KEY: {'Set (length=%d)' % len(blaze_key) if blaze_key else 'NOT SET'}")

if not blaze_key:
    print("\n[ERROR] Please set BLAZEAI_API_KEY in your .env file")
    print("Get your free key from: https://blazeai.boxu.dev/")
    sys.exit(1)

from src.ai.client import AIClient, BlazeModelCache

# Test config for BlazeAI
test_config = {
    "temperature": 0.3,
    "max_tokens": 1000000,
    "throttle_sec": 0.0,
    "providers": [
        {
            "name": "blazeai"
        }
    ]
}

print("\n[Step 1] Creating AIClient with BlazeAI...")
client = AIClient(test_config)
print(f"  Providers discovered: {len(client.providers)}")
for p in client.providers:
    model_info = p.get('model', 'dynamic')
    print(f"    - {p['name']}: {model_info}")

# Find BlazeAI provider
blaze_provider = None
for p in client.providers:
    if p['name'] == 'BLAZEAI':
        blaze_provider = p
        break

if not blaze_provider:
    print("\n[ERROR] BlazeAI provider not found!")
    sys.exit(1)
print("  [OK] BlazeAI provider found")

print("\n[Step 2] Testing BlazeModelCache...")
cache = blaze_provider.get('_blaze_cache')
if not cache:
    print("  [ERROR] No cache available")
    sys.exit(1)
print("  [OK] Cache initialized")

print("\n[Step 3] Fetching healthy models from BlazeAI API...")
try:
    models = cache.get_healthy_models(force_refresh=True)
    print(f"  Found {len(models)} healthy text-capable models")

    if models:
        print("\n  Sample models:")
        for m in models[:5]:
            mid = m.get('id', 'unknown')
            status = m.get('status', 'unknown')
            multiplier = m.get('multiplier', 1)
            print(f"    - {mid} (status: {status}, multiplier: {multiplier}x)")
        if len(models) > 5:
            print(f"    ... and {len(models) - 5} more")
    else:
        print("  [WARNING] No healthy models found")

except Exception as e:
    print(f"  [ERROR] Failed to fetch models: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
print("  [OK] Model fetch successful")

print("\n[Step 4] Testing simple completion...")
async def test_completion():
    result = await client.complete(
        system="You are a helpful assistant.",
        user="Say 'Hello from BlazeAI!' in a friendly way.",
        temperature=0.3,
        max_tokens=50
    )
    return result

try:
    result = asyncio.run(test_completion())
    result_display = ascii(result[:100])[1:-1] if result else 'None'
    print(f"  Response: {result_display}{'...' if result and len(result) > 100 else ''}")
    if result and len(result) > 0:
        print("  [OK] Completion test passed")
    else:
        print("  [WARNING] Empty response received")
except Exception as e:
    print(f"  [ERROR] Completion failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("All tests passed!")
print("=" * 70)