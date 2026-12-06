import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
from datetime import datetime, timedelta
import sqlite3
import random
import csv
import os
import webbrowser
import tempfile
import math

# ============================================================================
# 🎨 ESTILO IoT INDUSTRIAL
# ============================================================================
class IoTStyle:
    BG_APP = '#050b14'
    BG_CARD = '#0a192f'
    BG_DARK = '#020c1b'
    BORDER_CYAN = '#00d4ff'
    BORDER_GREEN = '#00ff88'
    BORDER_RED = '#ff4757'
    TEXT_CYAN = '#00d4ff'
    TEXT_GREEN = '#00ff88'
    TEXT_RED = '#ff4757'
    TEXT_YELLOW = '#ffa502'
    TEXT_WHITE = '#ffffff'
    TEXT_DIM = '#8892b0'
    
    THRESHOLDS = {
        'vibracion': {'warning': 12.0, 'critical': 15.0, 'unit': 'mm/s²', 'min': 0, 'max': 20},
        'temperatura': {'warning': 45.0, 'critical': 55.0, 'unit': '°C', 'min': 0, 'max': 100},
        'presion': {'warning': 8.5, 'critical': 10.0, 'unit': 'bar', 'min': 0, 'max': 12},
        'humedad': {'warning': 75.0, 'critical': 85.0, 'unit': '%', 'min': 0, 'max': 100},
        'rotacion': {'warning': 1500.0, 'critical': 2000.0, 'unit': 'RPM', 'min': 0, 'max': 3000},
        'aceleracion': {'warning': 5.0, 'critical': 8.0, 'unit': 'm/s²', 'min': 0, 'max': 15},
        'empuje': {'warning': 500.0, 'critical': 800.0, 'unit': 'N', 'min': 0, 'max': 1000},
        'despiche_linea': {'warning': 5.0, 'critical': 8.0, 'unit': 'mm', 'min': 0, 'max': 15},
    }

# ============================================================================
# 📊 GRÁFICO ESTILO "DARK CYBERPUNK"
# ============================================================================
class SensorChart(tk.Canvas):
    def __init__(self, parent, title, unit, color, style=IoTStyle, initial_data=None):
        super().__init__(parent, bg='#0b1a30', highlightthickness=2, highlightbackground=color, width=280, height=180)
        self.title = title
        self.unit = unit
        self.color = color
        self.style = style
        self.data = deque(initial_data or [], maxlen=60)
        self._draw_chart()
        
    def _draw_chart(self):
        self.delete("all")
        w, h = self.winfo_width() if self.winfo_width() > 2 else 280, self.winfo_height() if self.winfo_height() > 2 else 180
        icon = self._get_icon()
        self.create_text(12, 14, text=f"{icon} {self.title}", fill="white", font=('Segoe UI', 9, 'bold'), anchor='w')
        self.create_text(w-8, 14, text=f"({self.unit})", fill="#556677", font=('Segoe UI', 8), anchor='e')
        max_val = self._get_rounded_max()
        for i in range(5):
            val = (max_val * i) / 4
            y = h - 30 - (i * (h - 55) / 4)
            self.create_line(40, y, w-10, y, fill='#1c3350', width=1)
            self.create_text(36, y, text=f"{val:.0f}", fill="#556677", font=('Segoe UI', 7), anchor='e')
        x_labels = [0, 15, 30, 45, 60]
        for xl in x_labels:
            x_pos = 40 + (xl / 60) * (w - 50)
            self.create_line(x_pos, h-30, x_pos, h-26, fill='#1c3350', width=1)
            self.create_text(x_pos, h-24, text=str(xl), fill="#556677", font=('Segoe UI', 7), anchor='n')
        if len(self.data) > 0:
            points = []
            for i, val in enumerate(self.data):
                x = 40 + (i / (len(self.data)-1 if len(self.data)>1 else 1)) * (w - 50)
                y = h - 30 - ((val / max_val) * (h - 55)) if max_val > 0 else h - 30
                points.append((x, y))
            if len(points) > 1:
                area_points = [(points[0][0], h-30)] + points + [(points[-1][0], h-30)]
                self.create_polygon(area_points, fill=self.color, outline='', stipple='gray25')
                self.create_line(points, fill=self.color, width=3, smooth=True)
                last_x, last_y = points[-1]
                self.create_oval(last_x-4, last_y-4, last_x+4, last_y+4, fill=self.color, outline='white', width=2)
            else:
                self.create_oval(points[0][0]-4, points[0][1]-4, points[0][0]+4, points[0][1]+4, fill=self.color, outline='white', width=2)

    def _get_icon(self):
        icons = {'Vibración': '⚡', 'Temperatura': '🌡️', 'Presión': '⚙️', 'Humedad': '💧', 'Rotación': '🔄', 'Aceleración': '🚀', 'Empuje': '📈', 'Despiche línea': '📏'}
        return icons.get(self.title, '📊')

    def _get_rounded_max(self):
        if not self.data: return 10
        m = max(self.data)
        if m == 0: return 10
        if m <= 5: return 5
        if m <= 10: return 10
        if m <= 20: return 20
        if m <= 50: return 50
        if m <= 100: return 100
        return (int(m/100) + 1) * 100

    def update_data(self, value):
        self.data.append(value)
        self._draw_chart()

# ============================================================================
# 📈 GRÁFICO DE EVENTOS EN TIEMPO REAL (NUEVO)
# ============================================================================
class EventTimelineChart(tk.Canvas):
    def __init__(self, parent, style=IoTStyle):
        super().__init__(parent, bg='#0b1a30', highlightthickness=2, highlightbackground=style.BORDER_CYAN, 
                        width=1200, height=200)
        self.style = style
        self.event_data = {
            'info': deque([0] * 50, maxlen=50),
            'warning': deque([0] * 50, maxlen=50),
            'critical': deque([0] * 50, maxlen=50),
            'total': deque([0] * 50, maxlen=50)
        }
        self.colors = {
            'info': '#00ff88',
            'warning': '#ffa502',
            'critical': '#ff4757',
            'total': '#00d4ff'
        }
        self._draw_chart()
    
    def _draw_chart(self):
        self.delete("all")
        w, h = self.winfo_width() if self.winfo_width() > 2 else 1200, self.winfo_height() if self.winfo_height() > 2 else 200
        
        # Título
        self.create_text(15, 12, text="📊 Registro de Eventos en Tiempo Real", 
                        fill=self.style.TEXT_CYAN, font=('Segoe UI', 10, 'bold'), anchor='w')
        
        # Líneas de grid horizontal
        max_events = max(max(self.event_data['total']) if self.event_data['total'] else 1, 10)
        for i in range(5):
            y = h - 35 - (i * (h - 55) / 4)
            self.create_line(50, y, w-10, y, fill='#1c3350', width=1)
            val = int((max_events * i) / 4)
            self.create_text(45, y, text=str(val), fill="#556677", font=('Segoe UI', 7), anchor='e')
        
        # Dibujar líneas de datos
        data_len = len(self.event_data['total'])
        if data_len > 1:
            for event_type in ['total', 'critical', 'warning', 'info']:
                points = []
                for i, val in enumerate(self.event_data[event_type]):
                    x = 50 + (i / (data_len - 1)) * (w - 70)
                    y = h - 35 - ((val / max_events) * (h - 55)) if max_events > 0 else h - 35
                    points.append((x, y))
                
                if len(points) > 1:
                    color = self.colors[event_type]
                    width = 3 if event_type == 'total' else 2
                    self.create_line(points, fill=color, width=width, smooth=True)
        
        # Leyenda
        legend_y = h - 18
        legend_items = [
            ("Total", self.colors['total']),
            ("Críticos", self.colors['critical']),
            ("Advertencias", self.colors['warning']),
            ("Info", self.colors['info'])
        ]
        x_offset = 50
        for label, color in legend_items:
            self.create_line(x_offset, legend_y, x_offset+20, legend_y, fill=color, width=2)
            self.create_text(x_offset+25, legend_y, text=label, fill="#8892b0", font=('Segoe UI', 7), anchor='w')
            x_offset += 90
        
        # Eje X - timestamps
        time_labels = [f"{i*2}s" for i in range(0, 26, 5)]
        for i, label in enumerate(time_labels):
            x_pos = 50 + (i / 5) * (w - 70)
            self.create_text(x_pos, h-8, text=label, fill="#556677", font=('Segoe UI', 7), anchor='n')
    
    def update_event(self, event_type):
        """Actualizar gráfico con nuevo evento"""
        for key in self.event_data:
            if key == event_type or key == 'total':
                current = list(self.event_data[key])
                if current:
                    current.append(current[-1] + 1 if key == event_type else 1)
                    self.event_data[key] = deque(current[-50:], maxlen=50)
        self._draw_chart()
    
    def reset_counts(self):
        """Resetear contadores (para cuando se limpian las alertas)"""
        for key in self.event_data:
            self.event_data[key] = deque([0] * 50, maxlen=50)
        self._draw_chart()

# ============================================================================
# 🎯 INDICADOR TIPO VELOCÍMETRO CON ESTADOS
# ============================================================================
class GaugeIndicator(tk.Frame):
    def __init__(self, parent, name, style=IoTStyle):
        super().__init__(parent, bg=style.BG_CARD, highlightbackground=style.BORDER_GREEN, highlightthickness=1, padx=8, pady=6)
        self.name = name
        self.style = style
        self.current_value = 0
        self.sensor_key = self._get_sensor_key()
        self.max_value = self.style.THRESHOLDS.get(self.sensor_key, {}).get('max', 100)
        self.warning_threshold = self.style.THRESHOLDS.get(self.sensor_key, {}).get('warning', 50)
        self.critical_threshold = self.style.THRESHOLDS.get(self.sensor_key, {}).get('critical', 75)
        self._build()
        
    def _build(self):
        self.canvas = tk.Canvas(self, bg=self.style.BG_CARD, width=80, height=75, highlightthickness=0)
        self.canvas.pack(pady=(0, 2))
        self.value_lbl = tk.Label(self, text="0.0", bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, font=('Segoe UI', 12, 'bold'))
        self.value_lbl.pack()
        tk.Label(self, text=self.name, bg=self.style.BG_CARD, fg=self.style.TEXT_WHITE, font=('Segoe UI', 7)).pack()
        self.status_lbl = tk.Label(self, text="• NORMAL", bg=self.style.BG_CARD, fg=self.style.TEXT_GREEN, font=('Segoe UI', 7, 'bold'))
        self.status_lbl.pack(pady=(2, 0))
        self._draw_gauge()
        
    def _draw_gauge(self):
        self.canvas.delete("all")
        cx, cy = 40, 40
        radius = 32
        if self.current_value >= self.critical_threshold: 
            needle_color = self.style.TEXT_RED
        elif self.current_value >= self.warning_threshold: 
            needle_color = self.style.TEXT_YELLOW
        else: 
            needle_color = self.style.TEXT_GREEN
        self.canvas.create_arc(cx-radius, cy-radius, cx+radius, cy+radius, start=135, extent=270, style=tk.ARC, outline='#1a2a4a', width=8)
        self.canvas.create_arc(cx-radius, cy-radius, cx+radius, cy+radius, start=135, extent=135, style=tk.ARC, outline='#00ff88', width=8)
        self.canvas.create_arc(cx-radius, cy-radius, cx+radius, cy+radius, start=270, extent=67.5, style=tk.ARC, outline='#ffa502', width=8)
        self.canvas.create_arc(cx-radius, cy-radius, cx+radius, cy+radius, start=337.5, extent=67.5, style=tk.ARC, outline='#ff4757', width=8)
        percentage = min(self.current_value / self.max_value, 1.0) if self.max_value > 0 else 0
        angle = 135 + (percentage * 270)
        needle_length = radius - 8
        rad = math.radians(angle)
        x2 = cx + needle_length * math.cos(rad)
        y2 = cy - needle_length * math.sin(rad)
        self.canvas.create_line(cx, cy, x2, y2, fill=needle_color, width=3, capstyle=tk.ROUND)
        self.canvas.create_oval(cx-4, cy-4, cx+4, cy+4, fill='white', outline=needle_color, width=2)
    
    def update_status(self, status, value):
        self.current_value = value
        if value >= self.critical_threshold:
            status_text, status_color, border_color = "• CRÍTICO", self.style.TEXT_RED, self.style.BORDER_RED
        elif value >= self.warning_threshold:
            status_text, status_color, border_color = "• ADVERTENCIA", self.style.TEXT_YELLOW, self.style.TEXT_YELLOW
        else:
            status_text, status_color, border_color = "• NORMAL", self.style.TEXT_GREEN, self.style.BORDER_GREEN
        self.value_lbl.config(text=f"{value:.1f}", fg=status_color)
        self.status_lbl.config(text=status_text, fg=status_color)
        self.config(highlightbackground=border_color)
        self._draw_gauge()
    
    def _get_sensor_key(self):
        mapping = {'Vibración': 'vibracion', 'Temperatura': 'temperatura', 'Presión': 'presion', 'Humedad': 'humedad', 'Rotación': 'rotacion', 'Aceleración': 'aceleracion', 'Empuje': 'empuje', 'Despiche línea': 'despiche_linea'}
        return mapping.get(self.name)

