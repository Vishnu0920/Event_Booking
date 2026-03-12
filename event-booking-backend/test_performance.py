#!/usr/bin/env python
import redis
import requests
import time

print("=" * 70)
print("CACHE HIT/MISS PERFORMANCE TEST")
print("=" * 70)

# Clear Redis
print("\n▶ Clearing Redis cache...")
r = redis.Redis(host='localhost', port=6379, decode_responses=True)
r.flushdb()
print("  ✅ Cache cleared\n")

url = 'http://localhost:8000/events/?skip=0&limit=5'

# Request 1: Cache MISS
print("Request 1: Cache MISS (database query)")
start = time.time()
response1 = requests.get(url)
time1 = time.time() - start
print(f"  Status: {response1.status_code}")
print(f"  Time: {time1*1000:.2f}ms")
data1 = response1.json()
print(f"  Events returned: {len(data1['data'])}")

# Request 2: Cache HIT
print("\nRequest 2: Cache HIT (from Redis)")
start = time.time()
response2 = requests.get(url)
time2 = time.time() - start
print(f"  Status: {response2.status_code}")
print(f"  Time: {time2*1000:.2f}ms")
data2 = response2.json()
print(f"  Events returned: {len(data2['data'])}")

# Request 3: Cache HIT
print("\nRequest 3: Cache HIT (from Redis)")
start = time.time()
response3 = requests.get(url)
time3 = time.time() - start
print(f"  Status: {response3.status_code}")
print(f"  Time: {time3*1000:.2f}ms")
data3 = response3.json()
print(f"  Events returned: {len(data3['data'])}")

# Verify all responses are identical
identical_1_2 = data1 == data2
identical_2_3 = data2 == data3

print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)
print(f"Miss → Hit speedup: {time1/time2:.1f}x")
print(f"Hit 1 → Hit 2 consistency: {'✅ PASS' if identical_1_2 and identical_2_3 else '❌ FAIL'}")

# Check cache in Redis
keys = r.keys('events:*')
print(f"Cached entries in Redis: {len(keys)}")
if keys:
    for key in keys:
        ttl = r.ttl(key)
        print(f"  + {key} (TTL: {ttl}s)")

print("=" * 70)
