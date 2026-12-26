import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { FiArrowRight, FiCheckCircle, FiMapPin } from "react-icons/fi";
import { useAuth } from "../context/AuthContext";
import { updateCurrentUser } from "../services/api";
import { districts, getTaluks, getVillages } from "../data/tamilNaduLocations.js";

const CROPS = ["Paddy", "Tomato", "Sugarcane", "Maize", "Cotton", "Groundnut", "Banana", "Millet"];

export default function OnboardingPage() {
  const { session, updateSession } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    district: session?.district || districts[0] || "",
    taluk: session?.taluk || "",
    village: session?.village || "",
    crop: localStorage.getItem("smartCropPreference") || "Paddy",
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const taluks = getTaluks(form.district);
  const villages = getVillages(form.district, form.taluk);

  useEffect(() => {
    if (!form.taluk && taluks.length) {
      setForm((current) => ({ ...current, taluk: taluks[0] }));
    }
  }, [form.district]);

  async function submit(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      const profile = await updateCurrentUser({
        district: form.district,
        taluk: form.taluk,
        village: form.village || null,
      });
      updateSession(profile);
      localStorage.setItem("smartCropPreference", form.crop);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(err?.response?.data?.detail || "Unable to save your farm details. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <main className="onboarding-page">
      <div className="onboarding-visual">
        <div />
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
          <p>Welcome to Smart Farm AI</p>
          <h1>Your farm,<br /><em>clearly connected.</em></h1>
          <span>Set your location and primary crop to personalize your farm control center.</span>
        </motion.div>
      </div>
      <section className="onboarding-form">
        <form onSubmit={submit}>
          <p className="farm-auth-eyebrow">Farm setup</p>
          <h2>Tell us about your farm</h2>
          <p>These details personalize weather, regional information and crop guidance.</p>
          {error && <div className="farm-form-alert">{error}</div>}
          <div className="farm-form-grid">
            <label><span>District</span><select value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value, taluk: "", village: "" })}>{districts.map((item) => <option key={item}>{item}</option>)}</select></label>
            <label><span>Taluk</span><select value={form.taluk} onChange={(e) => setForm({ ...form, taluk: e.target.value, village: "" })}><option value="">Select taluk</option>{taluks.map((item) => <option key={item}>{item}</option>)}</select></label>
            <label><span>Village</span><select value={form.village} onChange={(e) => setForm({ ...form, village: e.target.value })}><option value="">Select village</option>{villages.map((item) => <option key={item}>{item}</option>)}</select></label>
          </div>
          <label className="farm-crop-label"><span>Primary crop</span></label>
          <div className="farm-crop-grid">
            {CROPS.map((crop) => (
              <button type="button" key={crop} className={form.crop === crop ? "active" : ""} onClick={() => setForm({ ...form, crop })}>
                {form.crop === crop && <FiCheckCircle />} {crop}
              </button>
            ))}
          </div>
          <button className="farm-primary-button" disabled={saving}>
            {saving ? "Saving farm details..." : "Save farm details"} <FiArrowRight />
          </button>
          <small><FiMapPin /> Your location is used only for farm intelligence and account personalization.</small>
        </form>
      </section>
    </main>
  );
}
