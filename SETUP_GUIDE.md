# 🚀 LinkedIn Posting Agent — Complete Setup Guide

---

## Overview

This agent takes a **topic name**, generates a professional LinkedIn post (Groq/Llama-3),
creates a matching image (Pollinations.ai — free, no key needed), shows you a preview,
and posts everything to LinkedIn using the **Official LinkedIn API v2 (OAuth 2.0)**.
No Selenium. No scraping. 100% account-safe.

---

## PART 1 — Get Your Groq API Key (Free)

1. Go to **https://console.groq.com** and sign up / log in.
2. Click **"API Keys"** in the left sidebar.
3. Click **"Create API Key"**, give it a name (e.g. `linkedin-agent`).
4. **Copy** the key immediately — it's only shown once.
5. Save it; you'll set it as `GROQ_API_KEY` in the next steps.

> The free Groq tier gives you generous rate limits on Llama-3 models.

---

## PART 2 — Create a LinkedIn Developer App & Get Your Access Token

This is the most important section. Follow every step carefully.

### Step 2.1 — Create a LinkedIn Developer App

1. Go to **https://www.linkedin.com/developers/** and log in with your LinkedIn account.
2. Click **"Create App"**.
3. Fill in the form:
   - **App name**: e.g. `My LinkedIn Posting Bot`
   - **LinkedIn Page**: Select your LinkedIn personal/company page
     (create a simple page if you don't have one — it's required).
   - **App logo**: Upload any image (required field).
4. Agree to the terms and click **"Create App"**.

### Step 2.2 — Configure App Permissions (Products)

1. In your new app's dashboard, click the **"Products"** tab.
2. Find **"Share on LinkedIn"** and click **"Request Access"**.
   - This gives you the `w_member_social` scope required for posting.
3. Also request **"Sign In with LinkedIn using OpenID Connect"** — this gives you
   access to the `/userinfo` endpoint needed to get your Person ID.
4. Wait a few minutes for LinkedIn to approve the scopes (usually instant for Share on LinkedIn).

### Step 2.3 — Get Your Client ID and Client Secret

1. Go to the **"Auth"** tab of your app.
2. Note down your **Client ID** and **Client Secret**.
3. Under **"OAuth 2.0 settings"**, add an Authorized Redirect URL:
   ```
   http://localhost:8000/callback
   ```
   Click **"Update"** to save it.

### Step 2.4 — Generate Your Access Token (One-Time Setup)

LinkedIn uses OAuth 2.0. You need to do a one-time browser-based flow to get a token.

#### Sub-step A — Build the Authorization URL

Paste this URL into your browser (replace `YOUR_CLIENT_ID`):

```
https://www.linkedin.com/oauth/v2/authorization?response_type=code&client_id=YOUR_CLIENT_ID&redirect_uri=http://localhost:8000/callback&scope=openid%20profile%20w_member_social
```

- Log in and click **"Allow"** on the consent screen.
- You'll be redirected to `http://localhost:8000/callback?code=XXXXXX`
- **Copy the `code` value** from the URL — you have ~30 seconds before it expires.

#### Sub-step B — Exchange the Code for an Access Token

Run this cURL command in your terminal (or use Postman):

```bash
curl.exe -X POST https://www.linkedin.com/oauth/v2/accessToken \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=authorization_code" \
  -d "code=AQSs9rV-QDSRRJlntLQTwrqxe8PujahwJeU056E4zPo5Dw79fiXz1wotqbjQohaH-etySJ22OL6TBh1m-Ob4tzsCzfTPW7KunynuOiwHYTcmNy8t6XFaMpp4GRxInzwkElG0uEl0nXGDx8M5oaEf_-eMh6BMyY5vXWgL1IpKUj66TKdohirMuDLQf4HpbyhTllqaIoDy2j_etqgZ7Yo" \
  -d "redirect_uri=http://localhost:8000/callback" \
  -d "client_id=77s4bea56mqq9z" \
  -d "client_secret=WPL_AP1.0XAcWxVrLkn5C9Ps.vBnnEg=="
```


curl.exe -X POST https://www.linkedin.com/oauth/v2/accessToken
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=authorization_code" \
  -d "code=AQSJYo1FHnNKbB1RhDN7rAxuefzR7uakQ9sA4HHatkkZpz4AWK3S3pMYphBw-pNpEimCBsBEQurzL77CAqjVMpm9mlLNPnd1a8HtcOF1KHGo7LxgPxh--43LtUsUyDp6pA02zTqwcn0qaVNVr9Z9co2SVWr7g4ZpmzF8-TL7rtCRF2wkx3zLfUhYkVLjhqmnwkQ5SYlxkwSUL5Iskf8" \
  -d "redirect_uri=http://localhost:8000/callback" \
  -d "client_id="77rla7g28z2h04" \
  -d "client_secret=WPL_AP1.UVB1pHBc2yWLqZuz.yUjxUg=="

The response will look like:
```json
{
  "access_token": "AQX...(very long token)...",
  "expires_in": 5183999
}
```

**Copy the `access_token`** — this is valid for ~60 days.

### Step 2.5 — Get Your LinkedIn Person ID (URN)

Run this command with your new access token:

