#include "rede.h"
#include <WiFi.h>

// Defina as credenciais da sua rede e do broker aqui
const char* WIFI_SSID = "home_room";
const char* WIFI_PASS = "Maralu.5";
const char* MQTT_URI  = "mqtt://192.168.0.173"; 

esp_mqtt_client_handle_t mqtt_client;

// Gerenciador de eventos do MQTT (Conexão, desconexão e dados recebidos)
static void mqtt_event_handler(void *handler_args, esp_event_base_t base, int32_t event_id, void *event_data) {
    esp_mqtt_event_handle_t event = (esp_mqtt_event_handle_t)event_data;
    
    switch ((esp_mqtt_event_id_t)event_id) {
        case MQTT_EVENT_CONNECTED:
            Serial.println("[MQTT] Conectado ao Broker!");
            // Se quiser receber comandos, você se inscreve no tópico aqui:
            esp_mqtt_client_subscribe(mqtt_client, "esp32/comandos", 1);
            break;
            
        case MQTT_EVENT_DISCONNECTED:
            Serial.println("[MQTT] Desconectado! Tentando reconectar...");
            break;
            
        case MQTT_EVENT_DATA:
            Serial.printf("[MQTT] Tópico: %.*s\n", event->topic_len, event->topic);
            Serial.printf("[MQTT] Mensagem: %.*s\n", event->data_len, event->data);
            break;
            
        default:
            break;
    }
}

void inicializarRede() {
    // 1. Conectar ao Wi-Fi de forma limpa usando FreeRTOS para o delay
    Serial.print("[Wi-Fi] Conectando");
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    while (WiFi.status() != WL_CONNECTED) {
        vTaskDelay(pdMS_TO_TICKS(500));
        Serial.print(".");
    }
    Serial.println("\n[Wi-Fi] Conectado com sucesso!");

    // 2. Configurar o Cliente MQTT Nativo (Sintaxe universal atualizada)
    esp_mqtt_client_config_t mqtt_cfg = {};
    
    // Altera a atribuição para usar o ponteiro direto ou a estrutura aninhada correta
    mqtt_cfg.uri = MQTT_URI; 

    mqtt_client = esp_mqtt_client_init(&mqtt_cfg);
    esp_mqtt_client_register_event(mqtt_client, MQTT_EVENT_ANY, mqtt_event_handler, NULL);
    esp_mqtt_client_start(mqtt_client);
}

