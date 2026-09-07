import json
from redis.asyncio import Redis

# Docker üzerinde 6379 portunda çalışan Redis sunucusuna asenkron bağlantı
redis_client = Redis(host="localhost", port=6379, db=0, decode_responses=True)

async def set_sim_state(scenario_id: int, state_dict: dict):
    """Anlık telemetri verisini (Python sözlüğünü) JSON formatında Redis'e yazar."""
    await redis_client.set(f"sim_state:{scenario_id}", json.dumps(state_dict))

async def get_sim_state(scenario_id: int):
    """Radar için güncel veriyi Redis'ten çok yüksek hızda okur."""
    data = await redis_client.get(f"sim_state:{scenario_id}")
    return json.loads(data) if data else None

async def delete_sim_state(scenario_id: int):
    """Operasyon bittiğinde (Durdurulduğunda) senaryoyu Redis belleğinden tamamen siler."""
    await redis_client.delete(f"sim_state:{scenario_id}")