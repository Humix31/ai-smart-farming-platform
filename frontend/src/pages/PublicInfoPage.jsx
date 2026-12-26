import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { FiArrowRight, FiCpu, FiDroplet, FiFeather, FiMapPin, FiShield, FiTrendingUp } from "react-icons/fi";

const PAGE_DATA = {
  about: { kicker: "About Smart Farm AI", title: "Agriculture, shaped by intelligence.", text: "We make advanced farm insight approachable, useful and connected to the realities of everyday agriculture.", image: "https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1600&q=90" },
  services: { kicker: "Our Services", title: "Practical intelligence for every field.", text: "Crop prediction, environmental monitoring, disease analysis and regional farm intelligence—all in one platform.", image: "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=1600&q=90" },
  features: { kicker: "AI Features", title: "A clearer view of your farm.", text: "Use connected AI tools to understand crop health, weather, soil conditions and the decisions that matter most.", image: "https://images.unsplash.com/photo-1530836369250-ef72a9f5cda8?auto=format&fit=crop&w=1600&q=90" },
  contact: { kicker: "Contact Us", title: "Let’s grow something better.", text: "Use the secure farmer account experience to access support, farm tools and personalized platform features.", image: "https://images.unsplash.com/photo-1523348837708-15d4a09cfac2?auto=format&fit=crop&w=1600&q=90" },
  "smart-agriculture": { kicker: "Smart Agriculture", title: "The modern farm is connected.", text: "Bring location, crop, weather and sensor data together to make timely, informed decisions.", image: "https://images.unsplash.com/photo-1592982537447-6f2a6a0c7d01?auto=format&fit=crop&w=1600&q=90" },
  "crop-disease": { kicker: "Crop Disease Detection", title: "Spot crop concerns earlier.", text: "Use AI-assisted crop image analysis to support faster, more informed disease checks.", image: "https://images.unsplash.com/photo-1530836369250-ef72a9f5cda8?auto=format&fit=crop&w=1600&q=90" },
  irrigation: { kicker: "Irrigation Monitoring", title: "Water with purpose.", text: "Read soil moisture and environmental conditions to understand when irrigation needs attention.", image: "https://images.unsplash.com/photo-1563514227147-6d2ff665a6a0?auto=format&fit=crop&w=1600&q=90" },
};

const featureItems = [
  [FiFeather, "AI crop analysis", "Prediction and disease tools informed by real farm data."],
  [FiDroplet, "Irrigation insight", "Soil moisture readings that support smarter water use."],
  [FiCpu, "Sensor integration", "Live ESP32 readings in a simple operational dashboard."],
  [FiMapPin, "Regional intelligence", "District, taluk and village-aware farm context."],
  [FiTrendingUp, "Yield forecasting", "Understand likely crop output before the season unfolds."],
  [FiShield, "Secure account access", "Authentication and protected farm information."],
];

export default function PublicInfoPage({ page }) {
  const data = PAGE_DATA[page] || PAGE_DATA.about;
  return (
    <main className="public-info">
      <section className="public-page-hero" style={{ backgroundImage: `url("${data.image}")` }}>
        <div />
        <motion.div initial={{ opacity: 0, y: 25 }} animate={{ opacity: 1, y: 0 }}>
          <p className="eyebrow light">{data.kicker}</p>
          <h1>{data.title}</h1>
          <p>{data.text}</p>
        </motion.div>
      </section>
      <section className="public-info-grid">
        {featureItems.map(([Icon, title, text], index) => (
          <motion.article initial={{ opacity: 0, y: 25 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: index * .08 }} key={title}>
            <Icon /><h2>{title}</h2><p>{text}</p>
          </motion.article>
        ))}
      </section>
      <section className="public-info-cta">
        <p className="eyebrow">Start with Smart Farm AI</p>
        <h2>Ready to see your farm more clearly?</h2>
        <div><Link to="/register" className="gold-btn">Create account <FiArrowRight /></Link><Link to="/login" className="transparent-btn dark">Farmer login</Link></div>
      </section>
    </main>
  );
}
