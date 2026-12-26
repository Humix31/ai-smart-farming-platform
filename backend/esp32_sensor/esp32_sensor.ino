#include <Arduino.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>

#include "secrets.h"

#define DHT_PIN 4
#define DHT_TYPE DHT11
#define SOIL_ADC_PIN 34
#define PUMP_RELAY_PIN 26
#define SOIL_DRY_ADC 3500
#define SOIL_WET_ADC 1200
#define SENSOR_INTERVAL_MS 10000UL
#define COMMAND_INTERVAL_MS 10000UL
#define MAX_PUMP_RUNTIME_SECONDS 600

const char ROOT_CA_CERT[] PROGMEM = R"EOF(
-----BEGIN CERTIFICATE-----
MIIFazCCA1OgAwIBAgIRAIIQz7DSQONZRGPgu2OCiwAwDQYJKoZIhvcNAQELBQAw
TzELMAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2Vh
cmNoIEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDEwHhcNMTUwNjA0MTEwNDM4
WhcNMzUwNjA0MTEwNDM4WjBPMQswCQYDVQQGEwJVUzEpMCcGA1UEChMgSW50ZXJu
ZXQgU2VjdXJpdHkgUmVzZWFyY2ggR3JvdXAxFTATBgNVBAMTDElTUkcgUm9vdCBY
MTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAK3oJHP0FDfzm54rVygc
h77ct984kIxuPOZXoHj3dcKi/vVqbvYATyjb3miGbESTtrFj/RQSa78f0uoxmyF+
0TM8ukj13Xnfs7j/EvEhmkvBioZxaUpmZmyPfjxwv60pIgbz5MDmgK7iS4+3mX6U
A5/TR5d8mUgjU+g4rk8Kb4Mu0UlXjIB0ttov0DiNewNwIRt18jA8+o+u3dpjq+sW
T8KOEUt+zwvo/7V3LvSye0rgTBIlDHCNAymg4VMk7BPZ7hm/ELNKjD+Jo2FR3qyH
B5T0Y3HsLuJvW5iB4YlcNHlsdu87kGJ55tukmi8mxdAQ4Q7e2RCOFvu396j3x+UC
B5iPNgiV5+I3lg02dZ77DnKxHZu8A/lJBdiB3QW0KtZB6awBdpUKD9jf1b0SHzUv
KBds0pjBqAlkd25HN7rOrFleaJ1/ctaJxQZBKT5ZPt0m9STJEadao0xAH0ahmbWn
OlFuhjuefXKnEgV4We0+UXgVCwOPjdAvBbI+e0ocS3MFEvzG6uBQE3xDk3SzynTn
jh8BCNAw1FtxNrQHusEwMFxIt4I7mKZ9YIqioymCzLq9gwQbooMDQaHWBfEbwrbw
qHyGO0aoSCqI3Haadr8faqU9GY/rOPNk3sgrDQoo//fb4hVC1CLQJ13hef4Y53CI
rU7m2Ys6xt0nUW7/vGT1M0NPAgMBAAGjQjBAMA4GA1UdDwEB/wQEAwIBBjAPBgNV
HRMBAf8EBTADAQH/MB0GA1UdDgQWBBR5tFnme7bl5AFzgAiIyBpY9umbbjANBgkq
hkiG9w0BAQsFAAOCAgEAVR9YqbyyqFDQDLHYGmkgJykIrGF1XIpu+ILlaS/V9lZL
ubhzEFnTIZd+50xx+7LSYK05qAvqFyFWhfFQDlnrzuBZ6brJFe+GnY+EgPbk6ZGQ
3BebYhtF8GaV0nxvwuo77x/Py9auJ/GpsMiu/X1+mvoiBOv/2X/qkSsisRcOj/KK
NFtY2PwByVS5uCbMiogziUwthDyC3+6WVwW6LLv3xLfHTjuCvjHIInNzktHCgKQ5
ORAzI4JMPJ+GslWYHb4phowim57iaztXOoJwTdwJx4nLCgdNbOhdjsnvzqvHu7Ur
TkXWStAmzOVyyghqpZXjFaH3pO3JLF+l+/+sKAIuvtd7u+Nxe5AW0wdeRlN8NwdC
jNPElpzVmbUq4JUagEiuTDkHzsxHpFKVK7q4+63SM1N95R1NbdWhscdCb+ZAJzVc
oyi3B43njTOQ5yOf+1CceWxG1bQVs5ZufpsMljq4Ui0/1lvh+wjChP4kqKOJ2qxq
4RgqsahDYVvTH9w7jXbyLeiNdd8XM2w9U/t7y0Ff/9yi0GE44Za4rF2LN9d11TPA
mRGunUHBcnWEvgJBQl9nJEiU0Zsnvgc/ubhPgXRR4Xq37Z0j4r7g1SgEEzwxA57d
emyPxgcYxn/eR44/KJ4EBs+lVDR3veyJm+kXQ99b21/+jh5Xos1AnX5iItreGCc=
-----END CERTIFICATE-----
)EOF";

DHT dht(DHT_PIN, DHT_TYPE);

unsigned long lastSensorPost = 0;
unsigned long lastCommandPoll = 0;
unsigned long pumpUntilMillis = 0;
bool pumpTimerActive = false;

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) {
    return;
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("[WiFi] Connecting");

  for (int attempt = 0; attempt < 40 && WiFi.status() != WL_CONNECTED; attempt++) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("[WiFi] Connected. IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("[WiFi] Connection failed. Will retry.");
  }
}

