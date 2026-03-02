import customtkinter as ctk
import os
from PIL import Image
from analyzer import MediaAnalyzer
import threading

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class MediaStudioApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Pro AI Media Studio V3")
        self.geometry("1500x900")
        self.analyzer = MediaAnalyzer()
        self.selected_item = None
        self.current_project = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # 1. Top Toolbar
        self.workspace_toolbar = ctk.CTkFrame(self, height=60, corner_radius=0)
        self.workspace_toolbar.grid(row=0, column=0, columnspan=3, sticky="ew")
        ctk.CTkLabel(self.workspace_toolbar, text="STUDIO AI PRO", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left", padx=20)
        self.project_selector = ctk.CTkOptionMenu(self.workspace_toolbar, values=["Default Project"], command=self.change_project)
        self.project_selector.pack(side="left", padx=10)
        self.btn_new_proj = ctk.CTkButton(self.workspace_toolbar, text="+ New Project", width=100, command=self.create_project_dialog)
        self.btn_new_proj.pack(side="left", padx=10)
        self.update_project_list()

        # 2. Sidebar
        self.sidebar = ctk.CTkFrame(self, width=260, corner_radius=0)
        self.sidebar.grid(row=1, column=0, sticky="nsew")
        ctk.CTkButton(self.sidebar, text="📦 Media Browser", anchor="w", command=lambda: self.select_tab("Browser")).pack(padx=20, pady=(20, 5), fill="x")
        ctk.CTkButton(self.sidebar, text="🤖 AI Insights", anchor="w", command=lambda: self.select_tab("AI")).pack(padx=20, pady=5, fill="x")
        ctk.CTkButton(self.sidebar, text="📊 Analytics", anchor="w", command=lambda: self.select_tab("Stats")).pack(padx=20, pady=5, fill="x")
        ctk.CTkLabel(self.sidebar, text="FILTERS", font=ctk.CTkFont(weight="bold")).pack(padx=20, pady=(20, 5), anchor="w")
        self.filter_tree = ctk.CTkScrollableFrame(self.sidebar, height=350)
        self.filter_tree.pack(padx=20, pady=5, fill="x")

        # 3. Center Tabs
        self.main_container = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_container.grid(row=1, column=1, sticky="nsew", padx=10, pady=10)
        self.main_container.grid_columnconfigure(0, weight=1)
        self.main_container.grid_rowconfigure(0, weight=1)
        self.tabs = {
            "Browser": ctk.CTkFrame(self.main_container, fg_color="transparent"),
            "AI": ctk.CTkFrame(self.main_container, fg_color="transparent"),
            "Stats": ctk.CTkFrame(self.main_container, fg_color="transparent")
        }
        self.setup_browser_tab()
        self.setup_ai_tab()
        self.setup_stats_tab()

        # 4. Right Inspector
        self.inspector = ctk.CTkFrame(self, width=340, corner_radius=0)
        self.inspector.grid(row=1, column=2, sticky="nsew")
        ctk.CTkLabel(self.inspector, text="PROPERTIES", font=ctk.CTkFont(weight="bold")).pack(pady=20)
        self.thumb_preview = ctk.CTkLabel(self.inspector, text="No Selection", width=300, height=220, fg_color="#1a1a1a", corner_radius=10)
        self.thumb_preview.pack(padx=20)
        self.meta_tabs = ctk.CTkTabview(self.inspector, height=450)
        self.meta_tabs.pack(padx=10, pady=10, fill="both", expand=True)
        self.meta_tabs.add("General"); self.meta_tabs.add("Metadata")

        self.select_tab("Browser")
        self.update_filter_tree()

    def setup_browser_tab(self):
        f = self.tabs["Browser"]
        f.grid_columnconfigure(0, weight=1); f.grid_rowconfigure(1, weight=1)
        tb = ctk.CTkFrame(f, height=50, fg_color="transparent"); tb.grid(row=0, column=0, sticky="ew")
        self.search_entry = ctk.CTkEntry(tb, placeholder_text="Search library...", width=400)
        self.search_entry.pack(side="left", padx=10, pady=5)
        self.search_entry.bind("<Return>", lambda e: self.refresh_browser())
        ctk.CTkButton(tb, text="📥 Import", width=80, command=self.import_dialog).pack(side="right", padx=10)
        self.media_grid = ctk.CTkScrollableFrame(f, label_text="Library Browser")
        self.media_grid.grid(row=1, column=0, sticky="nsew")
        for i in range(5): self.media_grid.grid_columnconfigure(i, weight=1)

    def setup_ai_tab(self):
        f = self.tabs["AI"]
        f.grid_columnconfigure(0, weight=1); f.grid_rowconfigure(1, weight=1)
        tb = ctk.CTkFrame(f, height=50, fg_color="transparent"); tb.grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(tb, text="🔍 Find Similar to Selected", command=self.run_similarity).pack(side="left", padx=10)
        ctk.CTkButton(tb, text="👯 Find Duplicates (pHash)", command=self.run_duplicates).pack(side="left", padx=10)
        self.ai_grid = ctk.CTkScrollableFrame(f, label_text="AI Analysis Results")
        self.ai_grid.grid(row=1, column=0, sticky="nsew")
        for i in range(5): self.ai_grid.grid_columnconfigure(i, weight=1)

    def run_similarity(self):
        if not self.selected_item: return
        for w in self.ai_grid.winfo_children(): w.destroy()
        res = self.analyzer.find_similar(self.selected_item.id)
        self._draw_items(self.ai_grid, [r[0] for r in res])

    def run_duplicates(self):
        for w in self.ai_grid.winfo_children(): w.destroy()
        dupes_groups = self.analyzer.find_duplicates()
        all_dupes = []
        for g in dupes_groups: all_dupes.extend(g)
        self._draw_items(self.ai_grid, all_dupes)

    def setup_stats_tab(self):
        f = self.tabs["Stats"]
        self.stats_canvas = ctk.CTkLabel(f, text="Click Refresh to generate charts")
        self.stats_canvas.pack(pady=50, fill="both", expand=True)
        ctk.CTkButton(f, text="🔄 Refresh Analytics", command=self.refresh_stats).pack(pady=20)

    def select_tab(self, name):
        for k, v in self.tabs.items():
            if k == name: v.grid(row=0, column=0, sticky="nsew")
            else: v.grid_forget()
        if name == "Browser": self.refresh_browser()

    def import_dialog(self):
        d = ctk.CTkInputDialog(text="Folder Path:", title="Import Media")
        p = d.get_input()
        if p and os.path.isdir(p):
            def bg():
                files = self.analyzer.scan_directory(p)
                for f, t in files: self.analyzer.process_and_save(f, t, project_id=self.current_project.id if self.current_project else None)
                self.after(0, self.refresh_browser); self.after(0, self.update_filter_tree)
            threading.Thread(target=bg, daemon=True).start()

    def refresh_browser(self, items=None):
        for w in self.media_grid.winfo_children(): w.destroy()
        if items is None:
            items = self.analyzer.search_items(query=self.search_entry.get(), project_id=self.current_project.id if self.current_project else None)
        self._draw_items(self.media_grid, items)

    def _draw_items(self, container, items):
        for i, item in enumerate(items):
            r, c = divmod(i, 5)
            card = ctk.CTkFrame(container, width=190, height=230, corner_radius=8); card.grid(row=r, column=c, padx=8, pady=8, sticky="nsew")
            card.grid_propagate(False)
            if item.thumbnail_path and os.path.exists(item.thumbnail_path):
                img = ctk.CTkImage(Image.open(item.thumbnail_path), size=(170, 130))
                ctk.CTkButton(card, image=img, text="", fg_color="transparent", command=lambda it=item: self.inspect_item(it)).pack(pady=10)
            else:
                ctk.CTkButton(card, text="MEDIA", height=130, command=lambda it=item: self.inspect_item(it)).pack(pady=10, fill="x", padx=10)
            ctk.CTkLabel(card, text=item.filename, font=ctk.CTkFont(size=11), wraplength=170).pack()

    def inspect_item(self, item):
        self.selected_item = item
        if item.thumbnail_path and os.path.exists(item.thumbnail_path):
            self.thumb_preview.configure(image=ctk.CTkImage(Image.open(item.thumbnail_path), size=(300, 220)), text="")
        else: self.thumb_preview.configure(image=None, text="No Preview")
        g = self.meta_tabs.tab("General"); m = self.meta_tabs.tab("Metadata")
        for tab in [g, m]:
            for w in tab.winfo_children(): w.destroy()
        ctk.CTkLabel(g, text=f"File: {item.filename}", wraplength=280, font=ctk.CTkFont(weight="bold")).pack(pady=10)
        ctk.CTkLabel(g, text=f"Type: {item.file_type} | Size: {item.file_size/1024:.1f} KB").pack()
        txt = ctk.CTkTextbox(m, height=350, width=300); txt.pack()
        meta_str = ""
        for k, v in (item.metadata_json or {}).items(): meta_str += f"• {k}: {v}\n"
        txt.insert("0.0", meta_str); txt.configure(state="disabled")

    def update_filter_tree(self):
        for w in self.filter_tree.winfo_children(): w.destroy()
        for f in self.analyzer.get_all_folders():
            ctk.CTkButton(self.filter_tree, text=f"📁 {os.path.basename(f)}", fg_color="transparent", anchor="w", command=lambda p=f: self.refresh_browser(items=self.analyzer.search_items(folder=p))).pack(fill="x")

    def refresh_stats(self):
        p = "stats.png"
        if self.analyzer.generate_stats_plot(p):
            self.stats_canvas.configure(image=ctk.CTkImage(Image.open(p), size=(800, 500)), text="")

    def update_project_list(self):
        ps = self.analyzer.list_projects(); names = [p.name for p in ps] if ps else ["Default Project"]
        self.project_selector.configure(values=names)

    def change_project(self, name):
        ps = self.analyzer.list_projects()
        self.current_project = next((p for p in ps if p.name == name), None)
        self.refresh_browser()

    def create_project_dialog(self):
        n = ctk.CTkInputDialog(text="Project Name:", title="New Project").get_input()
        if n: self.analyzer.create_project(n); self.update_project_list()

if __name__ == "__main__":
    app = MediaStudioApp(); app.mainloop()
