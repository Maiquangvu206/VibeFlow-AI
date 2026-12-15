from unittest.mock import patch
import pytest
from vibeflow.runtime import (CancellationToken, GenerationRequest, ModelCapabilities, Ollama,
                              RuntimeFailure, Settings, failure)


def test_local_contract() -> None:
    rt = Ollama()
    req = GenerationRequest(settings=Settings(model="fixture"), system="local", prompt="test")
    token = CancellationToken()
    cap = ModelCapabilities(name="fixture", context=4096, completion=True)
    with patch.object(rt, "capabilities", return_value=cap), patch.object(rt, "_read") as read:
        read.return_value = iter([{"message":{"content":"a"}},{"message":{"content":"b"},"done":True}])
        assert [p.delta for p in rt.stream(req, token)] == ["a","b"]
        with pytest.raises(RuntimeFailure, match="context"):
            list(rt.stream(req.model_copy(update={"prompt":"x"*5000}), token))
        read.side_effect = RuntimeFailure("timeout")
        with pytest.raises(RuntimeFailure, match="timeout"):
            list(rt.stream(req, token))
        token.cancel()
        with pytest.raises(RuntimeFailure, match="cancelled"):
            list(rt.stream(req, token))
    assert str(failure("requires more system memory")) == "memory"
    with patch.object(rt, "_read", return_value=iter([{"models":[{"name":"x:cloud"}]}])):
        assert not rt.health().models
