#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <ESP32Servo.h>

// Configurações do Anel de LEDs
#define LED_PIN    4
#define LED_COUNT  35
Adafruit_NeoPixel strip(LED_COUNT, LED_PIN, NEO_GRB + NEO_KHZ800);

// Configurações do Servo MG996R
#define SERVO_PIN  18
Servo meuServo;

// Definição manual do LED interno para o PlatformIO
#define LED_BUILTIN 2  

// Protótipos das Tasks do FreeRTOS
void TaskLedRing(void *pvParameters);
void TaskServoMotor(void *pvParameters);

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  strip.begin();
  strip.show();
  strip.setBrightness(1);
  // Alocação de timers de hardware para o Servo
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  meuServo.setPeriodHertz(50);

  // 1. Cria a Task do LED Ring no CORE 0
  xTaskCreatePinnedToCore(
    TaskLedRing,   
    "ControleLed", 
    3000,          
    NULL,          
    1,             
    NULL,          
    0              // Executa no Core 0
  );

  // 2. Cria a Task do Servo Motor no CORE 1
  xTaskCreatePinnedToCore(
    TaskServoMotor,   
    "ControleServo", 
    3000,            
    NULL,            
    1,               
    NULL,            
    1              // Executa no Core 1
  );
}

void loop() {
  // O loop principal roda no Core 1 junto com a Task do Servo.
  // Vamos usá-lo apenas para piscar o LED indicador da placa a cada 500ms.
  digitalWrite(LED_BUILTIN, HIGH);
  delay(500);
  digitalWrite(LED_BUILTIN, LOW);
  delay(500);
}

// ==========================================
// TASK 1: Controle dos 35 LEDs (Core 0)
// ==========================================
void TaskLedRing(void *pvParameters) {

  for (;;) {
    // Efeito: Acende o anel inteiro em azul progressivamente
    for(int i = 0; i < strip.numPixels(); i++) {
      strip.setPixelColor(i, strip.Color(0, 0, 255));
      strip.show();
      vTaskDelay(pdMS_TO_TICKS(20)); // Delay do FreeRTOS
    }

    // Apaga o anel inteiro progressivamente
    for(int i = 0; i < strip.numPixels(); i++) {
      strip.setPixelColor(i, strip.Color(0, 0, 0));
      strip.show();
      vTaskDelay(pdMS_TO_TICKS(20));
    }
  }
}

// ==========================================
// TASK 2: Controle do Servo MG996R (Core 1)
// ==========================================
void TaskServoMotor(void *pvParameters) {
  // Inicializa o servo com os tempos de pulso específicos do MG996R
  meuServo.attach(SERVO_PIN, 500, 2400); 

  for (;;) {
    // Varredura de 0 a 180 graus
    for (int pos = 0; pos <= 180; pos += 2) {
      meuServo.write(pos);
      vTaskDelay(pdMS_TO_TICKS(15)); // Delay do FreeRTOS mantendo a fluidez
    }

    // Varredura de 180 a 0 graus
    for (int pos = 180; pos >= 0; pos -= 2) {
      meuServo.write(pos);
      vTaskDelay(pdMS_TO_TICKS(15));
    }
    
    // Pausa de 1 segundo na posição zero antes de recomeçar
    vTaskDelay(pdMS_TO_TICKS(1000)); 
  }
}
