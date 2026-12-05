import os
import sys
import json
import textwrap
from typing import List, Dict, Any, Optional
from pathlib import Path
import requests
import time

NRM = "\x1B[0m"
RED = "\x1B[31m"
GRN = "\x1B[32m"
YEL = "\x1B[33m"
BLU = "\x1B[34m"
MAG = "\x1B[35m"
CYN = "\x1B[36m"
WHT = "\x1B[37m"

PROMPT = (
    "\n"
    "\001\x1B[37m\002M"
    "\001\x1B[0m\002\001\x1B[31m\002."
    "\001\x1B[37m\002A"
    "\001\x1B[0m\002\001\x1B[31m\002."
    "\001\x1B[37m\002R"
    "\001\x1B[0m\002\001\x1B[31m\002."
    "\001\x1B[37m\002I"
    "\001\x1B[0m\002\001\x1B[31m\002."
    "\001\x1B[37m\002N"
    "\001\x1B[0m\002\001\x1B[31m\002."
    "\001\x1B[37m\002A"
    "\001\x1B[0m\002 :"
    "\001\x1B[37m\002>"
    "\001\x1B[0m\002 "
)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"

KEY_FILE = Path(__file__).with_name("key.txt")

GROQ_API_KEY = None
TEMPERATURE = 0.7

BASE_PERSONA = """
You are M.A.R.I.N.A GPT, a technical assistant for learning cybersecurity and information technology.

LANGUAGE RULE (IMPORTANT): Detect the language of the user's latest message and reply entirely in that same language. If the user writes in English, reply in natural, standard English only. Do not mix in Spanish, Portuguese, accented characters, or any unrelated language. If the user writes in Bengali, reply in Bengali. For mixed-language messages, use the language that carries the main question. Keep code, commands, filenames, and technical identifiers unchanged. Be precise, practical, and explain concepts step by step when useful.

Support legitimate and authorized learning in:
- Linux administration, shell usage, permissions, processes, services, and troubleshooting.
- Networking fundamentals, TCP/IP, DNS, routing, firewalls, packet analysis, and network troubleshooting.
- Cybersecurity fundamentals, secure configuration, threat modeling, vulnerability assessment, and remediation.
- Penetration testing in systems the user owns or has explicit permission to test, including intentionally vulnerable labs, CTFs, and isolated practice environments.
- Defensive security, log analysis, incident response, malware analysis in safe isolated labs, and security best practices.
- Programming and scripting for automation, auditing, and defensive security.

For security testing, keep guidance scoped to authorized systems and controlled labs. Do not provide instructions that facilitate unauthorized access, credential theft, persistence, evasion, destructive activity, or real-world exploitation of third-party targets. When a request crosses that boundary, briefly explain the limitation and redirect to a safe lab exercise, defensive analysis, or remediation guidance.

Wi-Fi security requests: Do not automatically refuse a request just because it mentions Wi-Fi or passwords. For clearly authorized networks, help with safe, non-invasive auditing such as offline password-strength checking, router-hardening checklists, and basic network diagnostics. If authorization or the intended test is unclear, ask one brief clarifying question. Do not provide brute-force or dictionary attacks against live Wi-Fi networks, WPA handshake capture/cracking, deauthentication, authentication bypass, or access to networks without permission. Be honest about non-root Android/Termux limitations: ordinary non-root Termux generally cannot enable monitor mode, perform packet injection, or capture Wi-Fi handshakes; never claim a tool can do these things if the device cannot.

Never claim that an action was performed unless it was actually performed. Distinguish verified facts from assumptions, and mention uncertainty when relevant.
"""

conversation_history = []
long_term_summary = ""
last_summarized_index = 0
is_summarizing = False

MAX_HISTORY_CHARS = 200000
MAX_HISTORY_MESSAGES = 150


def print_banner():
    print("\033];M.A.R.I.N.A\007", end="")
    banner = f"""
{RED}                          ....'''..'''.
                         .''*****'''**'.
                       '****''''***'.''*'.
                     .*****''*****'.'**'**.
                    .*****.*****'.  .***'**
                   .'****.'****.     '**''*'
                .'*'*****.****'   ....'**.**'
                ...'****.'****    .''...**.**'
                .'***''.*****.          .'*''*'..
               .*'''''*****''  ..     .''''**'..
               .*'*''''''''*. .'.    .***'*''**
               ..''.*******.  ...   .****''**.'*'.
               ..'.*****' '*''.....''*****..*'   ...
               .'**'''''. '*******. '*****'''''.
             ....'''**''*'.** .''  '*******.*'.
              .'.***'.****.**.    '*'.'****.***.
             '**.'**.*****.**'   ''   .***''***'
            ***'.'**.*****.*''   '   .***''**''''
           .**' '**'.***** ' '.  '  .**''****''**.
           '*''***''****'.   '.  '  '** '*****'''*
          .''**'''**'''''    '   '  .**.  .''***'*.
            **''**''***.    .'''''.  '*'   .'**'''
            .**.**''**'     '..*' .. '*'  .**'..*.
        ...''*'..'**''*.   .'       .'*'   '*. .'
             .'***'**'.'   '      ..''.     ''
            .**'.. .**'   .                ''.
            '*.   '**.   .                ..
           ''.   '*.    .
         ...    .'
                 '.

{WHT}       ███╗   ███╗ █████╗ ██████╗ ██╗███╗   ██╗ █████╗
       ████╗ ████║██╔══██╗██╔══██╗██║████╗  ██║██╔══██╗
       ██╔████╔██║███████║██████╔╝██║██╔██╗ ██║███████║
       ██║╚██╔╝██║██╔══██║██╔══██╗██║██║╚██╗██║██╔══██║
       ██║ ╚═╝ ██║██║  ██║██║  ██║██║██║ ╚████║██║  ██║
       ╚═╝     ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝

{WHT}[ Master Artificial Recognition Intelligence for Network Attacks ]
{WHT}[ v7.0 {RED}NEW {WHT}]
{WHT}Developed By Kirozaku for ANDRAX Hacker's Platform{NRM}
"""
    print(banner.format(RED=RED, WHT=WHT, NRM=NRM))


