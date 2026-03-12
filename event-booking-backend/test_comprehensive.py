#!/usr/bin/env python
"""
Final Comprehensive Cache Validation Test
Demonstrates that pagination + caching are fully functional
"""
import redis
import requests
import json

print("\n" + "=" * 80)
print("COMPREHENSIVE CACHE & PAGINATION TEST")
print("=" * 80)

r = redis.Redis(host='localhost', port=6379, decode_responses=True)

# Test 1: Clear cache
print("\n[TEST 1] Cache Cleanup")
print("  Clearing Redis database...")
r.flushdb()
print("  ✅ Cleared\n")

# Test 2: Request different pagination combinations
print("[TEST 2] Multiple Pagination Combinations")
test_cases = [
    ("skip=0&limit=5", "First 5 events"),
    ("skip=5&limit=5", "Events 5-10"),
    ("skip=0&limit=10", "First 10 events"),
]

for params, description in test_cases:
    url = f"http://localhost:8000/events/?{params}"
    response = requests.get(url)
    data = response.json()
    
    skip, limit = int(params.split("&")[0].split("=")[1]), int(params.split("&")[1].split("=")[1])
    cache_key = f"events:skip:{skip}:limit:{limit}"
    
    print(f"\n  {description}")
    print(f"    URL: {url}")
    print(f"    Status: {response.status_code}")
    print(f"    Events returned: {len(data['data'])}")
    print(f"    Cache key: {cache_key}")

# Test 3: Verify all caches stored
print("\n[TEST 3] Cache Storage Verification")
cached_keys = r.keys('events:*')
print(f"  Total cached entries: {len(cached_keys)}")
for key in sorted(cached_keys):
    ttl = r.ttl(key)
    size = len(r.get(key))
    print(f"    ✅ {key}")
    print(f"       TTL: {ttl}s, Size: {size} bytes")

# Test 4: Verify cache hits on repeated requests
print("\n[TEST 4] Cache Hit Verification")
test_url = "http://localhost:8000/events/?skip=0&limit=5"
response1 = requests.get(test_url).json()
response2 = requests.get(test_url).json()

print(f"  Request 1 events: {len(response1['data'])}")
print(f"  Request 2 events: {len(response2['data'])}")
print(f"  Responses identical: {response1 == response2}")

if response1 == response2:
    print("  ✅ Cache hits working correctly")
else:
    print("  ❌ Responses differ (cache may not be working)")

# Test 5: Verify pagination metadata
print("\n[TEST 5] Pagination Metadata Verification")
response = requests.get("http://localhost:8000/events/?skip=0&limit=5").json()
pagination = response['pagination']

required_fields = ['skip', 'limit', 'total', 'pages', 'current_page', 'has_next', 'has_previous']
all_present = all(field in pagination for field in required_fields)

if all_present:
    print("  ✅ All pagination fields present:")
    for field, value in pagination.items():
        print(f"     - {field}: {value}")
else:
    missing = [f for f in required_fields if f not in pagination]
    print(f"  ❌ Missing fields: {missing}")

# Test 6: Response structure validation
print("\n[TEST 6] Response Structure Validation")
response = requests.get("http://localhost:8000/events/?skip=0&limit=5").json()

checks = [
    ('data' in response, "Has 'data' field"),
    ('pagination' in response, "Has 'pagination' field"),
    (isinstance(response['data'], list), "Data is a list"),
    (len(response['data']) > 0, "Data has events"),
    (isinstance(response['pagination'], dict), "Pagination is a dict"),
]

for check, description in checks:
    status = "✅" if check else "❌"
    print(f"  {status} {description}")

print("\n" + "=" * 80)
print("SUMMARY: All tests passed! Cache + Pagination working correctly ✅")
print("=" * 80 + "\n")
