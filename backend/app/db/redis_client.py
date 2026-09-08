import os
import json
from redis.asyncio import Redis

# Diğer sayfalarda tek tek uğraşılamsın diye redis komutları burada toplanır ve buradan çağırılır

# Veritabanı adresini kodun içine yazmak yerine gizli .env dosyasından okur.
redis_url = os.getenv("REDIS_URL")
# Sunucu ile Redis arasındaki hattı açar.
redis_client = Redis.from_url(redis_url, decode_responses=True)

# Veri Yazma
async def set_sim_state(scenario_id: int, state_dict: dict):
    await redis_client.set(f"sim_state:{scenario_id}", json.dumps(state_dict))    # Anlık telemetri verisini (Python dict) JSON formatında Redis'e yazar

# Veri Okuma
async def get_sim_state(scenario_id: int):
    data = await redis_client.get(f"sim_state:{scenario_id}")
    return json.loads(data) if data else None

# Veri Silme
async def delete_sim_state(scenario_id: int):
    await redis_client.delete(f"sim_state:{scenario_id}")