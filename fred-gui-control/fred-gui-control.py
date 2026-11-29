import os
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageFont
import paho.mqtt.client as mqtt

# --- Configurações MQTT Padrão ---
DEFAULT_BROKER = "localhost"
DEFAULT_PORT = 1883
BASE_TOPIC = "fred"
ICONS_DIR = "icons"       # Pasta onde você vai salvar as imagens
ICON_SIZE = (60, 60)      # Tamanho fixo de 60x60 pixels para cada imagem

class FredControlApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FRED - Painel de Controle com Imagens")
        self.root.geometry("820x720")
        self.root.minsize(700, 600)

        # Cache de imagens para o Garbage Collector do Tkinter não descartar
        self.image_cache = {}

        # Configuração do Cliente MQTT
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.is_connected = False

        self._build_ui()

    def get_button_image(self, action_name):
        """
        Carrega a imagem de icons/<action_name>.png ou .jpg e redimensiona para 60x60.
        Se o arquivo não existir, gera um placeholder cinza de 60x60 com as iniciais.
        """
        extensions = [".png", ".jpg", ".jpeg", ".webp"]
        img_path = None

        for ext in extensions:
            candidate = os.path.join(ICONS_DIR, f"{action_name}{ext}")
            if os.path.exists(candidate):
                img_path = candidate
                break

        if img_path:
            try:
                pil_img = Image.open(img_path).convert("RGBA")
                pil_img = pil_img.resize(ICON_SIZE, Image.Resampling.LANCZOS)
                tk_img = ImageTk.PhotoImage(pil_img)
                self.image_cache[action_name] = tk_img
                return tk_img
            except Exception as e:
                print(f"Erro ao abrir {img_path}: {e}")

        # Placeholder visual de 60x60 quando a imagem ainda não foi adicionada
        placeholder = Image.new("RGBA", ICON_SIZE, color=(225, 230, 235, 255))
        draw = ImageDraw.Draw(placeholder)
        draw.rectangle([0, 0, ICON_SIZE[0] - 1, ICON_SIZE[1] - 1], outline=(180, 185, 190), width=1)
        
        # Pega até 3 iniciais ou letras do comando
        short_text = action_name[:3].upper()
        draw.text((ICON_SIZE[0] // 2, ICON_SIZE[1] // 2), short_text, fill=(100, 110, 120), anchor="mm")

        tk_img = ImageTk.PhotoImage(placeholder)
        self.image_cache[action_name] = tk_img
        return tk_img

    def _build_ui(self):
        # 1. Barra de Conexão Superior
        conn_frame = ttk.LabelFrame(self.root, text="Conexão MQTT", padding=8)
        conn_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(conn_frame, text="Broker:").pack(side="left", padx=2)
        self.broker_entry = ttk.Entry(conn_frame, width=15)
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

        # 2. Notebook (Abas de Categorias)
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=10, pady=5)

        # Dados das Funcionalidades
        tabs_config = {
            "Expressões": {
                "subtopic": "expression",
                "columns": 4,
                "actions": [
                    "greetings", "in_love", "broken", "neutral", 
                    "pleased", "happy", "sad", "angry", 
                    "angry2", "surprised", "afraid", "speech_on_1", 
                    "speech_off_1", "speech_on_2", "speech_off_2"
                ]
            },
            "Movimentos": {
                "subtopic": "move",
                "columns": 4,
                "actions": [
                    "forward", "forward2", "backward", "backward2",
                    "left", "left_moon", "right", "right_moon",
                    "moonwalk", "moonwalk2", "dance1", "dance1_2",
                    "dance2", "dance2_2", "stomping_foot_r", "stomping_foot_l"
                ]
            },
            "Poses": {
                "subtopic": "pose",
                "columns": 4,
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
            # Container com barra de rolagem para caber todos os botões confortavelmente
            tab_outer = ttk.Frame(notebook)
            notebook.add(tab_outer, text=tab_name)

            canvas = tk.Canvas(tab_outer, borderwidth=0, highlightthickness=0)
            scrollbar = ttk.Scrollbar(tab_outer, orient="vertical", command=canvas.yview)
            scrollable_frame = ttk.Frame(canvas, padding=8)

            scrollable_frame.bind(
                "<Configure>",
                lambda e, c=canvas: c.configure(scrollregion=c.bbox("all"))
            )
            canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)

            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            self._populate_grid(scrollable_frame, config["subtopic"], config["actions"], config["columns"])

        # 3. Log de Comandos no Rodapé
        log_frame = ttk.LabelFrame(self.root, text="Último Comando Enviado", padding=6)
        log_frame.pack(fill="x", padx=10, pady=5)
        self.log_lbl = ttk.Label(log_frame, text="Nenhum comando enviado ainda.", foreground="#555")
        self.log_lbl.pack(anchor="w")

    def _populate_grid(self, parent, subtopic, actions, max_cols):
        for c in range(max_cols):
            parent.columnconfigure(c, weight=1, minsize=140)

        for idx, action in enumerate(actions):
            r = idx // max_cols
            c = idx % max_cols

            img = self.get_button_image(action)

            # Botão com imagem em cima (compound="top") e texto abaixo
            btn = ttk.Button(
                parent,
                text=action,
                image=img,
                compound="top",
                command=lambda act=action, sub=subtopic: self.publish_command(sub, act)
            )
            btn.grid(row=r, column=c, padx=5, pady=5, sticky="nsew")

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
            self.log_lbl.config(text=f"[Offline] {full_topic} -> \"{message}\" (Conecte ao broker)", foreground="orange")

if __name__ == "__main__":
    # Garante que a pasta 'icons' existe
    os.makedirs(ICONS_DIR, exist_ok=True)

    root = tk.Tk()
    app = FredControlApp(root)
    root.mainloop()