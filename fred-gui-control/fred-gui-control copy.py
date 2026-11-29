import tkinter as tk
from tkinter import ttk, messagebox
import paho.mqtt.client as mqtt

# --- Configurações MQTT Padrão ---
DEFAULT_BROKER = "localhost"
DEFAULT_PORT = 1883
BASE_TOPIC = "fred"  # Os tópicos finais serão: fred/expression, fred/leds, etc.

class FredControlApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FRED - Painel de Controle")
        self.root.geometry("640x560")
        self.root.minsize(580, 500)

        # Configuração do Cliente MQTT
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.is_connected = False

        self._build_ui()

    def _build_ui(self):
        # 1. Barra de Conexão Superior
        conn_frame = ttk.LabelFrame(self.root, text="Conexão MQTT", padding=8)
        conn_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(conn_frame, text="Broker:").pack(side="left", padx=2)
        self.broker_entry = ttk.Entry(conn_frame, width=16)
        self.broker_entry.insert(0, DEFAULT_BROKER)
        self.broker_entry.pack(side="left", padx=4)

        ttk.Label(conn_frame, text="Porta:").pack(side="left", padx=2)
        self.port_entry = ttk.Entry(conn_frame, width=6)
        self.port_entry.insert(0, str(DEFAULT_PORT))
        self.port_entry.pack(side="left", padx=4)

        ttk.Label(conn_frame, text="Tópico Base:").pack(side="left", padx=2)
        self.base_topic_entry = ttk.Entry(conn_frame, width=10)
        self.base_topic_entry.insert(0, BASE_TOPIC)
        self.base_topic_entry.pack(side="left", padx=4)

        self.btn_connect = ttk.Button(conn_frame, text="Conectar", command=self.toggle_connection)
        self.btn_connect.pack(side="left", padx=8)

        self.status_lbl = ttk.Label(conn_frame, text="Desconectado", foreground="red")
        self.status_lbl.pack(side="left", padx=4)

        # 2. Notebook (Abas de Controle)
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=5)

        # Dados das Funcionalidades
        tabs_config = {
            "Expressões": {
                "subtopic": "expression",
                "columns": 3,
                "actions": [
                    "greetings", "in_love", "broken", "neutral", 
                    "pleased", "happy", "sad", "angry", 
                    "angry2", "surprised", "afraid", "speech_on_1", 
                    "speech_off_1", "speech_on_2", "speech_off_2"
                ]
            },
            "Movimentos": {
                "subtopic": "move",
                "columns": 3,
                "actions": [
                    "forward", "forward2", "backward", "backward2",
                    "left", "left_moon", "right", "right_moon",
                    "moonwalk", "moonwalk2", "dance1", "dance1_2",
                    "dance2", "dance2_2", "stomping_foot_r", "stomping_foot_l"
                ]
            },
            "Poses": {
                "subtopic": "pose",
                "columns": 2,
                "actions": [
                    "neutral", "left_foot1", "left_foot2",
                    "right_foot1", "right_foot2", "sad_foot_slow",
                    "sad_foot_fast", "tiptoe_foot"
                ]
            },
            "LEDs RGB": {
                "subtopic": "leds",
                "columns": 4,
                "actions": [
                    "red0", "red1", "red", "blue0", "blue1", "blue",
                    "green0", "green1", "green", "white0", "white1", "white",
                    "black", "pink0", "pink1", "pink",
                    "yellow0", "yellow1", "yellow", "rainbow",
                    "green_blue", "blue_green", "green_red", "red_green",
                    "green_yellow", "yellow_green", "blue_red", "red_blue",
                    "blue_yellow", "yellow_blue", "yellow_red", "red_yellow"
                ]
            }
        }

        for tab_name, config in tabs_config.items():
            tab_frame = ttk.Frame(notebook, padding=10)
            notebook.add(tab_frame, text=tab_name)
            self._populate_grid(tab_frame, config["subtopic"], config["actions"], config["columns"])

        # 3. Log de Comandos Rodapé
        log_frame = ttk.LabelFrame(self.root, text="Último Comando Enviado", padding=5)
        log_frame.pack(fill="x", padx=10, pady=5)
        self.log_lbl = ttk.Label(log_frame, text="Nenhum comando enviado ainda.", foreground="#444")
        self.log_lbl.pack(anchor="w")

    def _populate_grid(self, parent, subtopic, actions, max_cols):
        # Permite expansão equilibrada das colunas
        for c in range(max_cols):
            parent.columnconfigure(c, weight=1)

        for idx, action in enumerate(actions):
            r = idx // max_cols
            c = idx % max_cols
            btn = ttk.Button(
                parent,
                text=action,
                command=lambda act=action, sub=subtopic: self.publish_command(sub, act)
            )
            btn.grid(row=r, column=c, padx=3, pady=3, sticky="nsew")

    def toggle_connection(self):
        if not self.is_connected:
            broker = self.broker_entry.get().strip()
            try:
                port = int(self.port_entry.get().strip())
                self.client.connect_async(broker, port, 60)
                self.client.loop_start()
            except Exception as e:
                messagebox.showerror("Erro de Conexão", f"Falha ao conectar: {e}")
        else:
            self.client.disconnect()
            self.client.loop_stop()
            self.on_disconnect(None, None, 0)

    def on_connect(self, client, userdata, flags, rc, properties=None):
        self.is_connected = True
        self.status_lbl.config(text="Conectado", foreground="green")
        self.btn_connect.config(text="Desconectar")

    def on_disconnect(self, client, userdata, flags=None, rc=0, properties=None):
        self.is_connected = False
        self.status_lbl.config(text="Desconectado", foreground="red")
        self.btn_connect.config(text="Conectar")

    def publish_command(self, subtopic, message):
        base = self.base_topic_entry.get().strip().rstrip("/")
        full_topic = f"{base}/{subtopic}" if base else subtopic

        if self.is_connected:
            self.client.publish(full_topic, message)
            self.log_lbl.config(text=f"Tópico: [{full_topic}] | Mensagem: \"{message}\"", foreground="black")
        else:
            # Mostra aviso visual sem travar a interface
            self.log_lbl.config(text=f"[Offline] {full_topic} -> \"{message}\" (Conecte ao broker)", foreground="orange")

if __name__ == "__main__":
    root = tk.Tk()
    app = FredControlApp(root)
    root.mainloop()