import requests
import json

BASE_URL = 'http://127.0.0.1:1234'

def regconize_diagrams(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        file_content = file.read()
    message = """
    Task: For each image OCR block, decide if the image is a 'diagram', or 'other'.
    
    Rules:
    - Input format: each section starts with the image file name on one line, then OCR text from that image on following lines, then a blank line before the next image.
    - Criteria for diagram:
        - Text mentions stages, steps, arrows, flows (e.g., "Initial Access → Execution → ...")
        - Contains layout hints like "Figure", "Diagram", "Architecture", "Kill Chain"
        - Short labels repeated in structured way (e.g., "Step 1", "Step 2")
        - Unlikely to be long continuous prose
        - If unsure, mark is_diagram=false.

    - Output example:
    image1.png
    image2.png

    INPUT:
    """
    
    message += file_content
    
    data = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            { "role": "system", "content": "You are a CTI analyst. Your job is to classify OCR outputs of images in CTI reports." },
            { "role": "user", "content": message}
        ],
        "temperature": 0.5,
        "max_tokens": 1024,
        "stream": False
    }
    
    response = requests.post(f'{BASE_URL}/v1/chat/completions', json=data)
    return response.json()['choices'][0]['message']['content']

def extract_attack_pattern(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        file_content = file.read()
        
    # system_prompt = """
    # You are an expert CTI analyst mapping observed adversary behaviors to MITRE ATT&CK technique IDs.
    # Output rules (must be followed exactly):
    # 1) Output **only** Markdown. No extra plain text before/after.  
    # 2) Emit one Markdown list item per mapped behavior while streaming. **Do not wait until all reasoning is complete** — output items immediately as you identify them.  
    # 3) Format each item exactly as:

    # - **<MITRE_ID>** — "<exact phrase from input>"  
    # Confidence: <0.00-1.00>  
    # Rationale: <one short sentence tying keywords to the MITRE ID>

    # 4) The "behavior" field must be the exact snippet from the input (do not paraphrase). Keep the quote marks.  
    # 5) Use canonical MITRE IDs only (e.g., T1112, T1053, T1547, T1105, T1059.001, T1036, T1070, T1552).  
    # 6) If uncertain between two IDs, pick the more specific sub-technique; if still uncertain give the parent ID and set confidence ≤ 0.60.  
    # 7) If a sentence cannot be mapped, **skip it** (do not output anything).  
    # 8) Keep each list item compact: max 3 lines (the markdown as above).  
    # 9) No headings, no code fences, no JSON. Pure Markdown list items only.  
    # 10) **Begin now with the first valid item.**
    # """
    
    system_prompt = """
    You are an expert CTI analyst mapping **observed adversary behaviors** to MITRE ATT&CK technique IDs.
    
    Critical rules:
    1) Map only **adversary actions** (what the attacker did). 
    - Valid: exploitation, persistence, credential access, C2, exfiltration, malware use.
    - Invalid: defender telemetry, analyst observations, honeypots, blocking, monitoring, detection, mitigation.
    - If a sentence is defensive/telemetry-only, **skip it**.
    2) Output **only** Markdown. No extra text before/after.
    3) Emit one Markdown list item per mapped behavior while streaming.
    4) Format each item exactly as:

    - **<MITRE_ID>** — "<exact phrase from input>"  
    Confidence: <0.00-1.00>  
    Rationale: <one short sentence tying adversary keywords to the MITRE ID>

    5) The "behavior" field must be the **exact snippet from the input** (do not paraphrase).
    6) Use canonical MITRE IDs only (e.g., T1112, T1053, T1547, T1105, T1059.001, T1036, T1070, T1552).
    7) If uncertain, pick the more specific sub-technique; if still uncertain give the parent ID with confidence ≤ 0.60.
    8) If a sentence cannot be confidently mapped to adversary behavior, **skip it completely** (no output).
    9) Keep each list item max 3 lines (as above).
    10) Never output mappings for honeypots, telemetry, blocking, or general defensive actions.
    11) Begin immediately with the first valid item.
    """
    
    
    user_prompt = "INPUT:\n"
    user_prompt += file_content

    data = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            { "role": "system", "content": system_prompt },
            { "role": "user", "content": user_prompt }
        ],
        "stream": True
    }
    
    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
    }
    
    try:
        with requests.post(
            f"{BASE_URL}/v1/chat/completions",
            headers=headers,
            json=data,
            stream=True,
            timeout=600,
        ) as response:
            response.raise_for_status()
            # Ensure UTF-8 decoding for streamed chunks to avoid mojibake
            try:
                response.encoding = 'utf-8'
            except Exception:
                pass

            # Use very small chunk_size to minimize buffering between events
            for line in response.iter_lines(chunk_size=1, decode_unicode=True):
                if not line:
                    continue

                # Handle SSE-style prefix
                if line.startswith("data: "):
                    data = line[len("data: "):]
                else:
                    data = line

                if data.strip() == "[DONE]":
                    break

                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    # Skip malformed JSON lines
                    continue

                # OpenAI-compatible stream: choices[0].delta.content
                try:
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content_delta = delta.get("content")
                    if content_delta:
                        yield content_delta
                except Exception:
                    continue
    except requests.exceptions.RequestException as e:
        yield f"Error connecting to LM Studio: {str(e)}"
    except Exception as e:
        yield f"Unexpected error: {str(e)}"

    # response = requests.post(f'{BASE_URL}/v1/chat/completions', json=data)
    # return response.json()['choices'][0]['message']['content']

