# Baba Desktop Universal v3

Any model • Zero VRAM • Grok Speed • Cross Platform

Runs on Windows / macOS / Linux / Raspberry Pi / Android

## Features

✅ Zero VRAM mode enabled by default
✅ Ngram speculative decoding (+40-80% CPU speed)
✅ OpenAI compatible API on port 8081
✅ Real-time CPU/RAM monitoring
✅ Live engine logs
✅ Full Baba OS integration

## Quick Start

```
install.bat
start.bat
```

## Baba OS Integration

Edit `baba-os/config.yaml`:
```yaml
llm_endpoint: http://127.0.0.1:8081/v1
api_key: YOUR_API_KEY_FROM_CONFIG_YAML
```

## Model Selection

| RAM | Model | TPS |
|-----|-------|-----|
| <8GB | Phi-4-mini | 40-70 |
| 8-16GB | Qwen2.5-7B | 20-35 |
| 16-32GB | Qwen2.5-32B | 10-18 |
| 32GB+ | Qwen2.5-72B | 4-9 |

