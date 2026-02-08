import { BrowserRouter, Routes, Route, Navigate, NavLink, Outlet } from 'react-router-dom';
import { UserProvider } from './contexts/UserContext';
import WelcomePage from './pages/WelcomePage';
import AppInfoPage from './pages/AppInfoPage';
import WardrobePage from './pages/WardrobePage';
import UploadPage from './pages/UploadPage';
import StylistPage from './pages/StylistPage';
import DeclutterPage from './pages/DeclutterPage';
import DoINeedThisPage from './pages/DoINeedThisPage';
import './App.css';

function AppLayout() {
  return (
    <div className="app-layout">
      <main className="main-content">
        <Outlet />
      </main>
      <nav className="tabs">
        <NavLink to="/app" end className={({ isActive }) => (isActive ? 'active' : '')}>
          Wardrobe
        </NavLink>
        <NavLink to="/app/stylist" className={({ isActive }) => (isActive ? 'active' : '')}>
          Stylist
        </NavLink>
        <NavLink to="/app/declutter" className={({ isActive }) => (isActive ? 'active' : '')}>
          Declutter
        </NavLink>
      </nav>
    </div>
  );
}

export default function App() {
  return (
    <UserProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<WelcomePage />} />
          <Route path="/app-info" element={<AppInfoPage />} />
          <Route path="/do-i-need-this" element={<DoINeedThisPage />} />
          <Route path="/app" element={<AppLayout />}>
            <Route index element={<WardrobePage />} />
            <Route path="stylist" element={<StylistPage />} />
            <Route path="declutter" element={<DeclutterPage />} />
          </Route>
          <Route path="/upload" element={<UploadPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </UserProvider>
  );
}
