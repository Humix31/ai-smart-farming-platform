import React, { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { FiArrowUpRight, FiMenu, FiX, FiFeather } from "react-icons/fi";

const NAV_LINKS = [
  { to: "/about", label: "About" },
  { to: "/services", label: "Services" },
  { to: "/features", label: "AI Features" },
  { to: "/smart-agriculture", label: "Smart Agriculture" },
  { to: "/contact", label: "Contact" },
];

export default function PublicLayout() {
  const [open, setOpen] = useState(false);
  const location = useLocation();

  useEffect(() => {
    setOpen(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, [location.pathname]);

  return (
    <div className="public-site">
      <header className="public-header">
        <Link to="/" className="public-brand" aria-label="Smart Farm AI home">
          <span><FiFeather /></span>
          <b>Smart Farm <em>AI</em></b>
        </Link>
        <nav className={`public-nav ${open ? "is-open" : ""}`} aria-label="Main navigation">
          {NAV_LINKS.map((item) => (
            <NavLink key={item.to} to={item.to}>{item.label}</NavLink>
          ))}
          <Link to="/login" className="public-nav-login">Farmer Login</Link>
        </nav>
        <button className="public-menu" onClick={() => setOpen((value) => !value)} aria-label="Toggle menu">
          {open ? <FiX /> : <FiMenu />}
        </button>
      </header>

      <Outlet />

      <footer className="public-footer">
        <div className="footer-main">
          <div>
            <Link to="/" className="public-brand footer-brand"><span><FiFeather /></span><b>Smart Farm <em>AI</em></b></Link>
            <p>AI-powered crop intelligence, environmental monitoring and practical farm decisions for modern agriculture.</p>
          </div>
          <div>
            <h3>Explore</h3>
            <Link to="/about">About Us</Link>
            <Link to="/services">Services</Link>
            <Link to="/features">AI Features</Link>
          </div>
          <div>
            <h3>Farm tools</h3>
            <Link to="/login">Farmer Dashboard</Link>
            <Link to="/crop-disease">Crop Disease Detection</Link>
            <Link to="/irrigation">Irrigation Monitoring</Link>
          </div>
          <div>
            <h3>Start today</h3>
            <p>Build a smarter, more resilient farm with Smart Farm AI.</p>
            <Link to="/register" className="footer-cta">Create Account <FiArrowUpRight /></Link>
          </div>
        </div>
        <div className="footer-bottom">
          <span>© {new Date().getFullYear()} Smart Farm AI</span>
          <span>Growing intelligence. Naturally.</span>
        </div>
      </footer>
    </div>
  );
}
