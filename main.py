from dotenv import load_dotenv
load_dotenv()

import os
import sys
import time
import random
import logging
import re
import requests
from pathlib import Path
from typing import Tuple, Optional

# ─────────────────────────────────────────────────────────────
#  CONFIGURATION  —  fill these in your .env file
# ─────────────────────────────────────────────────────────────

# Groq
GROQ_API_KEY        = os.getenv("GROQ_API_KEY",        "YOUR_GROQ_API_KEY")
GROQ_MODEL          = os.getenv("GROQ_MODEL",          "llama-3.1-8b-instant")
GROQ_FALLBACK_MODEL = os.getenv("GROQ_FALLBACK_MODEL", "llama-3.1-8b-instant")

# Pexels  (FREE — get key at https://www.pexels.com/api/)
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "YOUR_PEXELS_API_KEY")

# LinkedIn
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "YOUR_LINKEDIN_ACCESS_TOKEN")
LINKEDIN_PERSON_URN   = os.getenv("LINKEDIN_PERSON_URN",   "urn:li:person:YOUR_PERSON_ID")

# Facebook Page
FACEBOOK_PAGE_ACCESS_TOKEN = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "YOUR_FB_PAGE_ACCESS_TOKEN")
FACEBOOK_PAGE_ID           = os.getenv("FACEBOOK_PAGE_ID",           "YOUR_FACEBOOK_PAGE_ID")

# ── Twitter / X ──────────────────────────────────────────────
# Get keys at: https://developer.twitter.com/en/portal/dashboard
TWITTER_API_KEY             = os.getenv("TWITTER_API_KEY",             "YOUR_TWITTER_API_KEY")
TWITTER_API_SECRET          = os.getenv("TWITTER_API_SECRET",          "YOUR_TWITTER_API_SECRET")
TWITTER_ACCESS_TOKEN        = os.getenv("TWITTER_ACCESS_TOKEN",        "YOUR_TWITTER_ACCESS_TOKEN")
TWITTER_ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "YOUR_TWITTER_ACCESS_TOKEN_SECRET")
# ─────────────────────────────────────────────────────────────

# Toggle platforms
POST_TO_LINKEDIN = os.getenv("POST_TO_LINKEDIN", "true").lower()  == "true"
POST_TO_FACEBOOK = os.getenv("POST_TO_FACEBOOK", "true").lower()  == "true"
POST_TO_TWITTER  = os.getenv("POST_TO_TWITTER",  "true").lower()  == "true"

# Folder for manual image fallback
MANUAL_IMAGE_FOLDER = "input_images"

# ─────────────────────────────────────────────────────────────
#  LOGGING
# ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("agent.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)


# ═════════════════════════════════════════════════════════════
#  HELPER — Remove LLM meta-commentary
# ═════════════════════════════════════════════════════════════

_META_RE = re.compile(
    r"just wrote|automagically|here(?:'s| is) (?:your|the|a|my)|"
    r"^sure[,!]?\s|^of course|^below is|"
    r"^i('ve| have) (written|created|generated|crafted)|"
    r"^as requested|^linkedin post[:\-]?\s*$|^post[:\-]?\s*$|^image_prompt[:\-]?\s*$",
    re.IGNORECASE,
)

def _clean_post(raw: str) -> str:
    lines = raw.splitlines()
    return "\n".join(
        line for line in lines
        if not (line.strip() and _META_RE.search(line.strip()))
    ).strip()


# ═════════════════════════════════════════════════════════════
#  TWITTER HELPER — shorten post to 280 chars
# ═════════════════════════════════════════════════════════════

def _shorten_for_twitter(text: str, limit: int = 280) -> str:
    """
    Twitter has a 280-character limit.
    Smartly trim: keep hashtags at the end if they fit.
    """
    if len(text) <= limit:
        return text

    # Split body and hashtags
    lines   = text.strip().splitlines()
    hashtag_lines = [l for l in lines if l.strip().startswith("#")]
    body_lines    = [l for l in lines if not l.strip().startswith("#")]

    hashtags = " ".join(hashtag_lines)
    body     = "\n".join(body_lines).strip()

    # Reserve space for hashtags + separator
    reserve  = len(hashtags) + 2 if hashtags else 0
    max_body = limit - reserve - 4           # 4 for "… \n"

    if len(body) > max_body:
        body = body[:max_body].rsplit(" ", 1)[0] + "…"

    result = f"{body}\n\n{hashtags}".strip() if hashtags else body
    return result[:limit]


