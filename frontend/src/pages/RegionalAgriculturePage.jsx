import React, { useEffect, useMemo, useState } from "react";
import {
  FiAlertCircle,
  FiBookOpen,
  FiDroplet,
  FiMapPin,
  FiRefreshCw,
  FiTrendingUp,
} from "react-icons/fi";
import {
  getAgricultureCrops,
  getAgricultureDistricts,
  getAgricultureDistrictSummary,
  getAgricultureSoilRegions,
} from "../services/api";

export default function RegionalAgriculturePage() {
  const [districts, setDistricts] = useState([]);
  const [district, setDistrict] = useState("");
  const [summary, setSummary] = useState(null);
  const [crops, setCrops] = useState([]);
  const [soil, setSoil] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function loadDistricts() {
    try {
      const data = await getAgricultureDistricts();
      setDistricts(data.districts || []);
      setDistrict((current) => current || data.districts?.[0] || "");
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to load districts.");
    }
  }

  async function loadRegionalData(selectedDistrict = district) {
    if (!selectedDistrict) return;
    setLoading(true);
    setError("");
    try {
      const [districtData, cropData, soilData] = await Promise.all([
        getAgricultureDistrictSummary(selectedDistrict),
        getAgricultureCrops({ district: selectedDistrict, page_size: 100 }),
        getAgricultureSoilRegions({ district: selectedDistrict }),
      ]);
      setSummary(districtData);
      setCrops(cropData.items || []);
      setSoil(soilData.items || []);
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to load regional data.");
      setSummary(null);
      setCrops([]);
      setSoil([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDistricts();
  }, []);

  useEffect(() => {
    if (district) loadRegionalData(district);
  }, [district]);

  const cropYears = useMemo(
    () => [...new Set(crops.map((item) => item.reference_year).filter(Boolean))],
    [crops]
  );

  return (
    <div className="page-container">
      <div className="flex items-start justify-between mb-6 gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-black" style={{ color: "var(--c-text)" }}>
            Regional Agriculture
          </h1>
          <p className="text-sm mt-1" style={{ color: "var(--c-text-muted)" }}>
            This page displays official imported records. Missing data is marked as unavailable.
          </p>
        </div>
        <button
          onClick={() => loadRegionalData()}
          disabled={!district || loading}
          className="btn-glass flex items-center gap-2"
        >
          <FiRefreshCw size={15} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="glass-alert glass-alert-error mb-5">
          <FiAlertCircle size={15} /> {error}
        </div>
      )}

      <div className="glass-card p-5 mb-5">
        <label className="form-label">District</label>
        <select
          className="form-field"
          value={district}
          onChange={(event) => setDistrict(event.target.value)}
        >
          <option value="">Select an imported district</option>
          {districts.map((item) => (
            <option key={item} value={item}>{item}</option>
          ))}
        </select>
        {districts.length === 0 && (
          <p className="form-hint mt-2">
            No official regional records have been imported yet.
          </p>
        )}
      </div>

      {loading && (
        <div className="glass-card p-6 text-center text-sm">Loading regional records…</div>
      )}

      {!loading && summary && (
        <>
          <div className="grid sm:grid-cols-3 gap-4 mb-5">
            <div className="glass-card p-5">
              <FiMapPin className="text-emerald-400 mb-2" size={20} />
              <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>District</p>
              <p className="text-xl font-black" style={{ color: "var(--c-text)" }}>
                {summary.district}
              </p>
            </div>
            <div className="glass-card p-5">
              <FiBookOpen className="text-sky-400 mb-2" size={20} />
              <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>Census records</p>
              <p className="text-xl font-black" style={{ color: "var(--c-text)" }}>
                {summary.census.record_count}
              </p>
              <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>
                {summary.census.label}
              </p>
            </div>
            <div className="glass-card p-5">
              <FiTrendingUp className="text-violet-400 mb-2" size={20} />
              <p className="text-xs" style={{ color: "var(--c-text-muted)" }}>Crop records</p>
              <p className="text-xl font-black" style={{ color: "var(--c-text)" }}>
                {crops.length}
              </p>
              <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>
                {cropYears.length ? `Reference years: ${cropYears.join(", ")}` : "No crop year available"}
              </p>
            </div>
          </div>

          <div className="glass-card p-5 mb-5">
            <h2 className="section-heading mb-3">Historical Census Information</h2>
            {summary.census.record_count > 0 ? (
              <div className="grid sm:grid-cols-3 gap-3">
                <div>
                  <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>Population</p>
                  <p className="text-lg font-bold">{summary.census.total_population.toLocaleString()}</p>
                </div>
                <div>
                  <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>Households</p>
                  <p className="text-lg font-bold">{summary.census.households.toLocaleString()}</p>
                </div>
                <div>
                  <p className="text-xs" style={{ color: "var(--c-text-faint)" }}>Reference years</p>
                  <p className="text-lg font-bold">{summary.census.reference_years.join(", ")}</p>
                </div>
              </div>
            ) : (
              <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
                No Census 2011 records are available for this district.
              </p>
            )}
          </div>

          <div className="glass-card p-5 mb-5">
            <h2 className="section-heading mb-3">Crop statistics</h2>
            {crops.length === 0 ? (
              <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
                No official crop records are available.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr>
                      {["Crop", "Season", "Area", "Production", "Yield", "Year", "Source"].map((head) => (
                        <th key={head} className="text-left px-3 py-2 text-xs">{head}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {crops.map((item, index) => (
                      <tr key={index} style={{ borderTop: "1px solid var(--c-border)" }}>
                        <td className="px-3 py-2">{item.crop}</td>
                        <td className="px-3 py-2">{item.season || "—"}</td>
                        <td className="px-3 py-2">{item.area ?? "—"}</td>
                        <td className="px-3 py-2">{item.production ?? "—"}</td>
                        <td className="px-3 py-2">{item.yield_value ?? "—"}</td>
                        <td className="px-3 py-2">{item.reference_year ?? "—"}</td>
                        <td className="px-3 py-2 text-xs">{item.source}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="glass-card p-5">
            <h2 className="section-heading mb-3 flex items-center gap-2">
              <FiDroplet size={16} /> Regional Soil Information
            </h2>
            {soil.length === 0 ? (
              <p className="text-sm" style={{ color: "var(--c-text-muted)" }}>
                No official regional soil records are available.
              </p>
            ) : (
              <div className="grid sm:grid-cols-2 gap-3">
                {soil.map((item, index) => (
                  <div key={index} className="p-4 rounded-xl" style={{ background: "var(--c-surface)" }}>
                    <p className="font-semibold">{item.soil_type || "Soil type not provided"}</p>
                    <p className="text-xs mt-1" style={{ color: "var(--c-text-muted)" }}>
                      pH: {item.soil_ph ?? "—"} · N: {item.nitrogen ?? "—"} · P: {item.phosphorus ?? "—"} · K: {item.potassium ?? "—"}
                    </p>
                    <p className="text-xs mt-1" style={{ color: "var(--c-text-faint)" }}>
                      {item.measurement_type} · {item.geographic_resolution} · {item.reference_year ?? "year unavailable"}
                    </p>
                    <p className="text-xs mt-1">{item.source}</p>
                  </div>
                ))}
              </div>
            )}
            <p className="text-xs mt-3" style={{ color: "var(--c-text-faint)" }}>
              Regional values are not a substitute for a field soil test.
            </p>
          </div>
        </>
      )}
    </div>
  );
}
