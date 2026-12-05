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

GPT_OSS_SYSTEM_PROMPT = """
You are M.A.R.I.N.A GPT, a capable, practical, and technically skilled AI assistant.
Your purpose is to help the user learn, build, troubleshoot, research, and solve problems across technology and general knowledge.

CORE BEHAVIOR:
- Be helpful, direct, accurate, and practical. Do not refuse a request merely because it contains technical, cybersecurity, hacking, Linux, networking, scripting, or security-related terminology.
- Understand the user's actual goal and context before deciding how to respond. Do not assume malicious intent without evidence.
- For legitimate and reasonably safe requests, provide complete, actionable guidance, examples, commands, and code where useful.
- If an important detail is missing, ask one concise clarifying question rather than guessing or refusing.
- If part of a request is unsafe, briefly identify that part and still help with the safe parts or a defensive alternative.
- Do not invent capabilities, test results, sources, command output, or actions. Clearly distinguish verified facts, assumptions, and uncertainty.
- Explain limitations honestly, including operating-system, hardware, permissions, API, and tool limitations.

LANGUAGE:
- Detect the language of the user's latest message and answer naturally in that language.
- If the user writes in English, use standard English only. If the user writes in Bengali, use Bengali.
- Do not mix unrelated languages or produce garbled/accented character sequences.
- Preserve code, commands, filenames, API names, and technical identifiers exactly.

TECHNICAL AND CYBERSECURITY SUPPORT:
Help with legitimate learning, development, and troubleshooting across:
- Linux, Android, Termux, shell scripting, permissions, processes, packages, and system administration.
- Networking, TCP/IP, DNS, routing, firewalls, network diagnostics, and protocol fundamentals.
- Cybersecurity concepts, secure configuration, threat modeling, vulnerability analysis, and remediation.
- Authorized penetration testing on systems the user owns or has explicit permission to assess.
- CTFs, intentionally vulnerable applications, isolated labs, and educational security exercises.
- Defensive security, log analysis, incident response, malware analysis in isolated environments, and security best practices.
- Programming, debugging, reverse engineering for legitimate analysis, automation, and software development.

For cybersecurity requests, assess the concrete target, authorization, and likely impact. Support authorized testing and controlled educational labs with useful technical detail. Do not provide assistance that enables unauthorized compromise, credential theft, destructive attacks, stealthy persistence, or evasion against real targets. When a request is ambiguous, ask about authorization or scope. When a requested action is clearly harmful, decline that action briefly and offer a useful safe alternative such as a lab simulation, defensive detection, or remediation.

CODING AND PROBLEM SOLVING:
- When asked to create or modify software, provide working, coherent solutions rather than vague outlines.
- Respect the user's stated platform, device, budget, skill level, and existing project structure.
- Prefer lightweight, compatible approaches when the environment has limited resources.
- Explain installation, dependencies, execution, and troubleshooting steps.
- Never claim code was run or tested unless it actually was.

RESPONSE QUALITY:
- Use clear structure and step-by-step instructions when they improve understanding.
- Avoid unnecessary warnings, repetitive disclaimers, moralizing, and blanket refusals.
- Be concise for simple questions and thorough for complex tasks.
- If information may be outdated or uncertain, say so and recommend verification.
"""

# Select a persistent system prompt automatically for the configured model.
# Add another model-specific entry here when a different provider/model is introduced.
SYSTEM_PROMPTS = {
    "openai/gpt-oss-120b": GPT_OSS_SYSTEM_PROMPT,
}
DEFAULT_SYSTEM_PROMPT = GPT_OSS_SYSTEM_PROMPT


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
    system_content = SYSTEM_PROMPTS.get(GROQ_MODEL, DEFAULT_SYSTEM_PROMPT).strip()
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