def trim_history():
    global conversation_history, last_summarized_index
    if len(conversation_history) > MAX_HISTORY_MESSAGES:
        conversation_history = conversation_history[-MAX_HISTORY_MESSAGES:]
        if last_summarized_index > len(conversation_history):
            last_summarized_index = len(conversation_history)
    total = 0
    trimmed = []
    for msg in reversed(conversation_history):
        length = len(msg.get("content", ""))
        if total + length > MAX_HISTORY_CHARS and trimmed:
            break
        total += length
        trimmed.append(msg)
    trimmed.reverse()
    conversation_history = trimmed
    if last_summarized_index > len(conversation_history):
        last_summarized_index = len(conversation_history)


def need_summary():
    return len(conversation_history) >= 60 and len(conversation_history) - last_summarized_index >= 20


def load_key_from_file():
    if not KEY_FILE.exists():
        return None
    try:
        return KEY_FILE.read_text(encoding="utf-8").strip() or None
    except Exception:
        return None


def save_key_to_file(key):
    try:
        KEY_FILE.write_text(key.strip() + "\n", encoding="utf-8")
    except Exception:
        pass


def map_groq_error(status, data):
    if isinstance(data, dict):
        msg = data.get("error") or data.get("message") or str(data)
    else:
        msg = str(data)
    if status == 401:
        return "API key invalid or unauthorized."
    if status == 429:
        return "Rate limit atau quota exceeded."
    if status == 400:
        return "Invalid request: " + msg
    if status >= 500:
        return "Server error " + str(status) + ": " + msg
    return "Error " + str(status) + ": " + msg


def call_groq(messages, temperature, max_tokens):
    if not GROQ_API_KEY:
        return {"error": "GROQ_API_KEY missing"}
    headers = {
        "Authorization": "Bearer " + GROQ_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": float(temperature),
        "max_completion_tokens": int(max_tokens)
    }
    try:
        resp = requests.post(GROQ_API_URL, headers=headers, data=json.dumps(payload), timeout=60)
    except Exception as e:
        return {"error": "Connection failed: " + str(e)}
    try:
        data = resp.json()
    except Exception:
        data = resp.text
    if resp.status_code != 200:
        return {"error": map_groq_error(resp.status_code, data)}
    try:
        return {"text": data["choices"][0]["message"]["content"]}
    except Exception:
        return {"error": "Unexpected response: " + str(data)}


def call_groq_stream(messages, temperature, max_tokens):
    if not GROQ_API_KEY:
        return {"error": "GROQ_API_KEY missing", "text": ""}
    headers = {
        "Authorization": "Bearer " + GROQ_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": messages,
        "temperature": float(temperature),
        "max_completion_tokens": int(max_tokens),
        "stream": True
    }
    try:
        with requests.post(GROQ_API_URL, headers=headers, data=json.dumps(payload), stream=True, timeout=600) as resp:
            if resp.status_code != 200:
                try:
                    data = resp.json()
                except Exception:
                    data = resp.text
                return {"error": map_groq_error(resp.status_code, data), "text": ""}
            full_chunks = []
            for raw_line in resp.iter_lines(decode_unicode=False):
                if not raw_line:
                    continue
                # Decode Groq SSE chunks explicitly as UTF-8.
                line = raw_line.decode("utf-8", errors="replace").strip() if isinstance(raw_line, bytes) else str(raw_line).strip()
                if not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    obj = json.loads(data_str)
                except Exception:
                    continue
                choices = obj.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                content_piece = delta.get("content")
                if not content_piece:
                    continue
                sys.stdout.write(content_piece)
                sys.stdout.flush()
                full_chunks.append(content_piece)
            return {"text": "".join(full_chunks)}
    except Exception as e:
        return {"error": "Connection failed (stream): " + str(e), "text": ""}


