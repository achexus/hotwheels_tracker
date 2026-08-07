import sqlite3
import shutil
import os
from datetime import datetime

class DBManager:
    def __init__(self, db_name="hotwheels.db"):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_name)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand TEXT NOT NULL,
                model_name TEXT NOT NULL,
                vehicle_type TEXT,
                box_condition TEXT,
                quantity INTEGER DEFAULT 1,
                unit_cost REAL NOT NULL,
                status TEXT DEFAULT 'Stokta',
                is_deleted BOOLEAN DEFAULT 0,
                listing_expiry DATE -- İlan Bitiş Süresi Alarmı İçin
            )
            ''')
            
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                inventory_id INTEGER,
                platform TEXT NOT NULL,
                quantity_sold INTEGER NOT NULL,
                sale_price_per_unit REAL NOT NULL,
                commission_rate REAL NOT NULL,
                net_income REAL NOT NULL,
                cost_at_sale REAL NOT NULL,
                sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(inventory_id) REFERENCES inventory(id)
            )
            ''')

            # YENİ: KARGO TABLOSU
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS cargos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                c_type TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT DEFAULT 'Bekliyor',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            ''')




            cursor.execute('''
            CREATE TABLE IF NOT EXISTS global_models (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                brand TEXT,
                model_name TEXT UNIQUE,
                vehicle_type TEXT
            )
            ''')

            # YENİ: LOG (İşlem Geçmişi) TABLOSU
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_type TEXT,
                description TEXT,
                log_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            ''')
            
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_model_name ON inventory(model_name)")
            conn.commit()

    def log_action(self, action_type, description):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO activity_logs (action_type, description) VALUES (?, ?)", (action_type, description))
                conn.commit()
        except:
            pass

    def get_logs(self):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT action_type, description, strftime('%Y-%m-%d %H:%M', log_date) FROM activity_logs ORDER BY id DESC LIMIT 100")
                return cursor.fetchall()
        except:
            return []

    def backup_database(self):
        try:
            backup_folder = "Backups"
            if not os.path.exists(backup_folder):
                os.makedirs(backup_folder)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = os.path.join(backup_folder, f"hw_backup_{timestamp}.db")
            shutil.copy2(self.db_name, backup_path)
            self.log_action("SİSTEM YEDEKLEME", f"Veritabanı yedeklendi: {backup_path}")
            return True, f"Yedek alındı: {backup_path}"
        except Exception as e:
            return False, str(e)

    def insert_inventory(self, brand, model, v_type, box, qty, cost):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO inventory (brand, model_name, vehicle_type, box_condition, quantity, unit_cost)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (brand, model, v_type, box, qty, cost))
                
                try:
                    cursor.execute("INSERT OR IGNORE INTO global_models (brand, model_name, vehicle_type) VALUES (?, ?, ?)", (brand, model, v_type))
                except:
                    pass
                conn.commit()
                self.log_action("EKLEME", f"{qty} adet {brand} {model} stoğa eklendi. (Maliyet: ₺{cost:.2f})")
                return True, "Başarılı"
        except Exception as e:
            return False, str(e)

    def get_all_global_models(self):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT brand, model_name, vehicle_type FROM global_models")
                return cursor.fetchall()
        except:
            return []

    def get_item(self, item_id):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT brand, model_name, vehicle_type, box_condition, quantity, unit_cost FROM inventory WHERE id = ?", (item_id,))
                return cursor.fetchone()
        except:
            return None

    def update_inventory(self, item_id, brand, model, v_type, box, qty, cost):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                status = "Stokta" if qty > 0 else "Tükendi"
                cursor.execute('''
                    UPDATE inventory 
                    SET brand=?, model_name=?, vehicle_type=?, box_condition=?, quantity=?, unit_cost=?, status=?
                    WHERE id=?
                ''', (brand, model, v_type, box, qty, cost, status, item_id))
                conn.commit()
                self.log_action("GÜNCELLEME", f"ID:{item_id} - {model} güncellendi.")
                return True, "Güncellendi"
        except Exception as e:
            return False, str(e)

    def get_inventory(self, search_term="", f_type="Tümü", f_box="Tümü"):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                query = "SELECT id, brand, model_name, vehicle_type, box_condition, quantity, unit_cost, status FROM inventory WHERE is_deleted = 0"
                params = []

                if search_term:
                    query += " AND model_name LIKE ?"
                    params.append(f'%{search_term}%')
                if f_type != "Tümü":
                    query += " AND vehicle_type = ?"
                    params.append(f_type)
                if f_box != "Tümü":
                    query += " AND box_condition = ?"
                    params.append(f_box)

                query += " ORDER BY CASE WHEN status = 'Stokta' THEN 1 ELSE 2 END, id DESC"
                cursor.execute(query, params)
                return cursor.fetchall()
        except Exception as e:
            return []

    def sell_item(self, item_id, qty_to_sell, platform, sale_price, commission, net_income):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT quantity, unit_cost, model_name FROM inventory WHERE id = ?", (item_id,))
                item = cursor.fetchone()
                if not item: return False, "Ürün bulunamadı!"
                
                current_qty, unit_cost, model_name = item[0], item[1], item[2]
                if current_qty < qty_to_sell: return False, "Stok yetersiz!"

                new_qty = current_qty - qty_to_sell
                status = "Tükendi" if new_qty == 0 else "Stokta"

                cursor.execute("UPDATE inventory SET quantity = ?, status = ? WHERE id = ?", (new_qty, status, item_id))
                cursor.execute('''
                    INSERT INTO sales (inventory_id, platform, quantity_sold, sale_price_per_unit, commission_rate, net_income, cost_at_sale)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (item_id, platform, qty_to_sell, sale_price, commission, net_income, unit_cost))
                conn.commit()
                self.log_action("SATIŞ", f"{qty_to_sell} adet {model_name} {platform} üzerinden satıldı. Net: ₺{net_income:.2f}")
                return True, "Satış başarılı"
        except Exception as e:
            return False, str(e)

    def delete_item(self, item_id):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT model_name FROM inventory WHERE id = ?", (item_id,))
                model = cursor.fetchone()[0]
                cursor.execute("UPDATE inventory SET is_deleted = 1, status = 'Silindi' WHERE id = ?", (item_id,))
                conn.commit()
                self.log_action("SİLME", f"ID:{item_id} - {model} silindi.")
                return True, "Ürün silindi"
        except Exception as e:
            return False, str(e)

    def restore_item(self, item_id):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT quantity, model_name FROM inventory WHERE id = ?", (item_id,))
                item = cursor.fetchone()
                if item:
                    status = "Stokta" if item[0] > 0 else "Tükendi"
                    cursor.execute("UPDATE inventory SET is_deleted = 0, status = ? WHERE id = ?", (status, item_id))
                    conn.commit()
                    self.log_action("GERİ ALMA", f"ID:{item_id} - {item[1]} silinmekten kurtarıldı.")
                    return True, "Geri yüklendi"
                return False, "Ürün bulunamadı"
        except Exception as e:
            return False, str(e)

    def get_sales_history(self):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT s.id, i.model_name, s.platform, s.quantity_sold, s.sale_price_per_unit, s.net_income, strftime('%Y-%m-%d %H:%M', s.sale_date) 
                    FROM sales s
                    JOIN inventory i ON s.inventory_id = i.id
                    ORDER BY s.id DESC
                ''')
                return cursor.fetchall()
        except Exception as e:
            return []

    def revert_sale(self, sale_id):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT inventory_id, quantity_sold, platform FROM sales WHERE id = ?", (sale_id,))
                sale = cursor.fetchone()
                if not sale: return False, "Satış bulunamadı."
                
                inv_id, qty_sold, platform = sale[0], sale[1], sale[2]
                
                cursor.execute("SELECT quantity, model_name FROM inventory WHERE id = ?", (inv_id,))
                inv_item = cursor.fetchone()
                if inv_item:
                    new_qty = inv_item[0] + qty_sold
                    cursor.execute("UPDATE inventory SET quantity = ?, status = 'Stokta' WHERE id = ?", (new_qty, inv_id))
                
                cursor.execute("DELETE FROM sales WHERE id = ?", (sale_id,))
                conn.commit()
                self.log_action("SATIŞ İPTAL", f"ID:{sale_id} satış ({platform}) iptal edildi, {qty_sold} adet {inv_item[1]} stoğa döndü.")
                return True, "Satış iptal edildi."
        except Exception as e:
            return False, str(e)

    def get_dashboard_stats(self, period="all"):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT SUM(quantity), SUM(quantity * unit_cost) FROM inventory WHERE is_deleted = 0 AND quantity > 0")
                inv_data = cursor.fetchone()
                total_stock = inv_data[0] if inv_data[0] else 0
                total_assets = inv_data[1] if inv_data[1] else 0.0

                query = "SELECT SUM(net_income - (cost_at_sale * quantity_sold)) FROM sales"
                if period == "month":
                    query += " WHERE strftime('%Y-%m', sale_date) = strftime('%Y-%m', 'now')"
                elif period == "year":
                    query += " WHERE strftime('%Y', sale_date) = strftime('%Y', 'now')"
                
                cursor.execute(query)
                profit_data = cursor.fetchone()
                realized_profit = profit_data[0] if profit_data[0] else 0.0

                return total_stock, total_assets, realized_profit
        except Exception as e:
            return 0, 0.0, 0.0

    def get_platform_stats(self, period="all"):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                query = "SELECT platform, SUM(net_income) FROM sales"
                if period == "month":
                    query += " WHERE strftime('%Y-%m', sale_date) = strftime('%Y-%m', 'now')"
                elif period == "year":
                    query += " WHERE strftime('%Y', sale_date) = strftime('%Y', 'now')"
                
                query += " GROUP BY platform"
                cursor.execute(query)
                return cursor.fetchall()
        except:
            return []

    def get_platform_stats(self, period="all"):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                query = "SELECT platform, SUM(net_income) FROM sales"
                if period == "month":
                    query += " WHERE strftime('%Y-%m', sale_date) = strftime('%Y-%m', 'now')"
                elif period == "year":
                    query += " WHERE strftime('%Y', sale_date) = strftime('%Y', 'now')"
                
                query += " GROUP BY platform"
                cursor.execute(query)
                return cursor.fetchall()
        except:
            return []

    def insert_cargo(self, c_type, description, status="Bekliyor"):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO cargos (c_type, description, status) VALUES (?, ?, ?)", (c_type, description, status))
                conn.commit()
                self.log_action("KARGO EKLENDİ", f"{c_type.capitalize()} Kargo: {description} ({status})")
                return True, "Kargo başarıyla eklendi."
        except Exception as e:
            return False, str(e)

    def get_cargos(self, c_type):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, description, status FROM cargos WHERE c_type = ? ORDER BY id DESC", (c_type,))
                return cursor.fetchall()
        except:
            return []

    def update_cargo_status(self, cargo_id, new_status):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE cargos SET status = ? WHERE id = ?", (new_status, cargo_id))
                conn.commit()
                return True, "Kargo durumu güncellendi."
        except Exception as e:
            return False, str(e)

    def delete_cargo(self, cargo_id):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT description FROM cargos WHERE id = ?", (cargo_id,))
                desc = cursor.fetchone()[0]
                cursor.execute("DELETE FROM cargos WHERE id = ?", (cargo_id,))
                conn.commit()
                self.log_action("KARGO SİLİNDİ", f"Kargo kaydı silindi: {desc}")
                return True, "Kargo kaydı silindi."
        except Exception as e:
            return False, str(e)    

    def get_most_profitable_models(self, period="all", limit=5):
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                query = '''
                    SELECT i.model_name, SUM(s.net_income - (s.cost_at_sale * s.quantity_sold)) as profit 
                    FROM sales s 
                    JOIN inventory i ON s.inventory_id = i.id
                '''
                if period == "month":
                    query += " WHERE strftime('%Y-%m', s.sale_date) = strftime('%Y-%m', 'now')"
                elif period == "year":
                    query += " WHERE strftime('%Y', s.sale_date) = strftime('%Y', 'now')"
                
                query += " GROUP BY i.model_name ORDER BY profit DESC LIMIT ?"
                cursor.execute(query, (limit,))
                return cursor.fetchall()
        except Exception as e:
            return []

if __name__ == "__main__":
    db = DBManager()