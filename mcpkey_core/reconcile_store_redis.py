import json

from redis.asyncio import Redis

from .reconcile_store import ReconcileRecord


class RedisReconcileStore:
    def __init__(self, redis: Redis, ns: str = "mcpkey"):
        self._redis = redis
        self._ns = ns

    def _rk(self, request_key: str) -> str:
        return f"{self._ns}:rk:{request_key}"

    def _ps(self, proof_session: str) -> str:
        return f"{self._ns}:ps:{proof_session}"

    async def put(self, record: ReconcileRecord, ttl_s: int) -> None:
        payload = json.dumps(record.__dict__)
        pipe = self._redis.pipeline()
        pipe.set(self._rk(record.request_key), payload, ex=ttl_s)
        pipe.set(self._ps(record.proof_session), record.request_key, ex=ttl_s)
        await pipe.execute()

    async def pop_by_request_key(self, request_key: str) -> ReconcileRecord | None:
        key = self._rk(request_key)
        payload = await self._redis.get(key)
        if not payload:
            return None
        await self._redis.delete(key)
        data = json.loads(payload)
        await self._redis.delete(self._ps(data["proof_session"]))
        return ReconcileRecord(**data)

    async def pop_by_proof_session(self, proof_session: str) -> ReconcileRecord | None:
        ps_key = self._ps(proof_session)
        request_key = await self._redis.get(ps_key)
        if not request_key:
            return None
        await self._redis.delete(ps_key)
        return await self.pop_by_request_key(request_key)
