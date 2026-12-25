import React, { useEffect, useRef, useState } from "react";

const GOOGLE_SCRIPT_ID = "google-identity-services";
const GOOGLE_SCRIPT_URL = "https://accounts.google.com/gsi/client";

let googleScriptPromise;

function loadGoogleIdentityServices() {
  if (window.google?.accounts?.id) {
    return Promise.resolve();
  }

  if (googleScriptPromise) {
    return googleScriptPromise;
  }

  googleScriptPromise = new Promise((resolve, reject) => {
    const existing = document.getElementById(GOOGLE_SCRIPT_ID);
    const script = existing || document.createElement("script");

    const handleLoad = () => {
      if (window.google?.accounts?.id) {
        resolve();
      } else {
        reject(new Error("Google Identity Services failed to initialize."));
      }
    };

    const handleError = () => {
      reject(new Error("Google Identity Services could not be loaded."));
    };

    if (existing) {
      existing.addEventListener("load", handleLoad, { once: true });
      existing.addEventListener("error", handleError, { once: true });
      if (window.google?.accounts?.id) handleLoad();
    } else {
      script.id = GOOGLE_SCRIPT_ID;
      script.src = GOOGLE_SCRIPT_URL;
      script.async = true;
      script.defer = true;
      script.addEventListener("load", handleLoad, { once: true });
      script.addEventListener("error", handleError, { once: true });
      document.head.appendChild(script);
    }
  });

  return googleScriptPromise;
}

export default function GoogleLoginButton({
  onCredential,
  onError,
  disabled = false,
}) {
  const containerRef = useRef(null);
  const credentialRef = useRef(onCredential);
  const errorRef = useRef(onError);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    credentialRef.current = onCredential;
    errorRef.current = onError;
  }, [onCredential, onError]);

  useEffect(() => {
    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID?.trim();
    if (!clientId) {
      setLoadError("Google login is not configured.");
      return;
    }

    let cancelled = false;

    loadGoogleIdentityServices()
      .then(() => {
        if (cancelled || !containerRef.current) return;

        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: ({ credential }) => {
            if (!credential) {
              errorRef.current?.("Google login did not return a credential.");
              return;
            }
            credentialRef.current?.(credential);
          },
          cancel_callback: () => {
            errorRef.current?.("Google sign-in was cancelled.");
          },
        });

        containerRef.current.innerHTML = "";
        window.google.accounts.id.renderButton(containerRef.current, {
          type: "standard",
          theme: "outline",
          size: "large",
          shape: "pill",
          text: "signin_with",
          width: 320,
        });
        setLoadError("");
      })
      .catch((error) => {
        if (cancelled) return;
        const message = error?.message || "Google login could not be loaded.";
        setLoadError(message);
        errorRef.current?.(message);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="w-full">
      <div
        ref={containerRef}
        className="flex justify-center"
        style={{
          opacity: disabled ? 0.55 : 1,
          pointerEvents: disabled ? "none" : "auto",
        }}
      />
      {loadError && (
        <p className="mt-2 text-center text-xs text-amber-300">{loadError}</p>
      )}
    </div>
  );
}