int soilMoisturePercent(int raw) {
  int percentage = map(raw, SOIL_DRY_ADC, SOIL_WET_ADC, 0, 100);
  return constrain(percentage, 0, 100);
}

void configureSecureClient(WiFiClientSecure &client) {
  client.setCACert(ROOT_CA_CERT);
  client.setTimeout(8000);
}

bool postSensorData() {
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();
  int soilRaw = analogRead(SOIL_ADC_PIN);
  int soilMoisture = soilMoisturePercent(soilRaw);
  bool pumpOn = digitalRead(PUMP_RELAY_PIN) == LOW;

  if (isnan(temperature) || isnan(humidity)) {
    Serial.println("[DHT] Read failed. Sensor data was not sent.");
    return false;
  }

  StaticJsonDocument<384> json;
  json["temperature"] = temperature;
  json["humidity"] = humidity;
  json["soil_moisture"] = soilMoisture;
  json["soil_raw"] = soilRaw;
  json["device_id"] = DEVICE_ID;
  json["pump_status"] = pumpOn ? "ON" : "OFF";
  json["esp32_status"] = "online";

  String payload;
  serializeJson(json, payload);

  Serial.println("[Sensor] " + payload);

  WiFiClientSecure client;
  configureSecureClient(client);
  HTTPClient http;
  String url = "https://" + String(SERVER_HOST) + "/api/sensors";
  http.begin(client, url);
  http.setTimeout(8000);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Key", DEVICE_API_KEY);

  int code = http.POST(payload);
  Serial.print("[HTTP] Sensor POST response: ");
  Serial.println(code);
  if (code > 0) {
    Serial.println("[HTTP] Response: " + http.getString());
  } else {
    Serial.println("[HTTP] POST failed: " + http.errorToString(code));
  }
  http.end();
  return code >= 200 && code < 300;
}

bool acknowledgeCommand(long commandId, const char* status) {
  WiFiClientSecure client;
  configureSecureClient(client);
  HTTPClient http;
  String url = "https://" + String(SERVER_HOST) +
               "/api/iot/commands/" + String(commandId) +
               "/ack?device_id=" + String(DEVICE_ID) +
               "&status=" + String(status);

  http.begin(client, url);
  http.setTimeout(8000);
  http.addHeader("X-Device-Key", DEVICE_API_KEY);

  int code = http.POST("");
  Serial.print("[HTTP] Command ACK response: ");
  Serial.println(code);
  if (code > 0) {
    Serial.println("[HTTP] Response: " + http.getString());
  } else {
    Serial.println("[HTTP] ACK failed: " + http.errorToString(code));
  }
  http.end();
  return code >= 200 && code < 300;
}

void applyPumpCommand(long commandId, const char* command, int durationSeconds) {
  if (strcmp(command, "ON") == 0) {
    if (durationSeconds <= 0) {
      durationSeconds = 60;
    }
    durationSeconds = min(durationSeconds, MAX_PUMP_RUNTIME_SECONDS);
    digitalWrite(PUMP_RELAY_PIN, LOW);
    pumpUntilMillis = millis() + ((unsigned long)durationSeconds * 1000UL);
    pumpTimerActive = durationSeconds > 0;
  } else {
    digitalWrite(PUMP_RELAY_PIN, HIGH);
    pumpTimerActive = false;
  }

  Serial.print("[Pump] Command ");
  Serial.print(command);
  Serial.print(" applied for ");
  Serial.print(durationSeconds);
  Serial.println(" seconds.");

  acknowledgeCommand(commandId, "completed");
}

void pollPumpCommand() {
  WiFiClientSecure client;
  configureSecureClient(client);
  HTTPClient http;
  String url = "https://" + String(SERVER_HOST) +
               "/api/iot/commands/" + String(DEVICE_ID);

  http.begin(client, url);
  http.setTimeout(8000);
  http.addHeader("X-Device-Key", DEVICE_API_KEY);

  int code = http.GET();
  Serial.print("[HTTP] Command GET response: ");
  Serial.println(code);

  if (code == 200) {
    String response = http.getString();
    DynamicJsonDocument json(512);
    DeserializationError error = deserializeJson(json, response);
    if (error) {
      Serial.print("[JSON] Command parse failed: ");
      Serial.println(error.c_str());
      http.end();
      return;
    }

    if (json.containsKey("id")) {
      long commandId = json["id"];
      const char* command = json["command"] | "";
      int duration = json["duration_seconds"] | 0;
      applyPumpCommand(commandId, command, duration);
    }
  } else if (code != 204) {
    Serial.println("[HTTP] Command fetch failed: " + http.errorToString(code));
  }

  http.end();
}

void setup() {
  Serial.begin(115200);
  delay(500);

  dht.begin();
  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);

  pinMode(PUMP_RELAY_PIN, OUTPUT);
  digitalWrite(PUMP_RELAY_PIN, HIGH);

  connectWiFi();
  Serial.println("[System] Smart Farm AI ESP32 node ready.");
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }

  unsigned long now = millis();
  if (pumpTimerActive && now >= pumpUntilMillis) {
    digitalWrite(PUMP_RELAY_PIN, HIGH);
    pumpTimerActive = false;
    Serial.println("[Pump] Automatic runtime limit reached. Pump OFF.");
  }

  if (WiFi.status() == WL_CONNECTED && now - lastSensorPost >= SENSOR_INTERVAL_MS) {
    lastSensorPost = now;
    postSensorData();
  }

  if (WiFi.status() == WL_CONNECTED && now - lastCommandPoll >= COMMAND_INTERVAL_MS) {
    lastCommandPoll = now;
    pollPumpCommand();
  }
}
