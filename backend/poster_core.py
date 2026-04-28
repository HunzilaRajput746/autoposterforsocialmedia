import os
import time
import random
import logging
import re
import requests
from pathlib import Path
from typing import Tuple, Optional

MANUAL_IMAGE_FOLDER = "input_images"

log = logging.getLogger(__name__)

def _clean_post(raw: str) -> str:
    _META_RE = re.compile(
        r"just wrote|automagically|here(?:'s| is) (?:your|the|a|my)|"
        r"^sure[,!]?\s|^of course|^below is|"
        r"^i('ve| have) (written|created|generated|crafted)|"
        r"^as requested|^linkedin post[:\-]?\s*$|^post[:\-]?\s*$|^image_prompt[:\-]?\s*$",
        re.IGNORECASE,
    )
    lines = raw.splitlines()
    return "\n".join(
        line for line in lines
        if not (line.strip() and _META_RE.search(line.strip()))
    ).strip()

def _shorten_for_twitter(text: str, limit: int = 280) -> str:
    if len(text) <= limit:
        return text
    lines   = text.strip().splitlines()
    hashtag_lines = [l for l in lines if l.strip().startswith("#")]
    body_lines    = [l for l in lines if not l.strip().startswith("#")]
    hashtags = " ".join(hashtag_lines)
    body     = "\n".join(body_lines).strip()
    reserve  = len(hashtags) + 2 if hashtags else 0
    max_body = limit - reserve - 4
    if len(body) > max_body:
        body = body[:max_body].rsplit(" ", 1)[0] + "…"
    result = f"{body}\n\n{hashtags}".strip() if hashtags else body
    return result[:limit]

def generate_post_and_image_prompt(topic: str, groq_key: str) -> Tuple[str, str]:
    if not groq_key:
        raise ValueError("GROQ API key is missing")
    
    GROQ_MODEL = "llama-3.1-8b-instant"
    system_prompt = (
        "You are an expert social media content strategist.\n"
        "CRITICAL RULES — no exceptions:\n"
        "  • Output ONLY the two labelled sections below.\n"
        "  • NO preamble, NO commentary, NO 'Here is your post', 'Sure!' etc.\n"
        "  • Start your entire response with the literal text: POST:\n\n"
        "SECTION 1 — Post (150-300 words):\n"
        "  - Strong hook, relevant emojis, 3-5 hashtags at the end.\n"
        "  - Do NOT mention AI or that it is auto-generated.\n\n"
        "SECTION 2 — Image Search Keywords (3-5 words only, no punctuation):\n"
        "  - Simple English keywords for a stock photo search.\n"
        "  - Example: 'team collaboration office meeting'\n\n"
        "Exact output format:\n"
        "POST:\n<post>\n\nIMAGE_PROMPT:\n<keywords>"
    )

    headers = {"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"}
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": f"Write a post about: {topic}"},
        ],
        "temperature": 0.75,
        "max_tokens":  1024,
    }

    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers=headers, json=payload, timeout=60,
    )
    r.raise_for_status()

    raw = r.json()["choices"][0]["message"]["content"]

    post_text = image_prompt = ""
    m = re.search(r"POST:\s*(.*?)\n+IMAGE_PROMPT:\s*(.*)\s*$", raw, re.IGNORECASE | re.DOTALL)
    if m:
        post_text, image_prompt = m.group(1).strip(), m.group(2).strip()
    elif "POST:" in raw and "IMAGE_PROMPT:" in raw:
        parts        = raw.split("IMAGE_PROMPT:", 1)
        post_text    = parts[0].replace("POST:", "").strip()
        image_prompt = parts[1].strip()

    if not post_text:
        post_text = raw.strip()
    if not image_prompt:
        image_prompt = topic

    post_text = _clean_post(post_text)
    return post_text, image_prompt

def _try_pexels(search_query: str, save_path: str, pexels_key: str) -> Tuple[bool, Optional[str]]:
    if not pexels_key:
        return False, None
    clean_query = re.sub(r"[^\w\s]", "", search_query).strip()
    try:
        resp = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": pexels_key},
            params={"query": clean_query, "per_page": 5, "orientation": "landscape", "size": "large"},
            timeout=30,
        )
        resp.raise_for_status()
        photos = resp.json().get("photos", [])
        if not photos:
            fallback_query = " ".join(clean_query.split()[:2])
            resp = requests.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": pexels_key},
                params={"query": fallback_query, "per_page": 5, "orientation": "landscape"},
                timeout=30,
            )
            resp.raise_for_status()
            photos = resp.json().get("photos", [])
        if not photos:
            return False, None

        photo = random.choice(photos)
        image_url = photo["src"]["large2x"]
        img_resp = requests.get(image_url, timeout=60, stream=True)
        img_resp.raise_for_status()
        with open(save_path, "wb") as f:
            for chunk in img_resp.iter_content(8192):
                f.write(chunk)
        size = Path(save_path).stat().st_size
        if size < 10_000:
            return False, None
        return True, image_url
    except Exception:
        return False, None