```bash
curl -H "Authorization: Bearer AQUJvBsbtSOswNlzeNDgUH0cRWUPBDdhXpVAM2Snk_6pfMGZXdmvBhuWyjIhH2SGDYz5Q1mTjdwLyr0wSrVueKM7Is0RNkUO7D6dgKq4Ozd-kdZKA7OkTgQHFpq6HWf7coak78L0ee2OfJQMHkMFaiTBZzXm487fwcul2GhBITnNvig5YwvziXFHwRwfWzqPEHD33lWjx4rhjqTQjun9MKF3SGeH-cFuqfYi2t_goVqm5K73RLgIEyzOO3w-2vPIrpbnV1C7C9z6zKF0gDya3UbKomJsQGNuqI9vZEdwQFZPAVbN4YxzhtQ2jzicYbCMxbb__0Kf3fty163QEBbJabty3-QaaQ" \
     https://api.linkedin.com/v2/userinfo
```

The response includes a `sub` field:
```json
{
  "sub": "ABC123XYZ",
  "name": "Your Name",
  ...
}
```

Your **Person URN** is: `urn:li:person:ABC123XYZ`

---

## PART 3 — Project Setup

### Step 3.1 — File Structure

```
linkedin-agent/
├── main.py             ← The agent script
├── requirements.txt    ← Python dependencies
├── .env                ← Your secrets (never commit this!)
└── .gitignore          ← Ignore .env and images
```

### Step 3.2 — Create Your `.env` File

Create a file named `.env` in the same folder as `main.py`:

```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
LINKEDIN_ACCESS_TOKEN=AQXxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
LINKEDIN_PERSON_URN=urn:li:person:xxxxxxxxxxx
```

> ⚠️ **NEVER** commit `.env` to GitHub. Add it to `.gitignore`.

### Step 3.3 — Create `.gitignore`

```
.env
*.jpg
*.png
linkedin_agent.log
__pycache__/
```

### Step 3.4 — Install Dependencies

```bash
# Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt
```

### Step 3.5 — Load .env into `main.py`

Add these two lines at the very top of `main.py` (before the `os.getenv` calls):

```python
from dotenv import load_dotenv
load_dotenv()   # Reads .env and injects into os.environ
```

---

## PART 4 — Running the Agent

### Interactive Mode (recommended for beginners)

```bash
python main.py
```

You'll be prompted to type your topic interactively.

### CLI Mode (for scripting / automation)

```bash
python main.py "The Future of AI in Healthcare"
```

### Example Session

```
Enter the topic for your LinkedIn post: Generative AI in Education

📝  Generating LinkedIn post via Groq (llama3-70b-8192) …
✅  Post generated successfully.
🎨  Generating image via Pollinations.ai …
✅  Image saved → linkedin_image.jpg

────────────────────────────────────────────────────────────
  📋  GENERATED LINKEDIN POST
────────────────────────────────────────────────────────────
🎓 What if every student had a personal tutor available 24/7?

Generative AI is making that a reality — and it's changing
education faster than any technology since the internet...

[full post here]

#GenerativeAI #EdTech #FutureOfLearning #AI #Education
────────────────────────────────────────────────────────────
  🖼️   Image saved at: /home/user/linkedin-agent/linkedin_image.jpg
────────────────────────────────────────────────────────────

  ✅  Post to LinkedIn? [Y/N] → Y

📤  Registering image upload with LinkedIn …
⬆️   Uploading image binary to LinkedIn …
🚀  Publishing post to LinkedIn …
🎉  Post published! URN: urn:li:ugcPost:7123456789012345678
```

---

## PART 5 — Refreshing Your Access Token

LinkedIn access tokens expire in **~60 days**. When yours expires:

1. Repeat **Step 2.4** (Sub-steps A & B) to get a fresh code and token.
2. Update the `LINKEDIN_ACCESS_TOKEN` value in your `.env` file.

**Pro tip:** LinkedIn also supports **Refresh Tokens** for apps with the `r_basicprofile` scope
granted as a partner. For personal use, simply re-run the OAuth flow every 60 days.

---

## PART 6 — Troubleshooting

| Error | Likely Cause | Fix |
|-------|-------------|-----|
| `401 Unauthorized` | Expired or wrong access token | Re-run OAuth flow (Step 2.4) |
| `403 Forbidden` | Missing `w_member_social` scope | Re-request "Share on LinkedIn" product (Step 2.2) |
| `invalid_redirect_uri` | Redirect URI mismatch | Ensure `http://localhost:8000/callback` is added in app settings |
| `Groq 401` | Wrong API key | Double-check `GROQ_API_KEY` in `.env` |
| Image is blank/grey | Pollinations.ai timeout | Re-run the script; the free service can be slow under load |
| `422 Unprocessable Entity` | Wrong Person URN format | Must be `urn:li:person:XXXXX` (check Step 2.5) |

---

## PART 7 — Security Checklist ✅

- [x] Official LinkedIn API v2 only — no scraping, no Selenium
- [x] Secrets stored in `.env` — not hardcoded in source
- [x] `.env` in `.gitignore` — never pushed to version control  
- [x] Human approval gate before every post
- [x] Full logging to `linkedin_agent.log`
- [x] Randomized delays between API calls
- [x] All HTTP calls use `timeout=` to prevent hangs
- [x] Graceful error handling with `raise_for_status()`

---

*Built with ❤️ using Groq (Llama-3), Pollinations.ai, and the LinkedIn API v2.*
