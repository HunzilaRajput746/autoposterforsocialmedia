import os
import sqlite3
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

# Import our refactored core logic
from poster_core import (
    generate_post_and_image_prompt,
    generate_image,
    post_to_linkedin,
    post_to_facebook,
    post_to_twitter,
    post_to_instagram
)
import time
import random
import string

app = Flask(__name__)
CORS(app)

DB_PATH = "database.sqlite"
UPLOAD_FOLDER = "temp_images"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            groq_key TEXT,
            pexels_key TEXT,
            li_token TEXT,
            li_urn TEXT,
            fb_token TEXT,
            fb_page_id TEXT,
            tw_key TEXT,
            tw_secret TEXT,
            tw_access TEXT,
            tw_access_secret TEXT,
            ig_token TEXT,
            ig_user_id TEXT
        )
    ''')
    
    # Migrations: Add missing columns if database already exists
    c.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in c.fetchall()]
    
    if 'ig_token' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN ig_token TEXT")
    if 'ig_user_id' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN ig_user_id TEXT")
    if 'pexels_key' not in columns:
        c.execute("ALTER TABLE users ADD COLUMN pexels_key TEXT")
        
    conn.commit()
    
    # Load default .env values if available
    load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
    
    # Check if default user exists
    c.execute("SELECT id FROM users WHERE email = 'hunzilanisar123@gmail.com'")
    default_user = c.fetchone()
    
    if not default_user:
        default_pwd = generate_password_hash('Hunzila@123')
        c.execute('''
            INSERT INTO users (
                email, password, groq_key, pexels_key,
                li_token, li_urn, fb_token, fb_page_id,
                tw_key, tw_secret, tw_access, tw_access_secret,
                ig_token, ig_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            'hunzilanisar123@gmail.com', default_pwd,
            os.getenv('GROQ_API_KEY', ''),
            os.getenv('PEXELS_API_KEY', ''),
            os.getenv('LINKEDIN_ACCESS_TOKEN', ''),
            os.getenv('LINKEDIN_PERSON_URN', ''),
            os.getenv('FACEBOOK_PAGE_ACCESS_TOKEN', ''),
            os.getenv('FACEBOOK_PAGE_ID', ''),
            os.getenv('TWITTER_API_KEY', ''),
            os.getenv('TWITTER_API_SECRET', ''),
            os.getenv('TWITTER_ACCESS_TOKEN', ''),
            os.getenv('TWITTER_ACCESS_TOKEN_SECRET', ''),
            os.getenv('IG_ACCESS_TOKEN', ''),
            os.getenv('IG_USER_ID', '')
        ))
        conn.commit()
    else:
        # Update Instagram and Pexels keys for default user if they changed in .env
        c.execute('''
            UPDATE users SET 
                ig_token = COALESCE(NULLIF(ig_token, ''), ?),
                ig_user_id = COALESCE(NULLIF(ig_user_id, ''), ?),
                pexels_key = COALESCE(NULLIF(pexels_key, ''), ?)
            WHERE email = 'hunzilanisar123@gmail.com'
        ''', (os.getenv('IG_ACCESS_TOKEN', ''), os.getenv('IG_USER_ID', ''), os.getenv('PEXELS_API_KEY', '')))
        conn.commit()
    conn.close()

init_db()

@app.route('/temp_images/<path:filename>')
def serve_image(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

def get_user_by_email(email):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = c.fetchone()
    conn.close()
    return user

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({"success": False, "message": "Missing email or password"}), 400
        
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    try:
        c.execute("INSERT INTO users (email, password) VALUES (?, ?)", 
                  (email, generate_password_hash(password)))
        conn.commit()
        return jsonify({"success": True, "message": "User registered successfully", "email": email})
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Email already exists"}), 400
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    user = get_user_by_email(email)
    if user and check_password_hash(user['password'], password):
        return jsonify({"success": True, "message": "Logged in", "email": email})
    return jsonify({"success": False, "message": "Invalid credentials"}), 401

@app.route('/api/settings', methods=['POST'])
def update_settings():
    data = request.json
    email = data.get('email')
    if not email:
        return jsonify({"success": False, "message": "Not authenticated"}), 401
        
    # We allow updating specific fields
    fields = [
        'groq_key', 'pexels_key', 'li_token', 'li_urn', 
        'fb_token', 'fb_page_id', 'tw_key', 'tw_secret', 
        'tw_access', 'tw_access_secret', 'ig_token', 'ig_user_id'
    ]
    
    updates = {}
    for f in fields:
        if f in data:
            updates[f] = data[f]
            
    if not updates:
        return jsonify({"success": True, "message": "Nothing to update"})
        
    set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
    values = list(updates.values()) + [email]
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(f"UPDATE users SET {set_clause} WHERE email = ?", values)
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "message": "Settings updated"})