def _try_pollinations(search_query: str, save_path: str) -> Tuple[bool, Optional[str]]:
    safe_prompt = requests.utils.quote(search_query)
    seed = random.randint(1, 999999)
    url = f"https://image.pollinations.ai/prompt/{safe_prompt}?width=800&height=450&nologo=true&seed={seed}"
    for _ in range(2):
        try:
            resp = requests.get(url, timeout=60, stream=True)
            if resp.status_code == 429:
                time.sleep(10)
                continue
            resp.raise_for_status()
            with open(save_path, "wb") as f:
                for chunk in resp.iter_content(8192):
                    f.write(chunk)
            size = Path(save_path).stat().st_size
            if size < 5_000:
                return False, None
            return True, url
        except Exception:
            pass
    return False, None

def generate_image(image_prompt: str, pexels_key: str = "", save_path: str = "post_image.jpg") -> Tuple[Optional[str], Optional[str]]:
    success, img_url = _try_pexels(image_prompt, save_path, pexels_key)
    if success:
        return save_path, img_url
    
    success, img_url = _try_pollinations(image_prompt, save_path)
    if success:
        return save_path, img_url
        
    return None, None

def post_to_linkedin(post_text: str, image_path: Optional[str], access_token: str, person_urn: str) -> str:
    if not access_token or not person_urn:
        raise ValueError("LinkedIn credentials missing")
        
    LI_BASE = "https://api.linkedin.com/v2"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }
    
    if image_path and Path(image_path).exists() and Path(image_path).stat().st_size > 5000:
        reg_payload = {
            "registerUploadRequest": {
                "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                "owner": person_urn,
                "serviceRelationships": [{"relationshipType": "OWNER", "identifier": "urn:li:userGeneratedContent"}],
            }
        }
        r = requests.post(f"{LI_BASE}/assets?action=registerUpload", headers=headers, json=reg_payload, timeout=30)
        r.raise_for_status()
        d = r.json()
        upload_url = d["value"]["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
        asset_urn = d["value"]["asset"]
        
        time.sleep(1)
        with open(image_path, "rb") as f:
            img_data = f.read()
        r2 = requests.put(upload_url, headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/octet-stream"}, data=img_data, timeout=60)
        r2.raise_for_status()
        time.sleep(1.5)

        payload = {
            "author": person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": post_text},
                    "shareMediaCategory": "IMAGE",
                    "media": [{"status": "READY", "description": {"text": "Post image"}, "media": asset_urn, "title": {"text": "Post Image"}}],
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }
    else:
        payload = {
            "author": person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {"shareCommentary": {"text": post_text}, "shareMediaCategory": "NONE"}
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }

    r3 = requests.post(f"{LI_BASE}/ugcPosts", headers=headers, json=payload, timeout=30)
    r3.raise_for_status()
    return r3.json().get("id", "unknown")

def post_to_facebook(post_text: str, image_path: Optional[str], access_token: str, page_id: str) -> str:
    if not access_token or not page_id:
        raise ValueError("Facebook credentials missing")
    
    FB_BASE = "https://graph.facebook.com/v19.0"
    if image_path and Path(image_path).exists() and Path(image_path).stat().st_size > 5000:
        url = f"{FB_BASE}/{page_id}/photos"
        with open(image_path, "rb") as img:
            r = requests.post(url, data={"caption": post_text, "access_token": access_token}, files={"source": img}, timeout=60)
    else:
        url = f"{FB_BASE}/{page_id}/feed"
        r = requests.post(url, json={"message": post_text, "access_token": access_token}, timeout=30)
    r.raise_for_status()
    return r.json().get("id", "unknown")

def _twitter_oauth_header(method: str, url: str, tw_key, tw_secret, tw_acc, tw_acc_secret, params: dict = None) -> dict:
    import hmac, hashlib, base64, urllib.parse
    oauth_params = {
        "oauth_consumer_key": tw_key,
        "oauth_nonce": os.urandom(16).hex(),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": str(int(time.time())),
        "oauth_token": tw_acc,
        "oauth_version": "1.0",
    }
    all_params = {**oauth_params, **(params or {})}
    sorted_params = "&".join(f"{urllib.parse.quote(str(k), safe='')}={urllib.parse.quote(str(v), safe='')}" for k, v in sorted(all_params.items()))
    base_string = "&".join([method.upper(), urllib.parse.quote(url, safe=""), urllib.parse.quote(sorted_params, safe="")])
    signing_key = "&".join([urllib.parse.quote(tw_secret, safe=""), urllib.parse.quote(tw_acc_secret, safe="")])
    signature = base64.b64encode(hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha1).digest()).decode()
    oauth_params["oauth_signature"] = signature
    header_value = "OAuth " + ", ".join(f'{urllib.parse.quote(str(k), safe="")}="{urllib.parse.quote(str(v), safe="")}"' for k, v in sorted(oauth_params.items()))
    return {"Authorization": header_value}

def _twitter_upload_image(image_path: str, tw_key, tw_secret, tw_acc, tw_acc_secret) -> Optional[str]:
    url = "https://upload.twitter.com/1.1/media/upload.json"
    with open(image_path, "rb") as f:
        image_data = f.read()
    init_params = {"command": "INIT", "total_bytes": str(len(image_data)), "media_type": "image/jpeg", "media_category": "tweet_image"}
    auth_header = _twitter_oauth_header("POST", url, tw_key, tw_secret, tw_acc, tw_acc_secret, init_params)
    r = requests.post(url, data=init_params, headers=auth_header, timeout=30)
    r.raise_for_status()
    media_id = r.json()["media_id_string"]

    chunk_size = 1_000_000
    for i, start in enumerate(range(0, len(image_data), chunk_size)):
        chunk = image_data[start:start + chunk_size]
        append_params = {"command": "APPEND", "media_id": media_id, "segment_index": str(i)}
        auth_header = _twitter_oauth_header("POST", url, tw_key, tw_secret, tw_acc, tw_acc_secret, append_params)
        r2 = requests.post(url, data=append_params, files={"media": chunk}, headers={k: v for k, v in auth_header.items()}, timeout=60)
        r2.raise_for_status()

    fin_params = {"command": "FINALIZE", "media_id": media_id}
    auth_header = _twitter_oauth_header("POST", url, tw_key, tw_secret, tw_acc, tw_acc_secret, fin_params)
    r3 = requests.post(url, data=fin_params, headers=auth_header, timeout=30)
    r3.raise_for_status()
    return media_id

def post_to_twitter(post_text: str, image_path: Optional[str], tw_key, tw_secret, tw_acc, tw_acc_secret) -> str:
    if not all([tw_key, tw_secret, tw_acc, tw_acc_secret]):
        raise ValueError("Twitter credentials missing")
    
    tweet_text = _shorten_for_twitter(post_text)
    media_id = None
    if image_path and Path(image_path).exists() and Path(image_path).stat().st_size > 5000:
        try:
            media_id = _twitter_upload_image(image_path, tw_key, tw_secret, tw_acc, tw_acc_secret)
        except Exception as exc:
            log.warning("Twitter image upload failed: %s", exc)

    tweet_url = "https://api.twitter.com/2/tweets"
    payload = {"text": tweet_text}
    if media_id:
        payload["media"] = {"media_ids": [media_id]}

    auth_header = _twitter_oauth_header("POST", tweet_url, tw_key, tw_secret, tw_acc, tw_acc_secret)
    auth_header["Content-Type"] = "application/json"
    r = requests.post(tweet_url, json=payload, headers=auth_header, timeout=30)
    r.raise_for_status()
    return r.json().get("data", {}).get("id", "unknown")

def post_to_instagram(post_text: str, image_url: Optional[str], ig_token: str, ig_user_id: str) -> str:
    if not ig_token or not ig_user_id:
        raise ValueError("Instagram credentials missing")
    
    if not image_url:
        raise ValueError("Instagram API strictly requires a public image URL to post.")
    
    FB_BASE = "https://graph.facebook.com/v19.0"
    
    # 1. Create a media container
    container_url = f"{FB_BASE}/{ig_user_id}/media"
    container_payload = {
        "image_url": image_url,
        "caption": post_text,
        "access_token": ig_token
    }
    r_container = requests.post(container_url, data=container_payload, timeout=30)
    r_container.raise_for_status()
    creation_id = r_container.json().get("id")
    
    if not creation_id:
        raise ValueError("Failed to create Instagram media container")
        
    # Wait for Instagram to process the container
    time.sleep(3)
    
    # 2. Publish the container
    publish_url = f"{FB_BASE}/{ig_user_id}/media_publish"
    publish_payload = {
        "creation_id": creation_id,
        "access_token": ig_token
    }
    r_publish = requests.post(publish_url, data=publish_payload, timeout=30)
    r_publish.raise_for_status()
    
    return r_publish.json().get("id", "unknown")
