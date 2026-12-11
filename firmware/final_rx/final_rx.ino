// ============================================================
//  МОТОЦИКЛ (RX) — финальная версия
//  ESP32-C3 SuperMini + NRF24L01 + TB6612FNG + серво MG90S
//
//  Пины:
//    NRF:  CE = 1, CSN = 4, SCK = 6, MOSI = 7, MISO = 5
//    TB6612: PWMA = 10, AIN1 = 20, AIN2 = 21, STBY -> 3V3
//    Серво: GPIO 3
//
//  Управление:
//    - газ -100..100 -> ШИМ мотора, вперёд/назад
//    - руль: целевой угол кратен 10, поворот со скоростью 10°/с
//    - нет пакетов 400 мс -> мотор стоп, руль в центр
//
//  ВАЖНО: ESP32Servo не используется. Серво на 50 Гц, мотор на
//  1 кГц — у ESP32-C3 для них выделяются разные таймеры LEDC,
//  поэтому они не конфликтуют. Частота 1 кГц даёт мотору ровный
//  крутящий момент (на 50 Гц он дёргается и слабо тянет).
// ============================================================

#include <SPI.h>
#include <RF24.h>

// --- Радио ---
const int PIN_CE   = 1;
const int PIN_CSN  = 4;
const int PIN_SCK  = 6;
const int PIN_MOSI = 7;
const int PIN_MISO = 5;

const uint8_t ADDRESS[6] = "00001";
const uint8_t CHANNEL = 76;
const uint8_t MAGIC = 0x5A;

RF24 radio(PIN_CE, PIN_CSN);

struct Packet {
  uint8_t magic;
  int8_t  throttle;
  uint8_t steer;
  uint8_t crc;
};

// --- Мотор и серво ---
const int PWMA_PIN = 10;
const int AIN1_PIN = 20;
const int AIN2_PIN = 21;
const int SERVO_PIN = 3;

const int SERVO_CH = 0;
const int MOTOR_CH = 1;

const int RES_BITS = 14;
const unsigned long PERIOD_US = 20000UL;   // 50 Гц
const unsigned long MAX_DUTY = 16383UL;

const int MAX_MOTOR_DUTY = 255;            // полная мощность
const unsigned long FAILSAFE_MS = 400;

// Серво
float servoAngle = 90.0;
int targetAngle = 90;
const float SERVO_SPEED_DEG_PER_SEC = 10.0;
const unsigned long SERVO_STEP_MS = 100;   // 1 градус за 100 мс = 10°/с
unsigned long lastServoStep = 0;

// Связь
bool linkOk = false;
unsigned long lastPacket = 0;

// Текущее состояние
int throttle = 0;

void setup() {
  Serial.begin(115200);
  delay(300);

  pinMode(AIN1_PIN, OUTPUT);
  pinMode(AIN2_PIN, OUTPUT);
  digitalWrite(AIN1_PIN, LOW);
  digitalWrite(AIN2_PIN, LOW);

  bool okServo = ledcAttachChannel(SERVO_PIN, 50, RES_BITS, SERVO_CH);
  bool okMotor = ledcAttachChannel(PWMA_PIN, 1000, RES_BITS, MOTOR_CH);

  servoWriteAngle(90.0);
  motorWrite(0);

  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CSN);
  bool radioOk = radio.begin();
  radio.setChannel(CHANNEL);
  radio.setDataRate(RF24_250KBPS);
  radio.setPALevel(RF24_PA_LOW);
  radio.setPayloadSize(sizeof(Packet));
  radio.openReadingPipe(1, ADDRESS);
  radio.startListening();

  Serial.print("Серво: ");
  Serial.println(okServo ? "OK" : "ОШИБКА");
  Serial.print("Мотор: ");
  Serial.println(okMotor ? "OK" : "ОШИБКА");
  Serial.print("NRF:   ");
  Serial.println(radioOk ? "OK" : "ОШИБКА");
  Serial.println("RX готов");
}

void loop() {
  if (radio.available()) {
    Packet p;
    radio.read(&p, sizeof(p));

    uint8_t crc = p.magic ^ (uint8_t)p.throttle ^ p.steer;
    if (p.magic == MAGIC && p.crc == crc) {
      lastPacket = millis();
      linkOk = true;

      throttle = constrain((int)p.throttle, -100, 100);

      targetAngle = constrain((int)p.steer, 40, 140);
      targetAngle = 90 + (int)round((targetAngle - 90) / 10.0) * 10;
      targetAngle = constrain(targetAngle, 40, 140);
    }
  }

  // Потеря связи
  if (millis() - lastPacket > FAILSAFE_MS) {
    linkOk = false;
    throttle = 0;
    targetAngle = 90;
  }

  updateServo();
  updateMotor();
}

// --- Серво: плавный поворот 10°/с ---
void updateServo() {
  if (millis() - lastServoStep < SERVO_STEP_MS) return;
  lastServoStep = millis();

  if (servoAngle < targetAngle) servoAngle += 1.0;
  else if (servoAngle > targetAngle) servoAngle -= 1.0;

  if (servoAngle > targetAngle && servoAngle - targetAngle < 1.0) servoAngle = targetAngle;
  if (servoAngle < targetAngle && targetAngle - servoAngle < 1.0) servoAngle = targetAngle;

  servoWriteAngle(servoAngle);
}

void servoWriteAngle(float angle) {
  angle = constrain(angle, 0.0, 180.0);
  unsigned long us = 500UL + (unsigned long)(angle * 2000.0 / 180.0);
  unsigned long duty = us * MAX_DUTY / PERIOD_US;
  ledcWrite(SERVO_PIN, duty);
}

// --- Мотор ---
void updateMotor() {
  int duty = (long)abs(throttle) * MAX_MOTOR_DUTY / 100;
  duty = constrain(duty, 0, MAX_MOTOR_DUTY);

  if (throttle > 0) {
    digitalWrite(AIN1_PIN, HIGH);
    digitalWrite(AIN2_PIN, LOW);
  } else if (throttle < 0) {
    digitalWrite(AIN1_PIN, LOW);
    digitalWrite(AIN2_PIN, HIGH);
  } else {
    digitalWrite(AIN1_PIN, LOW);
    digitalWrite(AIN2_PIN, LOW);
  }

  motorWrite(duty);
}

void motorWrite(int duty8) {
  unsigned long duty = (unsigned long)duty8 * MAX_DUTY / 255UL;
  ledcWrite(PWMA_PIN, duty);
}