@app.route('/api/settings', methods=['GET'])
def get_settings():
    email = request.args.get('email')
    if not email:
        return jsonify({"success": False, "message": "Missing email"}), 400
        
    user = get_user_by_email(email)
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404
        
    return jsonify({
        "success": True,
        "settings": {
            "groq_key": user['groq_key'] or '',
            "pexels_key": user['pexels_key'] or '',
            "li_token": user['li_token'] or '',
            "li_urn": user['li_urn'] or '',
            "fb_token": user['fb_token'] or '',
            "fb_page_id": user['fb_page_id'] or '',
            "tw_key": user['tw_key'] or '',
            "tw_secret": user['tw_secret'] or '',
            "tw_access": user['tw_access'] or '',
            "tw_access_secret": user['tw_access_secret'] or '',
            "ig_token": user['ig_token'] or '',
            "ig_user_id": user['ig_user_id'] or ''
        }
    })

@app.route('/api/post', methods=['POST'])
def auto_post():
    data = request.json
    email = data.get('email')
    topic = data.get('prompt')
    
    user = get_user_by_email(email)
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404
        
    results = {}
    
    try:
        # 0. Load global keys for fallback
        load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
        global_pexels = os.getenv('PEXELS_API_KEY', '')

        # 1. Generate Text
        if not user['groq_key']:
             return jsonify({"success": False, "message": "Missing Groq API Key in Settings"}), 400
        
        post_text, image_prompt = generate_post_and_image_prompt(topic, user['groq_key'])
        
        # 2. Get Image
        # Use user's pexels key if provided, otherwise fallback to global one
        effective_pexels = user['pexels_key'] if user['pexels_key'] else global_pexels
        image_path, image_url = generate_image(image_prompt, effective_pexels)
        
        # 3. Publish to platforms
        # LinkedIn
        if user['li_token'] and user['li_urn']:
            try:
                li_id = post_to_linkedin(post_text, image_path, user['li_token'], user['li_urn'])
                results['linkedin'] = {"status": "success", "message": "OK"}
            except Exception as e:
                results['linkedin'] = {"status": "error", "message": str(e)}
        else:
            results['linkedin'] = {"status": "error", "message": "Keys missing in Settings"}
                
        # Facebook
        if user['fb_token'] and user['fb_page_id']:
            try:
                fb_id = post_to_facebook(post_text, image_path, user['fb_token'], user['fb_page_id'])
                results['facebook'] = {"status": "success", "message": "OK"}
            except Exception as e:
                results['facebook'] = {"status": "error", "message": str(e)}
        else:
            results['facebook'] = {"status": "error", "message": "Keys missing in Settings"}
                
        # Twitter
        if user['tw_key'] and user['tw_secret'] and user['tw_access'] and user['tw_access_secret']:
            try:
                tw_id = post_to_twitter(post_text, image_path, user['tw_key'], user['tw_secret'], user['tw_access'], user['tw_access_secret'])
                results['twitter'] = {"status": "success", "message": "OK"}
            except Exception as e:
                results['twitter'] = {"status": "error", "message": str(e)}
        else:
            results['twitter'] = {"status": "error", "message": "Keys missing in Settings"}

        # Instagram
        if user['ig_token'] and user['ig_user_id']:
            try:
                ig_id = post_to_instagram(post_text, image_url, user['ig_token'], user['ig_user_id'])
                results['instagram'] = {"status": "success", "message": "OK"}
            except Exception as e:
                results['instagram'] = {"status": "error", "message": str(e)}
        else:
            results['instagram'] = {"status": "error", "message": "Keys missing in Settings"}

        return jsonify({"success": True, "message": "Posting complete", "results": results})
    except Exception as e:
        print("Error during posting:", e)
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/upload', methods=['POST'])
def upload_image():
    if 'image' not in request.files:
        return jsonify({"success": False, "message": "No file part"}), 400
    file = request.files['image']
    if file.filename == '':
        return jsonify({"success": False, "message": "No selected file"}), 400
    
    random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    filename = f"upload_{random_str}.jpg"
    image_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(image_path)
    
    return jsonify({
        "success": True,
        "image_url": f"http://localhost:5000/temp_images/{filename}",
        "local_path": image_path
    })

