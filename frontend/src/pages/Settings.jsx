import React, { useState, useEffect } from 'react';
import { Save, Info, X } from 'lucide-react';

const Settings = ({ userEmail }) => {
  const [tokens, setTokens] = useState({
    groq_key: '',
    li_token: '',
    li_urn: '',
    fb_token: '',
    fb_page_id: '',
    tw_key: '',
    tw_secret: '',
    tw_access: '',
    tw_access_secret: '',
    ig_token: '',
    ig_user_id: ''
  });
  const [isSaving, setIsSaving] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [toast, setToast] = useState(null);

  useEffect(() => {
    const fetchSettings = async () => {
      try {
        const res = await fetch(`http://localhost:5000/api/settings?email=${encodeURIComponent(userEmail)}`);
        const data = await res.json();
        if (data.success && data.settings) {
          setTokens(data.settings);
        }
      } catch (e) {
        console.error("Failed to load settings", e);
      }
    };
    fetchSettings();
  }, [userEmail]);

  const handleSave = async (e) => {
    e.preventDefault();
    setIsSaving(true);
    
    try {
      const res = await fetch('http://localhost:5000/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...tokens, email: userEmail })
      });
      const data = await res.json();
      if (data.success) {
        setToast({ type: 'success', message: 'API credentials saved securely.' });
      } else {
        setToast({ type: 'error', message: data.message || 'Failed to save credentials.' });
      }
    } catch (e) {
      setToast({ type: 'error', message: 'Network error. Could not save.' });
    } finally {
      setIsSaving(false);
      setTimeout(() => setToast(null), 3000);
    }
  };

  return (
    <div className="animate-fade-in" style={{maxWidth: '800px', margin: '0 auto'}}>
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="mb-2">API Dashboard</h1>
          <p>Manage your integration credentials securely for <strong>{userEmail}</strong>.</p>
        </div>
        <button className="btn btn-outline" onClick={() => setShowModal(true)}>
          <Info size={18} />
          How to get these tokens?
        </button>
      </div>

      <div className="card">
        <form onSubmit={handleSave}>
          <h3 className="mb-6 pb-4" style={{borderBottom: '1px solid var(--border-color)'}}>AI & Media API Keys</h3>
          <div className="form-group">
            <label className="form-label">Groq API Key</label>
            <input type="password" className="form-input" placeholder="gsk_..."
              value={tokens.groq_key} onChange={(e) => setTokens({...tokens, groq_key: e.target.value})} />
          </div>

          <h3 className="mb-6 pb-4 mt-8" style={{borderBottom: '1px solid var(--border-color)'}}>LinkedIn Credentials</h3>
          <div className="form-group">
            <label className="form-label">Access Token</label>
            <input type="password" className="form-input" placeholder="Enter your LinkedIn Access Token"
              value={tokens.li_token} onChange={(e) => setTokens({...tokens, li_token: e.target.value})} />
          </div>
          <div className="form-group">
            <label className="form-label">Person URN</label>
            <input type="text" className="form-input" placeholder="urn:li:person:..."
              value={tokens.li_urn} onChange={(e) => setTokens({...tokens, li_urn: e.target.value})} />
          </div>

          <h3 className="mb-6 pb-4 mt-8" style={{borderBottom: '1px solid var(--border-color)'}}>Facebook Credentials</h3>
          <div className="form-group">
            <label className="form-label">Page Access Token</label>
            <input type="password" className="form-input" placeholder="Enter your Facebook Page Token"
              value={tokens.fb_token} onChange={(e) => setTokens({...tokens, fb_token: e.target.value})} />
          </div>
          <div className="form-group">
            <label className="form-label">Page ID</label>
            <input type="text" className="form-input" placeholder="Facebook Page ID"
              value={tokens.fb_page_id} onChange={(e) => setTokens({...tokens, fb_page_id: e.target.value})} />
          </div>

          <h3 className="mb-6 pb-4 mt-8" style={{borderBottom: '1px solid var(--border-color)'}}>Twitter (X) Credentials</h3>
          <div className="form-group">
            <label className="form-label">API Key</label>
            <input type="password" className="form-input" placeholder="Enter your Twitter API Key"
              value={tokens.tw_key} onChange={(e) => setTokens({...tokens, tw_key: e.target.value})} />
          </div>
          <div className="form-group">
            <label className="form-label">API Secret</label>
            <input type="password" className="form-input" placeholder="Enter your Twitter API Secret"
              value={tokens.tw_secret} onChange={(e) => setTokens({...tokens, tw_secret: e.target.value})} />
          </div>
          <div className="form-group">
            <label className="form-label">Access Token</label>
            <input type="password" className="form-input" placeholder="Enter your Twitter Access Token"
              value={tokens.tw_access} onChange={(e) => setTokens({...tokens, tw_access: e.target.value})} />
          </div>
          <div className="form-group mb-8">
            <label className="form-label">Access Token Secret</label>
            <input type="password" className="form-input" placeholder="Enter your Twitter Access Token Secret"
              value={tokens.tw_access_secret} onChange={(e) => setTokens({...tokens, tw_access_secret: e.target.value})} />
          </div>

          <h3 className="mb-6 pb-4 mt-8" style={{borderBottom: '1px solid var(--border-color)'}}>Instagram Credentials</h3>
          <div className="form-group">
            <label className="form-label">Access Token</label>
            <input type="password" className="form-input" placeholder="Enter your Instagram / Facebook Graph Access Token"
              value={tokens.ig_token} onChange={(e) => setTokens({...tokens, ig_token: e.target.value})} />
          </div>
          <div className="form-group mb-8">
            <label className="form-label">Instagram Business Account ID</label>
            <input type="text" className="form-input" placeholder="Enter your Instagram User ID"
              value={tokens.ig_user_id} onChange={(e) => setTokens({...tokens, ig_user_id: e.target.value})} />
          </div>

          <div className="flex justify-end pt-6" style={{borderTop: '1px solid var(--border-color)'}}>
            <button type="submit" className="btn btn-primary" disabled={isSaving}>
              {isSaving ? <span className="animate-spin">⟳</span> : <Save size={18} />}
              {isSaving ? 'Saving...' : 'Save Credentials'}
            </button>
          </div>
        </form>
      </div>

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal-content animate-fade-in" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>How to obtain API Tokens</h3>
              <button className="modal-close" onClick={() => setShowModal(false)}>
                <X size={20} />
              </button>
            </div>
            <div>
              <p className="mb-4">Follow our step-by-step guide to get your API keys and tokens for each platform.</p>
              
              <div className="mb-4">
                <h4 className="mb-2">LinkedIn</h4>
                <p style={{fontSize: '0.875rem'}}>1. Go to the LinkedIn Developer Portal.<br/>2. Create a new App.<br/>3. Generate an Access Token under Auth.</p>
              </div>

              <div className="mb-4">
                <h4 className="mb-2">Facebook</h4>
                <p style={{fontSize: '0.875rem'}}>1. Visit Meta for Developers.<br/>2. Create an App and set up Facebook Login.<br/>3. Use the Graph API Explorer to generate a Page Access Token.</p>
              </div>

              <div className="mb-4">
                <h4 className="mb-2">Twitter (X)</h4>
                <p style={{fontSize: '0.875rem'}}>1. Go to Twitter Developer Portal.<br/>2. Create a Project and App.<br/>3. Generate your API Key and API Secret Key.</p>
              </div>

              <div className="mb-4">
                <h4 className="mb-2">Instagram</h4>
                <p style={{fontSize: '0.875rem'}}>1. Ensure you have an Instagram Business Account linked to a Facebook Page.<br/>2. Use Meta for Developers Graph API Explorer to generate a Page Access Token.<br/>3. Query your connected Instagram Business Account ID.</p>
              </div>

              <div className="mt-6 p-4" style={{backgroundColor: 'var(--bg-secondary)', borderRadius: 'var(--radius-md)'}}>
                <p style={{fontSize: '0.875rem', fontWeight: '500'}}>For detailed instructions, please read the <a href="#" style={{color: 'var(--accent-color)'}}>SETUP_GUIDE.md</a> in the repository root.</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {toast && (
        <div className="toast-container">
          <div className={`toast ${toast.type}`}>
            {toast.type === 'success' ? <Save size={20} color="var(--success-color)" /> : <X size={20} color="var(--error-color)" />}
            <span style={{fontWeight: '500', fontSize: '0.875rem'}}>{toast.message}</span>
          </div>
        </div>
      )}
    </div>
  );
};

export default Settings;
