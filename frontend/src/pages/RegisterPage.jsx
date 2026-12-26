import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { FiAlertCircle, FiArrowRight, FiEye, FiEyeOff, FiLock, FiMail, FiPhone, FiUser } from "react-icons/fi";
import { useAuth } from "../context/AuthContext";
import FarmAuthShell from "../components/FarmAuthShell";
import GoogleLoginButton from "../components/GoogleLoginButton";
import { districts, getTaluks } from "../data/tamilNaduLocations.js";

export default function RegisterPage() {
  const { register, googleLogin, authLoading, authError, authSuccess, setAuthError, session } = useAuth();
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [form, setForm] = useState({
    name: "",
    email: "",
    phone: "",
    password: "",
    confirmPassword: "",
    role: "farmer",
    district: districts[0] || "",
    taluk: "",
    language: "en",
  });
  const [formError, setFormError] = useState("");
  const taluks = getTaluks(form.district);

  useEffect(() => {
    if (session) navigate("/dashboard", { replace: true });
  }, [session, navigate]);

  useEffect(() => () => setAuthError(""), [setAuthError]);

  function update(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
    setFormError("");
    setAuthError("");
  }

  async function submit(event) {
    event.preventDefault();
    if (!form.name.trim()) { setFormError("Enter your full name."); return; }
    if (!form.email.trim()) { setFormError("Enter your email address."); return; }
    if (form.password.length < 6) { setFormError("Use at least 6 characters."); return; }
    if (form.password !== form.confirmPassword) { setFormError("Passwords do not match."); return; }
    const result = await register({
      name: form.name.trim(),
      email: form.email.trim(),
      phone: form.phone.trim() || null,
      password: form.password,
      role: form.role,
      district: form.district || null,
      taluk: form.taluk || null,
      language: form.language,
    });
    if (result.ok) navigate("/login", { replace: true });
  }

  async function googleCredential(credential) {
    const result = await googleLogin(credential);
    if (result.ok) navigate(result.session?.village ? "/dashboard" : "/onboarding", { replace: true });
  }

  const error = formError || authError;

  return (
    <FarmAuthShell eyebrow="Create your account" title="Create your farm account">
      <p className="farm-auth-intro">Join Smart Farm AI for crop intelligence, live weather and connected field monitoring.</p>
      {error && <div className="farm-form-alert"><FiAlertCircle /> {error}</div>}
      {authSuccess && <div className="farm-form-success">{authSuccess}</div>}
      <form className="farm-auth-form farm-register-form" onSubmit={submit}>
        <div className="farm-auth-two-column">
          <label><span>Full name</span><div><FiUser /><input value={form.name} onChange={(e) => update("name", e.target.value)} placeholder="Your name" /></div></label>
          <label><span>Email address</span><div><FiMail /><input type="email" value={form.email} onChange={(e) => update("email", e.target.value)} placeholder="you@example.com" /></div></label>
          <label><span>Phone <small>optional</small></span><div><FiPhone /><input value={form.phone} onChange={(e) => update("phone", e.target.value)} placeholder="+91" /></div></label>
          <label><span>Account type</span><select value={form.role} onChange={(e) => update("role", e.target.value)}><option value="farmer">Farmer</option><option value="officer">Agriculture Officer</option><option value="researcher">Researcher</option></select></label>
          <label><span>Password</span><div><FiLock /><input type={showPassword ? "text" : "password"} value={form.password} onChange={(e) => update("password", e.target.value)} placeholder="At least 6 characters" /><button type="button" onClick={() => setShowPassword((value) => !value)}>{showPassword ? <FiEyeOff /> : <FiEye />}</button></div></label>
          <label><span>Confirm password</span><div><FiLock /><input type={showPassword ? "text" : "password"} value={form.confirmPassword} onChange={(e) => update("confirmPassword", e.target.value)} placeholder="Re-enter password" /></div></label>
          <label><span>District</span><select value={form.district} onChange={(e) => update("district", e.target.value)}>{districts.map((item) => <option key={item}>{item}</option>)}</select></label>
          <label><span>Taluk</span><select value={form.taluk} onChange={(e) => update("taluk", e.target.value)}><option value="">Select taluk</option>{taluks.map((item) => <option key={item}>{item}</option>)}</select></label>
        </div>
        <button disabled={authLoading}>{authLoading ? "Creating account..." : "Create your account"} <FiArrowRight /></button>
      </form>
      <div className="farm-auth-divider"><span>or sign up with</span></div>
      <GoogleLoginButton onCredential={googleCredential} onError={setAuthError} disabled={authLoading} />
      <p className="farm-auth-switch">Already have an account? <Link to="/login">Sign in</Link></p>
    </FarmAuthShell>
  );
}