@app.route('/api/generate', methods=['POST'])
def generate_content():
    data = request.json
    email = data.get('email')
    topic = data.get('prompt')
    manual_text = data.get('post_text')
    manual_image_path = data.get('image_path')
    
    user = get_user_by_email(email)
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404
        
    try:
        final_text = manual_text
        final_image_path = manual_image_path
        final_image_url = f"http://localhost:5000/temp_images/{os.path.basename(manual_image_path)}" if manual_image_path else None
        public_image_url = None # For Instagram (only if generated)

        # 1. Handle Text
        if not final_text:
            if not user['groq_key']:
                return jsonify({"success": False, "message": "Missing Groq API Key"}), 400
            final_text, image_prompt = generate_post_and_image_prompt(topic, user['groq_key'])
        else:
            image_prompt = topic # Use topic as fallback for image prompt if text is manual

        # 2. Handle Image
        if not final_image_path:
            load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
            global_pexels = os.getenv('PEXELS_API_KEY', '')
            effective_pexels = user['pexels_key'] if user['pexels_key'] else global_pexels
            
            random_str = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
            filename = f"post_{random_str}.jpg"
            final_image_path = os.path.join(UPLOAD_FOLDER, filename)
            
            _, public_image_url = generate_image(image_prompt, effective_pexels, save_path=final_image_path)
            final_image_url = f"http://localhost:5000/temp_images/{filename}"
        
        return jsonify({
            "success": True, 
            "post_text": final_text, 
            "image_url": final_image_url,
            "local_path": final_image_path,
            "public_url": public_image_url
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/publish', methods=['POST'])
def publish_to_platform():
    data = request.json
    email = data.get('email')
    platform = data.get('platform')
    post_text = data.get('post_text')
    image_path = data.get('image_path')
    image_url = data.get('image_url') # The public URL for Instagram
    
    user = get_user_by_email(email)
    if not user:
        return jsonify({"success": False, "message": "User not found"}), 404

    try:
        if platform == 'linkedin':
            if user['li_token'] and user['li_urn']:
                post_to_linkedin(post_text, image_path, user['li_token'], user['li_urn'])
            else:
                raise ValueError("LinkedIn credentials missing")
        elif platform == 'facebook':
            if user['fb_token'] and user['fb_page_id']:
                post_to_facebook(post_text, image_path, user['fb_token'], user['fb_page_id'])
            else:
                raise ValueError("Facebook credentials missing")
        elif platform == 'twitter':
            if user['tw_key'] and user['tw_secret'] and user['tw_access'] and user['tw_access_secret']:
                post_to_twitter(post_text, image_path, user['tw_key'], user['tw_secret'], user['tw_access'], user['tw_access_secret'])
            else:
                raise ValueError("Twitter credentials missing")
        elif platform == 'instagram':
            if user['ig_token'] and user['ig_user_id']:
                post_to_instagram(post_text, image_url, user['ig_token'], user['ig_user_id'])
            else:
                raise ValueError("Instagram credentials missing")
        else:
            return jsonify({"success": False, "message": "Unknown platform"}), 400

        return jsonify({"success": True, "message": f"Successfully posted to {platform}"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/api/cleanup', methods=['POST'])
def cleanup_images():
    data = request.json
    image_path = data.get('image_path')
    if image_path and os.path.exists(image_path):
        try:
            os.remove(image_path)
            return jsonify({"success": True, "message": "Image deleted"})
        except Exception as e:
            return jsonify({"success": False, "message": str(e)}), 500
    return jsonify({"success": False, "message": "File not found"}), 404

if __name__ == '__main__':
    app.run(port=5000, debug=True)
