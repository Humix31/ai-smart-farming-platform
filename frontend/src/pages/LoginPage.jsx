import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { FiAlertCircle, FiArrowRight, FiEye, FiEyeOff, FiLock, FiMail } from "react-icons/fi";
import { useAuth } from "../context/AuthContext";
import FarmAuthShell from "../components/FarmAuthShell";
import GoogleLoginButton from "../components/GoogleLoginButton";

export default function LoginPage() {
  const { login, googleLogin, authLoading, authError, setAuthError, session } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [role, setRole] = useState("farmer");

  useEffect(() => {
    if (session) navigate(session.village ? "/dashboard" : "/onboarding", { replace: true });
  }, [session, navigate]);

  useEffect(() => () => setAuthError(""), [setAuthError]);

  async function submit(event) {
    event.preventDefault();
    if (!email.trim()) { setAuthError("Enter your email address."); return; }
    if (!password) { setAuthError("Enter your password."); return; }
    const result = await login({ email: email.trim(), password, role });
    if (result.ok) {
      navigate(result.session?.village ? "/dashboard" : "/onboarding", { replace: true });
    }
  }

  async function googleCredential(credential) {
    const result = await googleLogin(credential);
    if (result.ok) navigate(result.session?.village ? "/dashboard" : "/onboarding", { replace: true });
  }

  return (
    <FarmAuthShell eyebrow="Welcome back" title="Sign in to your farm">
      <p className="farm-auth-intro">Access your live farm control center, AI insights and sensor monitoring.</p>
      {authError && <div className="farm-form-alert"><FiAlertCircle /> {authError}</div>}
      <form className="farm-auth-form" onSubmit={submit}>
        <label>
          <span>Email address</span>
          <div><FiMail /><input type="email" value={email} onChange={(e) => { setEmail(e.target.value); setAuthError(""); }} placeholder="you@example.com" autoComplete="email" /></div>
        </label>
        <label>
          <span>Password</span>
          <div><FiLock /><input type={showPassword ? "text" : "password"} value={password} onChange={(e) => { setPassword(e.target.value); setAuthError(""); }} placeholder="Your password" autoComplete="current-password" /><button type="button" onClick={() => setShowPassword((value) => !value)}>{showPassword ? <FiEyeOff /> : <FiEye />}</button></div>
        </label>
        <label>
          <span>Account type</span>
          <select value={role} onChange={(e) => setRole(e.target.value)}>
            <option value="farmer">Farmer</option>
            <option value="officer">Agriculture Officer</option>
            <option value="researcher">Researcher</option>
            <option value="admin">Administrator</option>
          </select>
        </label>
        <div className="farm-auth-options">
          <span><input type="checkbox" /> Keep me signed in</span>
          <Link to="/forgot-password">Forgot password?</Link>
        </div>
        <button disabled={authLoading}>{authLoading ? "Signing in…" : "Enter farm dashboard"} <FiArrowRight /></button>
      </form>
      <div className="farm-auth-divider"><span>or continue with</span></div>
      <GoogleLoginButton onCredential={googleCredential} onError={setAuthError} disabled={authLoading} />
      <p className="farm-auth-switch">New to Smart Farm AI? <Link to="/register">Create your account</Link></p>
    </FarmAuthShell>
  );
}
