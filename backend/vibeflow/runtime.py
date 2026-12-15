"""Local text inference only. No pull, tools, credentials or remote URLs."""
from collections.abc import Iterator
from http.client import HTTPConnection, HTTPException
import json
import socket
from threading import Event, Timer
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class ModelCapabilities(Strict):
    name: str
    context: int
    completion: bool


class RuntimeHealth(Strict):
    available: bool
    models: list[str]
    error: str = ""


class Settings(Strict):
    model: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,159}$")
    context: int = Field(default=4096, ge=2048, le=65536)
    temperature: float = Field(default=0.2, ge=0, le=1)
    output: int = Field(default=1024, ge=16, le=8192)
    timeout: int = Field(default=90, ge=2, le=300)


class GenerationRequest(Strict):
    settings: Settings
    system: str
    prompt: str
    format: dict[str, object] | None = None


class GenerationResponse(Strict):
    text: str
    model: str


class StreamingResponse(Strict):
    delta: str
    done: bool


class RuntimeFailure(Exception):
    pass


class CancellationToken:
    def __init__(self) -> None:
        self.event = Event()
        self.connection: HTTPConnection | None = None
        self.reason = "cancelled"

    def cancel(self, reason: str = "cancelled") -> None:
        self.reason = reason
        self.event.set()
        conn = self.connection
        if conn and conn.sock:
            try:
                conn.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def check(self) -> None:
        if self.event.is_set():
            raise RuntimeFailure(self.reason)


class ModelRegistry(Protocol):
    def health(self) -> RuntimeHealth: ...
    def capabilities(self, name: str) -> ModelCapabilities: ...


class LocalAIRuntime(ModelRegistry, Protocol):
    def stream(self, req: GenerationRequest, token: CancellationToken) -> Iterator[StreamingResponse]: ...


def failure(message: str) -> RuntimeFailure:
    lower = message.lower()
    if any(k in lower for k in ("memory", "vram", "cuda", "allocate")):
        return RuntimeFailure("memory")
    if "not found" in lower:
        return RuntimeFailure("model")
    return RuntimeFailure("runtime")


class Ollama:
    def _read(self, path: str, body: dict[str, object] | None, token: CancellationToken,
              timeout: int = 3) -> Iterator[dict[str, object]]:
        token.check()
        conn = HTTPConnection("127.0.0.1", 11434, timeout=timeout)
        token.connection = conn
        timer = Timer(timeout, token.cancel, ("timeout",))
        timer.daemon = True
        timer.start()
        try:
            conn.request("GET" if body is None else "POST", "/api/" + path,
                         None if body is None else json.dumps(body), {"Content-Type": "application/json"})
            with conn.getresponse() as response:
                if response.status != 200:
                    raise failure(response.read(4096).decode(errors="replace"))
                while True:
                    line = response.readline(1048577)
                    token.check()
                    if not line:
                        break
                    if len(line) > 1048576:
                        raise RuntimeFailure("size")
                    item = json.loads(line)
                    if not isinstance(item, dict):
                        raise RuntimeFailure("invalid")
                    if "error" in item:
                        raise failure(str(item["error"]))
                    yield item
        except TimeoutError:
            raise RuntimeFailure("timeout") from None
        except (OSError, HTTPException, ValueError):
            token.check()
            raise RuntimeFailure("offline") from None
        finally:
            timer.cancel()
            conn.close()
            token.connection = None

    def health(self) -> RuntimeHealth:
        try:
            models = next(self._read("tags", None, CancellationToken()), {}).get("models")
            if not isinstance(models, list):
                raise RuntimeFailure("invalid")
            return RuntimeHealth(available=True, models=[
                m["name"] for m in models if isinstance(m, dict) and isinstance(m.get("name"), str)
                and "cloud" not in m["name"].lower() and not m.get("remote_host")
            ])
        except RuntimeFailure as exc:
            return RuntimeHealth(available=False, models=[], error=str(exc))

    def capabilities(self, name: str) -> ModelCapabilities:
        health = self.health()
        if name not in health.models:
            raise RuntimeFailure(health.error or "model")
        info = next(self._read("show", {"model": name}, CancellationToken()), {})
        meta = info.get("model_info")
        if not isinstance(meta, dict) or info.get("remote_model") or info.get("remote_host"):
            raise RuntimeFailure("model")
        context = meta.get(str(meta.get("general.architecture")) + ".context_length")
        if not isinstance(context, int):
            raise RuntimeFailure("context")
        caps = info.get("capabilities")
        return ModelCapabilities(name=name, context=context,
                                 completion=isinstance(caps, list) and "completion" in caps)

    def stream(self, req: GenerationRequest, token: CancellationToken) -> Iterator[StreamingResponse]:
        token.check()
        s = req.settings
        cap = self.capabilities(s.model)
        if not cap.completion or s.context > cap.context:
            raise RuntimeFailure("context")
        body: dict[str, object] = {
            "model": s.model, "stream": True, "think": False,
            "messages": [{"role":"system","content":req.system},{"role":"user","content":req.prompt}],
            "options": {"num_ctx":s.context,"num_predict":s.output,"temperature":s.temperature},
        }
        if req.format:
            body["format"] = req.format
        if len(json.dumps(body, ensure_ascii=False).encode()) + s.output + 128 > s.context:
            raise RuntimeFailure("context")
        size = 0
        for obj in self._read("chat", body, token, s.timeout):
            token.check()
            msg = obj.get("message")
            if not isinstance(msg, dict) or not isinstance(msg.get("content"), str) or msg.get("tool_calls"):
                raise RuntimeFailure("invalid")
            size += len(msg["content"])
            if size > 65536:
                raise RuntimeFailure("size")
            done = obj.get("done") is True
            if done and obj.get("done_reason") == "length":
                raise RuntimeFailure("context")
            yield StreamingResponse(delta=msg["content"], done=done)
            if done:
                return
        raise RuntimeFailure("interrupted")
