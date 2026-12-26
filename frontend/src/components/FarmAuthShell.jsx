import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { FiArrowLeft, FiFeather, FiShield, FiWifi } from "react-icons/fi";

export default function FarmAuthShell({ eyebrow, title, children }) {
  return (
    <main className="farm-auth-page">
      <section className="farm-auth-visual">
        <div className="farm-auth-image" />
        <div className="farm-auth-shade" />
        <Link to="/" className="farm-auth-brand">
          <span><FiFeather /></span>
          <b>SMART FARM <em>AI</em></b>
        </Link>
        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: .65 }}
          className="farm-auth-story"
        >
          <p>Growing intelligence. Naturally.</p>
          <h1>Smart decisions<br />for <em>living fields.</em></h1>
          <div>
            <span><FiWifi /> Live farm signals</span>
            <span><FiShield /> Secure account access</span>
          </div>
        </motion.div>
      </section>

      <section className="farm-auth-form-side">
        <Link to="/" className="farm-auth-back"><FiArrowLeft /> Back to website</Link>
        <motion.div
          initial={{ opacity: 0, x: 18 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: .55 }}
          className="farm-auth-card"
        >
          <p className="farm-auth-eyebrow">{eyebrow}</p>
          <h2>{title}</h2>
          {children}
        </motion.div>
      </section>
    </main>
  );
}
