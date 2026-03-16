---
name: gemini-bridge
description: Talk to Gemini via Safari automation - REST API + CLI tool for Gemini without API key
trigger: When user wants to query Gemini, automate gemini.google.com, or needs free Google AI API alternative
version: 1.0
author: 驼哥的专属架构师
---

# Gemini Bridge v1.0

Turn Google Gemini into a REST API + CLI tool. No API key needed.

## Architecture
```
Client → Safari JS injection → gemini.google.com → DOM extraction → Response
```

## Core Innovation
- **Zero Permissions**: No Accessibility, no System Events, pure AppleScript + JS
- **Zero Dependencies**: Python stdlib only, no external packages
- **Based on grok-bridge**: Same proven architecture, adapted for Gemini

## Prerequisites
1. macOS with Safari
2. Logged into gemini.google.com (Gemini Pro recommended)
3. Safari > Settings > Advanced > Show features for web developers ✓
4. Safari > Develop > Allow JavaScript from Apple Events ✓

## Usage

### REST API Mode (Recommended)
```bash
# Start server
bash ~/脚本/skiils/gemini-bridge/start_server.sh

# Query from anywhere
curl -X POST http://localhost:19999/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt":"What is quantum computing?","timeout":60}'

# Health check
curl http://localhost:19999/health

# Read conversation history
curl http://localhost:19999/history

# Start new conversation
curl -X POST http://localhost:19999/new
```

### CLI Mode
```bash
bash ~/脚本/skiils/gemini-bridge/scripts/gemini_chat.sh "Explain blockchain" --timeout 30
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/chat` | Send prompt, wait for response |
| POST | `/new` | Start new conversation |
| GET | `/health` | Health check (Safari URL, Gemini status) |
| GET | `/history` | Read current page conversation |

## Technical Details

### Input Method
- `document.execCommand('insertText')` - bypasses React controlled input
- Works with Gemini's `contenteditable` div

### Submit Method
- JS `button.click()` on `button[aria-label="Send message"]`
- No permissions needed

### Response Extraction
- Poll `document.body.innerText` every 2s
- Detect stability (2 consecutive identical reads)
- Clean UI artifacts (buttons, suggestions, etc.)
- Extract content after "Gemini said" marker

## Performance
- Average response time: ~10s for simple queries, ~20s for complex ones
- Timeout: configurable (default 60s for CLI, 120s for API)
- Concurrent requests: supported via threading (API mode)

## Key Differences from Grok Bridge
- **Growth threshold**: 20 chars (vs 30 for Grok) - Gemini replies are shorter
- **Response marker**: "Gemini said" (vs user prompt for Grok)
- **Input element**: `div[contenteditable=true]` (vs `textarea` for Grok)
- **Default port**: 19999 (vs 19998 for Grok)

## Security Notes
- **No credentials stored**: Uses existing Safari login session
- **Local only by default**: Bind to 0.0.0.0 for remote access (use with caution)
- **Rate limiting**: Inherits Gemini's rate limits (Gemini Pro recommended)

## Troubleshooting

### "osascript error"
- Check Safari > Develop > Allow JavaScript from Apple Events
- Ensure Safari is running and has a window open

### "input not found"
- Verify logged into gemini.google.com
- Check if Gemini UI changed (update INPUT_SELECTORS in gemini_bridge.py)

### "timeout" or incomplete response
- Increase timeout parameter
- Check network connection
- Verify Gemini Pro subscription (faster responses)

## Use Cases
1. **Free LLM API**: Replace paid APIs with Gemini Pro subscription
2. **Batch Processing**: Automate multiple queries via REST API
3. **Integration**: Connect Gemini to custom workflows/scripts
4. **A/B Testing**: Compare Gemini vs Grok responses side-by-side
5. **Multi-Model Strategy**: Use both Grok and Gemini for different tasks

## Credits
- Architecture: Based on grok-bridge by ythx-101
- Gemini adaptation: 驼哥的专属架构师 (Claude Opus 4.6)

## License
MIT
