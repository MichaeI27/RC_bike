// ============================================================
//  Wi-Fi МОСТ для мотоцикла
//  Телефон (веб-страница) -> Wi-Fi -> ESP32 -> NRF24L01 -> мотоцикл
//
//  Плата: ESP32-C3 SuperMini (у неё слабый Wi-Fi, держите телефон близко)
//
//  NRF24L01: CE=5, CSN=6, SCK=7, MOSI=8, MISO=2
//
//  Включение:
//    1. Прошейте этот скетч.
//    2. На телефоне подключитесь к Wi-Fi сети "MotoRC" (пароль 12345678).
//    3. Откройте браузер и зайдите на http://192.168.4.1
//    4. Двигайте джойстик: вверх-вниз = газ, влево-вправо = руль.
//
//  Мотоцикл (RX) не меняется — он принимает тот же пакет.
// ============================================================

#include <WiFi.h>
#include <WebServer.h>
#include <SPI.h>
#include <RF24.h>

const int PIN_CE   = 5;
const int PIN_CSN  = 6;
const int PIN_SCK  = 7;
const int PIN_MOSI = 8;
const int PIN_MISO = 2;

const uint8_t ADDRESS[6] = "00001";
const uint8_t CHANNEL = 76;
const uint8_t MAGIC = 0x5A;

RF24 radio(PIN_CE, PIN_CSN);
WebServer server(80);

struct Packet {
  uint8_t magic;
  int8_t  throttle;   // -100..100
  uint8_t steer;      // 40..140, кратно 10
  uint8_t crc;
};

volatile int throttle = 0;
volatile int steer = 90;
bool linkOk = false;
unsigned long lastSend = 0;

// --- Веб-страница с джойстиком ---
const char HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>Пульт мотоцикла</title>
<style>
  body{margin:0;background:#111;color:#eee;font-family:Arial;touch-action:none;
       display:flex;flex-direction:column;align-items:center;height:100vh;}
  h1{font-size:20px;margin:12px 0 4px;}
  #link{font-size:14px;margin-bottom:8px;color:#9ac;}
  #joy{width:260px;height:260px;border-radius:50%;background:#222;
       border:3px solid #444;position:relative;margin:8px 0;}
  #nub{width:64px;height:64px;border-radius:50%;background:#2a7de1;
       position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);}
  .row{display:flex;gap:16px;font-size:16px;margin:6px;}
  .v{color:#7fd;font-weight:bold;min-width:48px;text-align:right;}
</style></head><body>
<h1>Мотоцикл — пульт</h1>
<div id="link">подключение...</div>
<div id="joy"><div id="nub"></div></div>
<div class="row">Газ <span class="v" id="tv">0</span> %</div>
<div class="row">Руль <span class="v" id="sv">90</span> &deg;</div>
<script>
var joy=document.getElementById('joy'), nub=document.getElementById('nub');
var tv=document.getElementById('tv'), sv=document.getElementById('sv'), lnk=document.getElementById('link');
var active=false, T=0, S=90;

function send(){ fetch('/ctl?t='+T+'&s='+S).catch(function(){}); }
function update(x,y){
  var r=joy.getBoundingClientRect();
  var dx=(x-r.left-r.width/2)/(r.width/2);
  var dy=(y-r.top-r.height/2)/(r.height/2);
  var len=Math.hypot(dx,dy); if(len>1){dx/=len;dy/=len;}
  nub.style.left=(50+dx*40)+'%'; nub.style.top=(50+dy*40)+'%';
  T=Math.round(-dy*100);                  // вверх = вперёд
  S=90+Math.round(dx*50/10)*10;           // шаг 10
  S=Math.max(40,Math.min(140,S));
  tv.textContent=T; sv.textContent=S; send();
}
function reset(){
  nub.style.left='50%'; nub.style.top='50%';
  T=0; S=90; tv.textContent='0'; sv.textContent='90'; send();
}
joy.addEventListener('pointerdown',function(e){active=true;joy.setPointerCapture(e.pointerId);update(e.clientX,e.clientY);});
joy.addEventListener('pointermove',function(e){if(active)update(e.clientX,e.clientY);});
joy.addEventListener('pointerup',function(){active=false;reset();});
joy.addEventListener('pointercancel',function(){active=false;reset();});
setInterval(function(){fetch('/status').then(function(r){return r.text();}).then(function(t){lnk.textContent=(t.indexOf('OK')>=0)?'связь с мотоциклом: OK':'связь: нет';}).catch(function(){});},1000);
</script></body></html>
)rawliteral";

void handleRoot() {
  server.send_P(200, "text/html", HTML);
}

void handleCtl() {
  if (server.hasArg("t")) throttle = constrain(server.arg("t").toInt(), -100, 100);
  if (server.hasArg("s")) steer = constrain(server.arg("s").toInt(), 40, 140);
  server.send(200, "text/plain", "ok");
}

void handleStatus() {
  server.send(200, "text/plain", linkOk ? "OK" : "NO");
}

void setup() {
  Serial.begin(115200);
  delay(300);

  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CSN);
  radio.begin();
  radio.setChannel(CHANNEL);
  radio.setDataRate(RF24_250KBPS);
  radio.setPALevel(RF24_PA_LOW);
  radio.setAutoAck(true);
  radio.setRetries(3, 5);
  radio.setPayloadSize(sizeof(Packet));
  radio.openWritingPipe(ADDRESS);
  radio.stopListening();

  WiFi.softAP("MotoRC", "12345678");
  server.on("/", handleRoot);
  server.on("/ctl", handleCtl);
  server.on("/status", handleStatus);
  server.begin();

  Serial.println();
  Serial.println("Wi-Fi: MotoRC, пароль 12345678");
  Serial.println("На телефоне открой http://192.168.4.1");
}

void loop() {
  server.handleClient();

  if (millis() - lastSend >= 40) {   // 25 Гц
    lastSend = millis();
    Packet p;
    p.magic = MAGIC;
    p.throttle = (int8_t)throttle;
    p.steer = (uint8_t)steer;
    p.crc = p.magic ^ (uint8_t)p.throttle ^ p.steer;
    linkOk = radio.write(&p, sizeof(p));
  }
}