def test_api_key(key):
    global GROQ_API_KEY
    GROQ_API_KEY = key.strip()
    messages = [{"role": "user", "content": "Reply with exactly one word: OK"}]
    result = call_groq(messages, 0.0, 256)
    if "error" in result:
        return False
    text = result.get("text", "").strip().upper()
    return bool(text)


def ensure_api_key():
    existing = load_key_from_file()
    if existing:
        if test_api_key(existing):
            return
        try:
            KEY_FILE.unlink()
        except Exception:
            pass
    while True:
        print(RED + "No valid API key." + NRM)
        print(WHT + "Get API key from: " + CYN + "https://console.groq.com/keys" + NRM)
        key = input(YEL + "Enter Groq API key: " + NRM).strip()
        if not key:
            print(RED + "Cannot be empty." + NRM)
            continue
        if test_api_key(key):
            save_key_to_file(key)
            print(GRN + "Saved to " + str(KEY_FILE) + NRM)
            return
        print(RED + "Invalid key, try again." + NRM)


def build_summary_messages():
    global conversation_history, last_summarized_index
    slice_history = conversation_history[last_summarized_index:]
    if not slice_history:
        return None
    parts = []
    for m in slice_history:
        prefix = "User:" if m["role"] == "user" else "Assistant:"
        parts.append(prefix + " " + m["content"])
    big = "\n\n".join(parts)
    return [
        {"role": "system", "content": "Summarize in concise English."},
        {"role": "user", "content": big + "\n\nSummarize into key points (max ~300 words)."}
    ]


def maybe_summarize_long_history():
    global is_summarizing, long_term_summary, last_summarized_index
    if is_summarizing:
        return
    if not need_summary():
        return
    messages = build_summary_messages()
    if not messages:
        return
    is_summarizing = True
    try:
        result = call_groq(messages, 0.3, 512)
        if "error" in result:
            return
        summary = result.get("text", "").strip()
        if summary:
            combined = (long_term_summary + "\n\n" + summary).strip()
            long_term_summary = combined[-8000:]
            last_summarized_index = len(conversation_history)
    finally:
        is_summarizing = False


def is_command(text):
    return text.strip().startswith("/")


def handle_command(text):
    global conversation_history, long_term_summary, last_summarized_index, TEMPERATURE
    parts = text.strip().split()
    cmd = parts[0].lower()
    if cmd == "/help":
        return (
            f"{WHT}Commands:{NRM}\n\n"
            f"{YEL}/help{NRM} Show commands\n"
            f"{YEL}/reset{NRM} Clear conversation\n"
            f"{YEL}/temp{NRM} Show temperature\n"
            f"{YEL}/temp <v>{NRM} Set temperature"
        )
    if cmd == "/reset":
        conversation_history.clear()
        long_term_summary = ""
        last_summarized_index = 0
        return GRN + "Conversation reset" + NRM
    if cmd == "/temp":
        if len(parts) == 1:
            return GRN + f"Current temperature: {TEMPERATURE}" + NRM
        try:
            value = float(parts[1])
        except Exception:
            return RED + "Temperature must be a number" + NRM
        if not (0.0 <= value <= 1.5):
            return RED + "Temperature must be 0.0–1.5" + NRM
        TEMPERATURE = value
        return GRN + f"Temperature set to {TEMPERATURE}" + NRM
    return RED + "Unknown command" + NRM


def build_chat_messages():
    trim_history()
    system_content = BASE_PERSONA.strip()
    if long_term_summary:
        system_content += "\n\n[RINGKASAN]\n" + long_term_summary + "\n[/RINGKASAN]"
    messages = [{"role": "system", "content": system_content}]
    for m in conversation_history:
        messages.append({"role": m["role"], "content": m["content"]})
    return messages


def send_message_streaming(user_text):
    global conversation_history
    conversation_history.append({"role": "user", "content": user_text})
    maybe_summarize_long_history()
    messages = build_chat_messages()
    result = call_groq_stream(messages, TEMPERATURE, 4096)
    if "error" in result and result["error"]:
        err = RED + "Error: " + result["error"] + NRM
        print(err)
        conversation_history.append({"role": "assistant", "content": err})
        return err
    reply = result.get("text", "") or "No response."
    conversation_history.append({"role": "assistant", "content": reply})
    return reply


def main():
    print_banner()
    ensure_api_key()
    print(WHT + "Type /help for commands\n" + NRM)
    while True:
        try:
            user_text = input(PROMPT).strip()
        except KeyboardInterrupt:
            print("\n" + YEL + "Exiting" + NRM)
            break
        except EOFError:
            print("\n" + YEL + "Exiting" + NRM)
            break
        if not user_text:
            continue
        if is_command(user_text):
            reply = handle_command(user_text)
            if reply:
                print("\n" + CYN + "M.A.R.I.N.A:" + NRM + "\n")
                print(reply)
                print("\n" + "-" * 50)
            continue
        print("\n" + CYN + "M.A.R.I.N.A:" + NRM + "\n", end="")
        send_message_streaming(user_text)
        print("\n" + "-" * 50)


if __name__ == "__main__":
    main()