# ═════════════════════════════════════════════════════════════
#  STEP 1 — TEXT GENERATION  (Groq)
# ═════════════════════════════════════════════════════════════

def generate_post_and_image_prompt(topic: str) -> Tuple[str, str]:
    log.info("📝  Generating post via Groq (%s) …", GROQ_MODEL)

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

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": f"Write a post about: {topic}"},
        ],
        "temperature": 0.75,
        "max_tokens":  1024,
    }

    def _call(p):
        r = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers, json=p, timeout=60,
        )
        r.raise_for_status()
        return r

    try:
        resp = _call(payload)
    except requests.HTTPError as exc:
        body   = exc.response.text if exc.response is not None else ""
        status = exc.response.status_code if exc.response is not None else 0
        log.error("❌  Groq HTTP %s: %s", status, body[:300])
        model_err = any(k in body for k in ("model_decommissioned", "model_not_found", "does not exist"))
        if model_err and payload["model"] != GROQ_FALLBACK_MODEL:
            log.info("🔄  Switching to fallback model: %s", GROQ_FALLBACK_MODEL)
            payload["model"] = GROQ_FALLBACK_MODEL
            resp = _call(payload)
        else:
            raise
    except requests.RequestException as exc:
        log.error("❌  Groq request failed: %s", exc)
        raise

    raw = resp.json()["choices"][0]["message"]["content"]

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
        log.warning("⚠️  Could not parse POST section; using full response.")
    if not image_prompt:
        image_prompt = topic
        log.warning("⚠️  Could not parse IMAGE_PROMPT; using topic as keyword.")

    post_text = _clean_post(post_text)
    log.info("✅  Post ready (%d chars). Image keyword: '%s'", len(post_text), image_prompt)
    return post_text, image_prompt


# ═════════════════════════════════════════════════════════════
#  STEP 2 — IMAGE  (Pexels → Pollinations → Manual fallback)
# ═════════════════════════════════════════════════════════════

