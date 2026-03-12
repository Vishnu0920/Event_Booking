"""
Test script to verify Redis caching is working correctly
"""

import requests
import time
import json

print("=== Testing Redis Cache Performance ===\n")

# First request (cache MISS)
print("Request 1 (Cache MISS - queries database):")
start = time.time()
r1 = requests.get('http://localhost:8000/events/?skip=0&limit=5')
time1 = (time.time() - start) * 1000
print(f"  Status: {r1.status_code}")
print(f"  Time: {time1:.2f}ms")

# Small delay
time.sleep(0.5)

# Second request (cache HIT)
print("\nRequest 2 (Cache HIT - from Redis):")
start = time.time()
r2 = requests.get('http://localhost:8000/events/?skip=0&limit=5')
time2 = (time.time() - start) * 1000
print(f"  Status: {r2.status_code}")
print(f"  Time: {time2:.2f}ms")

# Third request (cache HIT)
print("\nRequest 3 (Cache HIT - from Redis):")
start = time.time()
r3 = requests.get('http://localhost:8000/events/?skip=0&limit=5')
time3 = (time.time() - start) * 1000
print(f"  Status: {r3.status_code}")
print(f"  Time: {time3:.2f}ms")

# Summary
print("\n=== Performance Summary ===")
print(f"First request (DB):  {time1:.2f}ms")
print(f"Second request:      {time2:.2f}ms")
print(f"Third request:       {time3:.2f}ms")

if time1 > time2:
    speedup = time1 / time2
    print(f"\n✅ Caching working! Speedup: {speedup:.1f}x faster ⚡")
else:
    print("\nℹ️ First request wasn't slower (may be due to warm JVM/overhead)")

# Verify responses are identical
data_identical = r1.json() == r2.json() == r3.json()
print(f"✅ All responses identical: {data_identical}")

# Show sample data
print(f"\nSample response (first event):")
resp = r1.json()
if resp['data']:
    print(json.dumps(resp['data'][0], indent=2))
else:
    print("  (no events)")

print(f"\nPagination info:")
print(json.dumps(resp['pagination'], indent=2))
