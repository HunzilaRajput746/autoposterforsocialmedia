import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Navbar from './components/Navbar';
import Login from './pages/Login';
import Workspace from './pages/Workspace';
import Settings from './pages/Settings';
import './index.css';

function App() {
  const [userEmail, setUserEmail] = useState(localStorage.getItem('userEmail'));
  const isAuthenticated = !!userEmail;

  useEffect(() => {
    if (userEmail) {
      localStorage.setItem('userEmail', userEmail);
    } else {
      localStorage.removeItem('userEmail');
    }
  }, [userEmail]);

  return (
    <BrowserRouter>
      <div className="app-container">
        {isAuthenticated && <Navbar setUserEmail={setUserEmail} />}
        <main className="main-content">
          <Routes>
            <Route path="/login" element={!isAuthenticated ? <Login setUserEmail={setUserEmail} /> : <Navigate to="/" />} />
            <Route path="/" element={isAuthenticated ? <Workspace userEmail={userEmail} /> : <Navigate to="/login" />} />
            <Route path="/settings" element={isAuthenticated ? <Settings userEmail={userEmail} /> : <Navigate to="/login" />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