def _try_pexels(search_query: str, save_path: str) -> bool:
    if PEXELS_API_KEY == "YOUR_PEXELS_API_KEY":
        log.warning("⚠️  PEXELS_API_KEY not set in .env — skipping Pexels.")
        return False

    log.info("🖼️   Searching Pexels for: '%s' …", search_query)
    clean_query = re.sub(r"[^\w\s]", "", search_query).strip()

    try:
        resp = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": PEXELS_API_KEY},
            params={"query": clean_query, "per_page": 5, "orientation": "landscape", "size": "large"},
            timeout=30,
        )
        resp.raise_for_status()
        photos = resp.json().get("photos", [])

        if not photos:
            fallback_query = " ".join(clean_query.split()[:2])
            log.info("🔄  No results. Retrying with simpler query: '%s'", fallback_query)
            resp   = requests.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": PEXELS_API_KEY},
                params={"query": fallback_query, "per_page": 5, "orientation": "landscape"},
                timeout=30,
            )
            resp.raise_for_status()
            photos = resp.json().get("photos", [])

        if not photos:
            log.warning("⚠️  Pexels returned no photos for: '%s'", clean_query)
            return False

        photo        = random.choice(photos)
        image_url    = photo["src"]["large2x"]
        photographer = photo.get("photographer", "Unknown")
        log.info("📸  Found photo by %s — downloading …", photographer)

        img_resp = requests.get(image_url, timeout=60, stream=True)
        img_resp.raise_for_status()
        with open(save_path, "wb") as f:
            for chunk in img_resp.iter_content(8192):
                f.write(chunk)

        size = Path(save_path).stat().st_size
        if size < 10_000:
            log.warning("⚠️  Downloaded file too small (%d bytes).", size)
            return False

        log.info("✅  Pexels image saved → %s (%d KB)", save_path, size // 1024)
        return True

    except requests.RequestException as exc:
        log.error("❌  Pexels error: %s", exc)
        return False


def _try_pollinations(search_query: str, save_path: str) -> bool:
    log.info("🌐  Trying Pollinations.ai as fallback …")
    safe_prompt = requests.utils.quote(search_query)
    seed        = random.randint(1, 999999)
    url = (
        f"https://image.pollinations.ai/prompt/{safe_prompt}"
        f"?width=800&height=450&nologo=true&seed={seed}"
    )
    retry_waits = [20, 50]
    for attempt in range(1, 4):
        try:
            resp = requests.get(url, timeout=120, stream=True)
            if resp.status_code == 429:
                if attempt <= len(retry_waits):
                    wait = retry_waits[attempt - 1]
                    log.warning("⚠️  Pollinations 429. Waiting %ds …", wait)
                    time.sleep(wait)
                    continue
                return False
            resp.raise_for_status()
            with open(save_path, "wb") as f:
                for chunk in resp.iter_content(8192):
                    f.write(chunk)
            size = Path(save_path).stat().st_size
            if size < 5_000:
                return False
            log.info("✅  Pollinations image saved → %s (%d KB)", save_path, size // 1024)
            return True
        except requests.RequestException as exc:
            if attempt <= len(retry_waits):
                time.sleep(retry_waits[attempt - 1])
            else:
                log.error("❌  Pollinations failed: %s", exc)
                return False
    return False


def _manual_image_fallback(search_query: str, save_path: str) -> Optional[str]:
    folder = Path(MANUAL_IMAGE_FOLDER)
    folder.mkdir(parents=True, exist_ok=True)

    print("\n" + "═" * 62)
    print("  ⚠️  IMAGE AUTO-DOWNLOAD FAILED")
    print("═" * 62)
    print(f"\n  🔍  SEARCH QUERY:  {search_query}\n")
    print("  Free sites:  pexels.com  |  unsplash.com  |  pixabay.com")
    print(f"\n  📂  Save image in:  {folder.resolve()}")
    print("  Formats: .jpg  .jpeg  .png  .webp")
    print("═" * 62)

    while True:
        choice = input(
            "\n  [1] Image placed — continue\n"
            "  [2] Skip image — text only\n"
            "  Choice: "
        ).strip()

        if choice == "2":
            log.info("🚫  User chose text-only post.")
            return None

        if choice == "1":
            exts  = {".jpg", ".jpeg", ".png", ".webp"}
            found = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in exts]
            if not found:
                print(f"\n  ❌  No image found in '{folder}'. Please add a file first.")
                continue
            import shutil
            chosen = max(found, key=lambda f: f.stat().st_mtime)
            shutil.copy2(chosen, save_path)
            log.info("✅  Manual image used: %s", chosen.name)
            return save_path

        print("  Please enter 1 or 2.")


def generate_image(image_prompt: str, save_path: str = "post_image.jpg") -> Optional[str]:
    log.info("🎨  Getting image …  Keywords: '%s'", image_prompt)
    if _try_pexels(image_prompt, save_path):
        return save_path
    log.warning("⚠️  Pexels failed. Trying Pollinations …")
    if _try_pollinations(image_prompt, save_path):
        return save_path
    log.warning("⚠️  Both APIs failed. Asking user for manual image …")
    return _manual_image_fallback(image_prompt, save_path)


# ═════════════════════════════════════════════════════════════
#  STEP 3a — LINKEDIN  (Official API v2)
# ═════════════════════════════════════════════════════════════

LI_BASE = "https://api.linkedin.com/v2"

def _li_headers() -> dict:
    return {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "Content-Type":  "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

def post_to_linkedin(post_text: str, image_path: Optional[str]) -> str:
    log.info("🔗  Posting to LinkedIn …")

    if image_path and Path(image_path).exists() and Path(image_path).stat().st_size > 5000:
        reg_payload = {
            "registerUploadRequest": {
                "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                "owner": LINKEDIN_PERSON_URN,
                "serviceRelationships": [
                    {"relationshipType": "OWNER", "identifier": "urn:li:userGeneratedContent"}
                ],
            }
        }
        r = requests.post(
            f"{LI_BASE}/assets?action=registerUpload",
            headers=_li_headers(), json=reg_payload, timeout=30,
        )
        r.raise_for_status()
        d          = r.json()
        upload_url = d["value"]["uploadMechanism"][
            "com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
        asset_urn  = d["value"]["asset"]

        time.sleep(random.uniform(0.5, 1.5))
        with open(image_path, "rb") as f:
            img_data = f.read()
        r2 = requests.put(
            upload_url,
            headers={"Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}", "Content-Type": "application/octet-stream"},
            data=img_data, timeout=60,
        )
        r2.raise_for_status()
        time.sleep(random.uniform(1.0, 2.0))

        payload = {
            "author": LINKEDIN_PERSON_URN,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": post_text},
                    "shareMediaCategory": "IMAGE",
                    "media": [{"status": "READY", "description": {"text": "Post image"},
                                "media": asset_urn, "title": {"text": "Post Image"}}],
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }
    else:
        payload = {
            "author": LINKEDIN_PERSON_URN,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": post_text},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }

    r3  = requests.post(f"{LI_BASE}/ugcPosts", headers=_li_headers(), json=payload, timeout=30)
    r3.raise_for_status()
    urn = r3.json().get("id", "unknown")
    log.info("✅  LinkedIn done! URN: %s", urn)
    return urn


# ═════════════════════════════════════════════════════════════
#  STEP 3b — FACEBOOK PAGE  (Graph API v19)
# ═════════════════════════════════════════════════════════════

FB_BASE = "https://graph.facebook.com/v19.0"

def post_to_facebook(post_text: str, image_path: Optional[str]) -> str:
    log.info("📘  Posting to Facebook Page …")

    if image_path and Path(image_path).exists() and Path(image_path).stat().st_size > 5000:
        url = f"{FB_BASE}/{FACEBOOK_PAGE_ID}/photos"
        with open(image_path, "rb") as img:
            r = requests.post(
                url,
                data={"caption": post_text, "access_token": FACEBOOK_PAGE_ACCESS_TOKEN},
                files={"source": img},
                timeout=60,
            )
    else:
        url = f"{FB_BASE}/{FACEBOOK_PAGE_ID}/feed"
        r   = requests.post(
            url,
            json={"message": post_text, "access_token": FACEBOOK_PAGE_ACCESS_TOKEN},
            timeout=30,
        )

    r.raise_for_status()
    post_id = r.json().get("id", "unknown")
    log.info("✅  Facebook done! Post ID: %s", post_id)
    return post_id


# ═════════════════════════════════════════════════════════════
#  STEP 3c — TWITTER / X  (API v2 + OAuth 1.0a)
# ═════════════════════════════════════════════════════════════

def _twitter_oauth_header(method: str, url: str, params: dict = None) -> dict:
    """
    Build OAuth 1.0a Authorization header manually (no extra library needed).
    Uses HMAC-SHA1 signature.
    """
    import hmac, hashlib, base64, urllib.parse

    oauth_params = {
        "oauth_consumer_key":     TWITTER_API_KEY,
        "oauth_nonce":            os.urandom(16).hex(),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp":        str(int(time.time())),
        "oauth_token":            TWITTER_ACCESS_TOKEN,
        "oauth_version":          "1.0",
    }

    # Combine all params for signature base
    all_params = {**oauth_params, **(params or {})}
    sorted_params = "&".join(
        f"{urllib.parse.quote(str(k), safe='')}={urllib.parse.quote(str(v), safe='')}"
        for k, v in sorted(all_params.items())
    )

    base_string = "&".join([
        method.upper(),
        urllib.parse.quote(url, safe=""),
        urllib.parse.quote(sorted_params, safe=""),
    ])

    signing_key = "&".join([
        urllib.parse.quote(TWITTER_API_SECRET, safe=""),
        urllib.parse.quote(TWITTER_ACCESS_TOKEN_SECRET, safe=""),
    ])

    signature = base64.b64encode(
        hmac.new(signing_key.encode(), base_string.encode(), hashlib.sha1).digest()
    ).decode()

    oauth_params["oauth_signature"] = signature

    header_value = "OAuth " + ", ".join(
        f'{urllib.parse.quote(str(k), safe="")}="{urllib.parse.quote(str(v), safe="")}"'
        for k, v in sorted(oauth_params.items())
    )
    return {"Authorization": header_value}


def _twitter_upload_image(image_path: str) -> Optional[str]:
    """
    Upload image to Twitter using v1.1 media/upload endpoint.
    Returns media_id_string or None on failure.
    """
    url = "https://upload.twitter.com/1.1/media/upload.json"

    with open(image_path, "rb") as f:
        image_data = f.read()

    import base64
    b64_image = base64.b64encode(image_data).decode("utf-8")

    # Step 1 — INIT
    init_params = {
        "command":      "INIT",
        "total_bytes":  str(len(image_data)),
        "media_type":   "image/jpeg",
        "media_category": "tweet_image",
    }
    auth_header = _twitter_oauth_header("POST", url, init_params)
    r = requests.post(url, data=init_params, headers=auth_header, timeout=30)
    r.raise_for_status()
    media_id = r.json()["media_id_string"]
    log.info("🐦  Twitter media INIT — media_id: %s", media_id)

    # Step 2 — APPEND (send in chunks)
    chunk_size = 1_000_000  # 1 MB
    for i, start in enumerate(range(0, len(image_data), chunk_size)):
        chunk = image_data[start:start + chunk_size]
        append_params = {"command": "APPEND", "media_id": media_id, "segment_index": str(i)}
        auth_header   = _twitter_oauth_header("POST", url, append_params)
        r2 = requests.post(
            url,
            data=append_params,
            files={"media": chunk},
            headers={k: v for k, v in auth_header.items()},  # Content-Type set by requests
            timeout=60,
        )
        r2.raise_for_status()

    # Step 3 — FINALIZE
    fin_params  = {"command": "FINALIZE", "media_id": media_id}
    auth_header = _twitter_oauth_header("POST", url, fin_params)
    r3 = requests.post(url, data=fin_params, headers=auth_header, timeout=30)
    r3.raise_for_status()

    log.info("✅  Twitter image upload complete — media_id: %s", media_id)
    return media_id


def post_to_twitter(post_text: str, image_path: Optional[str]) -> str:
    """
    Post a tweet using Twitter API v2.
    Automatically shortens text to 280 characters.
    Attaches image if available.
    """
    log.info("🐦  Posting to Twitter/X …")

    tweet_text = _shorten_for_twitter(post_text)
    if len(post_text) > 280:
        log.info("✂️   Post shortened: %d → %d chars for Twitter", len(post_text), len(tweet_text))

    # Upload image if available
    media_id = None
    if image_path and Path(image_path).exists() and Path(image_path).stat().st_size > 5000:
        try:
            media_id = _twitter_upload_image(image_path)
        except Exception as exc:
            log.warning("⚠️  Twitter image upload failed (posting text only): %s", exc)

    # Build tweet payload
    tweet_url = "https://api.twitter.com/2/tweets"
    payload   = {"text": tweet_text}
    if media_id:
        payload["media"] = {"media_ids": [media_id]}

    auth_header = _twitter_oauth_header("POST", tweet_url)
    auth_header["Content-Type"] = "application/json"

    r = requests.post(tweet_url, json=payload, headers=auth_header, timeout=30)
    r.raise_for_status()

    tweet_id = r.json().get("data", {}).get("id", "unknown")
    log.info("✅  Twitter done! Tweet ID: %s", tweet_id)
    return tweet_id


# ═════════════════════════════════════════════════════════════
#  APPROVAL GATE
# ═════════════════════════════════════════════════════════════

def ask_for_approval(post_text: str, image_path: Optional[str]) -> bool:
    sep = "─" * 62
    print(f"\n{sep}")
    print("  📋  GENERATED POST PREVIEW")
    print(sep)
    print(post_text)
    print(sep)

    # Show Twitter preview separately (280-char limit)
    if POST_TO_TWITTER:
        twitter_preview = _shorten_for_twitter(post_text)
        if len(post_text) > 280:
            print("\n  🐦  TWITTER VERSION (shortened to 280 chars):")
            print("  " + "·" * 60)
            print(twitter_preview)
            print("  " + "·" * 60)

    has_image = image_path and Path(image_path).exists() and Path(image_path).stat().st_size > 5000
    print(f"\n  🖼️   Image  : {Path(image_path).resolve() if has_image else 'None (text only)'}")

    platforms = []
    if POST_TO_LINKEDIN: platforms.append("LinkedIn")
    if POST_TO_FACEBOOK: platforms.append("Facebook")
    if POST_TO_TWITTER:  platforms.append("Twitter/X")
    print(f"  🌐  Posting : {' + '.join(platforms) or 'NONE — check .env'}")
    print(sep)

    while True:
        ans = input("\n  Post now? [Y/N] → ").strip().upper()
        if ans == "Y": return True
        if ans == "N": return False
        print("  Please enter Y or N.")


# ═════════════════════════════════════════════════════════════
#  MAIN ORCHESTRATOR
# ═════════════════════════════════════════════════════════════

def run_agent(topic: str) -> None:
    log.info("═" * 55)
    log.info("  Social Media Posting Agent — Starting")
    log.info("  Topic: %s", topic)
    log.info("═" * 55)

    # Validate credentials
    missing = []
    if GROQ_API_KEY == "YOUR_GROQ_API_KEY":
        missing.append("GROQ_API_KEY")
    if PEXELS_API_KEY == "YOUR_PEXELS_API_KEY":
        missing.append("PEXELS_API_KEY  (free at pexels.com/api)")
    if POST_TO_LINKEDIN:
        if LINKEDIN_ACCESS_TOKEN == "YOUR_LINKEDIN_ACCESS_TOKEN":
            missing.append("LINKEDIN_ACCESS_TOKEN")
        if LINKEDIN_PERSON_URN == "urn:li:person:YOUR_PERSON_ID":
            missing.append("LINKEDIN_PERSON_URN")
    if POST_TO_FACEBOOK:
        if FACEBOOK_PAGE_ACCESS_TOKEN == "YOUR_FB_PAGE_ACCESS_TOKEN":
            missing.append("FACEBOOK_PAGE_ACCESS_TOKEN")
        if FACEBOOK_PAGE_ID == "YOUR_FACEBOOK_PAGE_ID":
            missing.append("FACEBOOK_PAGE_ID")
    if POST_TO_TWITTER:
        if TWITTER_API_KEY == "YOUR_TWITTER_API_KEY":
            missing.append("TWITTER_API_KEY")
        if TWITTER_API_SECRET == "YOUR_TWITTER_API_SECRET":
            missing.append("TWITTER_API_SECRET")
        if TWITTER_ACCESS_TOKEN == "YOUR_TWITTER_ACCESS_TOKEN":
            missing.append("TWITTER_ACCESS_TOKEN")
        if TWITTER_ACCESS_TOKEN_SECRET == "YOUR_TWITTER_ACCESS_TOKEN_SECRET":
            missing.append("TWITTER_ACCESS_TOKEN_SECRET")
    if missing:
        log.error("❌  Missing .env values:\n    %s", "\n    ".join(missing))
        sys.exit(1)

    # Step 1 — Generate text
    post_text, image_prompt = generate_post_and_image_prompt(topic)
    time.sleep(random.uniform(0.5, 1.5))

    # Step 2 — Get image
    image_path = generate_image(image_prompt)

    # Step 3 — Approval
    if not ask_for_approval(post_text, image_path):
        log.info("🚫  Aborted by user.")
        print("\n  Aborted. Nothing posted. Goodbye! 👋\n")
        return

    time.sleep(random.uniform(1.0, 2.5))

    # Step 4 — Publish
    results = {}

    if POST_TO_LINKEDIN:
        try:
            li_id = post_to_linkedin(post_text, image_path)
            results["LinkedIn"]  = f"✅  {li_id}"
        except Exception as exc:
            log.error("❌  LinkedIn failed: %s", exc)
            results["LinkedIn"]  = f"❌  {exc}"
        time.sleep(random.uniform(1.0, 3.0))

    if POST_TO_FACEBOOK:
        try:
            fb_id = post_to_facebook(post_text, image_path)
            results["Facebook"]  = f"✅  {fb_id}"
        except Exception as exc:
            log.error("❌  Facebook failed: %s", exc)
            results["Facebook"]  = f"❌  {exc}"
        time.sleep(random.uniform(1.0, 3.0))

    if POST_TO_TWITTER:
        try:
            tw_id = post_to_twitter(post_text, image_path)
            results["Twitter/X"] = f"✅  {tw_id}"
        except Exception as exc:
            log.error("❌  Twitter failed: %s", exc)
            results["Twitter/X"] = f"❌  {exc}"

    # Summary
    print("\n" + "═" * 55)
    print("  📊  POSTING RESULTS")
    print("═" * 55)
    for platform, status in results.items():
        print(f"  {platform:12} : {status}")
    print("═" * 55 + "\n")


# ═════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═════════════════════════════════════════════════════════════

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("\n  ╔═══════════════════════════════════════════════════╗")
        print("  ║   LinkedIn + Facebook + Twitter Posting Agent 🤖  ║")
        print("  ╚═══════════════════════════════════════════════════╝\n")
        topic_input = input("  Enter your post topic: ").strip()
        if not topic_input:
            print("  No topic provided. Exiting.")
            sys.exit(1)
    else:
        topic_input = " ".join(sys.argv[1:])

    run_agent(topic_input)