import React from "react";
import { Outlet, useLocation } from "react-router-dom";
import { FiActivity, FiBell, FiChevronRight, FiMapPin } from "react-icons/fi";
import FloatingSidebar from "./components/FloatingSidebar";
import MobileBottomNav from "./components/MobileBottomNav";
import { useAuth } from "./context/AuthContext";

const PAGE_LABELS = {
  dashboard: ["Farm Control Center", "Live overview"],
  predict: ["AI Crop Prediction", "Yield intelligence"],
  weather: ["Weather Intelligence", "Climate and rainfall"],
  sensors: ["Sensor Monitoring", "Live field signals"],
  history: ["Farm History", "Prediction records"],
  profile: ["Profile & Settings", "Account preferences"],
  onboarding: ["Farm Setup", "Personalize your farm"],
  "regional-agriculture": ["Regional Agriculture", "Official regional records"],
  disease: ["Crop Disease AI", "Leaf image analysis"],
  admin: ["Administration", "Platform analytics"],
  "admin/datasets": ["Dataset Management", "Official data imports"],
};

export default function AppLayout() {
  const location = useLocation();
  const { session } = useAuth();
  const pathKey = location.pathname.replace("/", "");
  const [title, subtitle] = PAGE_LABELS[pathKey] || ["Smart Farm AI", "Farm intelligence"];

  return (
    <div className="app-layout">
      <FloatingSidebar />
      <main className="app-main">
        <header className="farm-control-bar">
          <div>
            <span>Smart Farm AI</span>
            <FiChevronRight />
            <b>{title}</b>
          </div>
          <div className="farm-control-status">
            <span><FiActivity /> Live system</span>
            {session?.district && <span><FiMapPin /> {session.district}</span>}
            <button aria-label="Notifications"><FiBell /></button>
          </div>
        </header>
        <section className="farm-control-intro">
          <div>
            <p>{subtitle}</p>
            <h1>{title}</h1>
          </div>
          <span>{session?.name || "Farmer"} · {session?.role || "account"}</span>
        </section>
        <Outlet />
      </main>
      <MobileBottomNav />
    </div>
  );
}