# ============================================================================
# 🏭 DASHBOARD IoT INDUSTRIAL
# ============================================================================
class IoTIndustrialDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Dashboard IoT Industrial - Monitoreo en Tiempo Real")
        self.root.geometry("1600x900")
        self.root.configure(bg=IoTStyle.BG_APP)
        self.style = IoTStyle
        self.is_running = True
        self.manual_mode = False
        self.data = {k: deque([random.uniform(20, 60) for _ in range(60)], maxlen=60) for k in self.style.THRESHOLDS}
        self.alerts = deque(maxlen=50)
        self.alert_counts = {'info': 0, 'warning': 0, 'critical': 0}
        self.active_user = None
        self._init_db()
        self._load_active_user()
        self._build_ui()
        self._start_loops()
    
    def _init_db(self):
        with sqlite3.connect("iot_industrial.db") as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, ts TEXT, vibracion REAL, temperatura REAL, presion REAL, humedad REAL, status TEXT)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS operators (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, apellido TEXT, email TEXT UNIQUE, rol TEXT, creado_en TEXT, activo INTEGER DEFAULT 1)""")
            for col, definition in [('creado_en', 'TEXT'), ('activo', 'INTEGER DEFAULT 1')]:
                try: conn.execute(f"ALTER TABLE operators ADD COLUMN {col} {definition}")
                except sqlite3.OperationalError: pass
            try:
                conn.execute("""INSERT OR IGNORE INTO operators (id, nombre, apellido, email, rol, creado_en, activo) VALUES (1, 'Gary', 'Pierre', 'gary@iot.com', 'Administrador', ?, 1)""", (datetime.now().strftime('%Y-%m-%d %H:%M:%S'),))
            except sqlite3.IntegrityError:
                pass
            conn.commit()
    
    def _load_active_user(self):
        try:
            with sqlite3.connect("iot_industrial.db") as conn:
                row = conn.execute("SELECT id, nombre, apellido, email, rol FROM operators WHERE activo = 1 LIMIT 1").fetchone()
                if row:
                    self.active_user = {
                        'id': row[0],
                        'nombre_completo': f"{row[1]} {row[2]}",
                        'email': row[3],
                        'rol': row[4]
                    }
                else:
                    self.active_user = {'id': 0, 'nombre_completo': 'Admin (Sin Usuario)', 'email': 'N/A', 'rol': 'Sistema'}
        except Exception as e:
            print(f"Error cargando usuario: {e}")
            self.active_user = {'id': 0, 'nombre_completo': 'Error DB', 'email': 'N/A', 'rol': 'N/A'}

    def _build_ui(self):
        # HEADER
        header = tk.Frame(self.root, bg=self.style.BG_APP)
        header.pack(fill=tk.X, padx=15, pady=10)
        tk.Label(header, text="Dashboard IoT Industrial - Monitoreo en Tiempo Real", 
                bg=self.style.BG_APP, fg=self.style.TEXT_CYAN, 
                font=('Segoe UI', 14, 'bold')).pack(side=tk.LEFT)
        user_data = self.active_user if self.active_user else {'nombre_completo': 'Cargando...', 'rol': '...', 'email': '...'}
        user_frame = tk.Frame(header, bg=self.style.BG_CARD, 
                            highlightbackground=self.style.BORDER_GREEN, 
                            highlightthickness=2, padx=15, pady=8)
        user_frame.pack(side=tk.RIGHT, padx=10)
        tk.Label(user_frame, text=f"👤 {user_data['nombre_completo']}", 
                bg=self.style.BG_CARD, fg=self.style.TEXT_GREEN, 
                font=('Segoe UI', 9, 'bold')).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(user_frame, text=f"• {user_data['rol']}", 
                bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=(0, 8))
        tk.Label(user_frame, text=f"| {user_data['email']}", 
                bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                font=('Segoe UI', 8)).pack(side=tk.LEFT)
        
        # ROW 1: KPIs (3 boxes left) + Gauges (8 circles right)
        row1_frame = tk.Frame(self.root, bg=self.style.BG_APP)
        row1_frame.pack(fill=tk.X, padx=15, pady=(0, 8))
        
        # Left side - 3 KPI cards
        kpi_left = tk.Frame(row1_frame, bg=self.style.BG_APP)
        kpi_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        kpi_data = [("📊 Total Sensores", "8", self.style.TEXT_CYAN, "Activos"), 
                    ("⚡ Eficiencia", "94%", self.style.TEXT_GREEN, "Óptima"), 
                    ("🔔 Alertas Activas", str(sum(self.alert_counts.values())), self.style.TEXT_YELLOW, "Requieren atención")]
        for title, value, color, subtitle in kpi_data:
            kpi_card = tk.Frame(kpi_left, bg=self.style.BG_CARD, highlightbackground=color, highlightthickness=2)
            kpi_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
            tk.Label(kpi_card, text=title, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 8)).pack(pady=(8, 0))
            tk.Label(kpi_card, text=value, bg=self.style.BG_CARD, fg=color, font=('Segoe UI', 20, 'bold')).pack()
            tk.Label(kpi_card, text=subtitle, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 7)).pack(pady=(0, 8))
        
        # Right side - 8 circular gauges
        gauges_frame = tk.Frame(row1_frame, bg=self.style.BG_APP)
        gauges_frame.pack(side=tk.RIGHT)
        self.sensor_indicators = {}
        sensor_order = [('vibracion', 'Vibración'), ('temperatura', 'Temperatura'), ('presion', 'Presión'), 
                       ('humedad', 'Humedad'), ('rotacion', 'Rotación'), ('aceleracion', 'Aceleración'), 
                       ('empuje', 'Empuje'), ('despiche_linea', 'Despiche línea')]
        for key, name in sensor_order:
            ind = GaugeIndicator(gauges_frame, name, self.style)
            ind.pack(side=tk.LEFT, padx=3)
            self.sensor_indicators[key] = ind
        
        # ROW 2: Additional metrics (8 boxes)
        row2_frame = tk.Frame(self.root, bg=self.style.BG_APP)
        row2_frame.pack(fill=tk.X, padx=15, pady=(0, 8))
        metrics_left = tk.Frame(row2_frame, bg=self.style.BG_APP)
        metrics_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        metrics_data = [("Lat", "<2s", self.style.TEXT_CYAN), ("PDR", ">95%", self.style.TEXT_GREEN), 
                       ("Upt", "98%", self.style.TEXT_GREEN), ("CPU", "45%", self.style.TEXT_YELLOW),
                       ("RAM", "62%", self.style.TEXT_CYAN), ("Net", "1Gbps", self.style.TEXT_GREEN),
                       ("Disk", "78%", self.style.TEXT_YELLOW), ("Temp", "42°C", self.style.TEXT_RED)]
        for title, value, color in metrics_data:
            card = tk.Frame(metrics_left, bg=self.style.BG_CARD, highlightbackground=self.style.BG_DARK, 
                          highlightthickness=1, width=110, height=60)
            card.pack(side=tk.LEFT, padx=(0, 10))
            card.pack_propagate(False)
            tk.Label(card, text=title, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 8)).pack(pady=(8, 0))
            tk.Label(card, text=value, bg=self.style.BG_CARD, fg=color, font=('Segoe UI', 16, 'bold')).pack()
        
        # BUTTON BAR
        btn_bar = tk.Frame(self.root, bg=self.style.BG_DARK, height=40)
        btn_bar.pack(fill=tk.X, padx=15, pady=(0, 8))
        btn_bar.pack_propagate(False)
        self.btn_start_stop = tk.Button(btn_bar, text="🔴 DETENER", bg=self.style.TEXT_RED, fg=self.style.TEXT_WHITE, 
                                       font=('Segoe UI', 8, 'bold'), relief=tk.FLAT, padx=15, cursor="hand2", 
                                       command=self._toggle_system)
        self.btn_start_stop.pack(side=tk.LEFT, padx=3)
        for txt, color, cmd in [("Config", self.style.TEXT_DIM, self._show_config), ("📄 Informe", self.style.TEXT_CYAN, self._show_report), 
                               ("CSV", self.style.TEXT_CYAN, self._export_csv), ("💾 BD", self.style.TEXT_DIM, self._show_database), 
                               ("RealTime", self.style.TEXT_GREEN, self._show_realtime)]:
            bg = self.style.BG_CARD if txt != "RealTime" else self.style.TEXT_GREEN
            fg = self.style.BG_APP if txt == "RealTime" else color
            tk.Button(btn_bar, text=txt, bg=bg, fg=fg, font=('Segoe UI', 8, 'bold'), relief=tk.FLAT, 
                     padx=12, cursor="hand2", command=cmd).pack(side=tk.LEFT, padx=3)
        
        new_buttons = [("🌐 Red/Métricos", self.style.TEXT_CYAN, self._show_network_metrics), 
                      ("📡 Sensores", self.style.TEXT_GREEN, self._show_sensor_status), 
                      ("🔔 Alertas", self.style.TEXT_YELLOW, self._show_alerts_summary), 
                      ("🎛️ Controles", self.style.TEXT_DIM, self._show_process_controls), 
                      ("📋 Eventos", self.style.TEXT_WHITE, self._show_events)]
        for txt, color, cmd in new_buttons:
            tk.Button(btn_bar, text=txt, bg=self.style.BG_CARD, fg=color, font=('Segoe UI', 8, 'bold'), 
                     relief=tk.FLAT, padx=12, cursor="hand2", command=cmd).pack(side=tk.LEFT, padx=3)
        
        tk.Button(btn_bar, text="👥 Usuarios", bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                 font=('Segoe UI', 8, 'bold'), relief=tk.FLAT, padx=12, cursor="hand2", 
                 command=self._show_user_manager).pack(side=tk.LEFT, padx=3)
        tk.Button(btn_bar, text="Limpiar", bg=self.style.TEXT_RED, fg=self.style.TEXT_WHITE, 
                 font=('Segoe UI', 8, 'bold'), relief=tk.FLAT, padx=15, cursor="hand2", 
                 command=self._clear_alerts).pack(side=tk.RIGHT, padx=3)
        
        # MAIN CONTENT AREA
        main = tk.Frame(self.root, bg=self.style.BG_APP)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 8))
        
        # LEFT: Charts grid (2 rows x 4 columns)
        charts_frame = tk.Frame(main, bg=self.style.BG_APP)
        charts_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.charts = {}
        chart_configs = [('vibracion', 'Vibración', 'mm/s²', self.style.BORDER_GREEN), 
                        ('temperatura', 'Temperatura', '°C', self.style.BORDER_CYAN), 
                        ('presion', 'Presión', 'bar', self.style.BORDER_RED), 
                        ('humedad', 'Humedad', '%', self.style.BORDER_GREEN), 
                        ('rotacion', 'Rotación', 'RPM', self.style.BORDER_CYAN), 
                        ('aceleracion', 'Aceleración', 'm/s²', self.style.TEXT_GREEN), 
                        ('empuje', 'Empuje', 'N', self.style.TEXT_RED), 
                        ('despiche_linea', 'Despiche línea', 'mm', self.style.TEXT_YELLOW)]
        for idx, (key, title, unit, color) in enumerate(chart_configs):
            row, col = idx // 4, idx % 4
            chart = SensorChart(charts_frame, title, unit, color, self.style, initial_data=list(self.data[key]))
            chart.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")
            self.charts[key] = chart
        for i in range(4): charts_frame.columnconfigure(i, weight=1)
        for i in range(2): charts_frame.rowconfigure(i, weight=1)
        
        # RIGHT PANEL
        right_panel = tk.Frame(main, bg=self.style.BG_APP, width=350)
        right_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        right_panel.pack_propagate(False)
        
        # Manual mode card
        manual_card = tk.Frame(right_panel, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=2)
        manual_card.pack(fill=tk.X, pady=(0, 8))
        tk.Label(manual_card, text="Modo Manual", bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                font=('Segoe UI', 10, 'bold')).pack(anchor='w', padx=10, pady=6)
        mode_frame = tk.Frame(manual_card, bg=self.style.BG_CARD)
        mode_frame.pack(fill=tk.X, padx=10, pady=4)
        self.auto_var = tk.BooleanVar(value=True)
        tk.Radiobutton(mode_frame, text="Auto", variable=self.auto_var, value=True, bg=self.style.BG_CARD, 
                      fg=self.style.TEXT_GREEN, selectcolor=self.style.BG_DARK, font=('Segoe UI', 8)).pack(side=tk.LEFT, padx=8)
        tk.Radiobutton(mode_frame, text="Manual", variable=self.auto_var, value=False, bg=self.style.BG_CARD, 
                      fg=self.style.TEXT_RED, selectcolor=self.style.BG_DARK, font=('Segoe UI', 8)).pack(side=tk.LEFT)
        inputs_frame = tk.Frame(manual_card, bg=self.style.BG_CARD)
        inputs_frame.pack(fill=tk.X, padx=10, pady=6)
        self.manual_entries = {}
        manual_inputs = [('vibracion', 'Vibr'), ('temperatura', 'Temp'), ('presion', 'Pres'), ('humedad', 'Humed'), 
                        ('rotacion', 'Rot'), ('aceleracion', 'Acel'), ('empuje', 'Emp'), ('despiche_linea', 'Desp')]
        for i, (key, label) in enumerate(manual_inputs):
            row, col = i // 2, (i % 2) * 2
            tk.Label(inputs_frame, text=f"{label}:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 8)).grid(row=row, column=col, sticky='w', pady=3, padx=3)
            entry = tk.Entry(inputs_frame, bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, 
                           highlightbackground=self.style.BORDER_CYAN, width=9, justify='center', font=('Segoe UI', 8))
            entry.insert(0, f"{self.data[key][-1]:.1f}" if self.data[key] else "0.0")
            entry.grid(row=row, column=col+1, padx=3, pady=3)
            self.manual_entries[key] = entry
        tk.Button(manual_card, text="✓ PROCESAR", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP, 
                 font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, pady=5, cursor="hand2", 
                 command=self._process_manual_data).pack(fill=tk.X, padx=10, pady=6)
        
        # Alerts card
        alerts_card = tk.Frame(right_panel, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=2)
        alerts_card.pack(fill=tk.BOTH, expand=True)
        tk.Label(alerts_card, text="📋 Alertas", bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                font=('Segoe UI', 10, 'bold')).pack(anchor='w', padx=10, pady=6)
        count_frame = tk.Frame(alerts_card, bg=self.style.BG_CARD)
        count_frame.pack(fill=tk.X, padx=10, pady=4)
        tk.Label(count_frame, text="Total:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                font=('Segoe UI', 8)).pack(side=tk.LEFT, padx=3)
        self.count_labels = {}
        for status, color in [('info', self.style.TEXT_GREEN), ('warning', self.style.TEXT_YELLOW), 
                             ('critical', self.style.TEXT_RED)]:
            lbl = tk.Label(count_frame, text="0", bg=color, fg=self.style.BG_APP, 
                          font=('Segoe UI', 8, 'bold'), width=4, relief=tk.FLAT)
            lbl.pack(side=tk.LEFT, padx=2)
            self.count_labels[status] = lbl
        self.alerts_text = tk.Text(alerts_card, bg=self.style.BG_DARK, fg=self.style.TEXT_DIM, 
                                  font=('Consolas', 7), bd=0, highlightthickness=0)
        self.alerts_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=6)
        self.alerts_text.config(state='disabled')
        
        # BOTTOM SECTION - Event Timeline Chart (GRÁFICO EN LUGAR DE TEXTO)
        bottom_frame = tk.Frame(self.root, bg=self.style.BG_APP)
        bottom_frame.pack(fill=tk.X, padx=15, pady=(8, 10))
        bottom_card = tk.Frame(bottom_frame, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=2)
        bottom_card.pack(fill=tk.BOTH, expand=True)
        self.event_chart = EventTimelineChart(bottom_card, self.style)
        self.event_chart.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    # ========================================================================
    # MÉTODOS DE VENTANAS Y REPORTES (sin cambios - se mantienen iguales)
    # ========================================================================
    
    def _show_network_metrics(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            tk.Label(main, text="🌐 Estado de Red y Métricos", bg=self.style.BG_APP, fg=self.style.TEXT_CYAN, 
                    font=('Segoe UI', 13, 'bold')).pack(anchor='w', pady=(0,15))
            status_frame = tk.Frame(main, bg=self.style.BG_APP)
            status_frame.pack(fill=tk.X, pady=10)
            network_metrics = [("📡 Latencia", f"{random.uniform(0.8, 1.9):.2f}ms", self.style.TEXT_GREEN), 
                             ("📦 PDR", f"{random.uniform(96.5, 99.8):.1f}%", self.style.TEXT_GREEN), 
                             ("🔄 Paquetes/s", f"{random.randint(120, 450)}/s", self.style.TEXT_CYAN), 
                             ("⚡ Ancho de Banda", f"{random.uniform(2.1, 8.5):.1f} Mbps", self.style.TEXT_YELLOW), 
                             ("🔗 Conexiones", "8/10 Activas", self.style.TEXT_GREEN), 
                             ("📶 Señal", "-42 dBm", self.style.TEXT_GREEN)]
            for title, value, color in network_metrics:
                card = tk.Frame(status_frame, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
                card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
                tk.Label(card, text=value, bg=self.style.BG_CARD, fg=color, font=('Segoe UI', 16, 'bold')).pack(pady=12)
                tk.Label(card, text=title, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 9)).pack(pady=(0,12))
            details_card = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            details_card.pack(fill=tk.BOTH, expand=True, pady=15)
            tk.Label(details_card, text="📊 Detalles de Conexión", bg=self.style.BG_CARD, fg=self.style.TEXT_WHITE, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,8))
            cols = ("Sensor", "IP", "Estado", "Último Ping", "Calidad")
            tree = ttk.Treeview(details_card, columns=cols, show="headings", height=8)
            for col in cols: tree.heading(col, text=col.upper()); tree.column(col, width=120 if col != "Sensor" else 140, anchor='center')
            tree.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
            sensors = ['Vibración', 'Temperatura', 'Presión', 'Humedad', 'Rotación', 'Aceleración', 'Empuje', 'Despiche']
            for s in sensors:
                tree.insert("", tk.END, values=(s, f"192.168.1.{random.randint(10,99)}", 
                              "🟢 Online" if random.random() > 0.1 else "🟡 Intermitente", 
                              f"{random.uniform(0.5, 3.2):.1f}ms", f"{random.randint(85, 100)}%"))
            style = ttk.Style()
            style.configure("Treeview", background=self.style.BG_CARD, foreground=self.style.TEXT_WHITE, 
                          fieldbackground=self.style.BG_CARD, rowheight=25)
            style.configure("Treeview.Heading", background=self.style.BG_DARK, foreground=self.style.TEXT_CYAN, 
                          font=('Segoe UI', 9, 'bold'))
            def refresh_network():
                for widget in main.winfo_children(): widget.destroy()
                content(parent)
            tk.Button(main, text="🔄 Actualizar Métricos", bg=self.style.TEXT_CYAN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 10, 'bold'), relief=tk.FLAT, padx=20, command=refresh_network).pack(pady=10)
        self._open_window("🌐 Red y Métricos de Comunicación", content, width=950, height=600)

    def _show_sensor_status(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            tk.Label(main, text="📡 Estado Detallado de Sensores", bg=self.style.BG_APP, fg=self.style.TEXT_GREEN, 
                    font=('Segoe UI', 13, 'bold')).pack(anchor='w', pady=(0,15))
            sensor_frame = tk.Frame(main, bg=self.style.BG_APP)
            sensor_frame.pack(fill=tk.BOTH, expand=True)
            sensors_config = [('vibracion', 'Vibración', '⚡', 'mm/s²'), ('temperatura', 'Temperatura', '🌡️', '°C'), 
                            ('presion', 'Presión', '⚙️', 'bar'), ('humedad', 'Humedad', '💧', '%'), 
                            ('rotacion', 'Rotación', '🔄', 'RPM'), ('aceleracion', 'Aceleración', '🚀', 'm/s²'), 
                            ('empuje', 'Empuje', '📈', 'N'), ('despiche_linea', 'Despiche línea', '📏', 'mm')]
            for idx, (key, name, icon, unit) in enumerate(sensors_config):
                row, col = idx // 2, idx % 2
                card = tk.Frame(sensor_frame, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=2)
                card.grid(row=row, column=col, padx=10, pady=8, sticky="nsew")
                current_val = self.data[key][-1] if self.data[key] else 0
                cfg = self.style.THRESHOLDS[key]
                if current_val >= cfg['critical']: status_color, status_text = self.style.TEXT_RED, "🔴 CRÍTICO"
                elif current_val >= cfg['warning']: status_color, status_text = self.style.TEXT_YELLOW, "🟡 ADVERTENCIA"
                else: status_color, status_text = self.style.TEXT_GREEN, "🟢 NORMAL"
                header = tk.Frame(card, bg=self.style.BG_DARK)
                header.pack(fill=tk.X)
                tk.Label(header, text=f"{icon} {name}", bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, 
                        font=('Segoe UI', 10, 'bold')).pack(pady=8)
                tk.Label(card, text=f"{current_val:.2f}", bg=self.style.BG_CARD, fg=status_color, 
                        font=('Segoe UI', 24, 'bold')).pack(pady=5)
                tk.Label(card, text=unit, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 9)).pack(pady=(0,8))
                tk.Label(card, text=status_text, bg=self.style.BG_CARD, fg=status_color, 
                        font=('Segoe UI', 8, 'bold')).pack(pady=(0,5))
                thresholds_frame = tk.Frame(card, bg=self.style.BG_CARD)
                thresholds_frame.pack(fill=tk.X, pady=5)
                tk.Label(thresholds_frame, text=f"⚠️ {cfg['warning']}", bg=self.style.BG_CARD, 
                        fg=self.style.TEXT_YELLOW, font=('Segoe UI', 7)).pack(side=tk.LEFT, padx=10)
                tk.Label(thresholds_frame, text=f"🚨 {cfg['critical']}", bg=self.style.BG_CARD, 
                        fg=self.style.TEXT_RED, font=('Segoe UI', 7)).pack(side=tk.RIGHT, padx=10)
                canvas = tk.Canvas(card, bg=self.style.BG_DARK, height=40, highlightthickness=0)
                canvas.pack(fill=tk.X, padx=10, pady=(0,10))
                data_points = list(self.data[key])[-30:]
                if len(data_points) > 1:
                    max_val = max(max(data_points), cfg['warning'])
                    w, h = 200, 40
                    points = [(5 + (i / (len(data_points)-1)) * (w - 10), h - 5 - ((v / max_val) * (h - 10))) 
                             for i, v in enumerate(data_points)]
                    if len(points) > 1: canvas.create_line(points, fill=status_color, width=1)
            for i in range(2): sensor_frame.columnconfigure(i, weight=1)
            for i in range(4): sensor_frame.rowconfigure(i, weight=1)
            def refresh_sensors():
                for widget in main.winfo_children(): widget.destroy()
                content(parent)
            tk.Button(main, text="🔄 Actualizar Estado", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 10, 'bold'), relief=tk.FLAT, padx=20, command=refresh_sensors).pack(pady=10)
        self._open_window("📡 Estado de Sensores", content, width=850, height=700)

    def _show_alerts_summary(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            tk.Label(main, text="🔔 Resumen de Alertas del Sistema", bg=self.style.BG_APP, fg=self.style.TEXT_YELLOW, 
                    font=('Segoe UI', 13, 'bold')).pack(anchor='w', pady=(0,15))
            summary_frame = tk.Frame(main, bg=self.style.BG_APP)
            summary_frame.pack(fill=tk.X, pady=10)
            total_alerts = sum(self.alert_counts.values())
            cards = [("📊 Total Alertas", str(total_alerts), self.style.TEXT_CYAN), 
                    ("ℹ️ Info", str(self.alert_counts['info']), self.style.TEXT_GREEN), 
                    ("⚠️ Advertencias", str(self.alert_counts['warning']), self.style.TEXT_YELLOW), 
                    ("🚨 Críticas", str(self.alert_counts['critical']), self.style.TEXT_RED)]
            for title, value, color in cards:
                card = tk.Frame(summary_frame, bg=self.style.BG_CARD, highlightbackground=color, highlightthickness=2)
                card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
                tk.Label(card, text=value, bg=self.style.BG_CARD, fg=color, font=('Segoe UI', 24, 'bold')).pack(pady=12)
                tk.Label(card, text=title, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 9)).pack(pady=(0,12))
            alerts_card = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            alerts_card.pack(fill=tk.BOTH, expand=True, pady=15)
            tk.Label(alerts_card, text="📈 Alertas por Sensor", bg=self.style.BG_CARD, fg=self.style.TEXT_WHITE, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,8))
            sensor_alerts = {}
            for key in self.style.THRESHOLDS:
                cfg = self.style.THRESHOLDS[key]
                vals = list(self.data[key])
                critical = sum(1 for v in vals if v >= cfg['critical'])
                warning = sum(1 for v in vals if cfg['warning'] <= v < cfg['critical'])
                sensor_alerts[key] = {'critical': critical, 'warning': warning, 'total': critical + warning}
            cols = ("Sensor", "⚠️ Advertencias", "🚨 Críticas", "Total", "Estado")
            tree = ttk.Treeview(alerts_card, columns=cols, show="headings", height=10)
            for col in cols: tree.heading(col, text=col); tree.column(col, width=100 if col != "Sensor" else 130, anchor='center')
            tree.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
            sensor_names = {'vibracion': 'Vibración', 'temperatura': 'Temperatura', 'presion': 'Presión', 
                          'humedad': 'Humedad', 'rotacion': 'Rotación', 'aceleracion': 'Aceleración', 
                          'empuje': 'Empuje', 'despiche_linea': 'Despiche línea'}
            for key, name in sensor_names.items():
                alerts = sensor_alerts[key]
                total = alerts['total']
                status, status_color = (("🔴 Requiere Atención", self.style.TEXT_RED) if total >= 5 else 
                                      ("🟡 Monitorear", self.style.TEXT_YELLOW) if total >= 2 else 
                                      ("🟢 Estable", self.style.TEXT_GREEN))
                tree.insert("", tk.END, values=(name, alerts['warning'], alerts['critical'], total, status))
            recent_frame = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            recent_frame.pack(fill=tk.X, pady=(15,0))
            tk.Label(recent_frame, text="🕐 Últimas 5 Alertas", bg=self.style.BG_CARD, fg=self.style.TEXT_WHITE, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,8))
            alerts_list = tk.Text(recent_frame, bg=self.style.BG_DARK, fg=self.style.TEXT_DIM, 
                                font=('Consolas', 8), bd=0, highlightthickness=0, height=6)
            alerts_list.pack(fill=tk.X, padx=15, pady=10)
            alerts_list.config(state='normal')
            recent = list(self.alerts)[-5:] if self.alerts else [("N/A", "info", "Sin alertas registradas")]
            colors = {'info': self.style.TEXT_GREEN, 'warning': self.style.TEXT_YELLOW, 'critical': self.style.TEXT_RED}
            icons = {'info': 'ℹ️', 'warning': '⚠️', 'critical': '🚨'}
            for ts, level, msg in reversed(recent):
                alerts_list.insert('end', f"[{ts}] {icons[level]} ", (level,))
                alerts_list.insert('end', f"{msg}\n")
                alerts_list.tag_configure(level, foreground=colors[level])
            alerts_list.config(state='disabled')
            btn_frame = tk.Frame(main, bg=self.style.BG_APP)
            btn_frame.pack(fill=tk.X, pady=15)
            tk.Button(btn_frame, text="📤 Exportar Alertas", bg=self.style.TEXT_CYAN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showinfo("Exportar", "Alertas exportadas a CSV")).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="🗑️ Limpiar Historial", bg=self.style.TEXT_RED, fg=self.style.TEXT_WHITE, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, command=self._clear_alerts).pack(side=tk.LEFT, padx=5)
        self._open_window("🔔 Resumen de Alertas", content, width=800, height=650)

    def _show_process_controls(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            tk.Label(main, text="🎛️ Controles de Proceso Industrial", bg=self.style.BG_APP, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 13, 'bold')).pack(anchor='w', pady=(0,15))
            controls_frame = tk.Frame(main, bg=self.style.BG_APP)
            controls_frame.pack(fill=tk.BOTH, expand=True)
            mode_card = tk.Frame(controls_frame, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            mode_card.pack(fill=tk.X, pady=(0,10))
            tk.Label(mode_card, text="⚙️ Modos de Operación", bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,5))
            mode_frame = tk.Frame(mode_card, bg=self.style.BG_CARD)
            mode_frame.pack(fill=tk.X, padx=15, pady=10)
            modes = [("🟢 Producción", True), ("🟡 Mantenimiento", False), ("🔴 Parada", False)]
            for text, active in modes:
                var = tk.StringVar(value="prod" if active else "maint")
                rb = tk.Radiobutton(mode_frame, text=text, variable=var, value=text, bg=self.style.BG_CARD, 
                                   fg=self.style.TEXT_GREEN if active else self.style.TEXT_DIM, 
                                   selectcolor=self.style.BG_DARK, font=('Segoe UI', 9), 
                                   indicatoron=False, width=18, relief=tk.FLAT)
                rb.pack(side=tk.LEFT, padx=5)
                if active: rb.config(bg=self.style.TEXT_GREEN, fg=self.style.BG_APP)
            setpoint_card = tk.Frame(controls_frame, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            setpoint_card.pack(fill=tk.X, pady=10)
            tk.Label(setpoint_card, text="🎯 Puntos de Consigna (Setpoints)", bg=self.style.BG_CARD, 
                    fg=self.style.TEXT_CYAN, font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,5))
            sp_frame = tk.Frame(setpoint_card, bg=self.style.BG_CARD)
            sp_frame.pack(fill=tk.X, padx=15, pady=10)
            setpoints = [('Temperatura', '45.0', '°C'), ('Presión', '7.5', 'bar'), ('Rotación', '1450', 'RPM'), ('Flujo', '120', 'L/min')]
            for i, (name, value, unit) in enumerate(setpoints):
                row, col = i // 2, (i % 2) * 3
                tk.Label(sp_frame, text=f"{name}:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                        font=('Segoe UI', 9)).grid(row=row, column=col, sticky='w', pady=5, padx=10)
                entry = tk.Entry(sp_frame, bg=self.style.BG_DARK, fg=self.style.TEXT_CYAN, 
                               highlightbackground=self.style.BORDER_CYAN, width=10, justify='center', font=('Segoe UI', 9))
                entry.insert(0, value)
                entry.grid(row=row, column=col+1, padx=5, pady=5)
                tk.Label(sp_frame, text=unit, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                        font=('Segoe UI', 8)).grid(row=row, column=col+2, sticky='w', padx=3)
            emergency_card = tk.Frame(controls_frame, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_RED, highlightthickness=2)
            emergency_card.pack(fill=tk.X, pady=10)
            tk.Label(emergency_card, text="🚨 Controles de Emergencia", bg=self.style.BG_CARD, fg=self.style.TEXT_RED, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,5))
            emerg_frame = tk.Frame(emergency_card, bg=self.style.BG_CARD)
            emerg_frame.pack(fill=tk.X, padx=15, pady=10)
            tk.Button(emerg_frame, text="⏸ PAUSAR PROCESO", bg=self.style.TEXT_YELLOW, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showwarning("Pausar", "¿Confirmar pausa del proceso?")).pack(side=tk.LEFT, padx=5)
            tk.Button(emerg_frame, text="🛑 PARADA EMERGENCIA", bg=self.style.TEXT_RED, fg=self.style.TEXT_WHITE, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showerror("EMERGENCIA", "¡PARADA DE EMERGENCIA ACTIVADA!")).pack(side=tk.LEFT, padx=5)
            tk.Button(emerg_frame, text="🔄 RESET ALARMAS", bg=self.style.TEXT_CYAN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showinfo("Reset", "Alarmas reiniciadas")).pack(side=tk.LEFT, padx=5)
            auto_card = tk.Frame(controls_frame, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            auto_card.pack(fill=tk.X, pady=(10,0))
            tk.Label(auto_card, text="🤖 Configuración de Automatización", bg=self.style.BG_CARD, 
                    fg=self.style.TEXT_CYAN, font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,5))
            auto_frame = tk.Frame(auto_card, bg=self.style.BG_CARD)
            auto_frame.pack(fill=tk.X, padx=15, pady=10)
            auto_settings = [("Auto-ajuste de parámetros", True), ("Notificaciones por email", False), 
                           ("Registro extendido de logs", True), ("Backup automático cada hora", True)]
            for i, (label, active) in enumerate(auto_settings):
                var = tk.BooleanVar(value=active)
                cb = tk.Checkbutton(auto_frame, text=label, variable=var, bg=self.style.BG_CARD, 
                                   fg=self.style.TEXT_GREEN if active else self.style.TEXT_DIM, 
                                   selectcolor=self.style.BG_DARK, font=('Segoe UI', 9), 
                                   activebackground=self.style.BG_CARD, activeforeground=self.style.TEXT_GREEN)
                cb.grid(row=i//2, column=i%2, sticky='w', pady=5, padx=10)
            tk.Button(main, text="💾 Aplicar Cambios", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 11, 'bold'), relief=tk.FLAT, padx=30, 
                     command=lambda: messagebox.showinfo("✅ Aplicado", "Configuración de controles actualizada")).pack(pady=20)
        self._open_window("🎛️ Controles de Proceso", content, width=750, height=750)

    def _show_events(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            tk.Label(main, text="📋 Registro de Eventos del Sistema", bg=self.style.BG_APP, fg=self.style.TEXT_WHITE, 
                    font=('Segoe UI', 13, 'bold')).pack(anchor='w', pady=(0,15))
            filter_frame = tk.Frame(main, bg=self.style.BG_APP)
            filter_frame.pack(fill=tk.X, pady=(0,10))
            tk.Label(filter_frame, text="Filtrar por:", bg=self.style.BG_APP, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).pack(side=tk.LEFT)
            filter_var = tk.StringVar(value="Todos")
            filter_combo = ttk.Combobox(filter_frame, textvariable=filter_var, state="readonly", width=15)
            filter_combo['values'] = ("Todos", "Info", "Advertencia", "Crítico", "Sistema", "Usuario")
            filter_combo.pack(side=tk.LEFT, padx=10)
            events_card = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            events_card.pack(fill=tk.BOTH, expand=True)
            cols = ("⏰ Timestamp", "📊 Nivel", "🔖 Tipo", "📝 Descripción", "👤 Usuario")
            tree = ttk.Treeview(events_card, columns=cols, show="headings", height=15)
            for col in cols:
                tree.heading(col, text=col)
                if col == "📝 Descripción": tree.column(col, width=300, anchor='w')
                elif col == "👤 Usuario": tree.column(col, width=100, anchor='center')
                else: tree.column(col, width=120, anchor='center')
            tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            sample_events = [(datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'ℹ️ Info', 'Sistema', 'Monitoreo iniciado', 'System'), 
                           (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), '⚠️ Advertencia', 'Sensor', 'Vibración >12.3 mm/s²', 'Auto'), 
                           (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), '🚨 Crítico', 'Sensor', 'Temperatura >55°C', 'Auto'), 
                           (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'ℹ️ Info', 'Usuario', 'Exportación CSV realizada', 'gary@iot.com'), 
                           (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'ℹ️ Info', 'Sistema', 'Backup automático completado', 'System'), 
                           (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), '⚠️ Advertencia', 'Red', 'Latencia elevada detectada', 'Auto'), 
                           (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'ℹ️ Info', 'Usuario', 'Cambio de setpoint: Temperatura', 'gary@iot.com'), 
                           (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), '🚨 Crítico', 'Proceso', 'Parada de emergencia activada', 'Auto')]
            for event in sample_events: tree.insert("", tk.END, values=event)
            style = ttk.Style()
            style.configure("Treeview", background=self.style.BG_CARD, foreground=self.style.TEXT_WHITE, 
                          fieldbackground=self.style.BG_CARD, rowheight=28)
            style.configure("Treeview.Heading", background=self.style.BG_DARK, foreground=self.style.TEXT_CYAN, 
                          font=('Segoe UI', 9, 'bold'))
            details_frame = tk.Frame(main, bg=self.style.BG_DARK, height=80)
            details_frame.pack(fill=tk.X, pady=(10,0))
            details_frame.pack_propagate(False)
            tk.Label(details_frame, text="📄 Detalles del Evento Seleccionado:", bg=self.style.BG_DARK, 
                    fg=self.style.TEXT_CYAN, font=('Segoe UI', 9, 'bold')).pack(anchor='w', padx=10, pady=(5,0))
            details_text = tk.Text(details_frame, bg=self.style.BG_DARK, fg=self.style.TEXT_DIM, 
                                 font=('Consolas', 8), bd=0, highlightthickness=0, height=3)
            details_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
            details_text.insert('end', "Seleccione un evento para ver sus detalles completos...")
            details_text.config(state='disabled')
            def on_select(event):
                selected = tree.selection()
                if selected:
                    item = tree.item(selected[0])
                    details_text.config(state='normal')
                    details_text.delete('1.0', 'end')
                    details_text.insert('end', f"Timestamp: {item['values'][0]}\n")
                    details_text.insert('end', f"Nivel: {item['values'][1]} | Tipo: {item['values'][2]}\n")
                    details_text.insert('end', f"Descripción: {item['values'][3]}\nUsuario: {item['values'][4]}")
                    details_text.config(state='disabled')
            tree.bind("<<TreeviewSelect>>", on_select)
            btn_frame = tk.Frame(main, bg=self.style.BG_APP)
            btn_frame.pack(fill=tk.X, pady=15)
            tk.Button(btn_frame, text="🔄 Actualizar", bg=self.style.TEXT_CYAN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showinfo("Actualizar", "Eventos actualizados")).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="📤 Exportar Logs", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showinfo("Exportar", "Logs exportados a events_log.txt")).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="🔍 Buscar", bg=self.style.TEXT_DIM, fg=self.style.TEXT_WHITE, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showinfo("Búsqueda", "Función de búsqueda disponible")).pack(side=tk.LEFT, padx=5)
        self._open_window("📋 Eventos del Sistema", content, width=1000, height=700)

    def _show_user_manager(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            tk.Label(main, text="👥 Gestión de Usuarios y Roles", bg=self.style.BG_APP, fg=self.style.TEXT_CYAN, 
                    font=('Segoe UI', 13, 'bold')).pack(anchor='w', pady=(0,15))
            form_card = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            form_card.pack(fill=tk.X, pady=(0,15))
            tk.Label(form_card, text="➕ Crear Nuevo Usuario", bg=self.style.BG_CARD, fg=self.style.TEXT_GREEN, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,8))
            form_frame = tk.Frame(form_card, bg=self.style.BG_CARD)
            form_frame.pack(fill=tk.X, padx=15, pady=10)
            row1 = tk.Frame(form_frame, bg=self.style.BG_CARD)
            row1.pack(fill=tk.X, pady=3)
            tk.Label(row1, text="Nombre*:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=(0,5))
            entry_nombre = tk.Entry(row1, bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, 
                                   highlightbackground=self.style.BORDER_CYAN, width=25, font=('Segoe UI', 9))
            entry_nombre.pack(side=tk.LEFT, padx=5)
            tk.Label(row1, text="Apellido*:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=(15,5))
            entry_apellido = tk.Entry(row1, bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, 
                                     highlightbackground=self.style.BORDER_CYAN, width=25, font=('Segoe UI', 9))
            entry_apellido.pack(side=tk.LEFT, padx=5)
            row2 = tk.Frame(form_frame, bg=self.style.BG_CARD)
            row2.pack(fill=tk.X, pady=3)
            tk.Label(row2, text="Email*:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=(0,5))
            entry_email = tk.Entry(row2, bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, 
                                  highlightbackground=self.style.BORDER_CYAN, width=55, font=('Segoe UI', 9))
            entry_email.pack(side=tk.LEFT, padx=5)
            row3 = tk.Frame(form_frame, bg=self.style.BG_CARD)
            row3.pack(fill=tk.X, pady=8)
            tk.Label(row3, text="Rol*:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=(0,5))
            roles_disponibles = ["Operador", "Administrador", "Técnico sistema", "Especialista", "Monitor Evaluador", "Operador de entrada"]
            var_rol = tk.StringVar(value=roles_disponibles[0])
            combo_rol = ttk.Combobox(row3, textvariable=var_rol, values=roles_disponibles, state="readonly", 
                                    width=22, font=('Segoe UI', 9))
            combo_rol.pack(side=tk.LEFT, padx=5)
            row4 = tk.Frame(form_frame, bg=self.style.BG_CARD)
            row4.pack(fill=tk.X, pady=3)
            tk.Label(row4, text="Contraseña:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=(0,5))
            entry_password = tk.Entry(row4, bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, 
                                     highlightbackground=self.style.BORDER_CYAN, width=25, font=('Segoe UI', 9), show="•")
            entry_password.pack(side=tk.LEFT, padx=5)
            tk.Label(row4, text="(Opcional)", bg=self.style.BG_CARD, fg=self.style.TEXT_YELLOW, 
                    font=('Segoe UI', 8)).pack(side=tk.LEFT, padx=5)
            def save_user():
                nombre, apellido, email, rol = entry_nombre.get().strip(), entry_apellido.get().strip(), entry_email.get().strip(), var_rol.get()
                if not nombre or not apellido: messagebox.showwarning("⚠️ Campos requeridos", "Nombre y Apellido son obligatorios."); return
                if not email or '@' not in email: messagebox.showwarning("⚠️ Email inválido", "Por favor ingrese un email válido."); return
                try:
                    with sqlite3.connect("iot_industrial.db") as conn:
                        conn.execute("INSERT INTO operators (nombre, apellido, email, rol, creado_en, activo) VALUES (?, ?, ?, ?, ?, 1)", 
                                   (nombre, apellido, email, rol, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                        conn.commit()
                    entry_nombre.delete(0, tk.END); entry_apellido.delete(0, tk.END); entry_email.delete(0, tk.END); 
                    entry_password.delete(0, tk.END); var_rol.set(roles_disponibles[0])
                    messagebox.showinfo("✅ Usuario Creado", f"Usuario {nombre} {apellido}\nRol: {rol}\nEmail: {email}")
                    _refresh_users_list()
                except sqlite3.IntegrityError: messagebox.showerror("❌ Error", f"El email '{email}' ya está registrado.")
                except Exception as e: messagebox.showerror("❌ Error", f"No se pudo crear el usuario:\n{str(e)}")
            tk.Button(form_card, text="💾 Crear Usuario", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 10, 'bold'), relief=tk.FLAT, padx=25, pady=5, command=save_user).pack(pady=10)
            list_card = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            list_card.pack(fill=tk.BOTH, expand=True)
            tk.Label(list_card, text="📋 Usuarios Registrados", bg=self.style.BG_CARD, fg=self.style.TEXT_WHITE, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,8))
            cols = ("ID", "Nombre", "Apellido", "Email", "Rol", "Creado", "Estado")
            tree = ttk.Treeview(list_card, columns=cols, show="headings", height=10)
            for col in cols:
                tree.heading(col, text=col.upper())
                if col == "Email": tree.column(col, width=180, anchor='w')
                elif col == "Rol": tree.column(col, width=130, anchor='center')
                elif col == "Creado": tree.column(col, width=140, anchor='center')
                elif col == "Estado": tree.column(col, width=70, anchor='center')
                else: tree.column(col, width=60, anchor='center')
            tree.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
            style = ttk.Style()
            style.configure("Treeview", background=self.style.BG_CARD, foreground=self.style.TEXT_WHITE, 
                          fieldbackground=self.style.BG_CARD, rowheight=28)
            style.configure("Treeview.Heading", background=self.style.BG_DARK, foreground=self.style.TEXT_CYAN, 
                          font=('Segoe UI', 9, 'bold'))
            role_colors = {'Administrador': self.style.TEXT_RED, 'Especialista': self.style.TEXT_CYAN, 
                          'Técnico sistema': self.style.TEXT_YELLOW, 'Monitor Evaluador': self.style.TEXT_GREEN, 
                          'Operador': self.style.TEXT_GREEN, 'Operador de entrada': self.style.TEXT_DIM}
            def _refresh_users_list():
                for item in tree.get_children(): tree.delete(item)
                try:
                    with sqlite3.connect("iot_industrial.db") as conn:
                        users = conn.execute("SELECT id, nombre, apellido, email, rol, creado_en, activo FROM operators ORDER BY id DESC").fetchall()
                    for user in users:
                        uid, nombre, apellido, email, rol, creado, activo = user
                        estado = "🟢 Activo" if activo else "🔴 Inactivo"
                        values = (uid, nombre, apellido, email, rol, creado, estado)
                        item_id = tree.insert("", tk.END, values=values)
                        if rol in role_colors:
                            tree.item(item_id, tags=(rol,))
                            tree.tag_configure(rol, foreground=role_colors[rol])
                except Exception as e: messagebox.showerror("Error", f"No se pudieron cargar los usuarios:\n{str(e)}")
            _refresh_users_list()
            btn_frame = tk.Frame(main, bg=self.style.BG_APP)
            btn_frame.pack(fill=tk.X, pady=15)
            def _toggle_user_status():
                selected = tree.selection()
                if not selected: messagebox.showwarning("Seleccionar", "Seleccione un usuario para modificar."); return
                item = tree.item(selected[0])
                uid, current_status = item['values'][0], item['values'][6]
                new_status = 0 if "Activo" in current_status else 1
                status_text = "inactivar" if new_status == 0 else "activar"
                if messagebox.askyesno("Confirmar", f"¿Desea {status_text} este usuario?"):
                    with sqlite3.connect("iot_industrial.db") as conn:
                        conn.execute("UPDATE operators SET activo = ? WHERE id = ?", (new_status, uid))
                        conn.commit()
                    _refresh_users_list()
                    messagebox.showinfo("✅ Actualizado", f"Usuario {status_text} correctamente.")
            def _delete_user():
                selected = tree.selection()
                if not selected: messagebox.showwarning("Seleccionar", "Seleccione un usuario para eliminar."); return
                item = tree.item(selected[0])
                uid, nombre = item['values'][0], f"{item['values'][1]} {item['values'][2]}"
                if uid == 1: messagebox.showwarning("No permitido", "No se puede eliminar el usuario administrador principal."); return
                if messagebox.askyesno("⚠️ Confirmar Eliminación", f"¿Está seguro de eliminar permanentemente a:\n{nombre}?"):
                    with sqlite3.connect("iot_industrial.db") as conn:
                        conn.execute("DELETE FROM operators WHERE id = ?", (uid,))
                        conn.commit()
                    _refresh_users_list()
                    messagebox.showinfo("✅ Eliminado", f"Usuario {nombre} eliminado correctamente.")
            tk.Button(btn_frame, text="🔄 Actualizar Lista", bg=self.style.TEXT_CYAN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, command=_refresh_users_list).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="🔘 Activar/Desactivar", bg=self.style.TEXT_YELLOW, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, command=_toggle_user_status).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="🗑️ Eliminar Usuario", bg=self.style.TEXT_RED, fg=self.style.TEXT_WHITE, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, command=_delete_user).pack(side=tk.LEFT, padx=5)
            legend_frame = tk.Frame(main, bg=self.style.BG_APP)
            legend_frame.pack(fill=tk.X, pady=(10,0))
            tk.Label(legend_frame, text="Leyenda de Roles: ", bg=self.style.BG_APP, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 8)).pack(side=tk.LEFT)
            for rol, color in role_colors.items():
                tk.Label(legend_frame, text=f"● {rol}", bg=self.style.BG_APP, fg=color, 
                        font=('Segoe UI', 8)).pack(side=tk.LEFT, padx=8)
        self._open_window("👥 Gestión de Usuarios", content, width=950, height=700)

    def _show_config(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            user_card = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            user_card.pack(fill=tk.X, pady=(0, 20))
            tk.Label(user_card, text="👤 Usuario Activo - Información", bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(15,10))
            form_frame = tk.Frame(user_card, bg=self.style.BG_CARD)
            form_frame.pack(fill=tk.X, padx=15, pady=5)
            tk.Label(form_frame, text="Apellido:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).grid(row=0, column=0, sticky='w', pady=5)
            entry_apellido = tk.Entry(form_frame, bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, width=20)
            entry_apellido.grid(row=0, column=1, padx=10, pady=5)
            tk.Label(form_frame, text="Nombre:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).grid(row=0, column=2, sticky='w', pady=5)
            entry_nombre = tk.Entry(form_frame, bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, width=20)
            entry_nombre.grid(row=0, column=3, padx=10, pady=5)
            tk.Label(form_frame, text="Email:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).grid(row=1, column=0, sticky='w', pady=5)
            entry_email = tk.Entry(form_frame, bg=self.style.BG_DARK, fg=self.style.TEXT_WHITE, width=40)
            entry_email.grid(row=1, column=1, columnspan=2, padx=10, pady=5)
            tk.Label(form_frame, text="Función:", bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, 
                    font=('Segoe UI', 9)).grid(row=1, column=3, sticky='w', pady=5)
            all_roles = ["Operador", "Administrador", "Técnico sistema", "Especialista", "Monitor Evaluador", "Operador de entrada", "Usuario normal"]
            var_rol = tk.StringVar()
            combo_rol = ttk.Combobox(form_frame, textvariable=var_rol, values=all_roles, state="readonly", width=20)
            combo_rol.grid(row=1, column=4, padx=10, pady=5)
            active_user_id = None
            try:
                with sqlite3.connect("iot_industrial.db") as conn:
                    row = conn.execute("SELECT id, nombre, apellido, email, rol FROM operators WHERE activo = 1 LIMIT 1").fetchone()
                    if row:
                        active_user_id = row[0]
                        entry_nombre.delete(0, tk.END); entry_nombre.insert(0, row[1])
                        entry_apellido.delete(0, tk.END); entry_apellido.insert(0, row[2])
                        entry_email.delete(0, tk.END); entry_email.insert(0, row[3])
                        var_rol.set(row[4] if row[4] in all_roles else "Operador")
                    else:
                        messagebox.showwarning("Atención", "No hay ningún usuario marcado como activo.")
            except Exception as e:
                messagebox.showerror("Error BD", f"No se pudo cargar el usuario activo:\n{e}")
            def save_user():
                if active_user_id is None:
                    messagebox.showwarning("Error", "No hay usuario activo para guardar cambios.")
                    return
                nombre, apellido, email, rol = entry_nombre.get().strip(), entry_apellido.get().strip(), entry_email.get().strip(), var_rol.get()
                if not nombre or not apellido:
                    messagebox.showwarning("Atención", "Nombre y Apellido son obligatorios.")
                    return
                try:
                    with sqlite3.connect("iot_industrial.db") as conn:
                        conn.execute("UPDATE operators SET nombre=?, apellido=?, email=?, rol=? WHERE id=?", 
                                   (nombre, apellido, email, rol, active_user_id))
                        conn.commit()
                    self._load_active_user()
                    self._refresh_user_display()
                    messagebox.showinfo("✅ Guardado", f"Datos de {nombre} {apellido} actualizados correctamente.")
                except Exception as e:
                    messagebox.showerror("Error", f"No se pudo guardar: {e}")
            tk.Button(user_card, text="💾 Guardar Cambios", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=20, command=save_user).pack(pady=15)
            configs = [("🔧 Parámetros del Sistema", [("Umbral Vibración Alerta", f"{self.style.THRESHOLDS['vibracion']['warning']} mm/s²"), 
                                                   ("Umbral Vibración Crítico", f"{self.style.THRESHOLDS['vibracion']['critical']} mm/s²"), 
                                                   ("Umbral Temperatura Alerta", f"{self.style.THRESHOLDS['temperatura']['warning']} °C"), 
                                                   ("Umbral Presión Crítico", f"{self.style.THRESHOLDS['presion']['critical']} bar")]), 
                      ("📡 Configuración de Red", [("Latencia Máxima", "<2s"), ("PDR Mínimo", ">95%"), 
                                                 ("Intervalo Muestreo", "1000ms"), ("Timeout Conexión", "30s")]), 
                      ("💾 Base de Datos", [("Archivo", "iot_industrial.db"), ("Auto-guardado", "Activado"), 
                                          ("Retención", "90 días"), ("Compresión", "Activada")])]
            for title, items in configs:
                card = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
                card.pack(fill=tk.X, pady=10)
                tk.Label(card, text=title, bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                        font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,5))
                for label, value in items:
                    f = tk.Frame(card, bg=self.style.BG_CARD); f.pack(fill=tk.X, padx=15, pady=3)
                    tk.Label(f, text=label, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 9)).pack(side=tk.LEFT)
                    tk.Label(f, text=value, bg=self.style.BG_CARD, fg=self.style.TEXT_GREEN, 
                            font=('Segoe UI', 9, 'bold')).pack(side=tk.RIGHT)
            tk.Button(main, text="💾 Guardar Configuración General", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 10, 'bold'), relief=tk.FLAT, padx=30, 
                     command=lambda: messagebox.showinfo("✅ Configuración", "Configuración general guardada")).pack(pady=20)
        self._open_window("⚙️ Configuración del Sistema", content)

    def _refresh_user_display(self):
        header = self.root.winfo_children()[0]
        for child in header.winfo_children():
            if isinstance(child, tk.Frame) and len(child.winfo_children()) > 0:
                child.destroy()
        if self.active_user:
            user_frame = tk.Frame(header, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_GREEN, 
                                highlightthickness=2, padx=15, pady=8)
            user_frame.pack(side=tk.RIGHT, padx=10)
            tk.Label(user_frame, text=f"👤 {self.active_user['nombre_completo']}", bg=self.style.BG_CARD, 
                    fg=self.style.TEXT_GREEN, font=('Segoe UI', 9, 'bold')).pack(side=tk.LEFT, padx=(0, 8))
            tk.Label(user_frame, text=f"• {self.active_user['rol']}", bg=self.style.BG_CARD, 
                    fg=self.style.TEXT_CYAN, font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=(0, 8))
            tk.Label(user_frame, text=f"| {self.active_user['email']}", bg=self.style.BG_CARD, 
                    fg=self.style.TEXT_DIM, font=('Segoe UI', 8)).pack(side=tk.LEFT)

    def _open_window(self, title, content_func, width=900, height=650):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry(f"{width}x{height}")
        win.configure(bg=self.style.BG_APP)
        win.resizable(True, True)
        hdr = tk.Frame(win, bg=self.style.BG_CARD, height=50)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)
        tk.Label(hdr, text=title, bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                font=('Segoe UI', 14, 'bold')).pack(side=tk.LEFT, padx=20)
        tk.Button(hdr, text="✕ Cerrar", bg=self.style.TEXT_RED, fg=self.style.TEXT_WHITE, relief=tk.FLAT, 
                 padx=15, cursor="hand2", command=win.destroy).pack(side=tk.RIGHT, padx=15)
        content_func(win)
    
    def _generate_html_report(self):
        try:
            with sqlite3.connect("iot_industrial.db") as conn:
                operator_data = conn.execute("SELECT nombre, apellido, email, rol FROM operators WHERE activo = 1 LIMIT 1").fetchone()
                if operator_data:
                    operator_fullname = f"{operator_data[0]} {operator_data[1]}"
                    operator_role = operator_data[3]
                    operator_email = operator_data[2]
                else:
                    operator_fullname = "Usuario No Definido"
                    operator_role = "N/A"
                    operator_email = "N/A"
            
            info_count = sum(1 for a in self.alerts if a[1] == 'info')
            warning_count = sum(1 for a in self.alerts if a[1] == 'warning')
            critical_count = sum(1 for a in self.alerts if a[1] == 'critical')
            total_events = len(self.alerts) if self.alerts else 4
            
            datasets = {k: list(self.data[k])[-60:] for k in self.data}
            
            causes = []
            for key, name in [('vibracion', 'Vibración'), ('temperatura', 'Temperatura'), ('presion', 'Presión'), 
                            ('rotacion', 'Rotación'), ('aceleracion', 'Aceleración'), ('empuje', 'Empuje'), 
                            ('despiche_linea', 'Despiche línea')]:
                vals = datasets[key]
                cfg = self.style.THRESHOLDS[key]
                total_alerts_sensor = sum(1 for v in vals if v >= cfg['warning'])
                if total_alerts_sensor > 0: 
                    causes.append((name, total_alerts_sensor))
            
            causes.sort(key=lambda x: x[1], reverse=True)
            top_causes = causes[:3] if len(causes) >= 3 else causes + [('N/A', 0)] * (3 - len(causes))
            total_cause_alerts = sum(c[1] for c in top_causes) or 1
            
            alert_rows = self._generate_alert_rows(list(self.alerts)[-10:] if self.alerts else 
                                                 [(datetime.now().strftime('%H:%M:%S'), 'info', 'Monitoreo iniciado')])
            causes_html = self._generate_causes_html(top_causes, total_cause_alerts)
            
            sensor_data = {
                'vibracion': ','.join([f"{v:.1f}" for v in datasets['vibracion'][-20:]]),
                'temperatura': ','.join([f"{v:.1f}" for v in datasets['temperatura'][-20:]]),
                'presion': ','.join([f"{v:.1f}" for v in datasets['presion'][-20:]]),
                'humedad': ','.join([f"{v:.1f}" for v in datasets['humedad'][-20:]]),
                'rotacion': ','.join([f"{v:.1f}" for v in datasets['rotacion'][-20:]]),
                'aceleracion': ','.join([f"{v:.1f}" for v in datasets['aceleracion'][-20:]]),
                'empuje': ','.join([f"{v:.1f}" for v in datasets['empuje'][-20:]]),
                'despiche_linea': ','.join([f"{v:.1f}" for v in datasets['despiche_linea'][-20:]])
            }
            
            now = datetime.now()
            time_labels = [(now - timedelta(minutes=19-i)).strftime('%H:%M:%S') for i in range(20)]
            time_labels_str = ','.join([f'"{t}"' for t in time_labels])
            
            html_template = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Informe IoT Industrial</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: #0a192f;
            color: #e2e8f0;
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        
        .header {{
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            border-radius: 12px;
            padding: 20px 30px;
            margin-bottom: 20px;
            border: 1px solid #00d4ff;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 15px;
        }}
        
        .header-title h1 {{
            color: #00d4ff;
            font-size: 24px;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .header-subtitle {{
            color: #94a3b8;
            font-size: 13px;
            margin-bottom: 4px;
        }}
        
        .header-records {{
            color: #64748b;
            font-size: 12px;
        }}
        
        .user-badge {{
            background: rgba(0, 255, 136, 0.1);
            border: 1px solid #00ff88;
            border-radius: 8px;
            padding: 8px 16px;
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 14px;
        }}
        
        .user-badge .name {{
            color: #00ff88;
            font-weight: 600;
        }}
        
        .user-badge .role {{
            color: #94a3b8;
        }}
        
        .header-actions {{
            display: flex;
            gap: 10px;
        }}
        
        .btn {{
            padding: 10px 20px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            font-size: 13px;
            transition: all 0.3s;
            display: inline-flex;
            align-items: center;
            gap: 6px;
        }}
        
        .btn-export {{
            background: linear-gradient(135deg, #00d4ff 0%, #0099cc 100%);
            color: #0f172a;
        }}
        
        .btn-home {{
            background: rgba(148, 163, 184, 0.2);
            color: #e2e8f0;
        }}
        
        .btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
        }}
        
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
            margin-bottom: 20px;
        }}
        
        .metric-card {{
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            border-radius: 12px;
            padding: 20px;
            border-left: 4px solid;
            position: relative;
            overflow: hidden;
        }}
        
        .metric-card::before {{
            content: '';
            position: absolute;
            top: 0;
            right: 0;
            width: 60px;
            height: 60px;
            background: radial-gradient(circle, rgba(255,255,255,0.05) 0%, transparent 70%);
            border-radius: 50%;
        }}
        
        .metric-card.total {{ border-left-color: #00d4ff; }}
        .metric-card.info {{ border-left-color: #00ff88; }}
        .metric-card.warning {{ border-left-color: #ffa502; }}
        .metric-card.critical {{ border-left-color: #ff4757; }}
        
        .metric-icon {{
            font-size: 24px;
            margin-bottom: 10px;
            opacity: 0.8;
        }}
        
        .metric-value {{
            font-size: 42px;
            font-weight: 700;
            margin-bottom: 5px;
            line-height: 1;
        }}
        
        .metric-label {{
            color: #94a3b8;
            font-size: 13px;
        }}
        
        .metric-card.total .metric-value {{ color: #00d4ff; }}
        .metric-card.info .metric-value {{ color: #00ff88; }}
        .metric-card.warning .metric-value {{ color: #ffa502; }}
        .metric-card.critical .metric-value {{ color: #ff4757; }}
        
        .charts-section {{
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 15px;
            margin-bottom: 20px;
        }}
        
        .chart-card {{
            background: #0f172a;
            border-radius: 12px;
            padding: 20px;
            border: 1px solid rgba(0, 212, 255, 0.2);
        }}
        
        .chart-title {{
            color: #f8fafc;
            font-size: 14px;
            font-weight: 600;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        
        .chart-container {{
            position: relative;
            height: 300px;
        }}
        
        .alerts-section {{
            background: #0f172a;
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 20px;
            border: 1px solid rgba(0, 212, 255, 0.2);
        }}
        
        .section-title {{
            color: #ffa502;
            font-size: 14px;
            font-weight: 600;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        
        .alerts-table {{
            width: 100%;
            border-collapse: collapse;
        }}
        
        .alerts-table thead {{
            background: #0a1525;
        }}
        
        .alerts-table th {{
            color: #64748b;
            padding: 12px 15px;
            text-align: left;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
        }}
        
        .alerts-table td {{
            padding: 12px 15px;
            border-bottom: 1px solid rgba(0, 212, 255, 0.1);
            font-size: 13px;
        }}
        
        .badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 10px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        
        .badge-info {{
            background: rgba(0, 255, 136, 0.15);
            color: #00ff88;
        }}
        
        .badge-warning {{
            background: rgba(255, 165, 2, 0.15);
            color: #ffa502;
        }}
        
        .badge-critical {{
            background: rgba(255, 71, 87, 0.2);
            color: #ff4757;
        }}
        
        .causes-section {{
            background: #0f172a;
            border-radius: 12px;
            padding: 20px;
            border: 1px solid rgba(0, 212, 255, 0.2);
            margin-bottom: 20px;
        }}
        
        .cause-item {{
            margin-bottom: 15px;
        }}
        
        .cause-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 6px;
        }}
        
        .cause-name {{
            color: #e2e8f0;
            font-size: 13px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        
        .cause-icon {{
            width: 10px;
            height: 10px;
            border-radius: 2px;
            display: inline-block;
        }}
        
        .cause-percent {{
            color: #64748b;
            font-size: 12px;
            font-weight: 600;
        }}
        
        .progress-bar {{
            height: 8px;
            background: #1e293b;
            border-radius: 4px;
            overflow: hidden;
        }}
        
        .progress-fill {{
            height: 100%;
            border-radius: 4px;
            transition: width 1s ease;
        }}
        
        .footer {{
            text-align: center;
            margin-top: 20px;
            padding: 15px;
            color: #64748b;
            font-size: 11px;
            border-top: 1px solid rgba(0, 212, 255, 0.1);
        }}
        
        @media (max-width: 968px) {{
            .metrics-grid {{ grid-template-columns: repeat(2, 1fr); }}
            .charts-section {{ grid-template-columns: 1fr; }}
            .header {{ flex-direction: column; text-align: center; }}
        }}
        
        @media print {{
            body {{ background: #0a192f !important; -webkit-print-color-adjust: exact; }}
            .btn {{ display: none !important; }}
            .container {{ max-width: 100%; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div class="header-left">
                <div class="header-title">
                    <h1>🌿 Informe IoT Industrial</h1>
                </div>
                <div class="header-subtitle">
                    Monitoreo en Tiempo Real • Generado: {fecha}
                </div>
                <div class="header-records">
                    📊 Registros: {total} eventos
                </div>
            </div>
            
            <div class="user-badge">
                <span>👤</span>
                <span class="name">{operador}</span>
                <span class="role">• {operator_role}</span>
            </div>
            
            <div class="header-actions">
                <button class="btn btn-export" onclick="window.print()">📄 Exportar PDF</button>
                <button class="btn btn-home" onclick="location.reload()">🏠 Inicio</button>
            </div>
        </div>

        <div class="metrics-grid">
            <div class="metric-card total">
                <div class="metric-icon">📊</div>
                <div class="metric-value">{total}</div>
                <div class="metric-label">Total Eventos</div>
            </div>
            <div class="metric-card info">
                <div class="metric-icon">ℹ️</div>
                <div class="metric-value">{info}</div>
                <div class="metric-label">Información</div>
            </div>
            <div class="metric-card warning">
                <div class="metric-icon">⚠️</div>
                <div class="metric-value">{warning}</div>
                <div class="metric-label">Alertas</div>
            </div>
            <div class="metric-card critical">
                <div class="metric-icon">🚨</div>
                <div class="metric-value">{critical}</div>
                <div class="metric-label">Críticas</div>
            </div>
        </div>

        <div class="charts-section">
            <div class="chart-card">
                <div class="chart-title">📈 Tendencia de Sensores (Últimas 60 muestras)</div>
                <div class="chart-container">
                    <canvas id="lineChart"></canvas>
                </div>
            </div>
            <div class="chart-card">
                <div class="chart-title">🍩 Distribución de Alertas</div>
                <div class="chart-container">
                    <canvas id="doughnutChart"></canvas>
                </div>
            </div>
        </div>

        <div class="alerts-section">
            <div class="section-title">📋 Historial de Alertas Recientes</div>
            <table class="alerts-table">
                <thead>
                    <tr>
                        <th>⏰ Hora</th>
                        <th>⚡ Nivel</th>
                        <th>💬 Mensaje</th>
                    </tr>
                </thead>
                <tbody>{alert_rows}</tbody>
            </table>
        </div>

        <div class="causes-section">
            <div class="section-title">🔥 Principales Causas de Alerta (Top 3)</div>
            {causes_html}
        </div>

        <div class="footer">
            Dashboard IoT Industrial • Informe generado automáticamente<br>
            © 2026 • Usuario: {operador} ({operator_role}) • {operator_email}<br>
            Datos sujetos a actualización en tiempo real
        </div>
    </div>

    <script>
        const timeLabels = [{time_labels}];
        
        const lineCtx = document.getElementById('lineChart').getContext('2d');
        new Chart(lineCtx, {{
            type: 'line',
            data: {{
                labels: timeLabels,
                datasets: [
                    {{
                        label: 'Vibración',
                        data: [{vibracion}],
                        borderColor: '#00ff88',
                        backgroundColor: 'rgba(0, 255, 136, 0.1)',
                        tension: 0.4,
                        fill: false,
                        pointRadius: 0,
                        pointHoverRadius: 3,
                        borderWidth: 2
                    }},
                    {{
                        label: 'Temperatura',
                        data: [{temperatura}],
                        borderColor: '#00d4ff',
                        backgroundColor: 'rgba(0, 212, 255, 0.1)',
                        tension: 0.4,
                        fill: false,
                        pointRadius: 0,
                        pointHoverRadius: 3,
                        borderWidth: 2
                    }},
                    {{
                        label: 'Presión',
                        data: [{presion}],
                        borderColor: '#ff4757',
                        backgroundColor: 'rgba(255, 71, 87, 0.1)',
                        tension: 0.4,
                        fill: false,
                        pointRadius: 0,
                        pointHoverRadius: 3,
                        borderWidth: 2
                    }},
                    {{
                        label: 'Humedad',
                        data: [{humedad}],
                        borderColor: '#ffa502',
                        backgroundColor: 'rgba(255, 165, 2, 0.1)',
                        tension: 0.4,
                        fill: false,
                        pointRadius: 0,
                        pointHoverRadius: 3,
                        borderWidth: 2
                    }},
                    {{
                        label: 'Rotación',
                        data: [{rotacion}],
                        borderColor: '#a855f7',
                        backgroundColor: 'rgba(168, 85, 247, 0.1)',
                        tension: 0.4,
                        fill: false,
                        pointRadius: 0,
                        pointHoverRadius: 3,
                        borderWidth: 2
                    }},
                    {{
                        label: 'Aceleración',
                        data: [{aceleracion}],
                        borderColor: '#06b6d4',
                        backgroundColor: 'rgba(6, 182, 212, 0.1)',
                        tension: 0.4,
                        fill: false,
                        pointRadius: 0,
                        pointHoverRadius: 3,
                        borderWidth: 2
                    }},
                    {{
                        label: 'Empuje',
                        data: [{empuje}],
                        borderColor: '#ec4899',
                        backgroundColor: 'rgba(236, 72, 153, 0.1)',
                        tension: 0.4,
                        fill: false,
                        pointRadius: 0,
                        pointHoverRadius: 3,
                        borderWidth: 2
                    }},
                    {{
                        label: 'Despiche Línea',
                        data: [{despiche_linea}],
                        borderColor: '#14b8a6',
                        backgroundColor: 'rgba(20, 184, 166, 0.1)',
                        tension: 0.4,
                        fill: false,
                        pointRadius: 0,
                        pointHoverRadius: 3,
                        borderWidth: 2
                    }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{
                    mode: 'index',
                    intersect: false
                }},
                plugins: {{
                    legend: {{
                        display: true,
                        position: 'top',
                        labels: {{
                            color: '#94a3b8',
                            usePointStyle: true,
                            padding: 15,
                            font: {{ size: 10 }},
                            boxWidth: 8
                        }}
                    }},
                    tooltip: {{
                        backgroundColor: 'rgba(15, 23, 42, 0.95)',
                        titleColor: '#00d4ff',
                        bodyColor: '#e2e8f0',
                        borderColor: 'rgba(0, 212, 255, 0.3)',
                        borderWidth: 1,
                        padding: 12,
                        mode: 'index',
                        intersect: false
                    }}
                }},
                scales: {{
                    x: {{
                        grid: {{
                            color: 'rgba(0, 212, 255, 0.05)'
                        }},
                        ticks: {{
                            color: '#64748b',
                            font: {{ size: 9 }},
                            maxRotation: 45,
                            minRotation: 45
                        }}
                    }},
                    y: {{
                        grid: {{
                            color: 'rgba(0, 212, 255, 0.1)'
                        }},
                        ticks: {{
                            color: '#64748b',
                            font: {{ size: 9 }}
                        }},
                        beginAtZero: true
                    }}
                }}
            }}
        }});

        const doughnutCtx = document.getElementById('doughnutChart').getContext('2d');
        new Chart(doughnutCtx, {{
            type: 'doughnut',
            data: {{
                labels: ['Info', 'Alertas', 'Críticas'],
                datasets: [{{
                    data: [{info}, {warning}, {critical}],
                    backgroundColor: ['#00ff88', '#a855f7', '#ff4757'],
                    borderWidth: 0,
                    hoverOffset: 10
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: {{
                    legend: {{
                        position: 'bottom',
                        labels: {{
                            color: '#94a3b8',
                            usePointStyle: true,
                            padding: 15,
                            font: {{ size: 11 }}
                        }}
                    }},
                    tooltip: {{
                        backgroundColor: 'rgba(15, 23, 42, 0.95)',
                        titleColor: '#00d4ff',
                        bodyColor: '#e2e8f0',
                        borderColor: 'rgba(0, 212, 255, 0.3)',
                        borderWidth: 1
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>"""
            
            html_content = html_template.format(
                fecha=datetime.now().strftime('%d de %B de %Y - %H:%M:%S'),
                operador=operator_fullname,
                operator_role=operator_role,
                operator_email=operator_email,
                total=total_events,
                info=info_count,
                warning=warning_count,
                critical=critical_count,
                alert_rows=alert_rows,
                causes_html=causes_html,
                vibracion=sensor_data['vibracion'],
                temperatura=sensor_data['temperatura'],
                presion=sensor_data['presion'],
                humedad=sensor_data['humedad'],
                rotacion=sensor_data['rotacion'],
                aceleracion=sensor_data['aceleracion'],
                empuje=sensor_data['empuje'],
                despiche_linea=sensor_data['despiche_linea'],
                time_labels=time_labels_str
            )
            return html_content
        except Exception as e:
            print(f"Error al generar HTML: {e}")
            messagebox.showerror("Error", f"Error al generar el informe HTML:\n{str(e)}")
            return None
    
    def _generate_alert_rows(self, alerts):
        rows = []
        for ts, level, message in reversed(alerts):
            rows.append(f'<tr><td>{ts}</td><td><span class="badge badge-{level}">{level.upper()}</span></td><td>{message}</td></tr>')
        return '\n'.join(rows)
    
    def _generate_causes_html(self, causes, total):
        bar_colors = {
            'Vibración': '#3b82f6', 'Temperatura': '#10b981', 'Presión': '#ef4444', 
            'Humedad': '#06b6d4', 'Rotación': '#8b5cf6', 'Aceleración': '#f59e0b', 
            'Empuje': '#ec4899', 'Despiche línea': '#14b8a6'
        }
        
        icons = {
            'Vibración': '📊', 'Temperatura': '🌡️', 'Presión': '⚙️', 
            'Humedad': '💧', 'Rotación': '🔄', 'Aceleración': '🚀', 
            'Empuje': '⬆️', 'Despiche línea': '📏', 'N/A': ''
        }
        
        html_parts = []
        for name, count in causes:
            percent = (count / total * 100) if total > 0 else 0
            icon = icons.get(name, '📊')
            color = bar_colors.get(name, '#3b82f6')
            
            html_parts.append(f'''
            <div class="cause-item">
                <div class="cause-header">
                    <div class="cause-left">
                        <span class="cause-icon" style="background-color: {color};"></span>
                        <span class="cause-name">{name} ({percent:.0f}%)</span>
                    </div>
                    <div class="cause-right">
                        <span class="cause-percent">{percent:.0f}%</span>
                    </div>
                </div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {percent}%; background: {color};"></div>
                </div>
            </div>''')
        
        return '\n'.join(html_parts)
    
    def _show_report(self):
        try:
            html_content = self._generate_html_report()
            if html_content is None: return
            with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
                f.write(html_content)
                temp_path = f.name
            webbrowser.open(f'file://{temp_path}')
            messagebox.showinfo("✅ Informe Generado", f"Informe HTML generado exitosamente.\nUsuario activo: {self.active_user['nombre_completo']}\nArchivo: {temp_path}")
        except Exception as e:
            messagebox.showerror("❌ Error", f"No se pudo generar el informe.\n\nError: {str(e)}")
    
    def _show_database(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            with sqlite3.connect("iot_industrial.db") as conn:
                total = conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0]
                last_entry = conn.execute("SELECT ts FROM logs ORDER BY id DESC LIMIT 1").fetchone()
                size = os.path.getsize("iot_industrial.db") / 1024 if os.path.exists("iot_industrial.db") else 0
            stats = tk.Frame(main, bg=self.style.BG_APP); stats.pack(fill=tk.X, pady=10)
            cards = [("📊 Total Registros", f"{total:,}", self.style.TEXT_CYAN), 
                    (" Tamaño BD", f"{size:.2f} KB", self.style.TEXT_GREEN), 
                    ("🕐 Último Registro", last_entry[0] if last_entry else "N/A", self.style.TEXT_YELLOW), 
                    (" Registros/Hora", f"~{total//max(1, (datetime.now().hour))}", self.style.TEXT_GREEN)]
            for title, value, color in cards:
                card = tk.Frame(stats, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
                card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
                tk.Label(card, text=value, bg=self.style.BG_CARD, fg=color, font=('Segoe UI', 18, 'bold')).pack(pady=10)
                tk.Label(card, text=title, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 9)).pack(pady=(0,10))
            tk.Label(main, text=" Últimos 10 Registros", bg=self.style.BG_APP, fg=self.style.TEXT_WHITE, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', pady=(15,10))
            cols = ("ID", "Timestamp", "Vibración", "Temp", "Presión", "Humedad", "Estado")
            tree = ttk.Treeview(main, columns=cols, show="headings", height=10)
            for col in cols: tree.heading(col, text=col.upper()); tree.column(col, width=100 if col != "Timestamp" else 140, anchor='center')
            tree.pack(fill=tk.BOTH, expand=True, pady=10)
            with sqlite3.connect("iot_industrial.db") as conn:
                for row in conn.execute("SELECT * FROM logs ORDER BY id DESC LIMIT 10").fetchall(): 
                    tree.insert("", tk.END, values=row)
            style = ttk.Style()
            style.configure("Treeview", background=self.style.BG_CARD, foreground=self.style.TEXT_WHITE, 
                          fieldbackground=self.style.BG_CARD, rowheight=25)
            style.configure("Treeview.Heading", background=self.style.BG_DARK, foreground=self.style.TEXT_CYAN, 
                          font=('Segoe UI', 9, 'bold'))
            btn_frame = tk.Frame(main, bg=self.style.BG_APP); btn_frame.pack(fill=tk.X, pady=15)
            tk.Button(btn_frame, text=" Optimizar BD", bg=self.style.TEXT_CYAN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showinfo("✅ Optimizado", "Base de datos optimizada")).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="💾 Crear Backup", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.showinfo("✅ Backup", "Backup creado en /backups")).pack(side=tk.LEFT, padx=5)
            tk.Button(btn_frame, text="🗑️ Limpiar Logs", bg=self.style.TEXT_RED, fg=self.style.TEXT_WHITE, 
                     font=('Segoe UI', 9, 'bold'), relief=tk.FLAT, padx=15, 
                     command=lambda: messagebox.askyesno("Confirmar", "¿Eliminar todos los registros?")).pack(side=tk.LEFT, padx=5)
        self._open_window(" Gestión de Base de Datos", content, width=1000, height=650)
    
    def _show_realtime(self):
        def content(parent):
            main = tk.Frame(parent, bg=self.style.BG_APP)
            main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
            tk.Label(main, text=" MÉTRICAS EN TIEMPO REAL", bg=self.style.BG_APP, fg=self.style.TEXT_GREEN, 
                    font=('Segoe UI', 13, 'bold')).pack(anchor='w', pady=(0,15))
            metrics_frame = tk.Frame(main, bg=self.style.BG_APP); metrics_frame.pack(fill=tk.X, pady=10)
            current_vals = {k: self.data[k][-1] if self.data[k] else 0 for k in self.data}
            for key, name in [('vibracion','Vibración'), ('temperatura','Temperatura'), ('presion','Presión'), 
                            ('humedad','Humedad'), ('rotacion','Rotación'), ('aceleracion','Aceleración'), 
                            ('empuje','Empuje'), ('despiche_linea','Despiche línea')]:
                card = tk.Frame(metrics_frame, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_GREEN, highlightthickness=2)
                card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)
                val = current_vals[key]; cfg = self.style.THRESHOLDS[key]
                color = self.style.TEXT_RED if val >= cfg['critical'] else self.style.TEXT_YELLOW if val >= cfg['warning'] else self.style.TEXT_GREEN
                tk.Label(card, text=name, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 10)).pack(pady=(12,3))
                tk.Label(card, text=f"{val:.2f}", bg=self.style.BG_CARD, fg=color, font=('Segoe UI', 26, 'bold')).pack()
                tk.Label(card, text=cfg['unit'], bg=self.style.BG_CARD, fg=self.style.TEXT_WHITE, font=('Segoe UI', 11)).pack(pady=(0,12))
            status_frame = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            status_frame.pack(fill=tk.X, pady=12)
            tk.Label(status_frame, text=" ESTADO DEL SISTEMA", bg=self.style.BG_CARD, fg=self.style.TEXT_CYAN, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', padx=15, pady=(10,6))
            status_items = [("Modo Operación", "🟢 Automático" if self.auto_var.get() else " Manual", self.style.TEXT_GREEN), 
                          ("Estado Monitoreo", "✅ Activo" if self.is_running else " Pausado", 
                           self.style.TEXT_GREEN if self.is_running else self.style.TEXT_YELLOW), 
                          ("Sensores Activos", "8/8", self.style.TEXT_GREEN), 
                          ("Última Actualización", datetime.now().strftime("%H:%M:%S"), self.style.TEXT_CYAN)]
            for label, value, color in status_items:
                f = tk.Frame(status_frame, bg=self.style.BG_CARD); f.pack(fill=tk.X, padx=15, pady=3)
                tk.Label(f, text=label, bg=self.style.BG_CARD, fg=self.style.TEXT_DIM, font=('Segoe UI', 9)).pack(side=tk.LEFT)
                tk.Label(f, text=value, bg=self.style.BG_CARD, fg=color, font=('Segoe UI', 9, 'bold')).pack(side=tk.RIGHT)
            tk.Label(main, text=" Comparación Actual vs Umbral", bg=self.style.BG_APP, fg=self.style.TEXT_WHITE, 
                    font=('Segoe UI', 11, 'bold')).pack(anchor='w', pady=(12,6))
            chart_frame = tk.Frame(main, bg=self.style.BG_CARD, highlightbackground=self.style.BORDER_CYAN, highlightthickness=1)
            chart_frame.pack(fill=tk.X, pady=6)
            canvas = tk.Canvas(chart_frame, bg=self.style.BG_DARK, height=180, highlightthickness=0)
            canvas.pack(fill=tk.X, padx=12, pady=12)
            bar_width, spacing, start_x = 48, 14, 18
            for i, (key, name) in enumerate([('vibracion','Vib'), ('temperatura','Temp'), ('presion','Pres'), 
                                            ('humedad','Hum'), ('rotacion','Rot'), ('aceleracion','Ace'), 
                                            ('empuje','Emp'), ('despiche_linea','Des')]):
                x = start_x + i * (bar_width + spacing); val = current_vals[key]; cfg = self.style.THRESHOLDS[key]
                height = (val / cfg['max']) * 140
                color = self.style.TEXT_RED if val >= cfg['critical'] else self.style.TEXT_YELLOW if val >= cfg['warning'] else self.style.TEXT_GREEN
                canvas.create_rectangle(x, 160-height, x+bar_width, 160, fill=color, outline='')
                canvas.create_text(x+bar_width//2, 172, text=name, fill=self.style.TEXT_DIM, font=('Segoe UI', 7))
                canvas.create_text(x+bar_width//2, 160-height-8, text=f"{val:.1f}", fill=self.style.TEXT_WHITE, 
                                 font=('Segoe UI', 8, 'bold'))
            def refresh():
                for widget in main.winfo_children(): widget.destroy()
                content(parent)
            tk.Button(main, text="🔄 Actualizar", bg=self.style.TEXT_CYAN, fg=self.style.BG_APP, 
                     font=('Segoe UI', 10, 'bold'), relief=tk.FLAT, padx=20, command=refresh).pack(pady=12)
        self._open_window("⚡ Métricas en Tiempo Real", content, width=900, height=700)
    
    def _toggle_system(self):
        self.is_running = not self.is_running
        if self.is_running:
            self.btn_start_stop.config(text="🔴 DETENER", bg=self.style.TEXT_RED, fg=self.style.TEXT_WHITE)
            self._add_alert("✅ Sistema reanudado", "info")
        else:
            self.btn_start_stop.config(text="▶ INICIAR", bg=self.style.TEXT_GREEN, fg=self.style.BG_APP)
            self._add_alert("⏸ Sistema pausado", "warning")

    def _process_manual_data(self):
        if not self.auto_var.get():
            try:
                values = {k: float(v.get()) for k, v in self.manual_entries.items()}
                for k, v in values.items():
                    if k in self.charts:
                        self.charts[k].update_data(v)
                        self.data[k].append(v)
                self._add_alert("Datos manuales procesados", "info")
            except ValueError:
                messagebox.showerror("Error", "Ingrese valores numéricos válidos")
    
    def _export_csv(self):
        path = "iot_data_export.csv"
        with open(path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Timestamp'] + list(self.data.keys()))
            for i in range(len(self.data['vibracion'])):
                row = [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
                for k in self.data: row.append(f"{self.data[k][i]:.2f}")
                writer.writerow(row)
        messagebox.showinfo("✅ Exportar", f"Datos exportados a:\n{path}")
    
    def _clear_alerts(self):
        self.alerts.clear()
        self.alert_counts = {'info': 0, 'warning': 0, 'critical': 0}
        self.alerts_text.config(state='normal')
        self.alerts_text.delete('1.0', tk.END)
        self.alerts_text.config(state='disabled')
        for lbl in self.count_labels.values(): lbl.config(text="0")
        # Reset event chart
        if hasattr(self, 'event_chart'):
            self.event_chart.reset_counts()
    
    def _add_alert(self, message, level='info'):
        ts = datetime.now().strftime('%H:%M:%S')
        self.alerts.append((ts, level, message))
        self.alert_counts[level] += 1
        for status, lbl in self.count_labels.items(): lbl.config(text=str(self.alert_counts[status]))
        self.alerts_text.config(state='normal')
        colors = {'info': self.style.TEXT_GREEN, 'warning': self.style.TEXT_YELLOW, 'critical': self.style.TEXT_RED}
        icons = {'info': 'ℹ️', 'warning': '⚠️', 'critical': '🚨'}
        self.alerts_text.insert('1.0', f"[{ts}] {icons[level]} {message}\n")
        self.alerts_text.tag_configure(level, foreground=colors[level])
        self.alerts_text.tag_add(level, f"1.0", f"1.{len(f'[{ts}] {icons[level]} {message}')}")
        self.alerts_text.config(state='disabled')
        # Update event chart
        if hasattr(self, 'event_chart'):
            self.event_chart.update_event(level)
    
    def _start_loops(self):
        self._update_data()
        self._update_time()
    
    def _update_time(self):
        self.root.after(1000, self._update_time)
    
    def _update_data(self):
        if not self.is_running:
            self.root.after(1000, self._update_data)
            return
        if self.auto_var.get():
            for key in self.data:
                cfg = self.style.THRESHOLDS[key]
                current = self.data[key][-1] if self.data[key] else 50
                new_val = max(cfg['min'], min(cfg['max'], current + random.uniform(-2, 2)))
                self.data[key].append(new_val)
                if key in self.charts: self.charts[key].update_data(new_val)
                if new_val >= cfg['critical']:
                    if random.random() < 0.1:
                        self._add_alert(f"{key.title()} crítica: {new_val:.1f}", 'critical')
                        self.sensor_indicators[key].update_status('critical', new_val)
                elif new_val >= cfg['warning']:
                    if random.random() < 0.15:
                        self._add_alert(f"{key.title()} alta: {new_val:.1f}", 'warning')
                        self.sensor_indicators[key].update_status('warning', new_val)
                else:
                    self.sensor_indicators[key].update_status('ok', new_val)
            self._log_db()
        self.root.after(1000, self._update_data)
    
    def _log_db(self):
        try:
            with sqlite3.connect("iot_industrial.db") as conn:
                vals = {k: self.data[k][-1] for k in self.data}
                status = "Normal"
                for k, cfg in self.style.THRESHOLDS.items():
                    if vals.get(k, 0) >= cfg['critical']: status = "Crítico"; break
                conn.execute("INSERT INTO logs (ts, vibracion, temperatura, presion, humedad, status) VALUES (?, ?, ?, ?, ?, ?)", 
                           (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), vals['vibracion'], vals['temperatura'], 
                            vals['presion'], vals['humedad'], status))
        except: pass

if __name__ == "__main__":
    root = tk.Tk()
    app = IoTIndustrialDashboard(root)
    root.mainloop()