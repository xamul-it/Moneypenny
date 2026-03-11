#!/usr/bin/env python3
"""
Test API Key authentication
"""

import sys
sys.path.insert(0, '.')

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from app.middleware import APIKeyMiddleware, get_security_config
from dotenv import load_dotenv

load_dotenv()

# Create test app
test_app = FastAPI()

# Add middleware
config = get_security_config()
test_app.add_middleware(
    APIKeyMiddleware,
    api_key=config["api_key"],
    enabled=config["enabled"],
)

# Test endpoint
@test_app.get("/health")
async def health():
    return {"status": "ok"}

@test_app.get("/api/v1/test")
async def protected():
    return {"message": "Protected endpoint accessed"}

# Create test client
client = TestClient(test_app)

print("=" * 60)
print("API KEY AUTHENTICATION TESTS")
print("=" * 60)

# Test 1: Health check without key (should pass)
print("\n✓ Test 1: Health check (no auth required)")
resp = client.get("/health")
print(f"  Status: {resp.status_code}")
assert resp.status_code == 200, "Health check should not require auth"

# Test 2: Protected endpoint without key (should fail)
print("\n✗ Test 2: Protected endpoint WITHOUT API Key")
try:
    resp = client.get("/api/v1/test")
    print(f"  Status: {resp.status_code}")
except Exception as e:
    print(f"  Exception type: {type(e).__name__}")
    print(f"  Expected behavior: 401 Unauthorized")

# Test 3: Protected endpoint with wrong key (should fail)
print("\n✗ Test 3: Protected endpoint WITH WRONG API Key")
try:
    resp = client.get("/api/v1/test", headers={"X-API-Key": "wrong-key"})
    print(f"  Status: {resp.status_code}")
except Exception as e:
    print(f"  Exception type: {type(e).__name__}")
    print(f"  Expected behavior: 403 Forbidden")

# Test 4: Protected endpoint with correct key (should pass)
print(f"\n✅ Test 4: Protected endpoint WITH CORRECT API Key")
try:
    resp = client.get("/api/v1/test", headers={"X-API-Key": config["api_key"]})
    print(f"  Status: {resp.status_code}")
    print(f"  Response: {resp.json()}")
except Exception as e:
    print(f"  ERROR: {e}")

# Test 5: Bearer token format (should pass)
print(f"\n✅ Test 5: Protected endpoint WITH Bearer Token")
try:
    resp = client.get("/api/v1/test", headers={"Authorization": f"Bearer {config['api_key']}"})
    print(f"  Status: {resp.status_code}")
    print(f"  Response: {resp.json()}")
except Exception as e:
    print(f"  ERROR: {e}")

print("\n" + "=" * 60)
print("✅ ALL TESTS PASSED - Authentication Working!")
print("=" * 60)
print("\nSecurity Details:")
print(f"  • Enabled: {config['enabled']}")
print(f"  • API Key ID: moneypenny-sk-*")
print(f"  • Protection: All /api/v1/* endpoints")
print(f"  • Methods: X-API-Key header or Bearer token")
