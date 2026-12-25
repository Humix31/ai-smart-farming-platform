import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  FiGrid,
  FiFeather,
  FiCloudRain,
  FiCpu,
  FiUser,
  FiShield,
  FiBookOpen,
  FiAlertCircle,
} from "react-icons/fi";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { key: "dashboard", path: "/dashboard", icon: FiGrid, labelKey: "dashboard" },
  { key: "predict", path: "/predict", icon: FiFeather, labelKey: "predict" },
  { key: "weather", path: "/weather", icon: FiCloudRain, labelKey: "weather" },
  { key: "sensors", path: "/sensors", icon: FiCpu, labelKey: "sensors" },
  { key: "profile", path: "/profile", icon: FiUser, labelKey: "profile" },
];

export default function MobileBottomNav() {
  const { t } = useTranslation();
  const { session } = useAuth();
  const location = useLocation();
  const navItems =
    session?.role === "admin"
      ? [
          ...NAV_ITEMS,
          {
            key: "regional-agriculture",
            path: "/regional-agriculture",
            icon: FiBookOpen,
            labelKey: "regionalAgriculture",
          },
          {
            key: "disease",
            path: "/disease",
            icon: FiAlertCircle,
            labelKey: "disease",
          },
          { key: "admin", path: "/admin", icon: FiShield, labelKey: "admin" },
        ]
      : [
          ...NAV_ITEMS,
          {
            key: "regional-agriculture",
            path: "/regional-agriculture",
            icon: FiBookOpen,
            labelKey: "regionalAgriculture",
          },
          {
            key: "disease",
            path: "/disease",
            icon: FiAlertCircle,
            labelKey: "disease",
          },
        ];

  return (
    <nav className="md:hidden fixed bottom-0 left-0 right-0 z-50 mobile-bottom-nav">
      <div className="flex items-center justify-around px-2 py-2">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path;
          return (
            <Link
              key={item.key}
              to={item.path}
              className={`mobile-nav-item ${isActive ? "mobile-nav-active" : ""}`}
            >
              <Icon size={20} />
              <span className="text-[10px] font-semibold mt-0.5">{t(item.labelKey, item.key)}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
