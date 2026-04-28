import React, { useState } from 'react';
import { LogIn, UserPlus } from 'lucide-react';

const Login = ({ setUserEmail }) => {
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({ email: '', password: '' });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');
    
    try {
      const endpoint = isLogin ? '/api/login' : '/api/register';
      const res = await fetch(`http://localhost:5000${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      const data = await res.json();
      
      if (data.success) {
        setUserEmail(data.email);
      } else {
        setError(data.message || 'An error occurred');
      }
    } catch (err) {
      setError('Could not connect to the server. Is it running?');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-container animate-fade-in">
      <div className="card auth-card">
        <div className="text-center mb-6">
          <h1 className="mb-2">{isLogin ? 'Welcome Back' : 'Create Account'}</h1>
          <p>{isLogin ? 'Enter your credentials to access your workspace' : 'Sign up to start auto-posting'}</p>
        </div>

        {error && (
          <div style={{ color: 'var(--error-color)', fontSize: '0.875rem', marginBottom: '1rem', textAlign: 'center', background: 'rgba(239, 68, 68, 0.1)', padding: '0.5rem', borderRadius: '4px' }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Email Address</label>
            <input 
              type="email" 
              className="form-input" 
              placeholder="you@example.com" 
              required
              value={formData.email}
              onChange={(e) => setFormData({...formData, email: e.target.value})}
            />
          </div>
          
          <div className="form-group mb-8">
            <label className="form-label">Password</label>
            <input 
              type="password" 
              className="form-input" 
              placeholder="••••••••" 
              required
              value={formData.password}
              onChange={(e) => setFormData({...formData, password: e.target.value})}
            />
          </div>

          <button type="submit" className="btn btn-primary btn-full mb-4" disabled={isLoading}>
            {isLoading ? (
              <span className="animate-spin">⟳</span>
            ) : isLogin ? (
              <><LogIn size={18} /> Sign In</>
            ) : (
              <><UserPlus size={18} /> Sign Up</>
            )}
          </button>
        </form>

        <div className="text-center mt-6">
          <p style={{fontSize: '0.875rem'}}>
            {isLogin ? "Don't have an account? " : "Already have an account? "}
            <button 
              style={{background: 'none', border: 'none', color: 'var(--accent-color)', fontWeight: '600', cursor: 'pointer', padding: 0}}
              onClick={() => { setIsLogin(!isLogin); setError(''); }}
              type="button"
            >
              {isLogin ? 'Sign up' : 'Sign in'}
            </button>
          </p>
        </div>
      </div>
    </div>
  );
};

export default Login;
