import { Link, useNavigate } from 'react-router-dom';
import { ShieldCheck, LogIn, LogOut, Sun, Moon, ArrowLeft, ArrowRight, ChevronDown, Activity, Layers, Search, Scale, User } from 'lucide-react';
import { useState, useEffect } from 'react';
import ProfileSidebar from './ProfileSidebar';

export default function Navbar({ isAuthenticated, session, onSignOut, theme, toggleTheme, openLoginModal, openInsuranceModal }) {
  const navigate = useNavigate();
  const [isScrolled, setIsScrolled] = useState(false);
  const [isProfileOpen, setIsProfileOpen] = useState(false);

  useEffect(() => {
    const handleScroll = () => setIsScrolled(window.scrollY > 20);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleAuthAction = async () => {
    if (isAuthenticated) {
      await onSignOut();
      navigate('/');
    } else {
      openLoginModal();
    }
  };

  return (
    <nav style={{ 
      borderBottom: '1px solid var(--border-color)', 
      backgroundColor: isScrolled ? 'color-mix(in srgb, var(--bg-secondary) 85%, transparent)' : 'var(--bg-secondary)',
      backdropFilter: isScrolled ? 'blur(12px)' : 'none',
      WebkitBackdropFilter: isScrolled ? 'blur(12px)' : 'none',
      position: 'sticky',
      top: 0,
      zIndex: 100,
      transition: 'background-color 0.3s ease, backdrop-filter 0.3s ease'
    }}>
      <div style={{ 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center', 
        height: '3.5rem',
        padding: '0 1.5rem'
      }}>
        {/* Dropdown CSS Injection */}
        <style>{`
          .dropdown-container {
            position: relative;
            cursor: pointer;
            height: 100%;
            padding: 0.5rem 0;
            display: flex;
            align-items: center;
          }
          .dropdown-menu {
            position: absolute;
            top: 100%;
            right: 0;
            margin-top: 5px;
            background-color: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            min-width: 210px;
            padding: 0.5rem;
            box-shadow: var(--shadow-lg);
            opacity: 0;
            visibility: hidden;
            transform: translateY(10px);
            transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
            z-index: 1000;
          }
          .dropdown-container:hover .dropdown-menu {
            opacity: 1;
            visibility: visible;
            transform: translateY(0);
          }
          .dropdown-item {
            padding: 0.65rem 0.85rem;
            font-size: 0.88rem;
            color: var(--text-primary);
            border-radius: 6px;
            display: flex;
            align-items: center;
            gap: 0.6rem;
            transition: all 0.2s;
            cursor: pointer;
          }
          .dropdown-item:hover {
            background-color: color-mix(in srgb, var(--primary-color) 8%, var(--bg-card));
            color: var(--primary-color);
            padding-left: 1rem;
          }
        `}</style>

        {/* Logo and Nav Arrows left */}
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <div style={{ display: 'flex', gap: '0.15rem', marginRight: '1.5rem' }}>
            <button title="Go Back" onClick={() => navigate(-1)} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-primary)', display: 'flex', padding: '0.2rem', borderRadius: '4px' }}>
              <ArrowLeft size={18} />
            </button>
            <button title="Go Forward" onClick={() => navigate(1)} style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-primary)', display: 'flex', padding: '0.2rem', borderRadius: '4px' }}>
              <ArrowRight size={18} />
            </button>
          </div>
          <a href="/" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontWeight: 700, fontSize: '1.5rem', textDecoration: 'none' }}>
            <ShieldCheck size={32} color="var(--primary-color)" />
            <span style={{ color: 'var(--text-primary)' }}>Clause<span style={{ color: 'var(--primary-color)' }}>Wise</span></span>
          </a>
        </div>
        
        {/* Right side alignment */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '1.25rem', fontSize: '0.94rem', fontWeight: 500 }}>
          <div className="dropdown-container">
            <span style={{ color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
              Services <ChevronDown size={14} />
            </span>
            <div className="dropdown-menu">
              {[
                { name: 'Analyze Policy', path: '/analyze', icon: <Activity size={16} /> },
                { name: 'Compare Policies', path: '/compare', icon: <Layers size={16} /> },
                { name: 'Find Recommendations', path: '/recommend', icon: <Search size={16} /> },
                { name: 'Draft Dispute', path: '/dispute', icon: <Scale size={16} /> },
                { name: 'My History', path: '/history', icon: <Activity size={16} />, authOnly: true },
              ].filter(s => !s.authOnly || isAuthenticated).map((service) => (
                <div
                  key={service.path}
                  className="dropdown-item"
                  onClick={() => {
                    if (isAuthenticated) {
                      if (service.path === '/analyze') {
                        openInsuranceModal();
                      } else {
                        navigate(service.path);
                      }
                    } else {
                      openLoginModal();
                    }
                  }}
                >
                  <span style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                    {service.icon} {service.name}
                  </span>
                </div>
              ))}
            </div>
          </div>
          <a href="#contact" style={{ color: 'var(--text-primary)' }}>Contact Us</a>
          <Link to="/about" style={{ color: 'var(--text-primary)' }}>About Us</Link>
          <Link to="/story" style={{ color: 'var(--text-primary)' }}>Our Story</Link>
          
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <button onClick={toggleTheme} style={{ 
              background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-primary)', display: 'flex', alignItems: 'center'
            }}>
              {theme === 'light' ? <Moon size={18} /> : <Sun size={18} />}
            </button>
            
            {isAuthenticated && (
              <button 
                onClick={() => setIsProfileOpen(true)}
                style={{ 
                  background: 'none', 
                  border: '1px solid var(--border-color)', 
                  cursor: 'pointer', 
                  color: 'var(--text-primary)', 
                  display: 'flex', 
                  alignItems: 'center',
                  padding: '0.5rem',
                  borderRadius: '6px',
                  backgroundColor: 'var(--bg-primary)'
                }}
                title="View Profile"
              >
                <User size={18} />
              </button>
            )}

            <a
              href="https://t.me/clausewise_bot"
              target="_blank"
              rel="noopener noreferrer"
              className="btn-outline"
              style={{ padding: '0.5rem 1.25rem', fontSize: '0.94rem', display: 'inline-flex', alignItems: 'center', gap: '0.4rem', textDecoration: 'none' }}
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M12 0C5.373 0 0 5.373 0 12s5.373 12 12 12 12-5.373 12-12S18.627 0 12 0zm5.894 8.221-1.97 9.28c-.145.658-.537.818-1.084.508l-3-2.21-1.447 1.394c-.16.16-.295.295-.605.295l.213-3.053 5.56-5.023c.242-.213-.054-.333-.373-.12L7.17 13.5l-2.964-.924c-.643-.204-.657-.643.136-.953l11.57-4.461c.537-.194 1.006.131.982.059z"/></svg>
              Connect on Telegram
            </a>

            <button onClick={handleAuthAction} className={isAuthenticated ? "btn-outline" : "btn-primary"} style={{ padding: '0.5rem 1.25rem', fontSize: '0.94rem' }}>
            {isAuthenticated ? (
              <><LogOut size={14} /> Sign Out</>
            ) : (
              <><LogIn size={14} /> Login / Sign Up</>
            )}
            </button>
          </div>
        </div>
      </div>
      <ProfileSidebar 
        isOpen={isProfileOpen} 
        onClose={() => setIsProfileOpen(false)} 
        session={session}
        onSignOut={onSignOut}
      />
    </nav>
  );
}
