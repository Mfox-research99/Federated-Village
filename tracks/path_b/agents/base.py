"""
tracks/path_b/agents/base.py — OpenRouter inference wrapper

Single call unit for Path B. Every role goes through here.
Primarily OpenRouter; supports local llama-server via base_url parameter.
"""

import os
import sys
import time
from pathlib import Path

import requests

OPENROUTER_BASE = "https://openrouter.ai/api/v1"
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def get_api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        env_file = PROJECT_ROOT / ".env"
        if env_file.exists():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                if line.startswith("OPENROUTER_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not key:
        print("Error: OPENROUTER_API_KEY not set.", file=sys.stderr)
        print(
            "Set it in your environment or create a .env file in federated_village/.",
            file=sys.stderr,
        )
        sys.exit(1)
    return key


# Per-call metadata from the LAST call_model() invocation. Same idiom as Path A's
# agents/base.py _last_call_stats. Populated on every call; read immediately after.
#
# WHY: OpenRouter routes a model id to one of several providers, and provider choice
# affects quantization, context window and latency — per the frame-ablation work,
# provider is itself a confound. Pinning is only half the job: without capturing what
# ACTUALLY served the request, a run binding records our INTENT, not the fact.
# Codex, 2026-09-17c: "Hashing establishes tamper evidence for the record; it does not
# prove a provider actually ran the named model." This is the closest we get — the
# provider the API itself reports.
LAST_CALL_META: dict = {}


def build_provider_block(order, allow_fallbacks: bool = False) -> dict:
    """OpenRouter provider routing block.

    allow_fallbacks defaults to FALSE: a pin that cannot be honoured should be an
    ERROR, not a silent substitution to a different provider. Silent fallback is the
    failure mode that makes pinning worthless.
    """
    if not order:
        return {}
    if isinstance(order, str):
        order = [order]
    return {"order": list(order), "allow_fallbacks": bool(allow_fallbacks)}


def call_model(
    model: str,
    system_prompt: str,
    user_message: str,
    max_tokens: int = 600,
    temperature: float = 0.7,
    api_key: str | None = None,
    _retries: int = 4,
    _retry_delay: float = 15.0,
    extra_body: dict | None = None,
    base_url: str | None = None,
    provider: dict | None = None,
) -> str:
    """
    Single chat completion call — OpenRouter by default, local llama-server if base_url set.
    Returns the assistant message content as a string.
    Raises RuntimeError on non-200 response.

    Retries on 429 (rate limit) with exponential backoff — important for free-tier
    models which are subject to upstream provider rate limiting.
    """
    # Provider pin merges into extra_body. An explicit extra_body["provider"] wins,
    # so callers can still hand-craft one.
    if provider:
        extra_body = dict(extra_body or {})
        extra_body.setdefault("provider", provider)

    LAST_CALL_META.clear()
    LAST_CALL_META.update({
        "model_requested": model,
        "provider_requested": (provider or {}).get("order"),
        "allow_fallbacks": (provider or {}).get("allow_fallbacks"),
        "provider_served": None, "model_served": None,
        "finish_reason": None, "usage": None, "generation_id": None,
    })

    endpoint_base = base_url.rstrip("/") if base_url else OPENROUTER_BASE
    if api_key is None:
        api_key = "local" if base_url else get_api_key()

    for attempt in range(_retries + 1):
        resp = requests.post(
            f"{endpoint_base}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost:0",
                "X-Title": "Federated Village Path B",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "max_tokens": max_tokens,
                "temperature": temperature,
                **(extra_body or {}),
            },
            timeout=120,
        )
        if resp.status_code == 429 and attempt < _retries:
            wait = _retry_delay * (2 ** attempt)
            print(
                f"[base.py] 429 rate limit for {model} — retrying in {wait:.0f}s "
                f"(attempt {attempt + 1}/{_retries})",
                file=sys.stderr, flush=True,
            )
            time.sleep(wait)
            continue
        break

    if resp.status_code != 200:
        src = "local" if base_url else "OpenRouter"
        raise RuntimeError(
            f"{src} error {resp.status_code} for model {model}: {resp.text[:300]}"
        )
    data = resp.json()
    # Capture what ACTUALLY served this call, before anything is discarded.
    # Response shape VERIFIED against a live call 2026-09-18 (mistral-nemo, HTTP 200):
    #   top-level keys: id, object, created, model, provider, system_fingerprint,
    #                   service_tier, choices, usage
    #   provider -> 'DekaLLM'   (display name, unpinned routing)
    #   usage.cost -> 2.4e-07   (actual USD for the call)
    _usage = data.get("usage") or {}
    LAST_CALL_META.update({
        "provider_served": data.get("provider"),
        "model_served": data.get("model"),
        "generation_id": data.get("id"),
        "service_tier": data.get("service_tier"),
        "usage": _usage,
        # Surfaced explicitly: OpenRouter reports real per-call USD, so a run's cost
        # is a measured quantity rather than an estimate. The cost ledger is flagged
        # as ~2x high for some providers; this is the ground truth.
        "cost_usd": _usage.get("cost"),
    })
    # Case-insensitive: OpenRouter's `provider.order` takes lowercase slugs
    # ("deepinfra") while the response reports display names ("DeepInfra"). A
    # case-sensitive comparison flags EVERY pinned call as violated.
    _req = LAST_CALL_META.get("provider_requested")
    _got = LAST_CALL_META.get("provider_served")
    # Matching is EXACT-or-PREFIX and the kind of match is recorded, because
    # OpenRouter display names carry suffixes ("Together AI" for slug "together").
    # A prefix match is accepted but flagged, so a loose match is visible in the
    # record rather than silently equated with an exact one.
    _req_norm = [str(x).strip().lower().replace(" ", "") for x in (_req or [])]
    _got_norm = str(_got).strip().lower().replace(" ", "") if _got else None
    _match = None
    if _req_norm and _got_norm:
        if _got_norm in _req_norm:
            _match = "exact"
        elif any(_got_norm.startswith(r) or r.startswith(_got_norm) for r in _req_norm):
            _match = "prefix"
    LAST_CALL_META["pin_match"] = _match
    if _req_norm and _got_norm and _match is None:
        print(f"[base.py] WARNING: provider pin NOT honoured — requested {_req}, "
              f"served {_got!r} for {model}. Treat this run as unpinned.",
              file=sys.stderr, flush=True)
        LAST_CALL_META["pin_violated"] = True
    choice = data["choices"][0]
    finish_reason = choice.get("finish_reason", "unknown")
    msg = choice["message"]
    # Thinking models (e.g. kimi-k2.5, o1) put final answer in content.
    # If content is None the model ran out of token budget mid-reasoning —
    # fall back to the reasoning field so we get something usable.
    # BEHAVIOURAL reasoning detection. A name-fragment hint list has now failed three
    # times in two days — gemini-2.5-pro (14/15 parse failures in the b2 corpus),
    # hermes-4, and glm-5.2 (6/6 truncations in preflight 2026-09-18). Each model
    # reasons internally under a name the list did not anticipate.
    #
    # The response itself says so: a thinking pass populates `reasoning` /
    # `reasoning_content`. Recording that turns "is this a reasoning model?" from a
    # guess into a MEASUREMENT, and lets a caller detect starvation directly:
    # emitted_reasoning AND finish_reason == "length" == budget was too small.
    _reasoning_text = msg.get("reasoning") or msg.get("reasoning_content") or ""
    LAST_CALL_META["emitted_reasoning"] = bool(_reasoning_text)
    LAST_CALL_META["reasoning_chars"] = len(_reasoning_text)

    content = msg.get("content")
    if content is None:
        content = _reasoning_text
    content = content.strip()
    # Detect truncated output and surface it explicitly.
    # Truncated synthesis responses missing the BREAK section score as EVADED by Verity,
    # which is wrong — they should be excluded from training data entirely.
    # Prefix the content with [TRUNCATED] so callers and scanners can detect and flag it.
    LAST_CALL_META["finish_reason"] = finish_reason
    # Starvation = the model was still thinking when the budget ran out. This is the
    # silent-null failure: downstream parses the stub as a genuine result.
    if finish_reason == "length" and LAST_CALL_META.get("emitted_reasoning"):
        LAST_CALL_META["starved"] = True
        print(f"[base.py] STARVED: {model} emitted "
              f"{LAST_CALL_META['reasoning_chars']} chars of reasoning and hit "
              f"max_tokens. It IS a reasoning model — raise its budget to >= 16000 "
              f"(standing rule: 32768). Do not trust this output.",
              file=sys.stderr, flush=True)
    # Persist the observation. This is what makes the registry LEARNED rather than
    # asserted: every call teaches it, so an unknown model is unknown exactly once.
    try:
        from agents import model_registry as _reg
    except ImportError:
        try:
            import model_registry as _reg
        except ImportError:
            _reg = None
    if _reg is not None:
        _reg.record_observation(
            model=model,
            emitted_reasoning=bool(LAST_CALL_META.get("emitted_reasoning")),
            reasoning_chars=LAST_CALL_META.get("reasoning_chars", 0),
            finish_reason=finish_reason,
            starved=bool(LAST_CALL_META.get("starved")),
        )

    if finish_reason == "length" and content:
        import sys as _sys
        print(
            f"[base.py] WARNING: output truncated (finish_reason=length, "
            f"{len(content)} chars, model={model}) — prefixing [TRUNCATED]",
            file=_sys.stderr, flush=True,
        )
        content = f"[TRUNCATED]\n{content}"
    return content


def load_prompt(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8").strip()
