// ============================================================
//  ТЕСТ МОТОЦИКЛА (RX) — проверка пайки модулей
//
//  Пины:
//    NRF24L01: CE=1, CSN=4, SCK=6, MOSI=7, MISO=5
//    TB6612:   PWMA=10, AIN1=20, AIN2=21, STBY -> 3V3
//    Серво MG90S: сигнал GPIO3
//    Батарея 2S (делитель 47к/10к): GPIO0
//
//  Серво и мотор работают на LEDC 50 Гц / 14 бит напрямую,
//  без библиотеки ESP32Servo (как в финальном коде).
//
//  Скетч прогоняет всё один раз и печатает результат в Serial.
//  Повтор — кнопка RESET.
// ============================================================

#include <SPI.h>
#include <RF24.h>

const int PIN_CE   = 1;
const int PIN_CSN  = 4;
const int PIN_SCK  = 6;
const int PIN_MOSI = 7;
const int PIN_MISO = 5;

const int PWMA = 10;
const int AIN1 = 20;
const int AIN2 = 21;
const int SERVO = 3;
const int BAT = 0;

const int SERVO_CH = 0;
const int MOTOR_CH = 1;
const unsigned long MAXD = 16383UL;   // 2^14-1
const unsigned long PER = 20000UL;    // 50 Гц

const float BAT_RATIO = 5.7;          // (47к+10к)/10к для 2S

RF24 radio(PIN_CE, PIN_CSN);

void servoAngle(float a) {
  a = constrain(a, 0.0f, 180.0f);
  unsigned long us = 500UL + (unsigned long)(a * 2000.0 / 180.0);
  ledcWrite(SERVO, us * MAXD / PER);
}

void motorDir(int dir, int duty8) {
  if (dir > 0)      { digitalWrite(AIN1, HIGH); digitalWrite(AIN2, LOW); }
  else if (dir < 0) { digitalWrite(AIN1, LOW);  digitalWrite(AIN2, HIGH); }
  else              { digitalWrite(AIN1, LOW);  digitalWrite(AIN2, LOW); }
  ledcWrite(PWMA, (unsigned long)constrain(duty8, 0, 255) * MAXD / 255UL);
}

void setup() {
  Serial.begin(115200);
  delay(300);

  pinMode(AIN1, OUTPUT);
  pinMode(AIN2, OUTPUT);
  digitalWrite(AIN1, LOW);
  digitalWrite(AIN2, LOW);

  bool s1 = ledcAttachChannel(SERVO, 50, 14, SERVO_CH);
  bool s2 = ledcAttachChannel(PWMA, 50, 14, MOTOR_CH);
  servoAngle(90);

  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CSN);
  bool nrfBegin = radio.begin();
  bool nrfOk = false;
  if (nrfBegin) {
    radio.setChannel(76);
    radio.setDataRate(RF24_250KBPS);
    radio.setPALevel(RF24_PA_LOW);
    nrfOk = radio.isChipConnected();
  }

  int batMv = analogReadMilliVolts(BAT);
  float batV = batMv * BAT_RATIO / 1000.0;

  Serial.println();
  Serial.println("=== ТЕСТ МОТОЦИКЛА (RX) ===");
  Serial.print("Серво канал:   "); Serial.println(s1 ? "OK" : "ОШИБКА");
  Serial.print("Мотор канал:   "); Serial.println(s2 ? "OK" : "ОШИБКА");
  Serial.print("NRF begin:     "); Serial.println(nrfBegin ? "OK" : "ОШИБКА");
  Serial.print("NRF чип:       "); Serial.println(nrfOk ? "OK" : "ОШИБКА");
  Serial.print("Батарея:       ");
  if (batMv < 100) Serial.println("нет сигнала (проверьте делитель)");
  else { Serial.print(batV, 2); Serial.println(" В"); }
  Serial.println();

  Serial.println("Серво: влево (45)");
  servoAngle(45); delay(800);
  Serial.println("Серво: центр (90)");
  servoAngle(90); delay(800);
  Serial.println("Серво: вправо (135)");
  servoAngle(135); delay(800);
  servoAngle(90);
  Serial.println("  -> серво должно было повернуться. Проверьте глазами.");
  Serial.println();

  Serial.println("Мотор: ВПЕРЁД 1 c (PWMA=120)");
  motorDir(1, 120); delay(1000);
  Serial.println("Мотор: СТОП");
  motorDir(0, 0); delay(800);
  Serial.println("Мотор: НАЗАД 1 c");
  motorDir(-1, 120); delay(1000);
  Serial.println("Мотор: СТОП");
  motorDir(0, 0);
  Serial.println("  -> мотор должен был крутиться в обе стороны.");
  Serial.println();
  Serial.println("=== ГОТОВО. Повтор — RESET. ===");
}

void loop() {
  delay(1000);
}
