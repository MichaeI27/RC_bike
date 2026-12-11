// ============================================================
//  ТЕСТ ПЛАТЫ ПУЛЬТА (TX) — финальная разводка
//
//  ESP32-C3 SuperMini:
//    OLED SSD1306 128x64, I2C: SDA = GPIO9, SCL = GPIO10
//    NRF24L01: CE = GPIO5, CSN = GPIO6,
//              SCK = GPIO7, MOSI = GPIO8, MISO = GPIO2
//    Стик KY-023: VRy (газ) = GPIO0, VRx (руль) = GPIO1
//    Батарея через делитель 47к/10к: VSENSE = GPIO3
//
//  На экране:
//    TX TEST
//    NRF: OK / FAIL
//    X: 2048  50%     (руль)
//    Y: 2010  49%     (газ)
//    BAT: 3.98V  82%
//
//  Serial Monitor 115200 дублирует значения.
// ============================================================

#include <Wire.h>
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <RF24.h>

Adafruit_SSD1306 display(128, 64, &Wire, -1);

const int PIN_CE   = 5;
const int PIN_CSN  = 6;
const int PIN_SCK  = 7;
const int PIN_MOSI = 8;
const int PIN_MISO = 2;

const int PIN_VRY = 0;   // газ
const int PIN_VRX = 1;   // руль
const int PIN_BAT = 3;   // VSENSE

const float BAT_RATIO = 5.7;   // (47к + 10к) / 10к

RF24 radio(PIN_CE, PIN_CSN);
bool oledOk = false;
bool radioOk = false;

unsigned long lastScreen = 0;
unsigned long lastSerial = 0;

void setup() {
  Serial.begin(115200);
  delay(300);

  Wire.begin(9, 10);
  if (display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) oledOk = true;
  else if (display.begin(SSD1306_SWITCHCAPVCC, 0x3D)) oledOk = true;

  if (oledOk) {
    display.clearDisplay();
    display.setTextColor(SSD1306_WHITE);
    display.setTextSize(1);
    display.setCursor(0, 0);
    display.println("TX TEST");
    display.println("boot...");
    display.display();
  }

  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CSN);
  radioOk = radio.begin();
  if (radioOk) {
    radio.setChannel(76);
    radio.setDataRate(RF24_250KBPS);
    radio.setPALevel(RF24_PA_LOW);
    radio.openWritingPipe((const uint8_t*)"00001");
    radio.stopListening();
    radioOk = radio.isChipConnected();
  }

  Serial.print("OLED: "); Serial.println(oledOk ? "OK" : "FAIL");
  Serial.print("NRF:  "); Serial.println(radioOk ? "OK" : "FAIL");
  delay(1200);
}

void loop() {
  unsigned long now = millis();

  int vry = analogReadMilliVolts(PIN_VRY);
  int vrx = analogReadMilliVolts(PIN_VRX);
  int vbat = analogReadMilliVolts(PIN_BAT);

  int pctY = constrain((long)vry * 100 / 3300, 0, 100);
  int pctX = constrain((long)vrx * 100 / 3300, 0, 100);
  float batV = vbat * BAT_RATIO / 1000.0;
  int batPct = constrain((int)((batV - 3.3) * 100.0 / 0.9), 0, 100);

  if (now - lastScreen >= 200) {
    lastScreen = now;
    if (oledOk) draw(analogRead(PIN_VRX), analogRead(PIN_VRY), pctX, pctY, batV, batPct, vbat);
  }

  if (now - lastSerial >= 500) {
    lastSerial = now;
    Serial.print("X="); Serial.print(vrx);
    Serial.print(" ("); Serial.print(pctX); Serial.print("%)  Y="); Serial.print(vry);
    Serial.print(" ("); Serial.print(pctY); Serial.print("%)  BAT=");
    if (vbat < 100) Serial.println("n/a");
    else { Serial.print(batV, 2); Serial.print("V "); Serial.print(batPct); Serial.println("%"); }
  }
}

void draw(int rawX, int rawY, int pctX, int pctY, float batV, int batPct, int vbatMv) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);

  display.setCursor(0, 0);
  display.print("TX TEST   NRF: ");
  display.println(radioOk ? "OK" : "FAIL");

  display.setCursor(0, 14);
  display.print("X ");
  display.print(rawX);
  display.print("  ");
  display.print(pctX);
  display.println("%");

  display.setCursor(0, 26);
  display.print("Y ");
  display.print(rawY);
  display.print("  ");
  display.print(pctY);
  display.println("%");

  // полоска стика по Y
  display.drawRect(0, 38, 128, 8, SSD1306_WHITE);
  display.fillRect(1, 39, map(pctY, 0, 100, 0, 126), 6, SSD1306_WHITE);

  display.setCursor(0, 50);
  if (vbatMv < 100) {
    display.print("BAT: no sensor");
  } else {
    display.print("BAT ");
    display.print(batV, 2);
    display.print("V ");
    display.print(batPct);
    display.print("%");
  }
  display.display();
}
