# Auto Poster SaaS

Welcome to Auto Poster! This platform allows you to generate AI-crafted social media posts and publish them simultaneously to LinkedIn, Facebook, and Twitter.

## Getting Started for New Users

When you create a new account, your API dashboard will be empty. You will need to bring your own API keys to enable posting. Here is exactly what you need and how to get it:

### 1. AI & Media Keys (Required)
- **Groq API Key**: This powers the AI text generation. 
  - Go to [console.groq.com](https://console.groq.com)
  - Create an account and generate an API key.
- **Pexels API Key**: (Optional but recommended for images)
  - Go to [pexels.com/api](https://www.pexels.com/api/)
  - Create an account and generate a free API key.

### 2. LinkedIn Credentials
- **Access Token** & **Person URN**:
  - Go to the [LinkedIn Developer Portal](https://developer.linkedin.com/).
  - Create an App and verify it with your company page.
  - Request the "Share on LinkedIn" and "Sign In with LinkedIn" products.
  - Generate an OAuth 2.0 Access Token using the token generator tool.
  - Your Person URN looks like `urn:li:person:YOUR_ID`.

### 3. Facebook Credentials
- **Page Access Token** & **Page ID**:
  - Go to [Meta for Developers](https://developers.facebook.com/).
  - Create a new App.
  - Go to Graph API Explorer.
  - Select your Page, grant permissions (`pages_manage_posts`, `pages_read_engagement`), and generate a Page Access Token.
  - Ensure you extend it to a never-expiring token if you want it to be permanent.

### 4. Instagram Credentials
- **Access Token** & **Instagram Business Account ID**:
  - You must have an Instagram Business Account linked to your Facebook Page.
  - You can use the same Page Access Token from Facebook (if granted `instagram_basic`, `instagram_content_publish` permissions).
  - To find your Instagram Business Account ID, use the Graph API Explorer: `GET /v19.0/{facebook_page_id}?fields=instagram_business_account`.

### 5. Twitter (X) Credentials
- **API Key, API Secret, Access Token, Access Token Secret**:
  - Go to [Twitter Developer Portal](https://developer.twitter.com/en/portal/dashboard).
  - Create a Project and an App.
  - Ensure your App permissions are set to **Read and Write**.
  - Generate the Consumer Keys (API Key & Secret) and Authentication Tokens (Access Token & Secret).

Once you have these keys, log into your account, go to the **Settings / API Dashboard**, and save them securely!

## Configuration (.env File)

You can set default API keys in the root `.env` file. These keys will be automatically assigned to the default user (`hunzilanisar123@gmail.com`) when the server starts.

```env
GROQ_API_KEY=your_key
PEXELS_API_KEY=your_key
LINKEDIN_ACCESS_TOKEN=your_token
LINKEDIN_PERSON_URN=your_urn
FACEBOOK_PAGE_ACCESS_TOKEN=your_token
FACEBOOK_PAGE_ID=your_id
TWITTER_API_KEY=your_key
TWITTER_API_SECRET=your_key
TWITTER_ACCESS_TOKEN=your_token
TWITTER_ACCESS_TOKEN_SECRET=your_token

# Instagram
IG_ACCESS_TOKEN=your_token
IG_USER_ID=your_user_id
```

### Updating Instagram Keys
To enable Instagram posting for the default user, simply add your `IG_ACCESS_TOKEN` and `IG_USER_ID` to the `.env` file and restart the backend server. The database will automatically update with these new values.

## Running the Application Locally

1. **Start the Backend:**
   Open a terminal, activate your virtual environment, and run the Flask server:
   ```bash
   venv\Scripts\activate
   cd backend
   python app.py
   ```
   *(Runs on http://localhost:5000)*

2. **Start the Frontend:**
   Open a new terminal, navigate to the frontend folder, and run:
   ```bash
   cd frontend
   npm run dev
   ```
   *(Runs on http://localhost:5173)*
