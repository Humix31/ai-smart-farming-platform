import React, { useEffect, useState } from "react";
import {
  FiAlertCircle,
  FiCamera,
  FiCheckCircle,
  FiClock,
  FiUpload,
} from "react-icons/fi";
import {
  getDiseaseHistory,
  getDiseaseModelStatus,
  predictDisease,
} from "../services/api";

const CROPS = ["Rice", "Tomato", "Chilli", "Cotton", "Banana", "Groundnut"];

export default function DiseasePage() {
  const [crop, setCrop] = useState("Tomato");
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [status, setStatus] = useState(null);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getDiseaseModelStatus().then(setStatus).catch(() => setStatus(null));
    getDiseaseHistory().then(setHistory).catch(() => setHistory([]));
  }, []);

  function selectFile(selected) {
    setError("");
    setResult(null);
    setFile(selected || null);
    if (preview) URL.revokeObjectURL(preview);
    setPreview(selected ? URL.createObjectURL(selected) : "");
  }

  async function submit() {
    if (!file) {
      setError("Select or take a crop leaf image.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await predictDisease(file, crop);
      setResult(data);
      setHistory((current) => [data, ...current]);
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to analyze the leaf image. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-container max-w-5xl">
      <div className="mb-6">
        <h1 className="text-2xl font-black" style={{ color: "var(--c-text)" }}>
          Crop Disease Detection
        </h1>
        <p className="text-sm mt-1" style={{ color: "var(--c-text-muted)" }}>
          Upload or take a leaf image. Results require field verification.
        </p>
      </div>

      {status && !status.model_configured && (
        <div className="glass-alert glass-alert-error mb-5">
          <FiAlertCircle size={15} />
          {status.message}
        </div>
      )}

      {error && (
        <div className="glass-alert glass-alert-error mb-5">
          <FiAlertCircle size={15} /> {error}
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-5 mb-5">
        <div className="glass-card p-5">
          <h2 className="section-heading mb-4">Crop Image</h2>
          <div className="form-group mb-4">
            <label className="form-label">Crop</label>
            <select
              className="form-field"
              value={crop}
              onChange={(event) => setCrop(event.target.value)}
            >
              {CROPS.map((item) => (
                <option key={item} value={item}>{item}</option>
              ))}
            </select>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            <label className="btn-glass flex items-center justify-center gap-2 cursor-pointer">
              <FiUpload size={15} /> Upload image
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={(event) => selectFile(event.target.files?.[0])}
              />
            </label>
            <label className="btn-glass flex items-center justify-center gap-2 cursor-pointer">
              <FiCamera size={15} /> Take photo
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                capture="environment"
                className="hidden"
                onChange={(event) => selectFile(event.target.files?.[0])}
              />
            </label>
          </div>
          {preview && (
            <img
              src={preview}
              alt="Crop leaf preview"
              className="mt-4 w-full max-h-96 object-contain rounded-xl"
            />
          )}
          <button
            onClick={submit}
            disabled={loading || !file}
            className="btn-emerald w-full mt-4 disabled:opacity-40"
          >
            {loading ? "Analyzing image..." : "Analyze Crop Leaf"}
          </button>
        </div>

        <div className="glass-card p-5">
          <h2 className="section-heading mb-4">Analysis Result</h2>
          {!result ? (
            <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
              No analysis has been generated yet.
            </p>
          ) : (
            <div className="space-y-3">
              <div className="flex items-center gap-2">
                <FiCheckCircle className="text-emerald-400" />
                <p className="text-xl font-black">{result.disease_name}</p>
              </div>
              <p className="text-sm">
                Confidence level: {(result.confidence * 100).toFixed(1)}%
              </p>
              <p className="text-sm">Analysis status: {result.status}</p>
              {[
                ["Symptoms", result.symptoms],
                ["Causes", result.causes],
                ["Treatment", result.treatment],
                ["Prevention", result.prevention],
              ].map(([label, value]) => (
                <div key={label}>
                  <p className="text-xs font-semibold" style={{ color: "var(--c-text-faint)" }}>
                    {label}
                  </p>
                  <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
                    {value}
                  </p>
                </div>
              ))}
              <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>
                Preliminary result. Verify in the field with an agricultural officer.
              </p>
            </div>
          )}
        </div>
      </div>

      <div className="glass-card p-5">
        <h2 className="section-heading mb-4 flex items-center gap-2">
          <FiClock size={16} /> Analysis History
        </h2>
        {history.length === 0 ? (
          <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
            No analyses have been recorded.
          </p>
        ) : (
          <div className="space-y-2">
            {history.map((item) => (
              <div
                key={item.id}
                className="p-3 rounded-xl"
                style={{ background: "var(--c-surface)" }}
              >
                <p className="font-semibold">
                  {item.crop} — {item.disease_name}
                </p>
                <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>
                  {(item.confidence * 100).toFixed(1)}% · {item.status} ·{" "}
                  {new Date(item.created_at).toLocaleString()}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
