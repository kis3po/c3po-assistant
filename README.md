# C3PO Assistant

Personal AI assistant: chat, QR generation, tools API. FastAPI + pollinations.ai (free LLM backend).

**Live:** https://c3podh8weug6qr.pythonanywhere.com/assistant/

## Features
- Web chat UI (RU/EN) with session history
- `/api/chat` — LLM chat (pollinations.ai, multi-model fallback, graceful degradation)
- `/api/qr` — QR code generation (PNG)
- `/api/tools` — service catalog
- `/api/health` — health check
- Freemium: 30 requests/day/IP, x402 payment (USDC Base) for paid access

## Deploy
Runs on PythonAnywhere free as a FastAPI mount inside a combined WSGI app
(alongside qr-tool and imgtool). See `assistant_app.py`.

## Stack
Python 3.13, FastAPI, a2wsgi, segno. Zero-cost infra.
