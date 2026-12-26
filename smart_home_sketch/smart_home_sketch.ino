#include "DHT.h"
#include <WiFi.h>
#include <WebServer.h>
#include <HTTPClient.h>
#include "secrets.h"

int ledGreen = 4;
int ledYellow = 5;
int ledRed = 6;
int ledRoom = 8;
int brightness = 100;
bool lightIsOn = false;

#define DHTPIN 7
#define DHTTYPE DHT11

DHT dht(DHTPIN, DHTTYPE);
WebServer server(80);
const char* serverUrl = "http://172.20.10.5:8000";
float humidity = 0;
float temperature = 0;
unsigned long lastSensorUpdate = 0;

void setup() {
  Serial.begin(115200);
  WiFi.begin(ssid, password);
  Serial.print("Conecting to WiFi!");
  while (WiFi.status() != WL_CONNECTED){
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.println("WiFi Connected!");
  Serial.print("IP-adress: ");
  Serial.println(WiFi.localIP());
  Serial.println("FastAPI adress:");
  Serial.println("http://172.20.10.5:8000");
  HTTPClient http;
  http.begin(String(serverUrl) + "/docs");
  int httpCode = http.GET();
  Serial.print("HTTP error: ");
  Serial.println(http.errorToString(httpCode));
  Serial.print("FastAPI respons code: ");
  Serial.println(httpCode);
  http.end();
  server.on("/", handleRoot);
  server.on("/light/on", turnLightOn);
  server.on("/light/off", turnLightOff);
  server.on("/light/brightness", handleBrightness);
  server.begin();

  dht.begin();
  pinMode(ledGreen, OUTPUT);
  pinMode(ledYellow, OUTPUT);
  pinMode(ledRed, OUTPUT);
  ledcAttach(ledRoom, 5000, 8);

}

void loop() {
    server.handleClient();

    if (millis() - lastSensorUpdate >= 2000) {
        lastSensorUpdate = millis();

        humidity = dht.readHumidity();
        temperature = dht.readTemperature();

        if (isnan(temperature)) {
            Serial.println("Failed to read from DHT sensor!");
            return;
        }

        digitalWrite(ledGreen, LOW);
        digitalWrite(ledYellow, LOW);
        digitalWrite(ledRed, LOW);

        if (temperature < 23) {
            digitalWrite(ledGreen, HIGH);
        }
        else if (temperature <= 25) {
            digitalWrite(ledYellow, HIGH);
        }
        else {
            digitalWrite(ledRed, HIGH);
        }

        Serial.print("Humidity: ");
        Serial.print(humidity);
        Serial.print(" % Temperature: ");
        Serial.print(temperature);
        Serial.println(" C");

        sendSensorData();
    }
}

void setRoomBrightness(int value) {
  brightness = constrain(value, 0, 100);

  if (lightIsOn) {
    int duty = map(brightness, 0, 100, 0, 255);
    ledcWrite(ledRoom, duty); 
  }
}

void turnLightOn() {
  lightIsOn = true;
  setRoomBrightness(brightness);
  server.send(200, "text/plain", "Light is ON");
}
void turnLightOff() {
  lightIsOn = false;
  ledcWrite(ledRoom, 0);
  server.send(200, "text/plain", "Light is OFF");
}

void handleBrightness() {
  if (!server.hasArg("value")) {
    server.send(400, "text/plain", "Missing brightness value");
    return;
  }

  int value = server.arg("value").toInt();

  setRoomBrightness(value);

  server.send(200, "text/plain", "Brightness: " + String(brightness) + "%");
}

void handleRoot() {

  String html = "<h1>ESP32 Smart Home</h1>";
  html += "<meta http-equiv='refresh' content='2'>";
  html += "<p>Temperature: " + String(temperature) + " &deg;C</p>";
  html += "<p>Humidity: " + String(humidity) + " %</p>";
  server.send(200, "text/html", html);
}
void sendSensorData() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;

    http.begin(String(serverUrl) + "/sensor-data");
    http.addHeader("Content-Type", "application/json");

    String jsonData = "{\"temperature\":" + String(temperature);
    jsonData += ",\"humidity\":" + String(humidity) + "}";

    int httpCode = http.POST(jsonData);

    Serial.print("FastAPI POST status: ");
    Serial.println(httpCode);

    http.end();
  }
}
