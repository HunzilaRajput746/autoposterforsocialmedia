import React from 'react';
import { NavLink } from 'react-router-dom';
import { Share2, Settings, LogOut } from 'lucide-react';

const Navbar = ({ setUserEmail }) => {
  return (
    <nav className="navbar">
      <NavLink to="/" className="nav-brand">
        <Share2 size={24} />
        Auto Poster
      </NavLink>
      <div className="nav-links">
        <NavLink to="/" className={({isActive}) => isActive ? "nav-link active" : "nav-link"}>
          Workspace
        </NavLink>
        <NavLink to="/settings" className={({isActive}) => isActive ? "nav-link active" : "nav-link"}>
          <div style={{display: 'flex', alignItems: 'center', gap: '0.25rem'}}>
            <Settings size={16} />
            Settings
          </div>
        </NavLink>
        <button 
          className="btn btn-outline" 
          style={{padding: '0.5rem 1rem'}}
          onClick={() => setUserEmail('')}
        >
          <LogOut size={16} />
          Logout
        </button>
      </div>
    </nav>
  );
};

export default Navbar;
