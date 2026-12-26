import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { FiArrowRight, FiCheckCircle, FiKey, FiMail } from "react-icons/fi";
import FarmAuthShell from "../components/FarmAuthShell";
import { confirmPasswordReset, requestPasswordReset } from "../services/api";

export default function PasswordResetPage({ mode = "request" }) {
  const [searchParams] = useSearchParams();
  const [email, setEmail] = useState("");
  const [token, setToken] = useState(searchParams.get("token") || "");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setToken(searchParams.get("token") || "");
  }, [searchParams]);

  async function submit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      if (mode === "request") {
        const data = await requestPasswordReset({ email });
        setMessage(data.message);
        if (data.development_token) {
          setToken(data.development_token);
        }
      } else {
        await confirmPasswordReset({ token, password });
        setMessage("Your password has been updated successfully. You can now sign in.");
      }
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to reset your password. Check the token and try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <FarmAuthShell
      eyebrow={mode === "request" ? "Account recovery" : "Secure reset"}
      title={mode === "request" ? "Recover your account" : "Create a new password"}
    >
      <p className="farm-auth-intro">
        {mode === "request"
          ? "Enter your account email to request a password reset."
          : "Enter your reset token and choose a strong new password."}
      </p>
      {message && <div className="farm-form-success"><FiCheckCircle /> {message}</div>}
      {error && <div className="farm-form-alert">{error}</div>}
      <form className="farm-auth-form" onSubmit={submit}>
        {mode === "request" ? (
          <label><span>Email address</span><div><FiMail /><input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></div></label>
        ) : (
          <>
            <label><span>Reset token</span><div><FiKey /><input required value={token} onChange={(e) => setToken(e.target.value)} placeholder="Paste your reset token" /></div></label>
            <label><span>New password</span><div><FiKey /><input type="password" minLength={8} required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Minimum 8 characters" /></div></label>
          </>
        )}
        <button disabled={loading}>{loading ? "Please wait..." : mode === "request" ? "Request password reset" : "Update password"} <FiArrowRight /></button>
      </form>
      {mode === "request" && token && (
        <Link className="farm-auth-link" to={`/reset-password?token=${encodeURIComponent(token)}`}>Continue with reset token</Link>
      )}
      <Link className="farm-auth-link" to="/login">Return to login</Link>
    </FarmAuthShell>
  );
}
