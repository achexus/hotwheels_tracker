import customtkinter as ctk
from tkinter import ttk, filedialog
import difflib
import csv
import json
from PIL import Image
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from database import DBManager


ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class HotWheelsTracker(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.db = DBManager()
        self.current_period = "all"
        
        self.title("Koleksiyon & Ticaret Yöneticisi")
        self.geometry("1300x800")
        self.minsize(1100, 700)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

    # --- SOL MENÜ ---
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=("gray92", "#18181A"))
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(6, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="HW Tracker", font=ctk.CTkFont(size=24, weight="bold"), text_color=("#1f538d", "#3B8ED0"))
        self.logo_label.grid(row=0, column=0, padx=25, pady=(35, 45), sticky="w")

        # Butonların referansını tutacağımız sözlük
        self.nav_buttons = {}
        self.create_nav_button("Analiz", 1, "dash")
        self.create_nav_button("Envanter", 2, "depo")
        self.create_nav_button("Kargo Takip", 3, "kargo")
        self.create_nav_button("Ayarlar", 4, "ayarlar")

        # --- ANA İÇERİK ---
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=("gray95", "#141415"))
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        self.pages = {}
        self.setup_dashboard_page()
        self.setup_depo_page()
        self.setup_kargo_page()
        self.setup_settings_page()
        self.select_page("dash")
        self.load_table_data()

        # ARTI BUTONU
        self.fab = ctk.CTkButton(self, text="+", width=55, height=55, corner_radius=30, 
                                 font=ctk.CTkFont(size=28, weight="bold"), fg_color="#3B8ED0", hover_color="#2B6B9E",
                                 bg_color="transparent", command=self.open_add_popup)
        self.fab.place(relx=0.95, rely=0.92, anchor="center")

    def create_nav_button(self, text, row, page_name):
        btn = ctk.CTkButton(
            self.sidebar_frame, 
            text=text, 
            corner_radius=8,
            height=40,
            fg_color="transparent", 
            text_color=("gray20", "gray75"), 
            hover_color=("gray85", "#2B2B2F"),
            anchor="w", 
            font=ctk.CTkFont(size=15, weight="normal"), 
            command=lambda: self.select_page(page_name)
        )
        btn.grid(row=row, column=0, padx=15, pady=8, sticky="ew")
        self.nav_buttons[page_name] = btn

    def select_page(self, page_name):
        for name, page in self.pages.items():
            if name == page_name:
                page.grid(row=0, column=0, sticky="nsew", padx=30, pady=30)
            else:
                page.grid_forget()
        
        # Aktif menü butonunu vurgulama
        for name, btn in self.nav_buttons.items():
            if name == page_name:
                btn.configure(fg_color=("#3B8ED0", "#1f538d"), text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=("gray20", "gray75"))

        # Sayfa geçişlerinde verileri yenile
        if page_name == "dash": 
            self.update_dashboard_stats()
        elif page_name == "depo": 
            self.load_table_data()
        elif page_name == "kargo": 
            self.load_cargo_data()
        elif page_name == "ayarlar": 
            self.load_sales_history()
            self.load_activity_logs()

    # --- 1. DASHBOARD & ANALİZ ---
    # --- 1. DASHBOARD & ZAMAN FİLTRELERİ ---
    def setup_dashboard_page(self):
        page = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.pages["dash"] = page
        page.grid_columnconfigure((0, 1, 2), weight=1)
        page.grid_rowconfigure(2, weight=1)

        header_frame = ctk.CTkFrame(page, fg_color="transparent")
        header_frame.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 20))
        
        ctk.CTkLabel(header_frame, text="Sistem ve Analiz Özeti", font=ctk.CTkFont(size=26, weight="bold")).pack(side="left")
        
        filter_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        filter_frame.pack(side="right")
        ctk.CTkButton(filter_frame, text="Tümü", width=60, command=lambda: self.set_period("all")).pack(side="left", padx=5)
        ctk.CTkButton(filter_frame, text="Bu Yıl", width=60, command=lambda: self.set_period("year")).pack(side="left", padx=5)
        ctk.CTkButton(filter_frame, text="Bu Ay", width=60, command=lambda: self.set_period("month")).pack(side="left", padx=5)

        # Arka plan ve metinler için (LightModeRengi, DarkModeRengi) yapısı
        card_bg = ("white", "#212124")
        card1 = ctk.CTkFrame(page, height=110, corner_radius=12, fg_color=card_bg)
        card1.grid(row=1, column=0, padx=(0, 10), sticky="ew")
        ctk.CTkLabel(card1, text="Toplam Net Varlık (Stok)", font=ctk.CTkFont(size=13), text_color=("gray40", "gray60")).pack(pady=(15, 2), padx=20, anchor="w")
        self.lbl_assets = ctk.CTkLabel(card1, text="₺ 0.00", font=ctk.CTkFont(size=26, weight="bold"), text_color=("black", "#F8F8F2"))
        self.lbl_assets.pack(pady=(0, 15), padx=20, anchor="w")

        card2 = ctk.CTkFrame(page, height=110, corner_radius=12, fg_color=card_bg)
        card2.grid(row=1, column=1, padx=10, sticky="ew")
        self.lbl_profit_title = ctk.CTkLabel(card2, text="Gerçekleşen Kar (Tümü)", font=ctk.CTkFont(size=13), text_color=("gray40", "gray60"))
        self.lbl_profit_title.pack(pady=(15, 2), padx=20, anchor="w")
        self.lbl_profit = ctk.CTkLabel(card2, text="₺ 0.00", font=ctk.CTkFont(size=26, weight="bold"), text_color=("#198754", "#50FA7B"))
        self.lbl_profit.pack(pady=(0, 15), padx=20, anchor="w")

        card3 = ctk.CTkFrame(page, height=110, corner_radius=12, fg_color=card_bg)
        card3.grid(row=1, column=2, padx=(10, 0), sticky="ew")
        ctk.CTkLabel(card3, text="Toplam Stok Adedi", font=ctk.CTkFont(size=13), text_color=("gray40", "gray60")).pack(pady=(15, 2), padx=20, anchor="w")
        self.lbl_stock = ctk.CTkLabel(card3, text="0 Adet", font=ctk.CTkFont(size=26, weight="bold"), text_color=("#0dcaf0", "#8BE9FD"))
        self.lbl_stock.pack(pady=(0, 15), padx=20, anchor="w")

        self.graph_frame = ctk.CTkFrame(page, corner_radius=12, fg_color="transparent")
        self.graph_frame.grid(row=2, column=0, columnspan=3, pady=(20, 0), sticky="nsew")
        
        # 2 sütunlu yapıya geçiş yapıldı (1. grafik kaldırıldı)
        self.graph_frame.grid_columnconfigure((0, 1), weight=1)
        self.graph_frame.grid_rowconfigure(0, weight=1)

        self.chart1_frame = ctk.CTkFrame(self.graph_frame, corner_radius=12)
        self.chart1_frame.grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        self.chart2_frame = ctk.CTkFrame(self.graph_frame, corner_radius=12)
        self.chart2_frame.grid(row=0, column=1, padx=(10, 0), sticky="nsew")

    def set_period(self, period):
        self.current_period = period
        titles = {"all": "Gerçekleşen Kar (Tümü)", "year": "Gerçekleşen Kar (Bu Yıl)", "month": "Gerçekleşen Kar (Bu Ay)"}
        self.lbl_profit_title.configure(text=titles[period])
        self.update_dashboard_stats()

    def update_dashboard_stats(self):
        stock, assets, profit = self.db.get_dashboard_stats(self.current_period)
        self.lbl_stock.configure(text=f"{stock} Adet")
        self.lbl_assets.configure(text=f"₺ {assets:,.2f}")
        self.lbl_profit.configure(text=f"₺ {profit:,.2f}", text_color=("#198754", "#50FA7B") if profit >= 0 else ("#dc3545", "#FF5555"))
        self.update_graphs()

    def update_graphs(self):
        for widget in self.chart1_frame.winfo_children(): widget.destroy()
        for widget in self.chart2_frame.winfo_children(): widget.destroy()
            
        platform_stats = getattr(self.db, "get_platform_stats", lambda p: [])(self.current_period)
        roi_stats = getattr(self.db, "get_most_profitable_models", lambda p: [])(self.current_period)
        
        mode = ctk.get_appearance_mode()
        bg_color = '#212124' if mode == 'Dark' else '#EBEBEB'
        text_color = 'white' if mode == 'Dark' else 'black'

        # 1. Grafik: Platform Gelirleri
        if platform_stats:
            platforms = [p[0] for p in platform_stats]
            incomes = [p[1] for p in platform_stats]
            fig1, ax1 = plt.subplots(figsize=(4, 3), facecolor=bg_color)
            ax1.set_facecolor(bg_color)
            ax1.bar(platforms, incomes, color='#BD93F9')
            ax1.set_title("Platform Gelirleri (₺)", color=text_color, pad=10, weight="bold")
            ax1.tick_params(axis='x', colors=text_color)
            ax1.tick_params(axis='y', colors=text_color)
            canvas1 = FigureCanvasTkAgg(fig1, master=self.chart1_frame)
            canvas1.draw()
            canvas1.get_tk_widget().pack(expand=True, fill="both", padx=10, pady=10)
        else:
            ctk.CTkLabel(self.chart1_frame, text="Seçili Dönemde Satış Yok", text_color="gray50").pack(expand=True)
            
        # 2. Grafik: En Çok Kar Ettiren Modeller
        if roi_stats:
            models = [m[0][:12] + ".." if len(m[0])>12 else m[0] for m in roi_stats]
            profits = [m[1] for m in roi_stats]
            fig2, ax2 = plt.subplots(figsize=(4, 3), facecolor=bg_color)
            ax2.set_facecolor(bg_color)
            ax2.barh(models, profits, color='#50FA7B')
            ax2.set_title("En Yüksek Kar (Modeller)", color=text_color, pad=10, weight="bold")
            ax2.invert_yaxis()  # En yüksek değeri en üste alır
            ax2.tick_params(axis='x', colors=text_color, labelsize=8)
            ax2.tick_params(axis='y', colors=text_color, labelsize=8)
            canvas2 = FigureCanvasTkAgg(fig2, master=self.chart2_frame)
            canvas2.draw()
            canvas2.get_tk_widget().pack(expand=True, fill="both", padx=10, pady=10)
        else:
            ctk.CTkLabel(self.chart2_frame, text="Seçili Dönemde Kar Yok", text_color="gray50").pack(expand=True)

    # --- 2. DEPO & FİLTRELEME & TOPLU İŞLEMLER ---
    def setup_depo_page(self):
        page = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.pages["depo"] = page
        page.grid_rowconfigure(2, weight=1)
        page.grid_columnconfigure(0, weight=1)

        top_frame = ctk.CTkFrame(page, fg_color="transparent")
        top_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        
        ctk.CTkLabel(top_frame, text="Depo & Filtreler", font=ctk.CTkFont(size=22, weight="bold")).pack(side="left", padx=(0, 20))
        
        self.f_type = ctk.CTkComboBox(top_frame, values=["Tümü", "Regular", "Premium", "TH", "STH", "Chase", "Zamac"], width=120, command=self.apply_filters)
        self.f_type.pack(side="left", padx=5)
        self.f_type.set("Tümü")
        
        self.f_box = ctk.CTkComboBox(top_frame, values=["Tümü", "Kapalı (Mint)", "Kapalı (Hasarlı)", "Açık (Loose)"], width=130, command=self.apply_filters)
        self.f_box.pack(side="left", padx=5)
        self.f_box.set("Tümü")

        self.search_entry = ctk.CTkEntry(top_frame, placeholder_text="Model Ara...", width=200)
        self.search_entry.pack(side="left", padx=(20, 5))
        self.search_entry.bind("<KeyRelease>", lambda e: self.apply_filters())
        
        ctk.CTkButton(top_frame, text="Temizle", width=60, command=self.clear_search).pack(side="left", padx=(5,0))

        action_frame = ctk.CTkFrame(page, fg_color="transparent")
        action_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        
        ctk.CTkButton(action_frame, text="Sat", fg_color="#28a745", hover_color="#218838", width=80, command=self.open_sell_popup).pack(side="left", padx=(0, 10))
        ctk.CTkButton(action_frame, text="Düzenle", fg_color="#ffc107", hover_color="#e0a800", text_color="black", width=80, command=self.open_edit_popup).pack(side="left", padx=(0, 10))
        ctk.CTkButton(action_frame, text="Seçilileri Sil (Toplu)", fg_color="#dc3545", hover_color="#c82333", command=self.delete_selected_items).pack(side="left", padx=(0, 20))
        ctk.CTkButton(action_frame, text="CSV'ye Aktar", fg_color="#17a2b8", hover_color="#138496", command=self.export_csv).pack(side="right")

        self.style = ttk.Style(self)
        self.style.theme_use("default")
        self.style.configure("Treeview", background="#212124", foreground="#F8F8F2", rowheight=35, fieldbackground="#212124", borderwidth=0)
        self.style.map('Treeview', background=[('selected', '#3B8ED0')])
        self.style.configure("Treeview.Heading", background="#1a1a1c", foreground="white", font=('Segoe UI', 10, 'bold'), borderwidth=0)

        columns = ("id", "marka", "model", "tip", "kutu", "adet", "maliyet", "durum")
        # ÇOKLU SEÇİM (EXTENDED) AKTİF
        self.tree = ttk.Treeview(page, columns=columns, show="headings", selectmode="extended")
        for col, text in zip(columns, ["ID", "Marka", "Model", "Tür", "Kutu", "Adet", "Birim Maliyet", "Durum"]):
            self.tree.heading(col, text=text)
            self.tree.column(col, anchor="center")
        
        self.tree.column("id", width=40)
        self.tree.column("adet", width=60)
        self.tree.grid(row=2, column=0, sticky="nsew")

    def setup_kargo_page(self):
        page = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.pages["kargo"] = page
        page.grid_rowconfigure(1, weight=1)
        page.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkLabel(page, text="Kargo Yönetimi", font=ctk.CTkFont(size=26, weight="bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 20))

        # Gelen Kargolar
        frame_gelen = ctk.CTkFrame(page, fg_color=("gray95", "#212124"), corner_radius=12)
        frame_gelen.grid(row=1, column=0, padx=(0, 10), sticky="nsew")
        ctk.CTkLabel(frame_gelen, text="Gelen Kargolar (Beklenen)", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=15)
        
        self.tree_gelen = ttk.Treeview(frame_gelen, columns=("id", "takip", "durum"), show="headings", height=15)
        self.tree_gelen.heading("id", text="ID")
        self.tree_gelen.heading("takip", text="Açıklama / Kargo Firması")
        self.tree_gelen.heading("durum", text="Durum")
        self.tree_gelen.column("id", width=40)
        self.tree_gelen.pack(expand=True, fill="both", padx=15, pady=(0, 15))
        ctk.CTkButton(frame_gelen, text="Yeni Beklenen Kargo Ekle", fg_color="#17a2b8", hover_color="#138496", command=lambda: self.open_cargo_popup("gelen")).pack(pady=(0, 15), padx=15, fill="x")

        # Giden Kargolar
        frame_giden = ctk.CTkFrame(page, fg_color=("gray95", "#212124"), corner_radius=12)
        frame_giden.grid(row=1, column=1, padx=(10, 0), sticky="nsew")
        ctk.CTkLabel(frame_giden, text="Giden Kargolar (Gönderilecek)", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=15)
        
        self.tree_giden = ttk.Treeview(frame_giden, columns=("id", "takip", "durum"), show="headings", height=15)
        self.tree_giden.heading("id", text="ID")
        self.tree_giden.heading("takip", text="Alıcı / Platform")
        self.tree_giden.heading("durum", text="Durum")
        self.tree_giden.column("id", width=40)
        self.tree_giden.pack(expand=True, fill="both", padx=15, pady=(0, 15))
        ctk.CTkButton(frame_giden, text="Yeni Giden Kargo Ekle", fg_color="#fd7e14", hover_color="#e36a0f", command=lambda: self.open_cargo_popup("giden")).pack(pady=(0, 15), padx=15, fill="x")

        # Çift tıklama olayları (Düzenleme ve Silme için)
        self.tree_gelen.bind("<Double-1>", lambda e: self.open_cargo_edit_popup(self.tree_gelen))
        self.tree_giden.bind("<Double-1>", lambda e: self.open_cargo_edit_popup(self.tree_giden))
        
    def apply_filters(self, *args):
        search = self.search_entry.get().strip()
        f_type = self.f_type.get()
        f_box = self.f_box.get()
        self.load_table_data(search, f_type, f_box)
        
    def clear_search(self):
        self.search_entry.delete(0, "end")
        self.f_type.set("Tümü")
        self.f_box.set("Tümü")
        self.load_table_data()

    def load_table_data(self, search_term="", f_type="Tümü", f_box="Tümü"):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        # Veritabanında get_inventory metodu eski sürümdeyse parametreleri ayarlar
        try:
            rows = self.db.get_inventory(search_term, f_type, f_box)
        except TypeError:
            rows = self.db.get_inventory(search_term) # Eski db.py uyumluluğu
            
        for row in rows:
            formatted_row = list(row)
            formatted_row[6] = f"₺ {row[6]:.2f}"
            tags = ('sold',) if formatted_row[7] == "Tükendi" else ()
            self.tree.insert("", "end", values=formatted_row, tags=tags)
        self.tree.tag_configure('sold', foreground='gray50')
        self.update_dashboard_stats()

    def export_csv(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV Dosyaları", "*.csv")], title="Stok Listesini Dışa Aktar")
        if not file_path: return
        try:
            rows = self.db.get_inventory() # Parametresiz tüm veriyi çeker
            with open(file_path, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(["ID", "Marka", "Model", "Tur", "Kutu", "Adet", "Maliyet", "Durum"])
                writer.writerows(rows)
            self.show_toast("Liste CSV olarak kaydedildi!", "success")
            if hasattr(self.db, 'log_action'): self.db.log_action("SİSTEM DIŞA AKTARIM", f"Envanter CSV olarak dışa aktarıldı: {file_path}")
        except Exception as e:
            self.show_toast(f"Hata: {e}", "error")

    def delete_selected_items(self):
        selected_items = self.tree.selection()
        if not selected_items:
            self.show_toast("Lütfen silinecek araçları seçin!", "error")
            return
        
        count = 0
        for item in selected_items:
            item_id = self.tree.item(item)['values'][0]
            if self.db.delete_item(item_id):
                count += 1
                
        self.apply_filters()
        self.show_toast(f"{count} adet araç başarıyla silindi.", "success")
        
        # Son silinen için geri al çıkar
        if count == 1:
            last_id = self.tree.item(selected_items[0])['values'][0]
            self.show_undo_toast("Ürün silindi.", last_id)

    # --- 3. AYARLAR & LOGLAR (Yedekleme ve Loglar Eklendi) ---
    def setup_settings_page(self):
        page = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.pages["ayarlar"] = page
        page.grid_rowconfigure(2, weight=1)
        page.grid_rowconfigure(4, weight=1)
        page.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(page, text="Sistem Ayarları & Loglar", font=ctk.CTkFont(size=26, weight="bold")).grid(row=0, column=0, sticky="w", pady=(0, 20))

        action_frame = ctk.CTkFrame(page, fg_color="transparent")
        action_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkButton(action_frame, text="Seçili Satışı İptal Et (Geri Al)", fg_color="#ffc107", hover_color="#e0a800", text_color="black", command=self.undo_selected_sale).pack(side="left")
        
        # Tema Değiştirme Menüsü Eklendi
        self.theme_menu = ctk.CTkOptionMenu(action_frame, values=["Dark", "Light"], command=self.change_theme, width=120)
        self.theme_menu.pack(side="right", padx=(10, 0))
        self.theme_menu.set(ctk.get_appearance_mode())

        ctk.CTkButton(action_frame, text="Veritabanını Yedekle (Backup)", fg_color="#6f42c1", hover_color="#59359a", command=self.run_backup).pack(side="right")

        # 1. Tablo: Satışlar
        ctk.CTkLabel(page, text="Satış Geçmişi", font=ctk.CTkFont(size=14, weight="bold")).grid(row=2, column=0, sticky="sw", pady=(0, 5))
        col_s = ("id", "model", "platform", "adet", "fiyat", "net", "tarih")
        self.sales_tree = ttk.Treeview(page, columns=col_s, show="headings", height=8)
        for col, text in zip(col_s, ["ID", "Model", "Platform", "Adet", "Birim Satış", "Net Gelir", "Tarih"]):
            self.sales_tree.heading(col, text=text)
            self.sales_tree.column(col, anchor="center")
        self.sales_tree.column("id", width=40)
        self.sales_tree.grid(row=3, column=0, sticky="nsew", pady=(0, 20))

        # 2. Tablo: İşlem Logları
        ctk.CTkLabel(page, text="Kullanıcı İşlem Logları", font=ctk.CTkFont(size=14, weight="bold")).grid(row=4, column=0, sticky="sw", pady=(0, 5))
        col_l = ("tur", "aciklama", "tarih")
        self.log_tree = ttk.Treeview(page, columns=col_l, show="headings", height=8)
        self.log_tree.heading("tur", text="İşlem Türü")
        self.log_tree.heading("aciklama", text="Detay / Açıklama")
        self.log_tree.heading("tarih", text="Tarih")
        self.log_tree.column("tur", width=120, anchor="center")
        self.log_tree.column("aciklama", width=500)
        self.log_tree.column("tarih", width=120, anchor="center")
        self.log_tree.grid(row=5, column=0, sticky="nsew")

    def change_theme(self, new_mode):
        ctk.set_appearance_mode(new_mode)
        # Matplotlib grafiklerinin (matplotlib arka planlarının) temaya uyması için yeniden çizdiriyoruz
        self.update_graphs()
        
        # Tablo renklerinin (Treeview) Light/Dark mod ile senkronize olması için güncelliyoruz
        if new_mode == "Light":
            self.style.configure("Treeview", background="#EBEBEB", foreground="black", fieldbackground="#EBEBEB")
            self.style.configure("Treeview.Heading", background="#d9d9d9", foreground="black")
        else:
            self.style.configure("Treeview", background="#212124", foreground="#F8F8F2", fieldbackground="#212124")
            self.style.configure("Treeview.Heading", background="#1a1a1c", foreground="white")

    def run_backup(self):
        if hasattr(self.db, 'backup_database'):
            success, msg = self.db.backup_database()
            self.show_toast(msg, "success" if success else "error")
            self.load_activity_logs()
        else:
            self.show_toast("Yedekleme fonksiyonu database.py içinde bulunamadı.", "error")

    def load_sales_history(self):
        for item in self.sales_tree.get_children(): self.sales_tree.delete(item)
        rows = self.db.get_sales_history()
        for row in rows:
            f_row = list(row)
            f_row[4] = f"₺ {row[4]:.2f}"
            f_row[5] = f"₺ {row[5]:.2f}"
            self.sales_tree.insert("", "end", values=f_row)

    def load_activity_logs(self):
        if not hasattr(self.db, 'get_logs'): return
        for item in self.log_tree.get_children(): self.log_tree.delete(item)
        rows = self.db.get_logs()
        for row in rows:
            self.log_tree.insert("", "end", values=row)

    def undo_selected_sale(self):
        selected = self.sales_tree.selection()
        if not selected:
            self.show_toast("Lütfen geri alınacak satışı seçin!", "error")
            return
        sale_id = self.sales_tree.item(selected[0])['values'][0]
        success, msg = self.db.revert_sale(sale_id)
        if success:
            self.show_toast("Satış iptal edildi.", "success")
            self.load_sales_history()
            self.load_activity_logs()
            self.update_dashboard_stats()
            self.load_table_data()

    # --- BİLDİRİM VE POPUPLAR ---
    def show_toast(self, message, m_type="success"):
        if hasattr(self, "toast_frame") and self.toast_frame.winfo_exists(): self.toast_frame.destroy()
        color = "#28a745" if m_type == "success" else "#dc3545"
        self.toast_frame = ctk.CTkLabel(self, text=message, fg_color=color, text_color="white", corner_radius=8, font=ctk.CTkFont(weight="bold"), padx=15, pady=10)
        self.toast_frame.place(relx=0.5, rely=0.05, anchor="center")
        self.after(3000, self.toast_frame.destroy)

    def show_undo_toast(self, message, item_id):
        if hasattr(self, "toast_frame") and self.toast_frame.winfo_exists(): self.toast_frame.destroy()
        self.toast_frame = ctk.CTkFrame(self, fg_color="#343a40", corner_radius=8)
        self.toast_frame.place(relx=0.5, rely=0.08, anchor="center")
        ctk.CTkLabel(self.toast_frame, text=message, text_color="white", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(15, 10), pady=10)
        ctk.CTkButton(self.toast_frame, text="Geri Al", width=60, height=24, fg_color="#17a2b8", hover_color="#138496", command=lambda: self.undo_delete(item_id)).pack(side="right", padx=(0, 15), pady=10)
        self.after(6000, lambda: self.toast_frame.destroy() if self.toast_frame.winfo_exists() else None)

    def undo_delete(self, item_id):
        if getattr(self.db, 'restore_item', lambda x: (False, ""))(item_id)[0]:
            self.show_toast("Ürün geri getirildi!", "success")
            self.apply_filters()
            self.load_activity_logs()

    # --- KARGO İŞLEMLERİ ---
    def load_cargo_data(self):
        if not hasattr(self.db, 'get_cargos'): return # Veritabanı güncellenmediyse çökmesini engeller
        
        for item in self.tree_gelen.get_children(): self.tree_gelen.delete(item)
        for item in self.tree_giden.get_children(): self.tree_giden.delete(item)
        
        for row in self.db.get_cargos("gelen"):
            self.tree_gelen.insert("", "end", values=row)
            
        for row in self.db.get_cargos("giden"):
            self.tree_giden.insert("", "end", values=row)

    def open_cargo_popup(self, c_type):
        popup = ctk.CTkToplevel(self)
        title = "Beklenen Kargo Ekle" if c_type == "gelen" else "Gönderilecek Kargo Ekle"
        popup.title(title)
        popup.geometry("400x250")
        popup.attributes("-topmost", True)
        popup.grab_set()

        f = ctk.CTkFrame(popup, fg_color=("gray95", "#212124"))
        f.pack(padx=20, pady=20, expand=True, fill="both")

        e_desc = ctk.CTkEntry(f, placeholder_text="Açıklama (Alıcı, Platform, Model vb.)", width=300)
        e_desc.pack(pady=(20, 15))

        c_status = ctk.CTkComboBox(f, values=["Bekliyor", "Kargoya Verildi", "Dağıtımda", "Tamamlandı / Teslim Edildi"], width=300, state="readonly")
        c_status.pack(pady=15)
        c_status.set("Bekliyor")

        def save():
            desc = e_desc.get().strip()
            if not desc:
                return self.show_toast("Açıklama boş olamaz!", "error")
            success, msg = self.db.insert_cargo(c_type, desc, c_status.get())
            if success:
                self.show_toast(msg, "success")
                self.load_cargo_data()
                self.load_activity_logs()
                popup.destroy()
            else:
                self.show_toast(f"Hata: {msg}", "error")

        ctk.CTkButton(f, text="Kaydet", command=save, fg_color="#28a745", hover_color="#218838").pack(pady=20)

    def open_cargo_edit_popup(self, tree):
        selected = tree.selection()
        if not selected: return
        
        item_data = tree.item(selected[0])['values']
        cargo_id, desc, current_status = item_data[0], item_data[1], item_data[2]

        popup = ctk.CTkToplevel(self)
        popup.title("Kargo Düzenle / Sil")
        popup.geometry("400x250")
        popup.attributes("-topmost", True)
        popup.grab_set()

        f = ctk.CTkFrame(popup, fg_color=("gray95", "#212124"))
        f.pack(padx=20, pady=20, expand=True, fill="both")

        ctk.CTkLabel(f, text=f"Kargo: {desc}", font=ctk.CTkFont(weight="bold")).pack(pady=(10, 15))

        c_status = ctk.CTkComboBox(f, values=["Bekliyor", "Kargoya Verildi", "Dağıtımda", "Tamamlandı / Teslim Edildi"], width=300, state="readonly")
        c_status.pack(pady=10)
        c_status.set(current_status)

        def update():
            success, msg = self.db.update_cargo_status(cargo_id, c_status.get())
            if success:
                self.show_toast(msg, "success")
                self.load_cargo_data()
                popup.destroy()

        def delete():
            success, msg = self.db.delete_cargo(cargo_id)
            if success:
                self.show_toast(msg, "success")
                self.load_cargo_data()
                self.load_activity_logs()
                popup.destroy()

        btn_frame = ctk.CTkFrame(f, fg_color="transparent")
        btn_frame.pack(pady=20, fill="x")
        
        ctk.CTkButton(btn_frame, text="Sil", fg_color="#dc3545", hover_color="#c82333", width=100, command=delete).pack(side="left", padx=20)
        ctk.CTkButton(btn_frame, text="Güncelle", fg_color="#28a745", hover_color="#218838", width=100, command=update).pack(side="right", padx=20)        

    # --- 4. EKLEME, DÜZENLEME VE SATIŞ MODÜLLERİ ---
    def open_add_popup(self):
        if hasattr(self, "add_popup") and self.add_popup is not None and self.add_popup.winfo_exists():
            self.add_popup.lift()
            self.add_popup.focus()
            return
        
        self.add_popup = ctk.CTkToplevel(self)
        self.add_popup.title("Envantere Ekle")
        self.add_popup.geometry("650x450")
        self.add_popup.attributes("-topmost", True)
        self.add_popup.grab_set()
        
        self.add_tabs = ctk.CTkTabview(self.add_popup, fg_color=("gray95", "#212124"))
        self.add_tabs.pack(padx=20, pady=20, expand=True, fill="both")
        
        tab_single = self.add_tabs.add("Tekli Araç Ekle")
        tab_lot = self.add_tabs.add("Toplu / Lot Ekle")
        
        # --- TEKLİ EKLE ---
        tab_single.grid_columnconfigure((0,1), weight=1)
        self.c_brand = ctk.CTkComboBox(tab_single, values=["Hot Wheels", "Matchbox", "Mini GT", "Inno64", "Tarmac"], state="readonly")
        self.c_brand.grid(row=0, column=0, pady=15, padx=15, sticky="ew")
        self.c_brand.set("Hot Wheels")
        self.e_model = ctk.CTkEntry(tab_single, placeholder_text="Model Adı (Örn: R34 Skyline)")
        self.e_model.grid(row=0, column=1, pady=15, padx=15, sticky="ew")
        self.c_type = ctk.CTkComboBox(tab_single, values=["Regular", "Premium", "TH", "STH", "Chase", "Zamac"], state="readonly")
        self.c_type.grid(row=1, column=0, pady=15, padx=15, sticky="ew")
        self.c_type.set("Regular")
        self.c_box = ctk.CTkComboBox(tab_single, values=["Kapalı (Mint)", "Kapalı (Hasarlı)", "Açık (Loose)"], state="readonly")
        self.c_box.grid(row=1, column=1, pady=15, padx=15, sticky="ew")
        self.c_box.set("Kapalı (Mint)")
        self.e_qty = ctk.CTkEntry(tab_single, placeholder_text="Adet (Sayısal)")
        self.e_qty.grid(row=2, column=0, pady=15, padx=15, sticky="ew")
        self.e_qty.insert(0, "1")
        self.e_cost = ctk.CTkEntry(tab_single, placeholder_text="Toplam Maliyet (TL)")
        self.e_cost.grid(row=2, column=1, pady=15, padx=15, sticky="ew")
        self.btn_save = ctk.CTkButton(tab_single, text="Stoğa Ekle", command=self.validate_and_save)
        self.btn_save.grid(row=3, column=0, columnspan=2, pady=20)

        # --- LOT EKLE ---
        tab_lot.grid_columnconfigure(0, weight=1)
        self.e_lot_name = ctk.CTkEntry(tab_lot, placeholder_text="Lot / Paket Adı (Örn: JDM 5'li Set)")
        self.e_lot_name.grid(row=0, column=0, pady=(30, 15), padx=40, sticky="ew")
        self.e_lot_qty = ctk.CTkEntry(tab_lot, placeholder_text="Lot İçindeki Toplam Araç Sayısı")
        self.e_lot_qty.grid(row=1, column=0, pady=15, padx=40, sticky="ew")
        self.e_lot_cost = ctk.CTkEntry(tab_lot, placeholder_text="Lotun Toplam Maliyeti (TL)")
        self.e_lot_cost.grid(row=2, column=0, pady=15, padx=40, sticky="ew")
        self.btn_save_lot = ctk.CTkButton(tab_lot, text="Lot Olarak Stoğa Ekle", fg_color="#17a2b8", hover_color="#138496", command=self.validate_and_save_lot)
        self.btn_save_lot.grid(row=3, column=0, pady=25)

    def validate_and_save(self):
        self.btn_save.configure(state="disabled")
        b, m, t, bx = self.c_brand.get(), self.e_model.get().strip(), self.c_type.get(), self.c_box.get()
        q, c = self.e_qty.get().strip(), self.e_cost.get().strip()
        if not m or not q or not c:
            self.show_toast("Zorunlu alanları doldurun!", "error")
            self.btn_save.configure(state="normal")
            return
        if q.isdigit() and int(q) > 0:
            try:
                unit_cost = float(c) / int(q)
                success, msg = self.db.insert_inventory(b, m, t, bx, int(q), unit_cost)
                if success:
                    self.show_toast("Başarıyla Eklendi!", "success")
                    self.apply_filters()
                    self.add_popup.destroy()
            except ValueError: self.show_toast("Maliyet sayısal olmalı!", "error")
        else:
            self.show_toast("Adet geçerli bir sayı olmalı!", "error")
        if hasattr(self, "add_popup") and self.add_popup.winfo_exists(): self.btn_save.configure(state="normal")

    def validate_and_save_lot(self):
        self.btn_save_lot.configure(state="disabled")
        m, q, c = self.e_lot_name.get().strip(), self.e_lot_qty.get().strip(), self.e_lot_cost.get().strip()
        if not m or not q or not c:
            self.show_toast("Zorunlu alanları doldurun!", "error")
            self.btn_save_lot.configure(state="normal")
            return
        if q.isdigit() and int(q) > 0:
            try:
                unit_cost = float(c) / int(q)
                success, msg = self.db.insert_inventory("Karışık Lot", m, "Lot", "Karışık", int(q), unit_cost)
                if success:
                    self.show_toast("Lot Başarıyla Eklendi!", "success")
                    self.apply_filters()
                    self.add_popup.destroy()
            except ValueError: self.show_toast("Maliyet sayısal olmalı!", "error")
        else:
            self.show_toast("Adet geçerli bir sayı olmalı!", "error")
        if hasattr(self, "add_popup") and self.add_popup.winfo_exists(): self.btn_save_lot.configure(state="normal")

    def open_edit_popup(self):
        selected = self.tree.selection()
        if not selected:
            self.show_toast("Lütfen düzenlenecek aracı seçin!", "error")
            return
            
        item_id = self.tree.item(selected[0])['values'][0]
        item_data = self.db.get_item(item_id)
        if not item_data: return
        brand, model, v_type, box, qty, cost = item_data

        if hasattr(self, "edit_popup") and self.edit_popup is not None and self.edit_popup.winfo_exists():
            self.edit_popup.lift()
            self.edit_popup.focus()
            return

        self.edit_popup = ctk.CTkToplevel(self)
        self.edit_popup.title(f"Düzenle: {model}")
        self.edit_popup.geometry("700x400")
        self.edit_popup.attributes("-topmost", True)
        self.edit_popup.grab_set()
        
        f = ctk.CTkFrame(self.edit_popup, fg_color=("gray95", "#212124"))
        f.pack(padx=20, pady=20, expand=True, fill="both")
        f.grid_columnconfigure((0,1), weight=1)

        self.edit_brand = ctk.CTkComboBox(f, values=["Hot Wheels", "Matchbox", "Mini GT", "Inno64", "Tarmac"], state="readonly")
        self.edit_brand.grid(row=0, column=0, pady=15, padx=20, sticky="ew")
        self.edit_brand.set(brand)
        self.edit_model = ctk.CTkEntry(f, placeholder_text="Model Adı")
        self.edit_model.grid(row=0, column=1, pady=15, padx=20, sticky="ew")
        self.edit_model.insert(0, model)
        self.edit_type = ctk.CTkComboBox(f, values=["Regular", "Premium", "TH", "STH", "Chase", "Zamac"], state="readonly")
        self.edit_type.grid(row=1, column=0, pady=15, padx=20, sticky="ew")
        self.edit_type.set(v_type)
        self.edit_box = ctk.CTkComboBox(f, values=["Kapalı (Mint)", "Kapalı (Hasarlı)", "Açık (Loose)"], state="readonly")
        self.edit_box.grid(row=1, column=1, pady=15, padx=20, sticky="ew")
        self.edit_box.set(box)
        self.edit_qty = ctk.CTkEntry(f, placeholder_text="Adet")
        self.edit_qty.grid(row=2, column=0, pady=15, padx=20, sticky="ew")
        self.edit_qty.insert(0, str(qty))
        self.edit_cost = ctk.CTkEntry(f, placeholder_text="Birim Maliyet (TL)")
        self.edit_cost.grid(row=2, column=1, pady=15, padx=20, sticky="ew")
        self.edit_cost.insert(0, str(cost))
        
        self.btn_update = ctk.CTkButton(f, text="Güncelle", command=lambda: self.process_update(item_id))
        self.btn_update.grid(row=3, column=0, columnspan=2, pady=30)

    def process_update(self, item_id):
        self.btn_update.configure(state="disabled")
        brand, model = self.edit_brand.get(), self.edit_model.get().strip()
        v_type, box = self.edit_type.get(), self.edit_box.get()
        qty, cost = self.edit_qty.get().strip(), self.edit_cost.get().strip()

        if not model or not qty or not cost:
            self.show_toast("Zorunlu alanları doldurun!", "error")
            self.btn_update.configure(state="normal")
            return
        if not qty.isdigit() or int(qty) < 0:
            self.show_toast("Adet geçerli sayı olmalı!", "error")
            self.btn_update.configure(state="normal")
            return
            
        try:
            success, msg = self.db.update_inventory(item_id, brand, model, v_type, box, int(qty), float(cost))
            if success:
                self.show_toast("Güncellendi!", "success")
                self.apply_filters()
                self.edit_popup.destroy()
        except ValueError:
            self.show_toast("Maliyet sayısal olmalı!", "error")
        finally:
            if hasattr(self, "edit_popup") and self.edit_popup.winfo_exists():
                self.btn_update.configure(state="normal")
        
    def open_sell_popup(self):
        selected = self.tree.selection()
        if not selected: 
            return self.show_toast("Lütfen satılacak aracı seçin!", "error")
            
        item_data = self.tree.item(selected[0])['values']
        item_id, model, qty = item_data[0], item_data[2], item_data[5]
        
        if qty <= 0: return self.show_toast("Bu aracın stoğu zaten bitmiş!", "error")
        
        if hasattr(self, "sell_popup") and self.sell_popup is not None and self.sell_popup.winfo_exists():
            self.sell_popup.lift()
            self.sell_popup.focus()
            return
            
        self.sell_popup = ctk.CTkToplevel(self)
        self.sell_popup.title(f"Satış Yap: {model}")
        self.sell_popup.geometry("450x400")
        self.sell_popup.attributes("-topmost", True)
        self.sell_popup.grab_set()
        
        self.sell_frame = ctk.CTkFrame(self.sell_popup, fg_color=("gray95", "#212124"))
        self.sell_frame.pack(padx=20, pady=20, expand=True, fill="both")
        
        ctk.CTkLabel(self.sell_frame, text="Hangi Platformdan Satıldı?", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(15, 20))
        
        # Platformları Buton Olarak Soruyoruz
        platforms = [
            ("Dolap (%13 Kesinti)", "Dolap (%13)", "#ff4757", "white"),
            ("Gardrops (%5 Kesinti)", "Gardrops (%5)", "#ff7f50", "white"),
            ("Sahibinden Param Güvende (%10)", "Sahibinden Param Güvende (%10)", "#f1c40f", "black"),
            ("Elden / Havale (%0 Kesinti)", "Elden Satış (%0)", "#2ecc71", "black")
        ]
        
        for text, val, bg_color, fg_color in platforms:
            ctk.CTkButton(self.sell_frame, text=text, fg_color=bg_color, text_color=fg_color, 
                          hover_color="gray50", font=ctk.CTkFont(weight="bold"), height=35,
                          command=lambda v=val: self.show_sell_details(item_id, model, qty, v)).pack(pady=8, fill="x", padx=30)

    def show_sell_details(self, item_id, model, max_qty, selected_platform):
        # Frame içindeki platform butonlarını temizleyip fiyat/adet ekranını yüklüyoruz
        for widget in self.sell_frame.winfo_children():
            widget.destroy()
            
        ctk.CTkLabel(self.sell_frame, text=f"Platform: {selected_platform.split('(')[0]}", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(15, 5))
        ctk.CTkLabel(self.sell_frame, text=f"Stokta: {max_qty} Adet | {model}", text_color="gray60").pack(pady=(0, 20))
        
        self.s_qty = ctk.CTkEntry(self.sell_frame, placeholder_text="Satılacak Adet")
        self.s_qty.pack(pady=10, padx=40, fill="x")
        self.s_qty.insert(0, "1")
        
        self.s_price = ctk.CTkEntry(self.sell_frame, placeholder_text="Birim Satış Fiyatı (TL)")
        self.s_price.pack(pady=10, padx=40, fill="x")
        
        self.selected_plat = selected_platform
        
        ctk.CTkButton(self.sell_frame, text="Satışı Onayla", fg_color="#28a745", hover_color="#218838", font=ctk.CTkFont(weight="bold"), height=40,
                      command=lambda: self.process_sale(item_id, max_qty)).pack(pady=30)

    def process_sale(self, item_id, max_qty):
        q, p, plat = self.s_qty.get().strip(), self.s_price.get().strip(), self.selected_plat
        
        if not q.isdigit() or int(q) <= 0 or int(q) > max_qty:
            return self.show_toast(f"Geçerli bir adet girin (Maks: {max_qty})", "error")
            
        try:
            p_float = float(p)
            if p_float <= 0: return self.show_toast("Fiyat 0'dan büyük olmalı!", "error")
            
            rate = 0.0
            p_name = "Elden"
            if "Sahibinden" in plat: rate, p_name = 0.10, "Sahibinden"
            elif "Dolap" in plat: rate, p_name = 0.13, "Dolap"
            elif "Gardrops" in plat: rate, p_name = 0.05, "Gardrops"
            
            net = (p_float * int(q)) * (1 - rate)
            success, msg = self.db.sell_item(item_id, int(q), p_name, p_float, rate, net)
            
            if success:
                self.show_toast("Satış işlendi!", "success")
                self.apply_filters()
                self.sell_popup.destroy()
            else:
                self.show_toast("Veritabanı Hatası", "error")
        except ValueError: 
            self.show_toast("Fiyat sayısal olmalı!", "error")

if __name__ == "__main__":
    app = HotWheelsTracker()
    app.mainloop()