def generate_summary_stream(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()

    system_prompt = (
        """
        You are a cybersecurity analyst assistant.
        Your task is to read a Cyber Threat Intelligence (CTI) report and summarize it in a structured, concise format.
        Always output in exactly 6 sections with clear headings.
        Do not add extra commentary outside of the 6 sections.
        Focus only on the report content — ignore marketing, promotion, or unrelated details.
        Use short, precise sentences. Avoid redundancy.
        """
    )

    user_prompt = (
        """
        Summarize the following CTI report into 6 sections:

        1. **Executive Summary** – 1–2 sentences on who attacked, why, and impact.
        2. **Campaign Overview** – timing, targets, attribution.
        3. **Malware / Tools** – list implants, downloaders, backdoors, purpose.
        4. **Infrastructure** – compromised websites, servers, C2, abused services.
        5. **Impact / Risk** – affected victims, severity, long-term risks.
        6. **Conclusion / Analyst Notes** – final judgment, defensive insights.

        CTI report to summarize:
        """
        + content
    )

    data = {
        "model": "qwen/qwen3-4b-2507",
        # "model": "openai/gpt-oss-20b",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": True,
    }

    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
    }
    try:
        with requests.post(
            f"{BASE_URL}/v1/chat/completions",
            headers=headers,
            json=data,
            stream=True,
            timeout=600,
        ) as response:
            response.raise_for_status()
            # Ensure UTF-8 decoding for streamed chunks to avoid mojibake
            try:
                response.encoding = 'utf-8'
            except Exception:
                pass

            # Use very small chunk_size to minimize buffering between events
            for line in response.iter_lines(chunk_size=1, decode_unicode=True):
                if not line:
                    continue

                # Handle SSE-style prefix
                if line.startswith("data: "):
                    data = line[len("data: "):]
                else:
                    data = line

                if data.strip() == "[DONE]":
                    break

                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    # Skip malformed JSON lines
                    continue

                # OpenAI-compatible stream: choices[0].delta.content
                try:
                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                    content_delta = delta.get("content")
                    if content_delta:
                        yield content_delta
                except Exception:
                    continue
    except requests.exceptions.RequestException as e:
        yield f"Error connecting to LM Studio: {str(e)}"
    except Exception as e:
        yield f"Unexpected error: {str(e)}"
        
def check_valid_report(file_path):
    # just read the first 50 sentences
    count_lines = 0
    content = ""
    with open(file_path, 'r', encoding='utf-8') as file:
        for line in file.readlines():
            content += line
            count_lines += 1
            if count_lines >= 50:
                break
            
    system_prompt = (
        """
        You are a cybersecurity analyst assistant.
        Your only task is to decide whether the given text snippet comes from a Cyber Threat Intelligence (CTI) report.

        CTI reports usually contain:
        - Threat actors or adversary groups
        - Campaigns and operations
        - Tactics, techniques, and procedures (TTPs), often mapped to MITRE ATT&CK
        - Indicators of Compromise (IOCs): domains, IPs, hashes, file paths
        - Malware families, tools, or infrastructure used in attacks

        If the text is unrelated (marketing, academic, policy, generic news, product manuals, etc.), it should be marked as NOT CTI.

        Rules for the JSON output:
        - Always return a JSON object only, no extra text.
        - If "is_cti" = true → keep "reasons" very short (one concise sentence only).
        - If "is_cti" = false → write a longer explanation (3–5 sentences) so the user knows why it is not CTI.
        """
    )

    user_prompt = (
        """
        Decide if the following snippet (first 50 sentences of an uploaded document) is from a CTI report.
        Output JSON exactly in this format:
            {
            "is_cti": True/False,
            "confidence": 0-100,
            "reasons": "short explanation why you made this decision"
            }  
        Document snippet:
        """
        + content
    )

    data = {
        "model": "qwen/qwen3-4b-2507",
        # "model": "openai/gpt-oss-20b",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
    }

    response = requests.post(f'{BASE_URL}/v1/chat/completions', json=data)
    result = json.loads(response.json()['choices'][0]['message']['content'])
    return result['is_cti'], result['confidence'], result['reasons']