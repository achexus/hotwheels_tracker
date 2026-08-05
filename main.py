import customtkinter as ctk
from tkinter import ttk
import difflib
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from database import DBManager

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class HotWheelsTracker(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.db = DBManager()
        
        self.title("Koleksiyon & Ticaret Yöneticisi")
        self.geometry("1200x750")
        self.minsize(1050, 650)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color="#1e1e21")
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(6, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="HW Tracker", font=ctk.CTkFont(size=22, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(30, 40))

        self.create_nav_button("Ana Sayfa (Özet)", 1, "dash")
        self.create_nav_button("Envanter (Depo)", 2, "depo")
        self.create_nav_button("Ayarlar & Geçmiş", 3, "ayarlar")

        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="#141415")
        self.main_frame.grid(row=0, column=1, sticky="nsew")
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        self.pages = {}
        self.setup_dashboard_page()
        self.setup_depo_page()
        self.setup_settings_page()
        self.select_page("dash")
        self.load_table_data()

        # ARTI BUTONU HATASI DÜZELTİLDİ: bg_color="transparent" eklendi.
        self.fab = ctk.CTkButton(self, text="+", width=55, height=55, corner_radius=30, 
                                 font=ctk.CTkFont(size=28, weight="bold"), fg_color="#3B8ED0", hover_color="#2B6B9E",
                                 bg_color="transparent",
                                 command=self.open_add_popup)
        self.fab.place(relx=0.95, rely=0.92, anchor="center")

    def create_nav_button(self, text, row, page_name):
        btn = ctk.CTkButton(self.sidebar_frame, text=text, fg_color="transparent", text_color="gray70", anchor="w", font=ctk.CTkFont(size=14), command=lambda: self.select_page(page_name))
        btn.grid(row=row, column=0, padx=15, pady=5, sticky="ew")

    def select_page(self, page_name):
        for name, page in self.pages.items():
            if name == page_name:
                page.grid(row=0, column=0, sticky="nsew", padx=30, pady=30)
            else:
                page.grid_forget()
        if page_name == "dash": self.update_dashboard_stats()
        elif page_name == "depo": self.load_table_data()
        elif page_name == "ayarlar": self.load_sales_history()

    # --- 1. DASHBOARD SAYFASI (Grafik Eklendi) ---
    def setup_dashboard_page(self):
        page = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.pages["dash"] = page
        page.grid_columnconfigure((0, 1, 2), weight=1)
        page.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(page, text="Sistem Özeti", font=ctk.CTkFont(size=26, weight="bold")).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 25))

        card_bg = "#212124"
        card1 = ctk.CTkFrame(page, height=110, corner_radius=12, fg_color=card_bg)
        card1.grid(row=1, column=0, padx=(0, 10), sticky="ew")
        ctk.CTkLabel(card1, text="Toplam Net Varlık (Stok)", font=ctk.CTkFont(size=13), text_color="gray60").pack(pady=(15, 2), padx=20, anchor="w")
        self.lbl_assets = ctk.CTkLabel(card1, text="₺ 0.00", font=ctk.CTkFont(size=26, weight="bold"), text_color="#F8F8F2")
        self.lbl_assets.pack(pady=(0, 15), padx=20, anchor="w")

        card2 = ctk.CTkFrame(page, height=110, corner_radius=12, fg_color=card_bg)
        card2.grid(row=1, column=1, padx=10, sticky="ew")
        ctk.CTkLabel(card2, text="Gerçekleşen Net Kar/Zarar", font=ctk.CTkFont(size=13), text_color="gray60").pack(pady=(15, 2), padx=20, anchor="w")
        self.lbl_profit = ctk.CTkLabel(card2, text="₺ 0.00", font=ctk.CTkFont(size=26, weight="bold"), text_color="#50FA7B")
        self.lbl_profit.pack(pady=(0, 15), padx=20, anchor="w")

        card3 = ctk.CTkFrame(page, height=110, corner_radius=12, fg_color=card_bg)
        card3.grid(row=1, column=2, padx=(10, 0), sticky="ew")
        ctk.CTkLabel(card3, text="Toplam Stok Adedi", font=ctk.CTkFont(size=13), text_color="gray60").pack(pady=(15, 2), padx=20, anchor="w")
        self.lbl_stock = ctk.CTkLabel(card3, text="0 Adet", font=ctk.CTkFont(size=26, weight="bold"), text_color="#8BE9FD")
        self.lbl_stock.pack(pady=(0, 15), padx=20, anchor="w")

        # Grafik Alanı (Alt Kısım)
        self.graph_frame = ctk.CTkFrame(page, corner_radius=12, fg_color="#212124")
        self.graph_frame.grid(row=2, column=0, columnspan=3, pady=(20, 0), sticky="nsew")

    def update_dashboard_stats(self):
        stock, assets, profit = self.db.get_dashboard_stats()
        self.lbl_stock.configure(text=f"{stock} Adet")
        self.lbl_assets.configure(text=f"₺ {assets:,.2f}")
        self.lbl_profit.configure(text=f"₺ {profit:,.2f}", text_color="#50FA7B" if profit >= 0 else "#FF5555")
        self.update_graph()

    def update_graph(self):
        # Önceki grafiği temizle
        for widget in self.graph_frame.winfo_children():
            widget.destroy()
            
        inventory = self.db.get_inventory()
        if not inventory:
            ctk.CTkLabel(self.graph_frame, text="Grafik oluşturulabilmesi için stoğa araç eklemelisiniz.", text_color="gray50").pack(expand=True)
            return
            
        # Verileri markalara göre topla
        brands = {}
        for item in inventory:
            brand = item[1] # 1. index marka
            qty = item[5]   # 5. index adet
            brands[brand] = brands.get(brand, 0) + qty
            
        # Matplotlib Pasta Grafiği Çizimi
        fig, ax = plt.subplots(figsize=(6, 4), facecolor='#212124')
        ax.set_facecolor('#212124')
        
        colors = ['#3B8ED0', '#50FA7B', '#FFB86C', '#FF5555', '#BD93F9']
        wedges, texts, autotexts = ax.pie(brands.values(), labels=brands.keys(), autopct='%1.1f%%', 
                                          colors=colors, textprops={'color':"w", 'weight':'bold'})
        
        ax.set_title("Stoktaki Marka Dağılımı", color="white", pad=15, weight="bold")
        
        canvas = FigureCanvasTkAgg(fig, master=self.graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(expand=True, fill="both", padx=10, pady=10)

    # --- 2. DEPO SAYFASI ---
    def setup_depo_page(self):
        page = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.pages["depo"] = page
        page.grid_rowconfigure(2, weight=1)
        page.grid_columnconfigure(0, weight=1)

        top_frame = ctk.CTkFrame(page, fg_color="transparent")
        top_frame.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        top_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(top_frame, text="Depo Envanteri", font=ctk.CTkFont(size=26, weight="bold")).grid(row=0, column=0, sticky="w")
        self.search_entry = ctk.CTkEntry(top_frame, placeholder_text="Model Ara...", width=250)
        self.search_entry.grid(row=0, column=2, sticky="e")
        self.search_entry.bind("<KeyRelease>", self.search_inventory)
        ctk.CTkButton(top_frame, text="Temizle", width=60, command=self.clear_search).grid(row=0, column=3, padx=(10,0))

        action_frame = ctk.CTkFrame(page, fg_color="transparent")
        action_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkButton(action_frame, text="Seçili Aracı Sat", fg_color="#28a745", hover_color="#218838", command=self.open_sell_popup).pack(side="left", padx=(0, 10))
        ctk.CTkButton(action_frame, text="Düzenle", fg_color="#ffc107", hover_color="#e0a800", text_color="black", command=self.open_edit_popup).pack(side="left", padx=(0, 10))
        ctk.CTkButton(action_frame, text="Seçili Aracı Sil", fg_color="#dc3545", hover_color="#c82333", command=self.delete_selected_item).pack(side="left")

        self.style = ttk.Style(self)
        self.style.theme_use("default")
        self.style.configure("Treeview", background="#212124", foreground="#F8F8F2", rowheight=35, fieldbackground="#212124", borderwidth=0)
        self.style.map('Treeview', background=[('selected', '#3B8ED0')])
        self.style.configure("Treeview.Heading", background="#1a1a1c", foreground="white", font=('Segoe UI', 10, 'bold'), borderwidth=0)

        columns = ("id", "marka", "model", "tip", "kutu", "adet", "maliyet", "durum")
        self.tree = ttk.Treeview(page, columns=columns, show="headings")
        for col, text in zip(columns, ["ID", "Marka", "Model", "Tür", "Kutu", "Adet", "Birim Maliyet", "Durum"]):
            self.tree.heading(col, text=text)
            self.tree.column(col, anchor="center")
        
        self.tree.column("id", width=40)
        self.tree.column("adet", width=60)
        self.tree.grid(row=2, column=0, sticky="nsew")

    def load_table_data(self, search_term=""):
        for item in self.tree.get_children():
            self.tree.delete(item)
        rows = self.db.get_inventory(search_term)
        for row in rows:
            formatted_row = list(row)
            formatted_row[6] = f"₺ {row[6]:.2f}"
            tags = ('sold',) if formatted_row[7] == "Tükendi" else ()
            self.tree.insert("", "end", values=formatted_row, tags=tags)
        self.tree.tag_configure('sold', foreground='gray50')
        self.update_dashboard_stats()

    def search_inventory(self, event):
        self.load_table_data(self.search_entry.get().strip())

    def clear_search(self):
        self.search_entry.delete(0, "end")
        self.load_table_data()

    # --- 3. AYARLAR & İŞLEM GEÇMİŞİ SAYFASI ---
    def setup_settings_page(self):
        page = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.pages["ayarlar"] = page
        page.grid_rowconfigure(2, weight=1)
        page.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(page, text="Ayarlar & İşlem Geçmişi", font=ctk.CTkFont(size=26, weight="bold")).grid(row=0, column=0, sticky="w", pady=(0, 20))

        action_frame = ctk.CTkFrame(page, fg_color="transparent")
        action_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkButton(action_frame, text="Seçili Satışı İptal Et (Geri Al)", fg_color="#ffc107", hover_color="#e0a800", text_color="black", command=self.undo_selected_sale).pack(side="left")

        columns = ("id", "model", "platform", "adet", "fiyat", "net", "tarih")
        self.sales_tree = ttk.Treeview(page, columns=columns, show="headings")
        for col, text in zip(columns, ["İşlem ID", "Model", "Platform", "Adet", "Birim Satış", "Net Gelir", "Tarih"]):
            self.sales_tree.heading(col, text=text)
            self.sales_tree.column(col, anchor="center")
        
        self.sales_tree.column("id", width=60)
        self.sales_tree.column("adet", width=60)
        self.sales_tree.grid(row=2, column=0, sticky="nsew")

    def load_sales_history(self):
        for item in self.sales_tree.get_children():
            self.sales_tree.delete(item)
        rows = self.db.get_sales_history()
        for row in rows:
            formatted_row = list(row)
            formatted_row[4] = f"₺ {row[4]:.2f}"
            formatted_row[5] = f"₺ {row[5]:.2f}"
            self.sales_tree.insert("", "end", values=formatted_row)

    def undo_selected_sale(self):
        selected = self.sales_tree.selection()
        if not selected:
            self.show_toast("Lütfen geri alınacak satışı seçin!", "error")
            return
            
        sale_id = self.sales_tree.item(selected[0])['values'][0]
        success, msg = self.db.revert_sale(sale_id)
        if success:
            self.show_toast("Satış iptal edildi, ürün stoğa eklendi.", "success")
            self.load_sales_history()
            self.update_dashboard_stats()

    # --- BİLDİRİM SİSTEMİ ---
    def show_toast(self, message, m_type="success"):
        if hasattr(self, "toast_frame") and self.toast_frame.winfo_exists():
            self.toast_frame.destroy()
        color = "#28a745" if m_type == "success" else "#dc3545"
        self.toast_frame = ctk.CTkLabel(self, text=message, fg_color=color, text_color="white", corner_radius=8, font=ctk.CTkFont(weight="bold"), padx=15, pady=10)
        self.toast_frame.place(relx=0.5, rely=0.08, anchor="center")
        self.after(3000, self.toast_frame.destroy)

    def show_undo_toast(self, message, item_id):
        if hasattr(self, "toast_frame") and self.toast_frame.winfo_exists():
            self.toast_frame.destroy()
        self.toast_frame = ctk.CTkFrame(self, fg_color="#343a40", corner_radius=8)
        self.toast_frame.place(relx=0.5, rely=0.08, anchor="center")
        ctk.CTkLabel(self.toast_frame, text=message, text_color="white", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(15, 10), pady=10)
        ctk.CTkButton(self.toast_frame, text="Geri Al", width=60, height=24, fg_color="#17a2b8", hover_color="#138496", 
                      command=lambda: self.undo_delete(item_id)).pack(side="right", padx=(0, 15), pady=10)
        self.after(6000, lambda: self.toast_frame.destroy() if self.toast_frame.winfo_exists() else None)

    def undo_delete(self, item_id):
        success, msg = self.db.restore_item(item_id)
        if success:
            self.show_toast("Silinen araç stoğa geri getirildi!", "success")
            self.load_table_data()

    # --- YENİ: NLP (DOĞAL DİL) & GLOBAL DB AKILLI ANALİZ SİSTEMİ ---
    def analyze_smart_text(self):
        text = self.e_smart_text.get().strip().lower()
        if not text: return

        brands = {"hot wheels": "Hot Wheels", "matchbox": "Matchbox", "mini gt": "Mini GT", "inno64": "Inno64", "tarmac": "Tarmac"}
        detected_brand = "Hot Wheels"
        for key, val in brands.items():
            if key in text:
                detected_brand = val
                text = text.replace(key, "")
                break
        self.c_brand.set(detected_brand)

        types = {"premium": "Premium", "sth": "STH", "super treasure hunt": "STH", "th": "TH", "treasure hunt": "TH", "chase": "Chase", "zamac": "Zamac"}
        detected_type = "Regular"
        for key, val in types.items():
            if key in text:
                detected_type = val
                text = text.replace(key, "")
                break
        self.c_type.set(detected_type)

        cleaned_model_text = text.strip().title()
        
        global_models = self.db.get_all_global_models()
        if global_models:
            model_names = [m[1] for m in global_models]
            matches = difflib.get_close_matches(cleaned_model_text, model_names, n=1, cutoff=0.6)
            if matches:
                cleaned_model_text = matches[0]
        
        self.e_model.delete(0, "end")
        self.e_model.insert(0, cleaned_model_text)
        self.show_toast("Metin analiz edildi ve form dolduruldu!", "success")

    # --- EKLEME VE DÜZENLEME MODÜLLERİ ---
    def open_add_popup(self):
        if hasattr(self, "add_popup") and self.add_popup is not None and self.add_popup.winfo_exists():
            self.add_popup.lift()
            self.add_popup.focus()
            return
        self.add_popup = ctk.CTkToplevel(self)
        self.add_popup.title("Araç Ekle & Akıllı Okuma")
        self.add_popup.geometry("700x500")
        self.add_popup.attributes("-topmost", True)
        self.add_popup.grab_set()
        
        f = ctk.CTkFrame(self.add_popup, fg_color="#212124")
        f.pack(padx=20, pady=20, expand=True, fill="both")
        f.grid_columnconfigure((0,1), weight=1)

        smart_frame = ctk.CTkFrame(f, fg_color="#2c2c2f", corner_radius=10)
        smart_frame.grid(row=0, column=0, columnspan=2, pady=(15, 10), padx=20, sticky="ew")
        smart_frame.grid_columnconfigure(0, weight=1)
        
        ctk.CTkLabel(smart_frame, text="Akıllı Ekle (İlan Metni, Kutu Yazısı veya Barkod Sonucu):", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=0, columnspan=2, pady=(10, 5), padx=10, sticky="w")
        self.e_smart_text = ctk.CTkEntry(smart_frame, placeholder_text="Örn: Hot Wheels Premium Nissan Skyline R34")
        self.e_smart_text.grid(row=1, column=0, pady=(0, 10), padx=(10, 5), sticky="ew")
        
        ctk.CTkButton(smart_frame, text="Çözümle", width=80, fg_color="#ffc107", hover_color="#e0a800", text_color="black", command=self.analyze_smart_text).grid(row=1, column=1, pady=(0, 10), padx=(0, 10))

        self.c_brand = ctk.CTkComboBox(f, values=["Hot Wheels", "Matchbox", "Mini GT", "Inno64", "Tarmac"], state="readonly")
        self.c_brand.grid(row=1, column=0, pady=15, padx=20, sticky="ew")
        self.e_model = ctk.CTkEntry(f, placeholder_text="Model Adı (Örn: R34 Skyline)")
        self.e_model.grid(row=1, column=1, pady=15, padx=20, sticky="ew")
        self.c_type = ctk.CTkComboBox(f, values=["Regular", "Premium", "TH", "STH", "Chase", "Zamac"], state="readonly")
        self.c_type.grid(row=2, column=0, pady=15, padx=20, sticky="ew")
        self.c_box = ctk.CTkComboBox(f, values=["Kapalı (Mint)", "Kapalı (Hasarlı)", "Açık (Loose)"], state="readonly")
        self.c_box.grid(row=2, column=1, pady=15, padx=20, sticky="ew")
        self.e_qty = ctk.CTkEntry(f, placeholder_text="Adet (Sayısal)")
        self.e_qty.grid(row=3, column=0, pady=15, padx=20, sticky="ew")
        self.e_cost = ctk.CTkEntry(f, placeholder_text="Toplam Maliyet (TL)")
        self.e_cost.grid(row=3, column=1, pady=15, padx=20, sticky="ew")
        
        self.btn_save = ctk.CTkButton(f, text="Stoğa Ekle", command=self.validate_and_save)
        self.btn_save.grid(row=4, column=0, columnspan=2, pady=20)

    def validate_and_save(self):
        self.btn_save.configure(state="disabled")
        brand, model = self.c_brand.get(), self.e_model.get().strip()
        v_type, box = self.c_type.get(), self.c_box.get()
        qty, cost = self.e_qty.get().strip(), self.e_cost.get().strip()

        if not model or not qty or not cost:
            self.show_toast("Zorunlu alanları doldurun!", "error")
            self.btn_save.configure(state="normal")
            return
        if not qty.isdigit() or int(qty) <= 0:
            self.show_toast("Adet geçerli bir sayı olmalıdır!", "error")
            self.btn_save.configure(state="normal")
            return
        try:
            unit_cost = float(cost) / int(qty)
            success, msg = self.db.insert_inventory(brand, model, v_type, box, int(qty), unit_cost)
            if success:
                self.show_toast(f"{qty} adet {model} eklendi!", "success")
                self.load_table_data()
                self.add_popup.destroy()
        except ValueError:
            self.show_toast("Maliyet sayısal olmalıdır!", "error")
        finally:
            if hasattr(self, "add_popup") and self.add_popup.winfo_exists():
                self.btn_save.configure(state="normal")

    def open_edit_popup(self):
        selected = self.tree.selection()
        if not selected:
            self.show_toast("Lütfen düzenlenecek bir araç seçin!", "error")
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
        
        f = ctk.CTkFrame(self.edit_popup, fg_color="#212124")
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
        self.edit_qty = ctk.CTkEntry(f, placeholder_text="Adet (Sayısal)")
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
            self.show_toast("Adet geçerli bir sayı olmalıdır!", "error")
            self.btn_update.configure(state="normal")
            return
        try:
            success, msg = self.db.update_inventory(item_id, brand, model, v_type, box, int(qty), float(cost))
            if success:
                self.show_toast(f"{model} başarıyla güncellendi!", "success")
                self.load_table_data()
                self.edit_popup.destroy()
        except ValueError:
            self.show_toast("Maliyet sayısal olmalıdır!", "error")
        finally:
            if hasattr(self, "edit_popup") and self.edit_popup.winfo_exists():
                self.btn_update.configure(state="normal")

    # --- SATIŞ VE SİLME MODÜLLERİ ---
    def open_sell_popup(self):
        selected = self.tree.selection()
        if not selected:
            self.show_toast("Lütfen satılacak bir araç seçin!", "error")
            return
            
        item_data = self.tree.item(selected[0])['values']
        item_id, model, qty, status = item_data[0], item_data[2], item_data[5], item_data[7]
        
        if status == "Tükendi" or qty <= 0:
            self.show_toast("Bu aracın stoğu zaten tükenmiş!", "error")
            return

        if hasattr(self, "sell_popup") and self.sell_popup is not None and self.sell_popup.winfo_exists():
            self.sell_popup.lift()
            self.sell_popup.focus()
            return

        self.sell_popup = ctk.CTkToplevel(self)
        self.sell_popup.title(f"Satış Yap: {model}")
        self.sell_popup.geometry("450x450")
        self.sell_popup.attributes("-topmost", True)
        self.sell_popup.grab_set()

        f = ctk.CTkFrame(self.sell_popup, fg_color="#212124")
        f.pack(padx=20, pady=20, expand=True, fill="both")
        ctk.CTkLabel(f, text=f"Stokta: {qty} Adet", font=ctk.CTkFont(weight="bold")).pack(pady=10)

        self.s_qty = ctk.CTkEntry(f, placeholder_text="Satılacak Adet")
        self.s_qty.pack(pady=10, padx=20, fill="x")
        self.s_qty.insert(0, "1")

        self.s_price = ctk.CTkEntry(f, placeholder_text="Birim Satış Fiyatı (TL)")
        self.s_price.pack(pady=10, padx=20, fill="x")

        self.s_platform = ctk.CTkComboBox(f, values=["Elden Satış (%0)", "Sahibinden Param Güvende (%10)", "Dolap (%13)", "Gardrops (%5)"], state="readonly")
        self.s_platform.pack(pady=10, padx=20, fill="x")
        self.s_platform.set("Elden Satış (%0)")

        self.btn_confirm_sell = ctk.CTkButton(f, text="Satışı Onayla", fg_color="#28a745", hover_color="#218838", command=lambda: self.process_sale(item_id, qty))
        self.btn_confirm_sell.pack(pady=30)

    def process_sale(self, item_id, max_qty):
        qty_str, price_str, platform_selection = self.s_qty.get().strip(), self.s_price.get().strip(), self.s_platform.get()

        if not qty_str.isdigit() or int(qty_str) <= 0 or int(qty_str) > max_qty:
            self.show_toast(f"Geçerli bir adet girin (Maks: {max_qty})", "error")
            return
        try:
            qty_to_sell, price_float = int(qty_str), float(price_str)
            if price_float <= 0:
                self.show_toast("Fiyat 0'dan büyük olmalı!", "error")
                return

            commission_rate, platform_name = 0.0, "Elden"
            if "Sahibinden" in platform_selection: commission_rate, platform_name = 0.10, "Sahibinden"
            elif "Dolap" in platform_selection: commission_rate, platform_name = 0.13, "Dolap"
            elif "Gardrops" in platform_selection: commission_rate, platform_name = 0.05, "Gardrops"

            total_sale = price_float * qty_to_sell
            net_income = total_sale - (total_sale * commission_rate)

            success, msg = self.db.sell_item(item_id, qty_to_sell, platform_name, price_float, commission_rate, net_income)
            if success:
                self.show_toast("Satış başarıyla işlendi!", "success")
                self.load_table_data()
                self.sell_popup.destroy()
        except ValueError:
            self.show_toast("Fiyat sayısal olmalıdır!", "error")

    def delete_selected_item(self):
        selected = self.tree.selection()
        if not selected:
            self.show_toast("Lütfen silinecek bir araç seçin!", "error")
            return
            
        item_id = self.tree.item(selected[0])['values'][0]
        success, msg = self.db.delete_item(item_id)
        if success:
            self.load_table_data()
            self.show_undo_toast("Ürün envanterden silindi.", item_id)
        else:
            self.show_toast("Silme işlemi başarısız!", "error")

if __name__ == "__main__":
    app = HotWheelsTracker()
    app.mainloop()