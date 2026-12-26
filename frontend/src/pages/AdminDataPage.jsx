import React, { useEffect, useState } from "react";
import {
  FiAlertCircle,
  FiDownload,
  FiEye,
  FiFileText,
  FiUpload,
} from "react-icons/fi";
import {
  deactivateAdminDataset,
  exportAdminDatasetMetadata,
  getAdminDatasetHistory,
  getAdminDatasets,
  importAdminDataset,
  previewAdminDataset,
} from "../services/api";

const INITIAL_METADATA = {
  dataset_name: "",
  source_organization: "",
  source_url: "",
  reference_year: "",
  geographic_level: "district",
  dataset_type: "agriculture",
  dataset_version: "",
  license_information: "",
  description: "",
  methodology: "",
};

export default function AdminDataPage() {
  const [datasets, setDatasets] = useState([]);
  const [history, setHistory] = useState([]);
  const [file, setFile] = useState(null);
  const [metadata, setMetadata] = useState(INITIAL_METADATA);
  const [preview, setPreview] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadData() {
    try {
      const [datasetData, historyData] = await Promise.all([
        getAdminDatasets(),
        getAdminDatasetHistory({ page_size: 50 }),
      ]);
      setDatasets(datasetData || []);
      setHistory(historyData || []);
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to load dataset records.");
    }
  }

  useEffect(() => {
    loadData();
  }, []);

  function updateMetadata(field, value) {
    setMetadata((current) => ({ ...current, [field]: value }));
  }

  async function handlePreview() {
    if (!file) {
      setError("Select a CSV, XLSX, or ZIP file.");
      return;
    }
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const data = await previewAdminDataset(file, metadata.dataset_type);
      setPreview(data);
      setMessage(
        `Preview ready: ${data.record_count} rows, ${data.rejected_rows} rejected, ${data.duplicate_rows} duplicates.`
      );
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to preview the file. Check the format and try again.");
      setPreview(null);
    } finally {
      setLoading(false);
    }
  }

  async function handleImport() {
    if (!file || !preview) {
      setError("Preview the file before importing.");
      return;
    }
    if (preview.missing_required_columns.length) {
      setError(
        `Missing required columns: ${preview.missing_required_columns.join(", ")}`
      );
      return;
    }
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const result = await importAdminDataset(file, metadata);
      setMessage(
        `Imported ${result.import.accepted_count} rows. ${result.import.rejected_count} rows rejected.`
      );
      setPreview(null);
      setFile(null);
      setMetadata(INITIAL_METADATA);
      await loadData();
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to import the dataset. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function downloadMetadata() {
    try {
      const blob = await exportAdminDatasetMetadata();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = "dataset-metadata.csv";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to export dataset metadata. Please try again.");
    }
  }

  async function deactivate(datasetId) {
    try {
      await deactivateAdminDataset(datasetId);
      await loadData();
      setMessage("Dataset deactivated. Historical records were preserved.");
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to deactivate the dataset. Please try again.");
    }
  }

  return (
    <div className="page-container">
      <div className="flex items-start justify-between mb-6 gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-black" style={{ color: "var(--c-text)" }}>
            Dataset Management
          </h1>
          <p className="text-sm mt-1" style={{ color: "var(--c-text-muted)" }}>
            Import official CSV, XLSX, or ZIP files with source and reference-year metadata.
          </p>
        </div>
        <button onClick={downloadMetadata} className="btn-glass flex items-center gap-2">
          <FiDownload size={15} /> Export Metadata
        </button>
      </div>

      {error && (
        <div className="glass-alert glass-alert-error mb-4">
          <FiAlertCircle size={15} /> {error}
        </div>
      )}
      {message && (
        <div className="glass-alert glass-alert-success mb-4">
          <FiEye size={15} /> {message}
        </div>
      )}

      <div className="glass-card p-5 mb-5">
        <h2 className="section-heading mb-4">Preview and import</h2>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          <div className="form-group">
            <label className="form-label">Dataset name</label>
            <input
              className="form-field"
              value={metadata.dataset_name}
              onChange={(event) => updateMetadata("dataset_name", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Source organization</label>
            <input
              className="form-field"
              value={metadata.source_organization}
              onChange={(event) => updateMetadata("source_organization", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Source URL</label>
            <input
              className="form-field"
              value={metadata.source_url}
              onChange={(event) => updateMetadata("source_url", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Reference year</label>
            <input
              type="number"
              className="form-field"
              value={metadata.reference_year}
              onChange={(event) => updateMetadata("reference_year", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Dataset type</label>
            <select
              className="form-field"
              value={metadata.dataset_type}
              onChange={(event) => updateMetadata("dataset_type", event.target.value)}
            >
              <option value="census">Census</option>
              <option value="agriculture">Agriculture statistics</option>
              <option value="soil">Regional Soil</option>
              <option value="crop">Crop Statistics</option>
              <option value="location">Location</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Geographic level</label>
            <select
              className="form-field"
              value={metadata.geographic_level}
              onChange={(event) => updateMetadata("geographic_level", event.target.value)}
            >
              <option value="district">District</option>
              <option value="taluk">Taluk</option>
              <option value="village">Village</option>
              <option value="state">State</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Dataset version</label>
            <input
              className="form-field"
              value={metadata.dataset_version}
              onChange={(event) => updateMetadata("dataset_version", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">License and usage terms</label>
            <input
              className="form-field"
              value={metadata.license_information}
              onChange={(event) => updateMetadata("license_information", event.target.value)}
            />
          </div>
          <div className="form-group">
            <label className="form-label">File</label>
            <input
              type="file"
              accept=".csv,.xlsx,.zip"
              className="form-field"
              onChange={(event) => {
                setFile(event.target.files?.[0] || null);
                setPreview(null);
              }}
            />
          </div>
        </div>
        <div className="form-group mt-3">
          <label className="form-label">Methodology</label>
          <textarea
            className="form-field min-h-20"
            value={metadata.methodology}
            onChange={(event) => updateMetadata("methodology", event.target.value)}
          />
        </div>
        <div className="flex gap-2 mt-4 flex-wrap">
          <button onClick={handlePreview} disabled={loading} className="btn-glass flex items-center gap-2">
            <FiEye size={15} /> Preview
          </button>
          <button onClick={handleImport} disabled={loading || !preview} className="btn-emerald flex items-center gap-2">
            <FiUpload size={15} /> Confirm Import
          </button>
        </div>

        {preview && (
          <div className="mt-5">
            <p className="text-sm font-semibold mb-2">Preview</p>
            <p className="text-xs mb-3" style={{ color: "var(--c-text-muted)" }}>
              Columns: {preview.columns.join(", ") || "None"}
            </p>
            {preview.missing_required_columns.length > 0 && (
              <p className="text-xs text-amber-400 mb-3">
                Missing required columns: {preview.missing_required_columns.join(", ")}
              </p>
            )}
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    {preview.columns.map((column) => (
                      <th key={column} className="text-left px-2 py-2">{column}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {preview.preview_rows.map((row, index) => (
                    <tr key={index} style={{ borderTop: "1px solid var(--c-border)" }}>
                      {preview.columns.map((column) => (
                        <td key={column} className="px-2 py-2">{String(row[column] ?? "")}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      <div className="glass-card p-5 mb-5">
        <h2 className="section-heading mb-4">Dataset registry</h2>
        {datasets.length === 0 ? (
          <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>No datasets have been registered.</p>
        ) : (
          <div className="space-y-3">
            {datasets.map((dataset) => (
              <div key={dataset.id} className="p-4 rounded-xl" style={{ background: "var(--c-surface)" }}>
                <div className="flex items-start justify-between gap-3 flex-wrap">
                  <div>
                    <p className="font-semibold">{dataset.dataset_name}</p>
                    <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>
                      {dataset.source_organization} · {dataset.dataset_version}
                    </p>
                    <p className="text-xs mt-1" style={{ color: "var(--c-text-faint)" }}>
                      Status: {dataset.status} · Validation: {dataset.validation_status} · Records: {dataset.record_count}
                    </p>
                  </div>
                  {dataset.active && dataset.status !== "identified" && (
                    <button onClick={() => deactivate(dataset.id)} className="btn-glass text-xs">
                      Deactivate
                    </button>
                  )}
                </div>
                {dataset.source_url && (
                  <a href={dataset.source_url} target="_blank" rel="noreferrer" className="text-xs text-emerald-400">
                    Official source
                  </a>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="glass-card p-5">
        <h2 className="section-heading mb-4">Import history</h2>
        {history.length === 0 ? (
          <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>No import attempts have been recorded.</p>
        ) : (
          <div className="space-y-2">
            {history.map((item) => (
              <div key={item.id} className="flex items-center justify-between gap-3 p-3 rounded-xl" style={{ background: "var(--c-surface)" }}>
                <div>
                  <p className="text-sm font-semibold"><FiFileText className="inline mr-1" />{item.file_name}</p>
                  <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>
                    {item.status} · Accepted: {item.accepted_count} · Rejected: {item.rejected_count}
                  </p>
                </div>
                <span className="text-xs" style={{ color: "var(--c-text-faint)" }}>
                  {new Date(item.started_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
