#!/usr/bin/env python
import sys
sys.path.insert(0, '.')

from app.core.cache import RedisCache
from app.models.schemas import EventResponse
import redis

# Test data
from datetime import datetime

test_response = {
    "data": [
        EventResponse(
            id=1,
            event_name="Test Event 1",
            event_date=datetime.now(),
            total_seats=100,
            status="ACTIVE",
            created_at=datetime.now()
        ),
        EventResponse(
            id=2,
            event_name="Test Event 2",
            event_date=datetime.now(),
            total_seats=200,
            status="ACTIVE",
            created_at=datetime.now()
        )
    ],
    "pagination": {
        "skip": 0,
        "limit": 5,
        "total": 2,
        "pages": 1,
        "current_page": 1,
        "has_next": False,
        "has_previous": False
    }
}

print("=" * 60)
print("DIRECT CACHE TEST")
print("=" * 60)

# Clear Redis first
print("\n1. Clearing Redis...")
r = redis.Redis(host='localhost', port=6379, decode_responses=True)
r.flushdb()
print("   ✅ Cleared")

# Create cache instance
print("\n2. Creating cache instance...")
cache = RedisCache()
print("   ✅ Created")

# Test set_cache
print("\n3. Testing cache.set_cache()...")
print(f"   Storing: events:skip:0:limit:5")
success = cache.set_cache("events:skip:0:limit:5", test_response, ttl=1800)
print(f"   Result: {success}")

# Check Redis directly
print("\n4. Checking Redis directly...")
keys = r.keys('events:*')
print(f"   Keys found: {keys}")
print(f"   Total: {len(keys)}")

if keys:
    for key in keys:
        stored_value = r.get(key)
        ttl = r.ttl(key)
        print(f"\n   Key: {key}")
        print(f"   TTL: {ttl}s")
        print(f"   Size: {len(stored_value)} bytes")
        
        # Try to retrieve via cache
        print(f"\n5. Testing cache.get_cache()...")
        cached = cache.get_cache(key)
        if cached:
            print(f"   ✅ Retrieved from cache")
            print(f"   Data items: {len(cached['data'])}")
            print(f"   Pagination total: {cached['pagination']['total']}")
        else:
            print(f"   ❌ Failed to retrieve")

print("\n" + "=" * 60)
