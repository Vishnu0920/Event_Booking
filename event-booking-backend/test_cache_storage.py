import redis
import requests
import json
import time

# First clear any existing cache
r = redis.Redis(host='localhost', port=6379, decode_responses=True)
r.flushdb()
print("✅ Redis cleared\n")

# Make a request
print("Making GET /events/ request...")
response = requests.get('http://localhost:8000/events/?skip=0&limit=5')
print(f"Response status: {response.status_code}\n")

# Check Redis immediately
print("Checking Redis cache...")
keys = r.keys('events:*')
print(f"Cached keys: {keys}")
print(f"Total cached entries: {len(keys)}")

if keys:
    # Show details of first key
    key = keys[0]
    value = r.get(key)
    ttl = r.ttl(key)
    print(f"\nFirst cached key: {key}")
    print(f"TTL remaining: {ttl} seconds")
    print(f"Value size: {len(value)} bytes")
    
    # Show sample of cached data
    data = json.loads(value)
    if data.get('data'):
        print(f"\n✅ Cached data (first event):")
        print(json.dumps(data['data'][0], indent=2))
    else:
        print("No data in cache")
else:
    print("\n⚠️  No cache entries found in Redis!")
    print("Checking server logs for cache errors...")
