import { Outlet, Link, useLocation } from 'react-router-dom';
import { Home, Upload, LogOut, Activity } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export function Layout() {
  const location = useLocation();
  const { user, logout } = useAuth();

  const navigation = [
    { name: 'Dashboard', href: '/', icon: Home },
    { name: 'Upload', href: '/upload', icon: Upload }
  ];

  const initials = user?.name
    ? user.name.split(' ').map((n: string) => n[0]).join('').toUpperCase().slice(0, 2)
    : 'AW';

  return (
    <div className="min-h-screen relative z-10">
      {/* Glass Header */}
      <header style={{
        background: 'rgba(10, 14, 26, 0.75)',
        backdropFilter: 'blur(24px)',
        WebkitBackdropFilter: 'blur(24px)',
        borderBottom: '1px solid rgba(255,255,255,0.08)',
      }} className="sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-14 sm:h-16 gap-4">
            {/* Logo */}
            <Link to="/" className="flex items-center gap-2.5 group shrink-0">
              <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-xl flex items-center justify-center"
                style={{ background: 'linear-gradient(135deg, #FF9900 0%, #e8870a 100%)' }}>
                <Activity className="w-4 h-4 sm:w-5 sm:h-5 text-white" />
              </div>
              <span className="text-sm sm:text-base font-bold text-white tracking-wide">SevaSetu</span>
            </Link>

            {/* Navigation */}
            <nav className="flex items-center gap-1">
              {navigation.map((item) => {
                const Icon = item.icon;
                const isActive = location.pathname === item.href;
                return (
                  <Link
                    key={item.name}
                    to={item.href}
                    className="flex items-center gap-1.5 sm:gap-2 px-3 sm:px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200"
                    style={{
                      background: isActive ? 'rgba(0,168,225,0.18)' : 'transparent',
                      color: isActive ? '#00a8e1' : 'rgba(255,255,255,0.65)',
                      border: isActive ? '1px solid rgba(0,168,225,0.3)' : '1px solid transparent',
                    }}
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    <span className="hidden xs:inline sm:inline">{item.name}</span>
                  </Link>
                );
              })}
            </nav>

            {/* User Menu */}
            <div className="flex items-center gap-2 sm:gap-3 shrink-0">
              {/* User info */}
              <div className="flex items-center gap-2 sm:gap-3">
                <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-full flex items-center justify-center text-xs sm:text-sm font-bold text-white"
                  style={{ background: 'linear-gradient(135deg, #00a8e1 0%, #0078b4 100%)' }}>
                  {initials}
                </div>
                <div className="hidden md:block text-right">
                  <p className="text-sm font-semibold text-white leading-tight">{user?.name || 'ASHA Worker'}</p>
                  <p className="text-xs" style={{ color: 'rgba(255,255,255,0.45)' }}>{user?.role || 'Healthcare Worker'}</p>
                </div>
              </div>

              {/* Divider */}
              <div className="hidden sm:block w-px h-6" style={{ background: 'rgba(255,255,255,0.12)' }} />

              {/* Logout */}
              <button
                onClick={logout}
                className="flex items-center gap-1.5 sm:gap-2 px-2 sm:px-3 py-2 rounded-lg text-sm transition-all duration-200"
                style={{ color: 'rgba(255,255,255,0.55)', background: 'transparent' }}
                onMouseEnter={e => { (e.currentTarget as HTMLElement).style.background = 'rgba(255,255,255,0.08)'; (e.currentTarget as HTMLElement).style.color = 'white'; }}
                onMouseLeave={e => { (e.currentTarget as HTMLElement).style.background = 'transparent'; (e.currentTarget as HTMLElement).style.color = 'rgba(255,255,255,0.55)'; }}
                title="Logout"
              >
                <LogOut className="w-4 h-4" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="relative z-10">
        <Outlet />
      </main>
    </div>
  );
}
