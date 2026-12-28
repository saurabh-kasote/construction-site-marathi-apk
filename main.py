import os
import sqlite3
from datetime import date

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.core.window import Window

PREFILLED_RENTED = ["प्लेट", "शिखंजे", "जॅक", "स्पॅन", "छोटे मशीन"]
PREFILLED_PURCHASED = ["Plywood", "फळी आणि पट्टी", "बांबू"]
DEFAULT_SITES = ["स्टोअर रूम", "कोल्हापूर साईट", "पुणे साईट"]


def find_devanagari_font():
    candidates = [
        "/system/fonts/NotoSansDevanagari-Regular.ttf",
        "C:/Windows/Fonts/Nirmala.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


FONT_NAME = find_devanagari_font()


def lbl(text, **kwargs):
    if FONT_NAME and "font_name" not in kwargs:
        kwargs["font_name"] = FONT_NAME
    return Label(text=text, **kwargs)


def btn(text, **kwargs):
    if FONT_NAME and "font_name" not in kwargs:
        kwargs["font_name"] = FONT_NAME
    return Button(text=text, **kwargs)


def spn(**kwargs):
    if FONT_NAME and "font_name" not in kwargs:
        kwargs["font_name"] = FONT_NAME
    return Spinner(**kwargs)


def txt(**kwargs):
    if FONT_NAME and "font_name" not in kwargs:
        kwargs["font_name"] = FONT_NAME
    return TextInput(**kwargs)


class ConstructionMobileApp(App):
    def build(self):
        Window.clearcolor = (0.95, 0.96, 0.98, 1)
        os.makedirs(self.user_data_dir, exist_ok=True)
        self.db_path = os.path.join(self.user_data_dir, "construction_site.db")
        self.init_db()

        root = BoxLayout(orientation="vertical", padding=6, spacing=6)

        top = BoxLayout(size_hint_y=None, height=48, spacing=6)
        self.site_filter = spn(
            text="सर्व साईट्स",
            values=["सर्व साईट्स"] + self.get_sites(),
            size_hint_x=0.45,
        )
        self.site_filter.bind(text=lambda *_: self.refresh_all())

        add_site_btn = btn("+ साईट", background_color=(0.15, 0.39, 0.92, 1), size_hint_x=0.27)
        add_site_btn.bind(on_release=self.open_add_site_popup)

        del_site_btn = btn("डिलीट", background_color=(0.86, 0.15, 0.15, 1), size_hint_x=0.28)
        del_site_btn.bind(on_release=self.delete_selected_site)

        top.add_widget(self.site_filter)
        top.add_widget(add_site_btn)
        top.add_widget(del_site_btn)
        root.add_widget(top)

        tabs = TabbedPanel(do_default_tab=False, tab_height=44)
        if FONT_NAME:
            tabs.font_name = FONT_NAME

        self.tab_rented = TabbedPanelItem(text="भाड्याचे")
        self.tab_purchased = TabbedPanelItem(text="विकत")
        self.tab_workers = TabbedPanelItem(text="कामगार")

        self.tab_rented.add_widget(self._build_rented_ui())
        self.tab_purchased.add_widget(self._build_purchased_ui())
        self.tab_workers.add_widget(self._build_workers_ui())

        tabs.add_widget(self.tab_rented)
        tabs.add_widget(self.tab_purchased)
        tabs.add_widget(self.tab_workers)
        root.add_widget(tabs)

        self.refresh_all()
        return root

    def conn(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS sites (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL)")
            c.execute("""
                CREATE TABLE IF NOT EXISTS rented (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    material TEXT NOT NULL, site TEXT NOT NULL, rate REAL DEFAULT 0,
                    qty REAL DEFAULT 1, date_taken TEXT, date_return TEXT, status TEXT DEFAULT 'चालू'
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS purchased (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    material TEXT NOT NULL, site TEXT NOT NULL, qty REAL DEFAULT 1,
                    date_bought TEXT, unit_price REAL DEFAULT 0
                )
            """)
            c.execute("""
                CREATE TABLE IF NOT EXISTS workers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL, role TEXT DEFAULT 'मजूर', site TEXT NOT NULL,
                    wage REAL DEFAULT 0, present INTEGER DEFAULT 1
                )
            """)
            for s in DEFAULT_SITES:
                c.execute("INSERT OR IGNORE INTO sites (name) VALUES (?)", (s,))

    def get_sites(self):
        with self.conn() as c:
            return [r[0] for r in c.execute("SELECT name FROM sites ORDER BY id").fetchall()]

    def open_add_site_popup(self, *_):
        box = BoxLayout(orientation="vertical", padding=10, spacing=8)
        inp = txt(hint_text="साईटचे नाव", multiline=False)
        save_btn = btn("जतन करा", background_color=(0.09, 0.64, 0.29, 1))
        box.add_widget(inp)
        box.add_widget(save_btn)
        pop = Popup(title="नवीन साईट", content=box, size_hint=(0.85, 0.35))

        def save(*_):
            name = inp.text.strip()
            if name:
                with self.conn() as c:
                    c.execute("INSERT OR IGNORE INTO sites (name) VALUES (?)", (name,))
            pop.dismiss()
            self.refresh_all()

        save_btn.bind(on_release=save)
        pop.open()

    def delete_selected_site(self, *_):
        sel = self.site_filter.text
        if sel in ("सर्व साईट्स", "स्टोअर रूम"):
            return
        with self.conn() as c:
            c.execute("DELETE FROM sites WHERE name=?", (sel,))
            c.execute("DELETE FROM rented WHERE site=?", (sel,))
            c.execute("DELETE FROM purchased WHERE site=?", (sel,))
            c.execute("DELETE FROM workers WHERE site=?", (sel,))
        self.site_filter.text = "सर्व साईट्स"
        self.refresh_all()

    def _build_rented_ui(self):
        box = BoxLayout(orientation="vertical", spacing=6, padding=4)
        grid = GridLayout(cols=2, size_hint_y=None, height=130, spacing=4)
        self.r_mat = spn(text=PREFILLED_RENTED[0], values=PREFILLED_RENTED)
        self.r_site = spn(text="स्टोअर रूम", values=DEFAULT_SITES)
        self.r_qty = txt(text="1", multiline=False, input_filter="float")
        self.r_rate = txt(text="0", multiline=False, input_filter="float")
        add_b = btn("+ भाड्याचे जोडा", background_color=(0.15, 0.39, 0.92, 1))
        add_b.bind(on_release=self.add_rented)
        clr_b = btn("परत केलेले हटवा", background_color=(0.5, 0.11, 0.11, 1))
        clr_b.bind(on_release=self.clear_returned)
        for w in (self.r_mat, self.r_site, self.r_qty, self.r_rate, add_b, clr_b):
            grid.add_widget(w)
        box.add_widget(grid)

        scroll = ScrollView()
        self.rented_list = BoxLayout(orientation="vertical", size_hint_y=None, spacing=4)
        self.rented_list.bind(minimum_height=self.rented_list.setter("height"))
        scroll.add_widget(self.rented_list)
        box.add_widget(scroll)
        return box

    def add_rented(self, *_):
        qty = float(self.r_qty.text or 1)
        rate = float(self.r_rate.text or 0)
        with self.conn() as c:
            c.execute(
                "INSERT INTO rented (material, site, rate, qty, date_taken, status) VALUES (?, ?, ?, ?, ?, 'चालू')",
                (self.r_mat.text, self.r_site.text, rate, qty, str(date.today())),
            )
        self.refresh_all()

    def toggle_rented(self, row_id, cur_status):
        new_status = "परत केले" if cur_status == "चालू" else "चालू"
        with self.conn() as c:
            c.execute("UPDATE rented SET status=? WHERE id=?", (new_status, row_id))
        self.refresh_all()

    def delete_rented(self, row_id):
        with self.conn() as c:
            c.execute("DELETE FROM rented WHERE id=?", (row_id,))
        self.refresh_all()

    def clear_returned(self, *_):
        with self.conn() as c:
            c.execute("DELETE FROM rented WHERE status='परत केले'")
        self.refresh_all()

    def _build_purchased_ui(self):
        box = BoxLayout(orientation="vertical", spacing=6, padding=4)
        grid = GridLayout(cols=2, size_hint_y=None, height=130, spacing=4)
        self.p_mat = spn(text=PREFILLED_PURCHASED[0], values=PREFILLED_PURCHASED)
        self.p_site = spn(text="स्टोअर रूम", values=DEFAULT_SITES)
        self.p_qty = txt(text="1", multiline=False, input_filter="float")
        self.p_price = txt(text="0", multiline=False, input_filter="float")
        add_b = btn("+ विकतचे जोडा", background_color=(0.09, 0.64, 0.29, 1))
        add_b.bind(on_release=self.add_purchased)
        self.p_total_lbl = lbl("एकूण: ₹0", color=(0.05, 0.46, 0.43, 1), bold=True)
        for w in (self.p_mat, self.p_site, self.p_qty, self.p_price, add_b, self.p_total_lbl):
            grid.add_widget(w)
        box.add_widget(grid)

        scroll = ScrollView()
        self.purchased_list = BoxLayout(orientation="vertical", size_hint_y=None, spacing=4)
        self.purchased_list.bind(minimum_height=self.purchased_list.setter("height"))
        scroll.add_widget(self.purchased_list)
        box.add_widget(scroll)
        return box

    def add_purchased(self, *_):
        qty = float(self.p_qty.text or 1)
        price = float(self.p_price.text or 0)
        with self.conn() as c:
            c.execute(
                "INSERT INTO purchased (material, site, qty, date_bought, unit_price) VALUES (?, ?, ?, ?, ?)",
                (self.p_mat.text, self.p_site.text, qty, str(date.today()), price),
            )
        self.refresh_all()

    def delete_purchased(self, row_id):
        with self.conn() as c:
            c.execute("DELETE FROM purchased WHERE id=?", (row_id,))
        self.refresh_all()

    def _build_workers_ui(self):
        box = BoxLayout(orientation="vertical", spacing=6, padding=4)
        grid = GridLayout(cols=2, size_hint_y=None, height=130, spacing=4)
        self.w_name = txt(hint_text="कामगाराचे नाव", multiline=False)
        self.w_site = spn(text="कोल्हापूर साईट", values=DEFAULT_SITES)
        self.w_wage = txt(text="500", multiline=False, input_filter="float")
        add_b = btn("+ कामगार जोडा", background_color=(0.15, 0.39, 0.92, 1))
        add_b.bind(on_release=self.add_worker)
        for w in (self.w_name, self.w_site, self.w_wage, add_b):
            grid.add_widget(w)
        box.add_widget(grid)

        scroll = ScrollView()
        self.worker_list = BoxLayout(orientation="vertical", size_hint_y=None, spacing=4)
        self.worker_list.bind(minimum_height=self.worker_list.setter("height"))
        scroll.add_widget(self.worker_list)
        box.add_widget(scroll)
        return box

    def add_worker(self, *_):
        name = self.w_name.text.strip()
        if not name:
            return
        wage = float(self.w_wage.text or 0)
        with self.conn() as c:
            c.execute("INSERT INTO workers (name, site, wage, present) VALUES (?, ?, ?, 1)", (name, self.w_site.text, wage))
        self.w_name.text = ""
        self.refresh_all()

    def toggle_worker(self, row_id, cur_p):
        with self.conn() as c:
            c.execute("UPDATE workers SET present=? WHERE id=?", (0 if cur_p else 1, row_id))
        self.refresh_all()

    def delete_worker(self, row_id):
        with self.conn() as c:
            c.execute("DELETE FROM workers WHERE id=?", (row_id,))
        self.refresh_all()

    def refresh_all(self):
        sites = self.get_sites()
        self.site_filter.values = ["सर्व साईट्स"] + sites
        self.r_site.values = sites
        self.p_site.values = sites
        self.w_site.values = sites

        sf = self.site_filter.text
        where = "" if sf == "सर्व साईट्स" else " WHERE site=?"
        args = () if sf == "सर्व साईट्स" else (sf,)

        with self.conn() as c:
            self.rented_list.clear_widgets()
            for rid, mat, site, qty, rate, st in c.execute(f"SELECT id, material, site, qty, rate, status FROM rented{where}", args):
                row = BoxLayout(size_hint_y=None, height=44, spacing=4)
                row.add_widget(lbl(f"{mat} | {site} | {qty} | ₹{qty*rate:.0f} | {st}", color=(0.1, 0.1, 0.1, 1)))
                tb = btn("परत" if st == "चालू" else "चालू", size_hint_x=0.22, background_color=(0.96, 0.62, 0.04, 1))
                tb.bind(on_release=lambda _, i=rid, s=st: self.toggle_rented(i, s))
                db = btn("X", size_hint_x=0.14, background_color=(0.86, 0.15, 0.15, 1))
                db.bind(on_release=lambda _, i=rid: self.delete_rented(i))
                row.add_widget(tb)
                row.add_widget(db)
                self.rented_list.add_widget(row)

            self.purchased_list.clear_widgets()
            total_inv = 0.0
            for pid, mat, site, qty, up in c.execute(f"SELECT id, material, site, qty, unit_price FROM purchased{where}", args):
                tot = qty * up
                total_inv += tot
                row = BoxLayout(size_hint_y=None, height=44, spacing=4)
                row.add_widget(lbl(f"{mat} | {site} | {qty} | ₹{tot:.0f}", color=(0.1, 0.1, 0.1, 1)))
                db = btn("X", size_hint_x=0.16, background_color=(0.86, 0.15, 0.15, 1))
                db.bind(on_release=lambda _, i=pid: self.delete_purchased(i))
                row.add_widget(db)
                self.purchased_list.add_widget(row)
            self.p_total_lbl.text = f"एकूण: ₹{total_inv:,.0f}"

            self.worker_list.clear_widgets()
            for wid, name, site, wage, pres in c.execute(f"SELECT id, name, site, wage, present FROM workers{where}", args):
                st = "उपस्थित" if pres else "अनुपस्थित"
                row = BoxLayout(size_hint_y=None, height=44, spacing=4)
                row.add_widget(lbl(f"{name} | {site} | ₹{wage:.0f} | {st}", color=(0.1, 0.1, 0.1, 1)))
                tb = btn("हजेरी", size_hint_x=0.22, background_color=(0.01, 0.52, 0.78, 1))
                tb.bind(on_release=lambda _, i=wid, p=pres: self.toggle_worker(i, p))
                db = btn("X", size_hint_x=0.14, background_color=(0.86, 0.15, 0.15, 1))
                db.bind(on_release=lambda _, i=wid: self.delete_worker(i))
                row.add_widget(tb)
                row.add_widget(db)
                self.worker_list.add_widget(row)


if __name__ == "__main__":
    ConstructionMobileApp().run()
