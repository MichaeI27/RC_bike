// ============================================================
//  ПУЛЬТ (TX) — финальная версия
//  ESP32-C3 SuperMini + NRF24L01 + OLED + стик KY-023
//
//  Пины:
//    NRF:  CE = 5, CSN = 6, SCK = 7, MOSI = 8, MISO = 2
//    Стик: VRy (газ) = GPIO 1, VRx (руль) = GPIO 0  (оси поменяны местами)
//    OLED: SDA = 9, SCL/SCK = 10
//    Батарея (делитель 47к/10к) = GPIO 3
//
//  Что делает:
//    - при включении 1.5 с калибрует центр стика
//    - газ: -100..100 (вперёд/назад), мёртвая зона 8%
//    - руль: угол 40..140°, шаг 10°
//    - отправляет пакет 25 раз в секунду с подтверждением
//    - на экране: связь, газ, руль, батарея
// ============================================================

#include <Wire.h>
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <RF24.h>

Adafruit_SSD1306 display(128, 64, &Wire, -1);

// --- Пины ---
const int PIN_CE   = 5;
const int PIN_CSN  = 6;
const int PIN_SCK  = 7;
const int PIN_MOSI = 8;
const int PIN_MISO = 2;
const int PIN_THR  = 1;   // газ теперь на GPIO1
const int PIN_STR  = 0;   // руль теперь на GPIO0
const int PIN_BAT  = 3;

// --- Радио ---
const uint8_t ADDRESS[6] = "00001";
const uint8_t CHANNEL = 76;
const uint8_t MAGIC = 0x5A;

RF24 radio(PIN_CE, PIN_CSN);

struct Packet {
  uint8_t magic;     // 0x5A
  int8_t  throttle;  // -100..100
  uint8_t steer;     // 0..180, кратно 10
  uint8_t crc;       // контрольная сумма
};

int centerThr = 1650;   // мВ
int centerStr = 1650;   // мВ
const int DEADZONE_MV = 120;
const int ADC_MAX_MV = 3300;

bool oledOk = false;
bool linkOk = false;
unsigned long lastSend = 0;
unsigned long lastScreen = 0;
unsigned long lastSerial = 0;

void setup() {
  Serial.begin(115200);
  delay(400);

  Wire.begin(9, 10);   // SDA = GPIO9, SCL = GPIO10 (плата TX)
  if (display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) oledOk = true;
  else if (display.begin(SSD1306_SWITCHCAPVCC, 0x3D)) oledOk = true;

  if (oledOk) {
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);
    display.setTextSize(1);
    display.setCursor(0, 0);
    display.println("TX CALIBRATION");
    display.println("Hold stick centered");
    display.display();
  }

  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CSN);
  radio.begin();
  radio.setChannel(CHANNEL);
  radio.setDataRate(RF24_250KBPS);
  radio.setPALevel(RF24_PA_LOW);   // для дальности поменять на RF24_PA_HIGH
  radio.setAutoAck(true);
  radio.setRetries(3, 5);
  radio.setPayloadSize(sizeof(Packet));
  radio.openWritingPipe(ADDRESS);
  radio.stopListening();

  delay(300);
  calibrate();
  Serial.println("Калибровка завершена. Пульт готов.");
}

void calibrate() {
  long sumT = 0, sumS = 0;
  const int N = 60;
  for (int i = 0; i < N; i++) {
    sumT += analogReadMilliVolts(PIN_THR);
    sumS += analogReadMilliVolts(PIN_STR);
    delay(25);
  }
  centerThr = sumT / N;
  centerStr = sumS / N;

  // защита от неподключённого стика
  if (centerThr < 300 || centerThr > 3000) centerThr = 1650;
  if (centerStr < 300 || centerStr > 3000) centerStr = 1650;
}

void loop() {
  unsigned long now = millis();

  if (now - lastSend >= 40) {     // 25 Гц
    lastSend = now;
    sendPacket();
  }

  if (now - lastScreen >= 200) {
    lastScreen = now;
    updateScreen();
  }

  if (now - lastSerial >= 500) {
    lastSerial = now;
    int thr = readThrottle();
    int angle = readSteerAngle();
    Serial.print("THR ");
    Serial.print(thr);
    Serial.print("%  STEER ");
    Serial.print(angle);
    Serial.print(" deg  LINK ");
    Serial.println(linkOk ? "OK" : "NO");
  }
}

int readThrottle() {
  int mv = analogReadMilliVolts(PIN_THR);
  int delta = mv - centerThr;

  if (delta > DEADZONE_MV) {
    int span = max(ADC_MAX_MV - centerThr, 1);
    return constrain((long)(delta - DEADZONE_MV) * 100 / span, 0, 100);
  }
  if (delta < -DEADZONE_MV) {
    int span = max(centerThr, 1);
    return -constrain((long)(-delta - DEADZONE_MV) * 100 / span, 0, 100);
  }
  return 0;
}

int readSteerAngle() {
  int mv = analogReadMilliVolts(PIN_STR);
  int delta = mv - centerStr;
  if (abs(delta) <= DEADZONE_MV) return 90;

  int angle;
  if (delta > 0) angle = 90 + (long)(delta - DEADZONE_MV) * 50 / max(ADC_MAX_MV - centerStr, 1);
  else           angle = 90 - (long)(-delta - DEADZONE_MV) * 50 / max(centerStr, 1);

  angle = constrain(angle, 40, 140);
  // шаг 10 градусов
  angle = 90 + (int)round((angle - 90) / 10.0) * 10;
  return constrain(angle, 40, 140);
}

void sendPacket() {
  Packet p;
  p.magic = MAGIC;
  p.throttle = (int8_t)readThrottle();
  p.steer = (uint8_t)readSteerAngle();
  p.crc = p.magic ^ (uint8_t)p.throttle ^ p.steer;

  linkOk = radio.write(&p, sizeof(p));
}

void updateScreen() {
  if (!oledOk) return;

  int thr = readThrottle();
  int angle = readSteerAngle();
  int batMv = analogReadMilliVolts(PIN_BAT);
  float batV = batMv * 5.7 / 1000.0;

  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);

  display.setCursor(0, 0);
  display.print("TX  LINK ");
  display.println(linkOk ? "OK" : "--");

  display.setCursor(0, 14);
  display.print("THR ");
  display.print(thr);
  display.print("%");
  display.drawRect(0, 24, 128, 8, SSD1306_WHITE);
  int w = map(abs(thr), 0, 100, 0, 126);
  display.fillRect(1, 25, w, 6, SSD1306_WHITE);

  display.setCursor(0, 38);
  display.print("STEER ");
  display.print(angle);
  display.print(" deg");

  display.setCursor(0, 52);
  display.print("BAT ");
  if (batV < 0.3) display.print("n/a");
  else { display.print(batV, 2); display.print(" V"); }

  display.display();
}
