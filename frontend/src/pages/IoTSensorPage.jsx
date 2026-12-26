import React, { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import { Line } from "react-chartjs-2";
import { useTranslation } from "react-i18next";
import {
  FiPlus,
  FiPower,
  FiRefreshCw,
  FiSave,
  FiSliders,
  FiWifi,
} from "react-icons/fi";
import IoTSensorWidget from "../components/IoTSensorWidget";
import {
  getIoTDevices,
  getLatestSensorData,
  getPumpCommandStatus,
  getSensorCalibration,
  getSensorHistory,
  registerIoTDevice,
  saveSensorCalibration,
  sendPumpCommand,
  updateIoTDevice,
} from "../services/api";

const DEFAULT_DEVICE_ID = "ESP32_FARM_01";

export default function IoTSensorPage() {
  const { t } = useTranslation();

  const [sensor, setSensor] = useState(null);
  const [sensorLoading, setSensorLoading] = useState(true);
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [calibration, setCalibration] = useState({ dry_value: 3500, wet_value: 1200, pump_on_below: 35, pump_off_above: 65 });
  const [calibMsg, setCalibMsg] = useState("");
  const [showCalib, setShowCalib] = useState(false);
  const [devices, setDevices] = useState([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState(DEFAULT_DEVICE_ID);
  const [commandLoading, setCommandLoading] = useState(false);
  const [commandMessage, setCommandMessage] = useState("");
  const [commandStatus, setCommandStatus] = useState("");
  const [showRegister, setShowRegister] = useState(false);
  const [registerForm, setRegisterForm] = useState({
    device_id: DEFAULT_DEVICE_ID,
    name: "",
    auto_irrigation: false,
    pump_on_below: 35,
    pump_off_above: 65,
    max_runtime_seconds: 600,
  });

  useEffect(() => {
    loadHistory();
    loadDevices();
    getSensorCalibration().then(setCalibration).catch(() => {});
  }, []);

  useEffect(() => {
    const deviceId = selectedDeviceId || DEFAULT_DEVICE_ID;
    loadLatest(deviceId);
    const timer = setInterval(() => loadLatest(deviceId), 5000);
    return () => clearInterval(timer);
  }, [selectedDeviceId]);

  async function loadLatest(deviceId = selectedDeviceId || DEFAULT_DEVICE_ID) {
    try {
      const d = await getLatestSensorData(deviceId || undefined);
      setSensor(d);
    } catch {
      setSensor(null);
    } finally {
      setSensorLoading(false);
    }
  }

  async function loadHistory(deviceId = selectedDeviceId) {
    try {
      const h = await getSensorHistory(deviceId || undefined);
      setHistory(h || []);
    } catch {
      setHistory([]);
    } finally {
      setHistoryLoading(false);
    }
  }

  async function loadDevices() {
    try {
      const rows = await getIoTDevices();
      setDevices(rows || []);
      const firstDeviceId = rows?.[0]?.device_id || "";
      setSelectedDeviceId((current) => current || firstDeviceId);
      if (firstDeviceId) {
        await loadLatest(firstDeviceId);
        await loadHistory(firstDeviceId);
      }
    } catch {
      setDevices([]);
      setCommandMessage(
        "Unable to load registered devices. Sign in again if your session has expired."
      );
    }
  }

  async function handleSaveCalibration() {
    try {
      const data = await saveSensorCalibration({
        dry_value: Number(calibration.dry_value),
        wet_value: Number(calibration.wet_value),
        pump_on_below: Number(calibration.pump_on_below),
        pump_off_above: Number(calibration.pump_off_above),
      });
      setCalibration(data);
      setCalibMsg(t("calibrationSaved"));
    } catch (err) {
      setCalibMsg(err?.response?.data?.detail || t("calibrationFailed"));
    }
  }

  function setCurrentRawAs(type) {
    if (!sensor?.soil_raw) { setCalibMsg(t("noRawSoilValue")); return; }
    setCalibration((c) => ({ ...c, [type]: Number(sensor.soil_raw) }));
    setCalibMsg(type === "dry_value" ? t("dryValueSelected") : t("wetValueSelected"));
  }

  async function handleRegister(event) {
    event.preventDefault();
    setCommandMessage("");
    try {
      const result = await registerIoTDevice({
        ...registerForm,
        device_id: registerForm.device_id.trim(),
        name: registerForm.name.trim() || null,
      });
      setCommandMessage("Device registered. Configure the matching DEVICE_ID in your ESP32 secrets file.");
      setShowRegister(false);
      await loadDevices();
      setSelectedDeviceId(result.device.device_id);
    } catch (err) {
      setCommandMessage(
        err?.response?.status === 401
          ? "Your sign-in session is no longer valid. Please sign in again."
          : err?.response?.data?.detail || "Unable to register the device."
      );
    }
  }

  async function waitForCommand(commandId) {
    for (let attempt = 0; attempt < 15; attempt += 1) {
      await new Promise((resolve) => setTimeout(resolve, 2000));
      try {
        const command = await getPumpCommandStatus(commandId);
        setCommandStatus(command.status);
        if (["completed", "failed", "stopped"].includes(command.status)) {
          return command;
        }
      } catch {
        // Keep polling while the command is being acknowledged.
      }
    }
    return null;
  }

  async function handlePumpCommand(command) {
    if (!selectedDeviceId) {
      setCommandMessage("Register a device before controlling the pump.");
      return;
    }
    setCommandLoading(true);
    setCommandMessage("");
    setCommandStatus("pending");
    try {
      const created = await sendPumpCommand({
        device_id: selectedDeviceId,
        command,
        duration_seconds: command === "ON" ? 60 : 0,
        reason: `Manual pump ${command.toLowerCase()} command`,
      });
      setCommandMessage("Command sent. Waiting for the ESP32 to acknowledge it...");
      const completed = await waitForCommand(created.id);
      if (completed?.status === "completed") {
        setCommandMessage("Pump command completed by the ESP32.");
      } else if (completed?.status === "failed") {
        setCommandMessage("The ESP32 reported that the pump command failed.");
      } else if (completed?.status === "stopped") {
        setCommandMessage("The pump command was stopped.");
      } else {
        setCommandMessage("The ESP32 has not acknowledged the command yet.");
      }
      await loadLatest();
    } catch (err) {
      setCommandMessage(
        err?.response?.status === 401
          ? "Your sign-in session is no longer valid. Please sign in again."
          : err?.response?.data?.detail || "Unable to send the pump command."
      );
      setCommandStatus("failed");
    } finally {
      setCommandLoading(false);
    }
  }

  async function handleAutoIrrigation(enabled) {
    if (!selectedDeviceId) return;
    setCommandMessage("");
    try {
      const updated = await updateIoTDevice(selectedDeviceId, {
        auto_irrigation: enabled,
      });
      setDevices((current) =>
        current.map((device) =>
          device.device_id === selectedDeviceId ? updated : device
        )
      );
      setCommandMessage(
        enabled
          ? "Automatic irrigation enabled."
          : "Automatic irrigation disabled."
      );
    } catch (err) {
      setCommandMessage(
        err?.response?.data?.detail || "Unable to update automatic irrigation."
      );
    }
  }

  const selectedDevice = devices.find(
    (device) => device.device_id === selectedDeviceId
  );

  const historyChart = useMemo(() => {
    const rows = history.slice(0, 20).reverse();
    return {
      labels: rows.map((row) =>
        row.timestamp ? new Date(row.timestamp).toLocaleTimeString() : "—"
      ),
      datasets: [
        {
          label: "Temperature (°C)",
          data: rows.map((row) => row.temperature),
          borderColor: "#d5ad63",
          backgroundColor: "rgba(213,173,99,.12)",
          tension: 0.35,
          fill: true,
        },
        {
          label: "Humidity (%)",
          data: rows.map((row) => row.humidity),
          borderColor: "#38bdf8",
          backgroundColor: "rgba(56,189,248,.08)",
          tension: 0.35,
        },
        {
          label: "Soil moisture (%)",
          data: rows.map((row) => row.soil_moisture),
          borderColor: "#34d399",
          backgroundColor: "rgba(52,211,153,.08)",
          tension: 0.35,
        },
      ],
    };
  }, [history]);

  return (
    <div className="page-container">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between mb-6 gap-4">
        <div>
          <h1 className="text-2xl font-black" style={{ color: "var(--c-text)" }}>IoT Sensor Monitoring</h1>
          <p className="text-sm mt-0.5" style={{ color: "var(--c-text-muted)" }}>
            Live ESP32 field readings refresh every five seconds.
          </p>
        </div>
        <div className="flex items-center gap-2 self-start sm:self-auto">
          <button onClick={loadLatest} className="btn-glass flex items-center gap-2 text-sm">
            <FiRefreshCw size={14} className={sensorLoading ? "animate-spin" : ""} />
            Refresh
          </button>
          <button onClick={() => setShowCalib(s => !s)} className="btn-glass flex items-center gap-2 text-sm">
            <FiSliders size={14} />
            Calibrate sensor
          </button>
        </div>
      </div>

      {/* Main Sensor Widget */}
      <IoTSensorWidget sensor={sensor} loading={sensorLoading} />

      <div className="glass-card p-5 mt-5">
        <div className="flex items-start justify-between gap-4 flex-wrap mb-4">
          <div>
            <h2 className="section-heading">Device and Pump Control</h2>
            <p className="text-xs mt-2" style={{ color: "var(--c-text-muted)" }}>
              Commands are sent to the ESP32 and acknowledged before the relay state is updated.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowRegister((current) => !current)}
            className="btn-glass flex items-center gap-2"
          >
            <FiPlus size={14} /> Register device
          </button>
        </div>

        {devices.length > 0 && (
          <div className="grid sm:grid-cols-2 gap-3 mb-4">
            <div className="form-group">
              <label className="form-label">Connected device</label>
              <select
                className="form-field"
                value={selectedDeviceId}
                onChange={(event) => {
                  setSelectedDeviceId(event.target.value);
                  loadLatest(event.target.value);
                  loadHistory(event.target.value);
                }}
              >
                {devices.map((device) => (
                  <option key={device.device_id} value={device.device_id}>
                    {device.name || device.device_id}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Automatic irrigation</label>
              <label className="flex items-center gap-3 h-[42px]">
                <input
                  type="checkbox"
                  checked={Boolean(selectedDevice?.auto_irrigation)}
                  onChange={(event) => handleAutoIrrigation(event.target.checked)}
                />
                <span className="text-sm" style={{ color: "var(--c-text-muted)" }}>
                  {selectedDevice?.auto_irrigation ? "Enabled" : "Disabled"}
                </span>
              </label>
            </div>
          </div>
        )}

        {showRegister && (
          <form onSubmit={handleRegister} className="p-4 mb-4 rounded-xl" style={{ background: "var(--c-surface)" }}>
            <h3 className="text-sm font-bold mb-3">Register ESP32 Device</h3>
            <div className="grid sm:grid-cols-2 gap-3">
              <div className="form-group">
                <label className="form-label">Device ID</label>
                <input
                  required
                  className="form-field"
                  value={registerForm.device_id}
                  onChange={(event) => setRegisterForm({ ...registerForm, device_id: event.target.value })}
                  placeholder="ESP32_FARM_01"
                />
              </div>
              <div className="form-group">
                <label className="form-label">Device name</label>
                <input
                  className="form-field"
                  value={registerForm.name}
                  onChange={(event) => setRegisterForm({ ...registerForm, name: event.target.value })}
                  placeholder="Main field"
                />
              </div>
              <div className="form-group">
                <label className="form-label">Pump ON below (%)</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  className="form-field"
                  value={registerForm.pump_on_below}
                  onChange={(event) => setRegisterForm({ ...registerForm, pump_on_below: Number(event.target.value) })}
                />
              </div>
              <div className="form-group">
                <label className="form-label">Pump OFF above (%)</label>
                <input
                  type="number"
                  min="0"
                  max="100"
                  className="form-field"
                  value={registerForm.pump_off_above}
                  onChange={(event) => setRegisterForm({ ...registerForm, pump_off_above: Number(event.target.value) })}
                />
              </div>
            </div>
            <label className="flex items-center gap-2 mt-3 text-sm" style={{ color: "var(--c-text-muted)" }}>
              <input
                type="checkbox"
                checked={registerForm.auto_irrigation}
                onChange={(event) => setRegisterForm({ ...registerForm, auto_irrigation: event.target.checked })}
              />
              Enable automatic irrigation
            </label>
            <button type="submit" className="btn-emerald mt-4">
              <FiWifi size={14} /> Register device
            </button>
          </form>
        )}

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => handlePumpCommand("ON")}
            disabled={commandLoading || !selectedDeviceId}
            className="btn-emerald flex items-center gap-2"
          >
            <FiPower size={14} /> Pump ON
          </button>
          <button
            type="button"
            onClick={() => handlePumpCommand("OFF")}
            disabled={commandLoading || !selectedDeviceId}
            className="btn-glass flex items-center gap-2"
          >
            <FiPower size={14} /> Pump OFF
          </button>
          <span className="text-sm" style={{ color: "var(--c-text-muted)" }}>
            ESP32 reported pump state: <strong>{sensor?.pump_status || "Unavailable"}</strong>
          </span>
        </div>

        {commandMessage && (
          <p className="text-sm mt-3" style={{ color: commandStatus === "failed" ? "#ef4444" : "var(--c-emerald)" }}>
            {commandMessage}
          </p>
        )}
      </div>

      {/* Calibration Panel */}
      {showCalib && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="glass-card p-5 mt-5"
        >
          <h2 className="section-heading mb-4">{t("iotCalibration")}</h2>
          <p className="text-xs mb-4" style={{ color: "var(--c-text-faint)" }}>{t("calibrationSteps")}</p>

          <div className="grid sm:grid-cols-2 gap-4 mb-4">
            <div className="form-group">
              <label className="form-label">{t("dryValue")}</label>
              <input className="form-field" type="number"
                value={calibration.dry_value}
                onChange={(e) => setCalibration(c => ({ ...c, dry_value: Number(e.target.value) }))} />
            </div>
            <div className="form-group">
              <label className="form-label">{t("wetValue")}</label>
              <input className="form-field" type="number"
                value={calibration.wet_value}
                onChange={(e) => setCalibration(c => ({ ...c, wet_value: Number(e.target.value) }))} />
            </div>
            <div className="form-group">
              <label className="form-label">{t("pumpOnBelow")}</label>
              <input className="form-field" type="number" min="0" max="100"
                value={calibration.pump_on_below}
                onChange={(e) => setCalibration(c => ({ ...c, pump_on_below: Number(e.target.value) }))} />
            </div>
            <div className="form-group">
              <label className="form-label">{t("pumpOffAbove")}</label>
              <input className="form-field" type="number" min="0" max="100"
                value={calibration.pump_off_above}
                onChange={(e) => setCalibration(c => ({ ...c, pump_off_above: Number(e.target.value) }))} />
            </div>
          </div>

          <div className="flex flex-wrap gap-2 mb-4">
            <button onClick={() => setCurrentRawAs("dry_value")} className="btn-glass text-sm">
              {t("setCurrentDry")}
            </button>
            <button onClick={() => setCurrentRawAs("wet_value")} className="btn-glass text-sm">
              {t("setCurrentWet")}
            </button>
          </div>

          <button onClick={handleSaveCalibration} className="btn-emerald flex items-center gap-2">
            <FiSave size={15} /> {t("saveCalibration")}
          </button>
          {calibMsg && (
            <p className="text-sm text-emerald-400 mt-3">{calibMsg}</p>
          )}
        </motion.div>
      )}

      {/* History */}
      {history.length > 0 && (
        <div className="glass-card p-5 mt-5">
          <h2 className="section-heading mb-4">Sensor History Chart</h2>
          <div className="h-72">
            <Line
              data={historyChart}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                interaction: { mode: "index", intersect: false },
                scales: {
                  y: { beginAtZero: true },
                },
              }}
            />
          </div>
        </div>
      )}

      <div className="mt-5">
        <h2 className="section-heading mb-3">Sensor Reading History</h2>
        {historyLoading ? (
          <div className="glass-card p-5 animate-pulse text-sm" style={{ color: "var(--c-text-faint)" }}>Loading sensor history...</div>
        ) : history.length === 0 ? (
          <div className="glass-card p-5 text-center text-sm" style={{ color: "var(--c-text-faint)" }}>
            No sensor readings are available yet. Connect your ESP32 device to begin monitoring.
          </div>
        ) : (
          <div className="glass-card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr style={{ borderBottom: "1px solid var(--c-border)" }}>
                    {["Time", "Device ID", t("temperature"), t("humidity"), t("soilMoisture"), "NPK", t("pumpStatus"), "Status"].map((h) => (
                      <th key={h} className="text-left px-4 py-2.5 text-xs font-semibold whitespace-nowrap" style={{ color: "var(--c-text-faint)" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {history.slice(0, 20).map((row, i) => {
                    const tsRaw = row.timestamp
                      ? (row.timestamp.endsWith("Z") || row.timestamp.includes("+") ? row.timestamp : row.timestamp + "Z")
                      : null;
                    const rowAge = tsRaw ? Date.now() - new Date(tsRaw).getTime() : Infinity;
                    const isStale = rowAge > 5 * 60 * 1000; // 5 minutes
                    return (
                    <tr key={i} className="transition" style={{ borderBottom: "1px solid var(--c-border)" }}>
                      <td className="px-4 py-2.5 text-xs whitespace-nowrap" style={{ color: "var(--c-text-muted)" }}>
                        {row.timestamp ? new Date(row.timestamp).toLocaleString() : "—"}
                      </td>
                      <td className="px-4 py-2.5 text-xs whitespace-nowrap" style={{ color: "var(--c-text-muted)" }}>
                        {row.device_id || "—"}
                      </td>
                      <td className="px-4 py-2.5 font-medium" style={{ color: "var(--c-text)" }}>{row.temperature}°C</td>
                      <td className="px-4 py-2.5 font-medium" style={{ color: "var(--c-text)" }}>{row.humidity}%</td>
                      <td className="px-4 py-2.5 font-medium" style={{ color: "var(--c-text)" }}>{Math.round(row.soil_moisture)}%</td>
                      <td className="px-4 py-2.5 text-xs whitespace-nowrap" style={{ color: "var(--c-text-muted)" }}>
                        {row.nitrogen != null ? `${row.nitrogen.toFixed(0)} / ` : "— / "}
                        {row.phosphorus != null ? `${row.phosphorus.toFixed(0)} / ` : "— / "}
                        {row.potassium != null ? row.potassium.toFixed(0) : "—"}
                      </td>
                      <td className="px-4 py-2.5">
                        <span className={`text-xs font-bold px-2 py-0.5 rounded-full whitespace-nowrap ${
                          String(row.pump_status).toUpperCase() === "ON"
                            ? "bg-emerald-500/20 text-emerald-400"
                            : "bg-rose-500/20 text-rose-400"
                        }`}>
                          {row.pump_status || "—"}
                        </span>
                      </td>
                      <td className="px-4 py-2.5">
                        <span className={`text-[10px] font-bold px-2 py-1 rounded-full uppercase tracking-wider whitespace-nowrap ${
                          isStale
                            ? "bg-amber-500/10 text-amber-500 border border-amber-500/20"
                            : "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                        }`}>
                          {isStale ? "Delayed" : "Live"}
                        </span>
                      </td>
                    </tr>
                  )})}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
