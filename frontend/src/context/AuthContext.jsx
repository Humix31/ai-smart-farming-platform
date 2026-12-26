import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import {
  getCurrentUser,
  googleLoginUser,
  loginUser,
  registerUser,
} from "../services/api";

const AuthContext = createContext(null);

function buildSession(data, me) {
  return {
    token: data.access_token,
    id: me.id || data.id,
    email: me.email || data.email,
    role: me.role || data.role,
    name: me.name || data.name,
    district: me.district || data.district || null,
    taluk: me.taluk || data.taluk || null,
    village: me.village || data.village || null,
    language: me.language || data.language || "en",
    profile_picture: me.profile_picture || data.profile_picture || null,
  };
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState(() => {
    try {
      const token = localStorage.getItem("smartCropToken");
      const stored = JSON.parse(localStorage.getItem("smartCropUser") || "null");
      return token && stored?.email ? { ...stored, token } : null;
    } catch {
      return null;
    }
  });

  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState("");
  const [authSuccess, setAuthSuccess] = useState("");

  useEffect(() => {
    if (!session?.token) return;
    let active = true;

    getCurrentUser()
      .then((me) => {
        if (!active) return;
        setSession((current) =>
          current ? { ...current, ...me, token: current.token } : current
        );
      })
      .catch((err) => {
        if (!active) return;
        if (err?.response?.status === 401) {
          localStorage.removeItem("smartCropToken");
          localStorage.removeItem("smartCropUser");
          localStorage.removeItem("smartCropSession");
          setSession(null);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  function clearAuth() {
    localStorage.removeItem("smartCropToken");
    localStorage.removeItem("smartCropUser");
    localStorage.removeItem("smartCropSession");
    setSession(null);
  }

  const logout = useCallback(() => {
    clearAuth();
    setAuthSuccess("");
    setAuthError("");
  }, []);

  const updateSession = useCallback((patch) => {
    setSession((current) => {
      const next = { ...(current || {}), ...patch };
      localStorage.setItem("smartCropUser", JSON.stringify(next));
      return next;
    });
  }, []);

  async function register(payload) {
    setAuthLoading(true);
    setAuthError("");
    setAuthSuccess("");
    try {
      await registerUser(payload);
      clearAuth();
      setAuthSuccess("Your account has been created successfully. Please sign in.");
      return { ok: true };
    } catch (err) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail || "";
      const detailLower = typeof detail === "string" ? detail.toLowerCase() : "";

      if (!err?.response) {
        setAuthError("Unable to connect to the server. Please try again.");
      } else if (
        status === 409 ||
        detailLower.includes("already") ||
        detailLower.includes("email")
      ) {
        setAuthError("An account with this email already exists. Please sign in.");
      } else if (status >= 500) {
        setAuthError("The server is unavailable. Please try again.");
      } else {
        setAuthError(
          typeof detail === "string"
            ? detail
            : "Unable to create your account. Please try again."
        );
      }
      return { ok: false };
    } finally {
      setAuthLoading(false);
    }
  }

  async function completeLogin(request) {
    setAuthLoading(true);
    setAuthError("");
    setAuthSuccess("");
    try {
      localStorage.removeItem("smartCropToken");
      const data = await request();
      localStorage.setItem("smartCropToken", data.access_token);
      const me = await getCurrentUser().catch(() => data);
      const nextSession = buildSession(data, me);
      localStorage.setItem("smartCropUser", JSON.stringify(nextSession));
      setSession(nextSession);
      return { ok: true, session: nextSession };
    } catch (err) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail || "";
      if (!err?.response) {
        setAuthError("Unable to connect to the server. Please try again.");
      } else if (status === 401 || status === 403 || status === 404) {
        setAuthError(
          typeof detail === "string" && detail
            ? detail
            : "The email address or password is incorrect."
        );
      } else if (status >= 500) {
        setAuthError("The server is unavailable. Please try again.");
      } else {
        setAuthError(
          typeof detail === "string" ? detail : "Unable to sign in. Please try again."
        );
      }
      return { ok: false };
    } finally {
      setAuthLoading(false);
    }
  }

  async function login(payload) {
    return completeLogin(() => loginUser(payload));
  }

  async function googleLogin(credential) {
    setAuthLoading(true);
    setAuthError("");
    setAuthSuccess("");
    try {
      localStorage.removeItem("smartCropToken");
      const data = await googleLoginUser({ credential });
      localStorage.setItem("smartCropToken", data.access_token);
      const me = await getCurrentUser().catch(() => data);
      const nextSession = buildSession(data, me);
      localStorage.setItem("smartCropUser", JSON.stringify(nextSession));
      setSession(nextSession);
      return { ok: true, session: nextSession };
    } catch (err) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail || "";
      if (!err?.response) {
        setAuthError("Unable to connect to the server. Please try again.");
      } else if (status === 401) {
        setAuthError("Unable to verify your Google sign-in.");
      } else if (status === 403) {
        setAuthError(
          typeof detail === "string" && detail
            ? detail
            : "Your Google email is not verified."
        );
      } else if (status === 503) {
        setAuthError("Google login is not configured.");
      } else if (status >= 500) {
        setAuthError("Unable to complete Google sign-in because of a server error.");
      } else {
        setAuthError(
          typeof detail === "string" ? detail : "Unable to complete Google sign-in. Please try again."
        );
      }
      return { ok: false };
    } finally {
      setAuthLoading(false);
    }
  }

  return (
    <AuthContext.Provider
      value={{
        session,
        login,
        googleLogin,
        register,
        logout,
        updateSession,
        authLoading,
        authError,
        authSuccess,
        setAuthError,
        setAuthSuccess,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
