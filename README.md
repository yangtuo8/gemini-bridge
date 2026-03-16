# Gemini Bridge

> Turn Google Gemini into a REST API + CLI tool. No API key needed.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform: macOS](https://img.shields.io/badge/Platform-macOS-blue.svg)](https://www.apple.com/macos/)
[![Python: 3.7+](https://img.shields.io/badge/Python-3.7+-green.svg)](https://www.python.org/)

## 🚀 Features

- **Zero API Key**: Uses your existing Gemini Pro subscription via Safari automation
- **Zero Permissions**: No Accessibility or System Events permissions needed
- **Zero Dependencies**: Pure Python stdlib + AppleScript
- **REST API**: Full HTTP API with JSON responses
- **CLI Tool**: Simple command-line interface
- **Concurrent Requests**: Thread-safe API server
- **Auto Response Detection**: Smart polling with stability checks

## 📋 Prerequisites

1. **macOS** with Safari
2. **Logged into** [gemini.google.com](https://gemini.google.com) (Gemini Pro recommended for faster responses)
3. **Safari Settings**:
   - Safari > Settings > Advanced > ✓ Show features for web developers
   - Safari > Develop > ✓ Allow JavaScript from Apple Events

## 🔧 Installation

```bash
# Clone the repository
git clone https://github.com/ythx-101/gemini-bridge.git
cd gemini-bridge

# Make scripts executable
chmod +x scripts/*.sh start_server.sh
```

## 📖 Usage

### REST API Mode (Recommended)

#### Start the server:
```bash
./start_server.sh
```

Server will start on `http://localhost:19999`

#### Send a query:
```bash
curl -X POST http://localhost:19999/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt":"What is quantum computing?","timeout":60}'
```

**Response:**
```json
{
  "status": "ok",
  "response": "Quantum computing is a type of computation that harnesses...",
  "elapsed": 12.3
}
```

#### Health check:
```bash
curl http://localhost:19999/health
```

**Response:**
```json
{
  "status": "ok",
  "url": "https://gemini.google.com/app/...",
  "on_gemini": true,
  "version": "v1"
}
```

#### Start new conversation:
```bash
curl -X POST http://localhost:19999/new
```

#### Read conversation history:
```bash
curl http://localhost:19999/history
```

### CLI Mode

```bash
./scripts/gemini_chat.sh "Explain blockchain in simple terms" --timeout 30
```

**Output:**
```
[gemini] New conversation...
[gemini] Sending (34 chars)...
[gemini] Baseline length: 189
[gemini] Waiting (max 30s)...
[gemini] Response detected, waiting for completion...
[gemini] Done (11x2s)
简单来说，区块链（Blockchain）就像一个全网共享的、不可随意篡改的公共数字账本...
```

## 🔌 API Endpoints

| Method | Path | Description | Parameters |
|--------|------|-------------|------------|
| POST | `/chat` | Send prompt and get response | `prompt` (string), `timeout` (int, default: 120) |
| POST | `/new` | Start new conversation | None |
| GET | `/health` | Check server and Safari status | None |
| GET | `/history` | Get current conversation content | None |

## 🎯 Use Cases

1. **Free LLM API**: Replace paid APIs with your Gemini Pro subscription
2. **Batch Processing**: Automate multiple queries via REST API
3. **Integration**: Connect Gemini to custom workflows/scripts
4. **A/B Testing**: Compare different LLM responses
5. **Multi-Model Strategy**: Use alongside other LLM bridges (e.g., grok-bridge)

## 🏗️ Architecture

```
┌─────────┐      ┌──────────────┐      ┌─────────────────┐      ┌──────────┐
│ Client  │─────▶│ REST API /   │─────▶│ Safari          │─────▶│ Gemini   │
│         │      │ CLI Script   │      │ (AppleScript +  │      │ Web UI   │
│         │◀─────│              │◀─────│  JS Injection)  │◀─────│          │
└─────────┘      └──────────────┘      └─────────────────┘      └──────────┘
```

### How It Works

1. **Input Injection**: Uses `document.execCommand('insertText')` to bypass React's controlled input
2. **Submit**: Clicks the send button via JavaScript (`button.click()`)
3. **Response Polling**: Monitors `document.body.innerText` every 2 seconds
4. **Stability Detection**: Waits for 2 consecutive identical reads
5. **Content Extraction**: Parses response after "Gemini said" marker
6. **Cleanup**: Removes UI artifacts (buttons, suggestions, etc.)

## ⚙️ Configuration

### Timeout Settings

**CLI:**
```bash
./scripts/gemini_chat.sh "your question" --timeout 60
```

**REST API:**
```json
{
  "prompt": "your question",
  "timeout": 60
}
```

### Port Configuration

Edit `start_server.sh` or run directly:
```bash
python3 scripts/gemini_bridge.py --port 8080
```

## 🔍 Troubleshooting

### "osascript error"
- ✓ Check: Safari > Develop > Allow JavaScript from Apple Events
- ✓ Ensure Safari is running with a window open

### "input not found"
- ✓ Verify you're logged into gemini.google.com
- ✓ Refresh the Gemini page
- ✓ Check if Gemini UI changed (update `INPUT_SELECTORS` in `gemini_bridge.py`)

### "timeout" or incomplete response
- ✓ Increase timeout parameter (default: 60s for CLI, 120s for API)
- ✓ Check network connection
- ✓ Verify Gemini Pro subscription (free tier may be slower)

### Response contains UI artifacts
- ✓ Update the `_clean()` method in `gemini_bridge.py`
- ✓ Add new patterns to the grep filter in `gemini_chat.sh`

## 🆚 Comparison with Other Tools

| Feature | Gemini Bridge | Official API | Selenium/Playwright |
|---------|---------------|--------------|---------------------|
| API Key Required | ❌ | ✅ | ❌ |
| Dependencies | None | SDK | Heavy (ChromeDriver, etc.) |
| Permissions | None | API Key | Accessibility |
| Speed | ~10-20s | ~2-5s | ~15-30s |
| Cost | Free (with Pro) | Pay-per-token | Free |
| Concurrent | ✅ | ✅ | ⚠️ (resource heavy) |

## 🤝 Related Projects

- [grok-bridge](https://github.com/ythx-101/grok-bridge) - Same architecture for Grok/X AI
- [claude-code](https://github.com/anthropics/claude-code) - Claude CLI tool

## 📝 Technical Details

### Key Differences from Grok Bridge

| Aspect | Grok Bridge | Gemini Bridge |
|--------|-------------|---------------|
| URL | grok.com | gemini.google.com |
| Input Element | `textarea` | `div[contenteditable=true]` |
| Send Button | `button[aria-label="Send"]` | `button[aria-label="Send message"]` |
| Response Marker | User prompt | "Gemini said" |
| Growth Threshold | 30 chars | 20 chars |
| Default Port | 19998 | 19999 |

### Performance Metrics

- **Simple queries** (e.g., "1+1"): ~10 seconds
- **Complex queries** (e.g., "Explain quantum physics"): ~20 seconds
- **REST API overhead**: ~1-2 seconds
- **Stability detection**: 2 consecutive identical reads (4 seconds minimum)

## 🔒 Security & Privacy

- **No credentials stored**: Uses your existing Safari login session
- **Local by default**: Server binds to `0.0.0.0` (change to `127.0.0.1` for localhost-only)
- **No data logging**: All conversations stay in your Safari session
- **Rate limiting**: Inherits Gemini's rate limits (respects ToS)

## ⚠️ Limitations

- **macOS only**: Requires Safari + AppleScript
- **Single Safari tab**: Uses the active Safari tab
- **No streaming**: Waits for complete response
- **UI dependent**: May break if Gemini changes their web UI
- **Rate limits**: Subject to Gemini's usage limits

## 🛠️ Development

### Project Structure
```
gemini-bridge/
├── scripts/
│   ├── gemini_bridge.py    # REST API server
│   └── gemini_chat.sh      # CLI tool
├── start_server.sh         # Quick start script
├── README.md               # This file
├── skill.md                # Claude Code skill definition
├── LICENSE                 # MIT License
└── .gitignore
```

### Testing

```bash
# Test CLI
./scripts/gemini_chat.sh "test question" --timeout 30

# Test REST API
./start_server.sh &
curl -X POST http://localhost:19999/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt":"test","timeout":30}'
```

## 📜 License

MIT License - see [LICENSE](LICENSE) file for details

## 👨‍💻 Credits

- **Architecture**: Based on [grok-bridge](https://github.com/ythx-101/grok-bridge) by ythx-101
- **Gemini Adaptation**: 驼哥的专属架构师 (Claude Opus 4.6)
- **Core Innovation**: Zero-permission Safari automation via AppleScript + JS injection

## 🌟 Star History

If you find this project useful, please consider giving it a star! ⭐

## 📮 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Support

- **Issues**: [GitHub Issues](https://github.com/ythx-101/gemini-bridge/issues)
- **Discussions**: [GitHub Discussions](https://github.com/ythx-101/gemini-bridge/discussions)

---

**Note**: This tool is for educational and personal use only. Please respect Google's Terms of Service and rate limits.
