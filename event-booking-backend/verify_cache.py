#!/usr/bin/env python
import redis
import requests
import time

print("=" * 60)
print("CACHE STORAGE VERIFICATION TEST")
print("=" * 60)

# Connect to Redis
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Clear cache
print("\n1. Clearing Redis cache...")
r.flushdb()
print("   ✅ Redis database cleared\n")

# Make API request
print("2. Making GET /events/?skip=0&limit=5 request...")
start = time.time()
response = requests.get('http://localhost:8000/events/?skip=0&limit=5')
elapsed = time.time() - start
print(f"   Status: {response.status_code}")
print(f"   Time: {elapsed*1000:.2f}ms\n")

# Check if cache was stored
print("3. Checking Redis for cached entries...")
keys = r.keys('events:*')
print(f"   Found {len(keys)} cache entries\n")

if keys:
    print("✅ CACHE IS WORKING!")
    for key in keys:
        ttl = r.ttl(key)
        size = len(r.get(key))
        print(f"\n   Key: {key}")
        print(f"   TTL: {ttl} seconds")
        print(f"   Size: {size} bytes")
else:
    print("❌ NO CACHE ENTRIES FOUND!")
    print("   This means _make_serializable() fix may not be working yet.")
    print("   Checking if there are any keys at all in Redis...")
    all_keys = r.keys('*')
    print(f"   Total Redis keys: {len(all_keys)}")

print("\n" + "=" * 60)
