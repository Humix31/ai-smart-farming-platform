import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import ProtectedRoute from "./routes/ProtectedRoute";
import AdminRoute from "./routes/AdminRoute";
import AppLayout from "./AppLayout";

import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import Dashboard from "./pages/Dashboard";
import PredictPage from "./pages/PredictPage";
import WeatherPage from "./pages/WeatherPage";
import IoTSensorPage from "./pages/IoTSensorPage";
import HistoryPage from "./pages/HistoryPage";
import ProfilePage from "./pages/ProfilePage";
import AdminPage from "./pages/AdminPage";
import AdminDataPage from "./pages/AdminDataPage";
import RegionalAgriculturePage from "./pages/RegionalAgriculturePage";
import DiseasePage from "./pages/DiseasePage";
import PublicLayout from "./components/PublicLayout";
import HomePage from "./pages/HomePage";
import PublicInfoPage from "./pages/PublicInfoPage";
import OnboardingPage from "./pages/OnboardingPage";
import PasswordResetPage from "./pages/PasswordResetPage";

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <AuthProvider>
          <Routes>
            <Route element={<PublicLayout />}>
              <Route path="/" element={<HomePage />} />
              <Route path="/about" element={<PublicInfoPage page="about" />} />
              <Route path="/services" element={<PublicInfoPage page="services" />} />
              <Route path="/features" element={<PublicInfoPage page="features" />} />
              <Route path="/contact" element={<PublicInfoPage page="contact" />} />
              <Route path="/smart-agriculture" element={<PublicInfoPage page="smart-agriculture" />} />
              <Route path="/crop-disease" element={<PublicInfoPage page="crop-disease" />} />
              <Route path="/irrigation" element={<PublicInfoPage page="irrigation" />} />
            </Route>

            {/* Public routes */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password" element={<PasswordResetPage mode="request" />} />
            <Route path="/reset-password" element={<PasswordResetPage mode="confirm" />} />

            {/* Protected routes — wrapped in sidebar layout */}
            <Route
              element={
                <ProtectedRoute>
                  <AppLayout />
                </ProtectedRoute>
              }
            >
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/predict" element={<PredictPage />} />
              <Route path="/weather" element={<WeatherPage />} />
              <Route path="/sensors" element={<IoTSensorPage />} />
              <Route path="/history" element={<HistoryPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/onboarding" element={<OnboardingPage />} />
              <Route
                path="/regional-agriculture"
                element={<RegionalAgriculturePage />}
              />
              <Route path="/disease" element={<DiseasePage />} />
              <Route
                path="/admin"
                element={
                  <AdminRoute>
                    <AdminPage />
                  </AdminRoute>
                }
              />
              <Route
                path="/admin/datasets"
                element={
                  <AdminRoute>
                    <AdminDataPage />
                  </AdminRoute>
                }
              />
            </Route>

            {/* Default redirect */}
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  );
}
