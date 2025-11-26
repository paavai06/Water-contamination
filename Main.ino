#include <WiFi.h>
#include "Adafruit_MQTT.h"
#include "Adafruit_MQTT_Client.h"

// WiFi credentials
#define WLAN_SSID     "YOUR_WIFI_SSID"
#define WLAN_PASS     "YOUR_WIFI_PASSWORD"

// Adafruit IO credentials
#define AIO_SERVER    "io.adafruit.com"
#define AIO_SERVERPORT 1883
#define AIO_USERNAME  "YOUR_ADAFRUIT_IO_USERNAME"
#define AIO_KEY       "YOUR_ADAFRUIT_IO_KEY"

// Setup WiFi client and MQTT client
WiFiClient client;
Adafruit_MQTT_Client mqtt(&client, AIO_SERVER, AIO_SERVERPORT, AIO_USERNAME, AIO_KEY);

// Define feeds for TDS and Turbidity sensors
Adafruit_MQTT_Publish tdsFeed = Adafruit_MQTT_Publish(&mqtt, AIO_USERNAME "/feeds/tds");
Adafruit_MQTT_Publish turbidityFeed = Adafruit_MQTT_Publish(&mqtt, AIO_USERNAME "/feeds/turbidity");

// Pins for sensors
#define TDS_PIN 35          // GPIO35 for TDS analog input
#define TURBIDITY_PIN 34    // GPIO34 for Turbidity analog input

void connectToWiFi() {
  Serial.print("Connecting to WiFi: ");
  Serial.println(WLAN_SSID);
  WiFi.begin(WLAN_SSID, WLAN_PASS);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("
WiFi connected!");
}

void connectToMQTT() {
  int8_t ret;

  if (mqtt.connected()) {
    return;
  }

  Serial.println("Connecting to MQTT...");

  while ((ret = mqtt.connect()) != 0) {
    Serial.print("Failed to connect: ");
    Serial.println(mqtt.connectErrorString(ret));
    Serial.println("Retrying in 5 seconds...");
    mqtt.disconnect();
    delay(5000);
  }

  Serial.println("MQTT connected!");
}

void setup() {
  Serial.begin(115200);
  delay(10);
  connectToWiFi();
  connectToMQTT();

  // ADC pins setup is internal for ESP32, no additional config required
}

void loop() {
  connectToMQTT();
  mqtt.processPackets(10000);
  mqtt.ping();

  // Read sensors
  int tdsRaw = analogRead(TDS_PIN);
  int turbidityRaw = analogRead(TURBIDITY_PIN);

  // Convert raw ADC values to voltage (3.3V reference, 12-bit ADC: 0-4095)
  float tdsVoltage = tdsRaw * (3.3 / 4095.0);
  float turbidityVoltage = turbidityRaw * (3.3 / 4095.0);

  // Convert to physical units (example calibration)
  float tdsValue = tdsVoltage * 500.0;            // Calibrate your sensor for correct ppm values
  float turbidityValue = turbidityVoltage * 100.0; // Calibrate your sensor for NTU or similar unit

  Serial.print("TDS: ");
  Serial.print(tdsValue);
  Serial.print(" ppm, Turbidity: ");
  Serial.print(turbidityValue);
  Serial.println(" NTU");

  // Publish to Adafruit IO feeds
  if (!tdsFeed.publish(tdsValue)) {
    Serial.println("Failed to publish TDS");
  }
  if (!turbidityFeed.publish(turbidityValue)) {
    Serial.println("Failed to publish Turbidity");
  }

  delay(2000); // Rate limit per free tier of Adafruit IO (max 30 posts per minute)
}