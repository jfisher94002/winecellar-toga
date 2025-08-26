import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW
from winecellar.data import db


class HomeView(toga.Box):
    def __init__(self, app):
        super().__init__(style=Pack(direction=COLUMN, margin=12))
        self.app = app
        
        self.table = toga.Table(headings=["Name", "Vintage", "Region"], style=Pack(flex=1))
        exit_btn = toga.Button("Exit App", on_press=self.exit_app, style=Pack(margin_top=8))
        
        self.add(self.table)
        self.add(exit_btn)
        self.refresh()

    def exit_app(self, widget):
        """Exit the application"""
        self.app.exit()

    def refresh(self):
        conn = self.app.conn
        self.table.data = []
        for row in db.list_wines(conn, limit=200):
            self.table.data.append([
                row["name"],
                row["vintage"] or "",
                row["region"] or ""
            ])


class AddView(toga.Box):
    def __init__(self, app):
        super().__init__()
        self.app = app

        def row(lbl, widget):
            box = toga.Box()
            label = toga.Label(lbl)
            
            # Apply styles after creation
            box.style.update(direction=ROW, align_items="center", margin=8)
            label.style.update(width=140)
            
            box.add(label)
            box.add(widget)
            return box

        # Create widgets first
        self.name = toga.TextInput(placeholder="e.g., Chateau Margaux")
        self.wine_name = toga.TextInput(placeholder="e.g., Grand Vin")
        self.varietals = toga.TextInput(placeholder="e.g., Cabernet Sauvignon, Merlot")
        self.vintage = toga.TextInput(placeholder="e.g., 2018, NV")
        self.region = toga.TextInput(placeholder="e.g., Margaux")
        self.country = toga.TextInput(placeholder="e.g., France")
        self.quantity = toga.NumberInput(step=1)
        save_btn = toga.Button("Save", on_press=self.save)

        # Apply styles after creation
        self.style.update(direction=COLUMN, margin=12)
        self.name.style.update(flex=1)
        self.wine_name.style.update(flex=1)
        self.varietals.style.update(flex=1)
        self.vintage.style.update(width=120)
        self.region.style.update(flex=1)
        self.country.style.update(flex=1)
        self.quantity.style.update(width=120)
        save_btn.style.update(width=120, margin_top=6)
        
        self.quantity.value = 1

        # layout in creation order = tab order
        self.add(row("Winery (required)", self.name))
        self.add(row("Wine name", self.wine_name))
        self.add(row("Varietals", self.varietals))
        self.add(row("Vintage", self.vintage))
        self.add(row("Region", self.region))
        self.add(row("Country", self.country))
        self.add(row("Quantity (bottles)", self.quantity))
        self.add(save_btn)

    def save(self, widget):
        name = (self.name.value or "").strip()
        if not name:
            self.app.main_window.info_dialog("Missing required field", "Winery is required.")
            return

        wid = db.add_wine(
            self.app.conn,
            name=name,
            wine_name=(self.wine_name.value or None),
            varietals=(self.varietals.value or None),
            vintage=(self.vintage.value or None),
            region=(self.region.value or None),
            country=(self.country.value or None),
        )

        q = int(self.quantity.value or 1)
        for _i in range(max(1, q)):
            db.add_bottle(self.app.conn, wid)

        # clear & go home
        for field in (self.name, self.wine_name, self.varietals, self.vintage, self.region, self.country):
            field.value = ""
        self.quantity.value = 1
        self.app.show_home()


class SearchView(toga.Box):
    def __init__(self, app):
        super().__init__()
        self.app = app

        # ── Top row: [ Query input | Vintage input | Clear ]
        top = toga.Box()

        self.q = toga.TextInput(placeholder="Search text (e.g., margaux AND 2016)")
        self.vintage = toga.NumberInput(step=1)
        clear_btn = toga.Button("Clear", on_press=self._clear)

        # Apply styles after creation
        self.style.update(direction=COLUMN, margin=12)
        top.style.update(direction=ROW, margin=8, margin_bottom=8)
        self.q.style.update(flex=1)
        self.vintage.style.update(width=110)
        clear_btn.style.update(width=80)

        # Set event handlers after style setup
        self.q.on_change = self._on_query_change
        self.vintage.on_change = self._on_query_change

        top.add(self.q)
        top.add(self.vintage)
        top.add(clear_btn)

        # ── Results table
        self.results = toga.Table(headings=["Name", "Vintage", "Region"])
        self.results.style.update(flex=1)

        self.add(top)
        self.add(self.results)

    def _on_query_change(self, widget):
        # Simple approach: just call search directly (no debounce for now)
        self._do_search()

    def _do_search(self):
        q = (self.q.value or "").strip()
        if not q:
            self.results.data = []
            return

        try:
            # Optional: if vintage is set, append it to the query
            v = int(self.vintage.value) if self.vintage.value else None
            if v:
                q += f" AND {v}"

            rows = db.search_wines(self.app.conn, q)
            self.results.data = []
            for row in rows:
                self.results.data.append([
                    row["name"],
                    row["vintage"] or "",
                    row["region"] or ""
                ])
        except Exception as e:
            # FTS query might fail; show empty results
            self.results.data = []

    def _clear(self, widget):
        self.q.value = ""
        self.vintage.value = None
        self.results.data = []


class WineCellarApp(toga.App):
    def startup(self):
        self.conn = db.connect()

        # Views
        self.home = HomeView(self)
        self.addview = AddView(self)
        self.search = SearchView(self)

        # Main window + top-level nav
        self.main_window = toga.MainWindow(title=self.formal_name, size=(800, 600))
        
        self.nav = toga.OptionContainer(
            content=[
                toga.OptionItem("Home", self.home),
                toga.OptionItem("Add", self.addview),
                toga.OptionItem("Search", self.search)
            ]
        )
        
        # Apply styles after creation
        self.nav.style.update(flex=1, width=800, height=600)
        
        self.main_window.content = self.nav
        self.nav.on_select = self._on_tab_changed
        self.main_window.show()
        try:
            self.main_window.size = (800, 600)
        except:
            pass  # Ignore if not supported

    def show_home(self):
        self.home.refresh()
        self.nav.current_tab = "Home"
        
    def _on_tab_changed(self, widget):
        # If "Home" is selected, refresh the list
        try:
            current = self.nav.current_tab
            # Check if "Home" tab is selected (could be index 0 or text "Home")
            if current == 0 or current == "Home":
                self.home.refresh()
        except Exception:
            pass

def main():
    return WineCellarApp("WineCellar", "com.example.winecellar")
