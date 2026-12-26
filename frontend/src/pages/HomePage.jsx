import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  FiArrowRight, FiCloudRain, FiCpu, FiDroplet, FiFeather, FiMapPin,
  FiShield, FiSun, FiTrendingUp, FiUserCheck, FiWifi
} from "react-icons/fi";

const reveal = {
  initial: { opacity: 0, y: 28 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-80px" },
  transition: { duration: 0.65, ease: "easeOut" },
};

const solutions = [
  { icon: FiFeather, title: "AI Crop Disease Detection", text: "Upload a crop image and receive fast, practical disease insights.", image: "https://images.unsplash.com/photo-1530836369250-ef72a9f5cda8?auto=format&fit=crop&w=900&q=85", link: "/crop-disease" },
  { icon: FiDroplet, title: "Smart Irrigation Monitoring", text: "Know when and where your field needs water.", image: "https://images.unsplash.com/photo-1563514227147-6d2ff665a6a0?auto=format&fit=crop&w=900&q=85", link: "/irrigation" },
  { icon: FiCpu, title: "Live Sensor Monitoring", text: "Monitor soil moisture, temperature, humidity and pump status in real time.", image: "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=900&q=85", link: "/login" },
];

const steps = [
  ["01", "Set up your farm", "Add your district, taluk, village and crop details."],
  ["02", "View live conditions", "Bring weather, soil and sensor information together."],
  ["03", "Act with confidence", "Use AI recommendations for timely farm decisions."],
];

export default function HomePage() {
  return (
    <main>
      <section className="farm-hero">
        <div className="hero-image" />
        <div className="hero-overlay" />
        <div className="hero-content">
          <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: .15 }} className="hero-kicker">
            <span /> Intelligent agriculture for every season
          </motion.p>
          <motion.h1 initial={{ opacity: 0, y: 35 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .8 }}>
            Smart Farm.<br /><em>Smarter Future.</em>
          </motion.h1>
          <motion.p initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: .25, duration: .7 }} className="hero-lead">
            AI-powered crop intelligence, live environmental insights and practical guidance—built to help your farm grow stronger.
          </motion.p>
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: .4 }} className="hero-actions">
            <Link to="/features" className="gold-btn">Explore Smart Farm <FiArrowRight /></Link>
            <Link to="/register" className="transparent-btn">Get Started</Link>
          </motion.div>
        </div>
        <div className="hero-scroll"><span>Scroll to discover</span><i /></div>
      </section>

      <section className="welcome-section">
        <motion.div {...reveal} className="welcome-copy">
          <p className="eyebrow">Welcome to Smart Farm AI</p>
          <h2>Where nature meets <em>intelligence.</em></h2>
          <p>Smart Farm AI brings crop prediction, disease analysis, weather, soil and sensor data into one calm, easy-to-use platform. Less guesswork. Better decisions. A healthier farm.</p>
          <Link to="/about" className="text-link">Discover our story <FiArrowRight /></Link>
        </motion.div>
        <motion.div {...reveal} className="welcome-visual">
          <img src="https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1400&q=90" alt="Golden farm landscape at sunrise" />
          <div className="visual-note"><FiShield /><span><b>Built for real farms</b>Simple, reliable, and field-focused</span></div>
        </motion.div>
      </section>

      <section className="solutions-section">
        <motion.div {...reveal} className="section-heading-row">
          <div><p className="eyebrow">Smart Agriculture Solutions</p><h2>Everything your farm needs,<br /><em>beautifully connected.</em></h2></div>
          <p>From a field-level view to real-time decisions, Smart Farm AI creates a clearer picture of your farm.</p>
        </motion.div>
        <div className="solution-grid">
          {solutions.map((item, index) => (
            <motion.article {...reveal} transition={{ delay: index * .12, duration: .65 }} className="solution-card" key={item.title}>
              <img src={item.image} alt="" />
              <div className="solution-shade" />
              <div className="solution-content">
                <item.icon />
                <h3>{item.title}</h3>
                <p>{item.text}</p>
                <Link to={item.link}>Learn more <FiArrowRight /></Link>
              </div>
            </motion.article>
          ))}
        </div>
      </section>

      <section className="feature-band">
        <div className="feature-band-image" />
        <motion.div {...reveal} className="feature-band-copy">
          <p className="eyebrow light">Real-Time Environmental Monitoring</p>
          <h2>Know your land.<br /><em>Every moment.</em></h2>
          <p>Bring temperature, humidity, soil moisture, rainfall and live ESP32 sensor readings into one clear operational view.</p>
          <div className="feature-points">
            <span><FiSun /> Weather insights</span>
            <span><FiDroplet /> Soil moisture</span>
            <span><FiWifi /> Live sensor data</span>
          </div>
          <Link to="/login" className="gold-btn">Open farm dashboard <FiArrowRight /></Link>
        </motion.div>
      </section>

      <section className="technology-section">
        <motion.div {...reveal} className="tech-copy">
          <p className="eyebrow">Our Technology</p>
          <h2>One intelligent platform.<br /><em>Many farm signals.</em></h2>
          <p>AI prediction and sensor systems work together to turn complex farm information into clear next steps.</p>
          <div className="tech-list">
            <div><FiTrendingUp /><span><b>Crop intelligence</b>Yield prediction informed by location and crop conditions.</span></div>
            <div><FiCloudRain /><span><b>Climate awareness</b>Weather and rainfall data for better planning.</span></div>
            <div><FiMapPin /><span><b>Regional insight</b>Tamil Nadu district, taluk and village intelligence.</span></div>
          </div>
        </motion.div>
        <motion.div {...reveal} className="tech-image">
          <img src="https://images.unsplash.com/photo-1592982537447-6f2a6a0c7d01?auto=format&fit=crop&w=1300&q=90" alt="Farmer inspecting healthy crops" />
          <div className="tech-badge"><FiCpu /><b>AI + IoT</b><span>Connected farm intelligence</span></div>
        </motion.div>
      </section>

      <section className="process-section">
        <motion.div {...reveal} className="process-title">
          <p className="eyebrow">How Smart Farm AI Works</p>
          <h2>From field to <em>focus.</em></h2>
        </motion.div>
        <div className="process-grid">
          {steps.map((step, index) => (
            <motion.div {...reveal} transition={{ delay: index * .12 }} className="process-step" key={step[0]}>
              <span>{step[0]}</span><i />
              <h3>{step[1]}</h3><p>{step[2]}</p>
            </motion.div>
          ))}
        </div>
      </section>

      <section className="benefits-section">
        <motion.div {...reveal} className="benefit-image">
          <img src="https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?auto=format&fit=crop&w=1300&q=90" alt="Green agricultural field" />
        </motion.div>
        <motion.div {...reveal} className="benefit-copy">
          <p className="eyebrow">Why Choose Smart Farm AI</p>
          <h2>Designed around<br /><em>the farmer.</em></h2>
          <div className="benefit-list">
            <span><FiUserCheck /><b>Easy to use</b><small>Clear information without technical complexity.</small></span>
            <span><FiShield /><b>Reliable insights</b><small>Real application data, live APIs and secure accounts.</small></span>
            <span><FiTrendingUp /><b>Better outcomes</b><small>Practical signals for stronger crop decisions.</small></span>
          </div>
        </motion.div>
      </section>

      <section className="cta-section">
        <div className="cta-image" />
        <motion.div {...reveal} className="cta-copy">
          <p className="eyebrow light">Farmer Benefits</p>
          <h2>Grow with <em>confidence.</em></h2>
          <p>Join Smart Farm AI and turn live farm information into a smarter, more sustainable future.</p>
          <div><Link to="/register" className="gold-btn">Get Started <FiArrowRight /></Link><Link to="/login" className="transparent-btn">Farmer Login</Link></div>
        </motion.div>
      </section>
    </main>
  );
}
