import React, { useState, useRef } from 'react';
import { Send, CheckCircle2, XCircle, Clock, Trash2, Eye, Forward, ShieldAlert, Upload, Sparkles, Image as ImageIcon, AlertTriangle } from 'lucide-react';

const Workspace = ({ userEmail }) => {
  const [topic, setTopic] = useState('');
  const [manualText, setManualText] = useState('');
  const [manualImage, setManualImage] = useState(null); // { url, path }
  const fileInputRef = useRef(null);

  const [isGenerating, setIsGenerating] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [generatedData, setGeneratedData] = useState(null); // { post_text, image_url, local_path, public_url }
  
  const [currentStep, setCurrentStep] = useState('input'); // input, review, confirmation, finished
  const [platformQueue, setPlatformQueue] = useState([]); // Array of platforms to process
  const [queueIndex, setQueueIndex] = useState(0);
  const [isPublishing, setIsPublishing] = useState(false);

  const [status, setStatus] = useState({
    twitter: { status: 'pending', message: 'Waiting' },
    linkedin: { status: 'pending', message: 'Waiting' },
    facebook: { status: 'pending', message: 'Waiting' },
    instagram: { status: 'pending', message: 'Waiting' }
  });
  const [toast, setToast] = useState(null);

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append('image', file);

    try {
      const res = await fetch('http://localhost:5000/api/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (data.success) {
        setManualImage({ url: data.image_url, path: data.local_path });
        setToast({ type: 'success', message: 'Image uploaded successfully!' });
      } else {
        setToast({ type: 'error', message: data.message || 'Upload failed.' });
      }
    } catch (e) {
      setToast({ type: 'error', message: 'Network error during upload.' });
    } finally {
      setIsUploading(false);
      setTimeout(() => setToast(null), 3000);
    }
  };

  const handleProcess = async () => {
    if (!topic.trim() && !manualText.trim()) {
      setToast({ type: 'error', message: 'Please provide a topic or write your own text.' });
      return;
    }
    
    setIsGenerating(true);
    setGeneratedData(null);
    
    try {
      const res = await fetch('http://localhost:5000/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          email: userEmail, 
          prompt: topic,
          post_text: manualText,
          image_path: manualImage?.path
        })
      });
      const data = await res.json();
      if (data.success) {
        setGeneratedData(data);
        setCurrentStep('review');
        setToast({ type: 'success', message: 'Campaign ready for review!' });
      } else {
        setToast({ type: 'error', message: data.message || 'Processing failed.' });
      }
    } catch (e) {
      setToast({ type: 'error', message: 'Network error. Could not connect to backend.' });
    } finally {
      setIsGenerating(false);
      setTimeout(() => setToast(null), 3000);
    }
  };

  const startConfirmationFlow = () => {
    setPlatformQueue(['linkedin', 'instagram', 'facebook', 'twitter']);
    setQueueIndex(0);
    setCurrentStep('confirmation');
    setStatus({
      twitter: { status: 'pending', message: 'Waiting' },
      linkedin: { status: 'pending', message: 'Waiting' },
      facebook: { status: 'pending', message: 'Waiting' },
      instagram: { status: 'pending', message: 'Waiting' }
    });
  };

  const processCurrentPlatform = async (confirm) => {
    const platform = platformQueue[queueIndex];
    
    if (confirm) {
      // Validation for Instagram + Manual Image
      if (platform === 'instagram' && !generatedData.public_url) {
        setStatus(prev => ({
          ...prev,
          [platform]: { status: 'error', message: 'Instagram requires a public URL (API limit)' }
        }));
        if (queueIndex < platformQueue.length - 1) {
          setQueueIndex(queueIndex + 1);
        } else {
          finishFlow();
        }
        return;
      }

      setIsPublishing(true);
      setStatus(prev => ({
        ...prev,
        [platform]: { status: 'pending', message: 'Publishing...' }
      }));

      try {
        const res = await fetch('http://localhost:5000/api/publish', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            email: userEmail,
            platform: platform,
            post_text: generatedData.post_text,
            image_path: generatedData.local_path,
            image_url: generatedData.public_url
          })
        });
        const data = await res.json();
        if (data.success) {
          setStatus(prev => ({
            ...prev,
            [platform]: { status: 'success', message: 'OK' }
          }));
        } else {
          setStatus(prev => ({
            ...prev,
            [platform]: { status: 'error', message: data.message || 'Failed' }
          }));
        }
      } catch (e) {
        setStatus(prev => ({
          ...prev,
          [platform]: { status: 'error', message: 'Network error' }
        }));
      } finally {
        setIsPublishing(false);
      }
    } else {
      setStatus(prev => ({
        ...prev,
        [platform]: { status: 'error', message: 'Skipped by User' }
      }));
    }

    if (queueIndex < platformQueue.length - 1) {
      setQueueIndex(queueIndex + 1);
    } else {
      finishFlow();
    }
  };

  const finishFlow = async () => {
    setCurrentStep('finished');
    try {
      await fetch('http://localhost:5000/api/cleanup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ image_path: generatedData.local_path })
      });
    } catch (e) {
      console.error("Cleanup failed", e);
    }
    setToast({ type: 'success', message: 'Local image deleted from server.' });
    setTimeout(() => setToast(null), 4000);
  };

  const getStatusIcon = (platform) => {
    switch(platform.status) {
      case 'success': return <CheckCircle2 size={20} />;
      case 'error': return <XCircle size={20} />;
      default: return <Clock size={20} />;
    }
  };

  return (
    <div className="animate-fade-in" style={{maxWidth: '1000px', margin: '0 auto'}}>
      <div className="mb-8">
        <h1 className="mb-2">Master Workspace</h1>
        <p>Flexible content creation: AI-powered, manual, or a perfect hybrid.</p>
      </div>

      {currentStep === 'input' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 animate-fade-in">
          <div className="lg:col-span-2 space-y-6">
            <div className="card">
              <h3 className="mb-4 flex items-center gap-2"><Sparkles size={20} color="var(--accent-color)" /> AI Prompt</h3>
              <div className="form-group mb-0">
                <label className="form-label">Topic for AI Generation</label>
                <textarea 
                  className="form-input" 
                  placeholder="Describe your topic here. We will use this to generate text or an image if you leave them blank below."
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                  style={{minHeight: '100px'}}
                ></textarea>
              </div>
            </div>

            <div className="card">
              <h3 className="mb-4 flex items-center gap-2"><ImageIcon size={20} color="var(--accent-color)" /> Custom Post Text</h3>
              <div className="form-group mb-0">
                <label className="form-label">Manual Text (Optional)</label>
                <textarea 
                  className="form-input" 
                  placeholder="Write your own post content here. Leave blank for AI generation."
                  value={manualText}
                  onChange={(e) => setManualText(e.target.value)}
                  style={{minHeight: '150px'}}
                ></textarea>
              </div>
            </div>
          </div>

          <div className="space-y-6">
            <div className="card text-center">
              <h3 className="mb-4">Image Source</h3>
              {manualImage ? (
                <div className="relative group">
                  <img src={manualImage.url} alt="Manual" style={{width: '100%', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)'}} />
                  <button 
                    className="btn btn-outline" 
                    style={{position: 'absolute', top: '10px', right: '10px', padding: '5px', borderRadius: '50%', backgroundColor: 'white'}}
                    onClick={() => setManualImage(null)}
                  >
                    <Trash2 size={16} />
                  </button>
                  <p className="mt-2 text-xs text-secondary">Custom Image Selected</p>
                </div>
              ) : (
                <div 
                  className="upload-area" 
                  onClick={() => fileInputRef.current.click()}
                  style={{border: '2px dashed var(--border-color)', padding: '40px', borderRadius: 'var(--radius-md)', cursor: 'pointer'}}
                >
                  <Upload size={32} className="mb-2 mx-auto" color="var(--text-secondary)" />
                  <p style={{fontSize: '0.875rem'}}>Click to upload custom image</p>
                  <p className="text-secondary" style={{fontSize: '0.75rem', marginTop: '10px'}}>Or leave blank for AI</p>
                  <input 
                    type="file" 
                    ref={fileInputRef} 
                    hidden 
                    accept="image/*" 
                    onChange={handleFileUpload} 
                  />
                </div>
              )}
              {isUploading && <p className="mt-2 text-xs animate-pulse">Uploading...</p>}
            </div>

            <button 
              className="btn btn-primary w-full py-4 text-lg" 
              onClick={handleProcess}
              disabled={isGenerating || isUploading}
            >
              {isGenerating ? <span className="animate-spin">⟳</span> : <Forward size={20} />}
              {isGenerating ? 'Processing...' : 'Prepare Campaign'}
            </button>
          </div>
        </div>
      )}

      {currentStep === 'review' && generatedData && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 animate-fade-in">
          <div className="card">
            <h3 className="mb-4 flex items-center gap-2"><Forward size={20} color="var(--accent-color)" /> Campaign Text</h3>
            <textarea 
              className="form-input" 
              value={generatedData.post_text}
              onChange={(e) => setGeneratedData({...generatedData, post_text: e.target.value})}
              style={{minHeight: '300px', fontSize: '0.95rem', backgroundColor: 'transparent'}}
            ></textarea>
          </div>
          <div>
            <div className="card mb-6 text-center">
              <h3 className="mb-4 flex items-center gap-2 text-left"><Eye size={20} color="var(--accent-color)" /> Image Preview</h3>
              <img 
                src={generatedData.image_url} 
                alt="Campaign" 
                style={{width: '100%', borderRadius: 'var(--radius-md)', marginBottom: '1rem', border: '1px solid var(--border-color)'}}
              />
              {!generatedData.public_url && (
                <div className="p-3 bg-yellow-50 border border-yellow-200 rounded flex gap-2 text-left items-start">
                  <AlertTriangle size={18} color="#b45309" />
                  <p style={{fontSize: '0.75rem', color: '#b45309'}}>
                    <strong>Instagram Notice:</strong> Manual uploads cannot be posted to Instagram due to API limits (it requires a public URL).
                  </p>
                </div>
              )}
            </div>
            <div className="flex gap-4">
              <button className="btn btn-outline flex-1" onClick={() => setCurrentStep('input')}>
                <Trash2 size={18} /> Discard
              </button>
              <button className="btn btn-primary flex-1" onClick={startConfirmationFlow}>
                Next: Publish <Forward size={18} />
              </button>
            </div>
          </div>
        </div>
      )}

      {currentStep === 'confirmation' && (
        <div className="animate-fade-in" style={{maxWidth: '600px', margin: '0 auto'}}>
          <div className="card text-center py-12">
            <div className="mb-6 flex justify-center">
              <div style={{
                width: '64px', height: '64px', borderRadius: '50%', 
                backgroundColor: 'rgba(59, 130, 246, 0.1)', 
                display: 'flex', alignItems: 'center', justifyContent: 'center'
              }}>
                <ShieldAlert size={32} color="var(--accent-color)" />
              </div>
            </div>
            <h2 className="mb-2">Platform Confirmation</h2>
            <p className="mb-8">Would you like to publish this post to <strong>{platformQueue[queueIndex].toUpperCase()}</strong>?</p>
            
            <div className="flex gap-4 justify-center">
              <button 
                className="btn btn-outline" 
                style={{minWidth: '120px'}}
                onClick={() => processCurrentPlatform(false)}
                disabled={isPublishing}
              >
                Skip / Deny
              </button>
              <button 
                className="btn btn-primary" 
                style={{minWidth: '120px'}}
                onClick={() => processCurrentPlatform(true)}
                disabled={isPublishing}
              >
                {isPublishing ? <span className="animate-spin">⟳</span> : 'Confirm & Post'}
              </button>
            </div>

            <div className="mt-8 flex justify-center gap-2">
              {platformQueue.map((p, i) => (
                <div key={p} style={{
                  width: '8px', height: '8px', borderRadius: '50%',
                  backgroundColor: i === queueIndex ? 'var(--accent-color)' : i < queueIndex ? 'var(--success-color)' : 'var(--border-color)'
                }}></div>
              ))}
            </div>
          </div>
        </div>
      )}

      {(currentStep === 'confirmation' || currentStep === 'finished') && (
        <div className="mt-8 animate-fade-in">
          <h3 className="mb-4">Live Posting Progress</h3>
          <div className="platform-status-list">
            {Object.entries(status).map(([plat, info]) => (
              <div key={plat} className={`status-badge ${info.status}`}>
                <div className="status-icon-wrapper">
                  {getStatusIcon(info)}
                </div>
                <div style={{ display: 'flex', flexDirection: 'column' }}>
                  <span className="status-label" style={{textTransform: 'capitalize'}}>{plat}</span>
                  <span className="status-text" style={{ fontSize: '0.75rem', marginTop: '2px', color: info.status === 'error' ? 'var(--error-color)' : 'inherit' }}>
                    {info.message}
                  </span>
                </div>
              </div>
            ))}
          </div>
          {currentStep === 'finished' && (
            <div className="mt-8 flex justify-center gap-4">
              <button className="btn btn-outline" onClick={() => {
                setGeneratedData(null);
                setCurrentStep('review');
              }}>
                Back to Review
              </button>
              <button className="btn btn-primary" onClick={() => {
                setCurrentStep('input');
                setTopic('');
                setManualText('');
                setManualImage(null);
                setGeneratedData(null);
              }}>
                Start New Campaign
              </button>
            </div>
          )}
        </div>
      )}

      {toast && (
        <div className="toast-container">
          <div className={`toast ${toast.type}`}>
            {toast.type === 'success' ? <CheckCircle2 size={20} color="var(--success-color)" /> : <XCircle size={20} color="var(--error-color)" />}
            <span style={{fontWeight: '500', fontSize: '0.875rem'}}>{toast.message}</span>
          </div>
        </div>
      )}
    </div>
  );
};

export default Workspace;
