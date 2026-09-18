#ifndef REDE_H
#define REDE_H

#include <Arduino.h>
#include "mqtt_client.h"

// Torna o cliente MQTT visível para o main.cpp enviar mensagens
extern esp_mqtt_client_handle_t mqtt_client;

// Função para ligar o Wi-Fi e conectar ao MQTT
void inicializarRede();

#endif
