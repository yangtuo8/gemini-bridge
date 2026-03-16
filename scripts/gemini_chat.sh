#!/bin/bash
# gemini_chat.sh v1 — Turn Gemini into a CLI tool
# 基于 grok_chat.sh 架构，适配 Gemini 网页版
#
# Usage: bash gemini_chat.sh "your question" [--timeout 60]
#
# Requirements:
#   - macOS with Safari logged into gemini.google.com
#   - Safari > 开发 > 允许来自 Apple Events 的 JavaScript ✓

set -euo pipefail

PROMPT="${1:?Usage: gemini_chat.sh 'question' [--timeout 60]}"
TIMEOUT=60
shift || true
while [[ $# -gt 0 ]]; do
  case "$1" in
    --timeout) TIMEOUT="$2"; shift 2 ;;
    *) shift ;;
  esac
done

MAC_SSH="${MAC_SSH:-}"

run_cmd() {
  if [[ -n "$MAC_SSH" ]]; then
    $MAC_SSH "$*"
  else
    eval "$*"
  fi
}

run_js() {
  local js="$1"
  run_cmd "osascript -e 'tell application \"Safari\" to do JavaScript \"${js}\" in current tab of window 1'" 2>/dev/null
}

# Ensure the CGEvent helper exists
ensure_swift_helper() {
  run_cmd "cat > /tmp/gemini_keys.swift" << 'SWIFT'
import Foundation
import CoreGraphics

let args = CommandLine.arguments
guard args.count >= 2 else {
    print("Usage: gemini_keys paste|enter|paste_enter")
    exit(1)
}

func pressKey(_ keyCode: CGKeyCode, flags: CGEventFlags = [], delayUs: UInt32 = 30000) {
    let src = CGEventSource(stateID: .hidSystemState)
    let down = CGEvent(keyboardEventSource: src, virtualKey: keyCode, keyDown: true)!
    let up = CGEvent(keyboardEventSource: src, virtualKey: keyCode, keyDown: false)!
    if !flags.isEmpty { down.flags = flags; up.flags = flags }
    down.post(tap: .cghidEventTap)
    usleep(delayUs)
    up.post(tap: .cghidEventTap)
    usleep(delayUs)
}

switch args[1] {
case "paste":
    pressKey(9, flags: .maskCommand)  // Cmd+V
case "enter":
    pressKey(36)  // Enter/Return
case "paste_enter":
    pressKey(9, flags: .maskCommand)
    usleep(500000)  // 0.5s between paste and enter
    pressKey(36)
default:
    print("Unknown command: \(args[1])")
    exit(1)
}
SWIFT
  run_cmd "swift -O /tmp/gemini_keys.swift paste 2>/dev/null && echo 'helper ok'" >/dev/null 2>&1 || true
}

# --- Step 0: Prepare Swift helper ---
ensure_swift_helper

# --- Step 1: New conversation ---
echo "[gemini] New conversation..." >&2
run_cmd "osascript -e 'tell application \"Safari\" to set URL of current tab of window 1 to \"https://gemini.google.com/\"'" 2>/dev/null
sleep 5

# --- Step 2: Activate Safari + focus input ---
echo "[gemini] Sending (${#PROMPT} chars)..." >&2
run_cmd "osascript -e 'tell application \"Safari\" to activate'" 2>/dev/null
sleep 1
run_js "var input=document.querySelector('div[contenteditable=true]')||document.querySelector('[role=textbox]');if(input){input.focus();input.click();}"
sleep 0.5

# Get baseline page length BEFORE submitting
INITIAL_LEN=$(run_js "String(Math.floor(document.body.innerText.length))" 2>/dev/null | grep -oE '^[0-9]+$' || echo "500")
echo "[gemini] Baseline length: $INITIAL_LEN" >&2

# --- Step 3: Paste + Submit via CGEvent ---
printf '%s' "$PROMPT" | run_cmd pbcopy
sleep 0.3

run_cmd "swift /tmp/gemini_keys.swift paste_enter" 2>/dev/null

# --- Step 4: Poll for response ---
echo "[gemini] Waiting (max ${TIMEOUT}s)..." >&2
PREV=""
STABLE=0
HAS_REPLY=false
sleep 3

for ((i=1; i<=TIMEOUT; i++)); do
  sleep 2
  CURRENT=$(run_js "document.body.innerText.substring(0,8000)" 2>/dev/null || echo "")
  CURRENT_LEN=${#CURRENT}

  # Wait until page content grows (Gemini started replying) - 降低到 20 字符
  if [[ "$HAS_REPLY" == "false" ]]; then
    if [[ $CURRENT_LEN -gt $((INITIAL_LEN + 20)) ]]; then
      HAS_REPLY=true
      echo "[gemini] Response detected, waiting for completion..." >&2
    fi
    PREV="$CURRENT"
    ((i % 10 == 0)) && echo "[gemini] Waiting for response... ${i}x2s" >&2
    continue
  fi

  # Once reply detected, check for stability
  if [[ -n "$CURRENT" && "$CURRENT" == "$PREV" ]]; then
    STABLE=$((STABLE + 1))
    [[ $STABLE -ge 2 ]] && { echo "[gemini] Done (${i}x2s)" >&2; break; }
  else
    STABLE=0
  fi
  PREV="$CURRENT"
  ((i % 5 == 0)) && echo "[gemini] Polling... ${i}x2s (stable=$STABLE)" >&2
done

[[ "$HAS_REPLY" == "false" ]] && { echo "[gemini] Error: no response detected (submit may have failed)" >&2; exit 1; }
[[ $STABLE -lt 2 ]] && echo "[gemini] Warning: timeout, response may be incomplete" >&2

# --- Step 5: Extract reply ---
FULL=$(run_js "document.body.innerText" 2>/dev/null || echo "")

# 提取 "Gemini said" 之后的内容
echo "$FULL" | awk '
  BEGIN { found=0; in_response=0 }
  /Gemini said/ { in_response=1; next }
  in_response { print }
' | grep -vE "^(Show thinking|Upgrade to|Tools|Pro|Gemini is AI|Conversation with Gemini|You said|需要我帮|还有其他|有什么|想要|可以帮).*$" \
  | sed '/^$/d' \
  | head -100
